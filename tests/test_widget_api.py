import asyncio
from copy import deepcopy
from dataclasses import replace
import json
import re
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from uuid import UUID

import httpx
from openai import APIConnectionError, APITimeoutError

import main
import panel_api
import widget_api
from core.recommendation_errors import RecommendationDataError
from core.admin_products import ProductInUse
from core.admin_recipes import RecipeNotFound
from core.catalog_brand import Brand, BrandNotFound
from core.widget_access import AccessSettings, WidgetInactive
from core.widget_theme import DEFAULT_THEME


def model_response(arguments=None, *, content=None):
    calls = [] if arguments is None else [
        SimpleNamespace(function=SimpleNamespace(name="get_recommendations", arguments=arguments))
    ]
    message = SimpleNamespace(tool_calls=calls, content=content, refusal=None)
    return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="tool_calls" if calls else "stop")])


class WidgetApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        demo = patch.object(panel_api, "LOCAL_DEMO", True)
        demo.start()
        self.addCleanup(demo.stop)
        self.enterContext(patch.object(widget_api, "_configured_brand", return_value=Brand(1, "winiary", "Winiary")))
        self.enterContext(patch.object(widget_api, "require_active_widget", return_value=AccessSettings(enabled=True)))
        self.browser = httpx.AsyncClient(transport=httpx.ASGITransport(app=widget_api.app), base_url="http://localhost",
                                         headers={"Origin": "http://localhost"})
        self.addAsyncCleanup(self.browser.aclose)
        self.model = Mock()
        sdk = patch.object(main.client, "with_options", return_value=self.model)
        self.sdk = sdk.start()
        self.addCleanup(sdk.stop)

    async def post(self, message):
        return await self.browser.post(widget_api.ENDPOINT, json={"message": message})

    def response_body(self, response, status, kind, code=None):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(response.headers["content-type"].split(";")[0], "application/json")
        body = response.json()
        UUID(body["request_id"])
        self.assertEqual(body["status"], kind)
        expected = {"request_id", "status", "recommendations" if kind == "recommendations" else "message"}
        if code is not None:
            expected.add("code")
            self.assertEqual(body["code"], code)
        self.assertEqual(set(body), expected)
        return body

    async def test_panel_entry_points_and_working_recipe_list(self):
        root = await self.browser.get("/")
        self.assertEqual((root.status_code, root.headers["location"]), (307, "/admin"))
        for path, marker in (("/admin", 'id="recipe-list"'), ("/demo/winiary", 'id="chat-launcher"'),
                             ("/widget", 'id="question-form"')):
            with self.subTest(path=path):
                page = await self.browser.get(path)
                self.assertEqual(page.status_code, 200)
                self.assertIn(marker, page.text)

        records = {"recipes": [
            dict(recipe_id="R001", title_pl="Jeden", category="obiad", time_min=30, servings=2),
            dict(recipe_id="R002", title_pl="Dwa", category="lunch", time_min=15, servings=1),
        ], "writes_enabled": True}
        with patch.object(widget_api, "list_recipes", return_value=records):
            response = await self.browser.get("/api/admin/recipes")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(response.json(), records)
        self.assertEqual((await self.browser.put("/api/admin/recipes", json={})).status_code, 405)
        self.sdk.assert_not_called()

    async def test_widget_theme_public_read_and_admin_write_have_distinct_contracts(self):
        with patch.object(widget_api, "read_widget_theme", return_value=DEFAULT_THEME):
            public = await self.browser.get("/api/widget/theme")
            admin = await self.browser.get("/api/admin/widget-theme")
        self.assertEqual(public.status_code, 200)
        self.assertEqual(public.json(), {"theme": DEFAULT_THEME})
        self.assertEqual(public.headers["cache-control"], "no-store")
        self.assertEqual(admin.status_code, 200)
        self.assertIn("georgia", admin.json()["options"]["fonts"])
        self.assertEqual((await self.browser.put("/api/widget/theme", json=DEFAULT_THEME)).status_code, 405)
        with patch.object(widget_api, "save_widget_theme", return_value=DEFAULT_THEME) as save:
            result = await self.browser.put("/api/admin/widget-theme", json=DEFAULT_THEME)
        self.assertEqual((result.status_code, result.json()), (200, {"theme": DEFAULT_THEME}))
        save.assert_called_once_with(DEFAULT_THEME)

    async def test_theme_documents_use_one_revision_for_styles_and_iframes(self):
        revisions = set()
        for path in ("/admin", "/demo/winiary", "/embed/winiary", "/widget?preview=1"):
            response = await self.browser.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["cache-control"], "no-store")
            assets = re.findall(r'"/assets/[^"?]+\.(?:css|js)([^"]*)"', response.text)
            self.assertTrue(assets)
            for suffix in assets:
                self.assertRegex(suffix, r"^\?v=[0-9a-f]{16}$")
                revisions.add(suffix.removeprefix("?v="))
            if path == "/admin":
                self.assertRegex(response.text, r'/widget\?preview=1&amp;v=[0-9a-f]{16}"')
            elif path in ("/demo/winiary", "/embed/winiary"):
                self.assertRegex(response.text, r'/widget\?host=demo&amp;v=[0-9a-f]{16}"')
        self.assertEqual(len(revisions), 1)

    async def test_public_brand_is_bound_to_its_widget_routes(self):
        brand = Brand(2, "knorr", "Knorr")
        with patch.object(widget_api, "_configured_brand", return_value=brand) as brand_lookup:
            demo = await self.browser.get("/demo/knorr")
            widget = await self.browser.get("/widget/knorr")
            with patch.object(widget_api, "load_active_publication", return_value=(20, widget_api.CATALOG)) as active, \
                    patch.object(widget_api, "resolve_recommendations", return_value=main.RecommendationAnswer(
                        "no_search", main.NO_TOOL_RESPONSE,
                    )) as resolve:
                answer = await self.browser.post("/api/v1/widgets/knorr/recommendations", json={"message": "Lunch"})
            active.assert_called_once_with(brand)
            self.assertEqual(resolve.call_args.args, ("Lunch", "Knorr"))
            self.assertTrue(all(call.args == ("knorr",) for call in brand_lookup.call_args_list))
        self.assertIn("Katalog Knorr", widget.text)
        self.assertIn('src="/widget/knorr?host=demo', demo.text)
        self.assertIn('data-recommendations-endpoint="/api/v1/widgets/knorr/recommendations"', widget.text)
        self.response_body(answer, 200, "no_search")
        with patch.object(widget_api, "_configured_brand", side_effect=BrandNotFound):
            self.assertEqual((await self.browser.get("/demo/unknown")).status_code, 404)
            answer = await self.browser.post("/api/v1/widgets/unknown/recommendations", json={"message": "Lunch"})
        self.response_body(answer, 404, "error", "brand_not_found")

    async def test_embed_page_keeps_theme_and_frame_on_the_requested_brand(self):
        brand = Brand(2, "knorr", "Knorr")
        with patch.object(widget_api, "_configured_brand", return_value=brand) as lookup:
            response = await self.browser.get("/embed/knorr?parent_origin=http://example.test&brand=winiary")
        lookup.assert_called_once_with("knorr")
        self.assertEqual(response.status_code, 200)
        self.assertIn('data-theme-endpoint="/api/widget/knorr/theme"', response.text)
        self.assertIn('src="/widget/knorr?host=demo', response.text)
        self.assertNotIn("example.test", response.text)
        self.assertNotIn("x-frame-options", response.headers)

    async def test_embed_returns_not_found_for_an_unknown_brand(self):
        with patch.object(widget_api, "_configured_brand", side_effect=BrandNotFound):
            response = await self.browser.get("/embed/unknown")
        self.assertEqual(response.status_code, 404)

    async def test_public_frames_and_aliases_use_the_saved_policy(self):
        access = AccessSettings(enabled=True, allowed_origins=("https://stage.example.test",))
        with patch.object(widget_api, "_configured_brand", return_value=Brand(1, "winiary", "Winiary")), \
                patch.object(widget_api, "require_active_widget", return_value=access) as guard:
            for path in ("/embed/winiary", "/widget/winiary", "/widget", "/demo/winiary"):
                response = await self.browser.get(path + "?parent_origin=https://other.example.test")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["content-security-policy"],
                                 "frame-ancestors 'self' https://stage.example.test")
                self.assertEqual(response.headers["cache-control"], "no-store")
            self.assertEqual(guard.call_count, 4)
            guard.assert_called_with(1)

    async def test_inactive_brand_stops_frames_and_recommendations(self):
        with patch.object(widget_api, "_configured_brand", return_value=Brand(1, "winiary", "Winiary")), \
                patch.object(widget_api, "require_active_widget", side_effect=WidgetInactive), \
                patch.object(widget_api, "load_active_publication") as publication, \
                patch.object(widget_api, "resolve_recommendations") as routing:
            for path in ("/embed/winiary", "/widget/winiary", "/widget", "/demo/winiary"):
                response = await self.browser.get(path)
                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.headers["content-security-policy"], "frame-ancestors 'none'")
            for path in (widget_api.ENDPOINT, "/api/v1/widgets/winiary/recommendations"):
                response = await self.browser.post(path, json={"message": "Podaj obiad."})
                self.response_body(response, 403, "error", "widget_inactive")
            publication.assert_not_called()
            routing.assert_not_called()

    async def test_admin_brand_comes_from_server_configuration(self):
        with patch.object(widget_api, "ADMIN_BRAND_SLUG", "knorr"), \
                patch.object(widget_api, "get_recipe_card", return_value=None) as recipe:
            response = await self.browser.get("/api/admin/recipes/R069?brand_slug=winiary")
        self.assertEqual(response.status_code, 404)
        recipe.assert_called_once_with("R069", brand_slug="knorr")

    async def test_invalid_widget_theme_is_rejected_before_opening_transaction(self):
        invalid = DEFAULT_THEME | {"font_size": True, "desktop_width": 561, "font_family": [], "accent_color": "#12345"}
        with patch("core.widget_theme.SessionLocal") as sessions:
            response = await self.browser.put("/api/admin/widget-theme", json=invalid)
            override = await self.browser.put("/api/admin/widget-theme", json=DEFAULT_THEME | {"client_id": 2})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(set(response.json()["fields"]), {"font_size", "desktop_width", "font_family", "accent_color"})
        self.assertEqual(override.status_code, 422)
        sessions.begin.assert_not_called()

    async def test_invalid_recipe_identifies_fields_before_snapshot_or_write(self):
        data = {
            "title_pl": "Zupa", "category": "lunch", "dish_type": "zupa", "time_min": 12.5, "servings": 2,
            "ingredients_data": [{"concept_id": "C007", "sku_ml": 0}],
            "steps_pl": [""],
        }
        with patch("core.admin_recipes.SessionLocal") as sessions:
            response = await self.browser.post("/api/admin/recipes", json=data)
            sessions.begin.assert_not_called()
        self.assertEqual(response.status_code, 422)
        self.assertEqual(set(response.json()["fields"]), {
            "time_min", "ingredients_data[0].sku_ml", "ingredients_data[0].sku_form", "steps_pl[0]",
        })

    async def test_recipe_preview_and_save_have_separate_operations(self):
        data = {
            "ingredients_data": [{"concept_id": "C007", "sku_ml": 120, "sku_form": "prepared"}],
            "steps_pl": ["Podgrzej wywar."],
        }
        with patch.object(widget_api, "preview_recipe", return_value=data) as preview, \
                patch.object(widget_api, "add_recipe", return_value="R181") as add:
            response = await self.browser.post("/api/admin/recipes/preview", json=data)
            self.assertEqual((response.status_code, response.json()), (200, {"recipe": data}))
            preview.assert_called_once_with(data)
            add.assert_not_called()
            response = await self.browser.post("/api/admin/recipes", json=data)
        add.assert_called_once_with(data)
        self.assertEqual((response.status_code, response.json()), (201, {"id": "R181"}))

    async def test_recipe_edit_preview_update_and_delete_use_the_existing_id(self):
        path = "/api/admin/recipes/R181"
        changes = {"title_pl": "Nowa nazwa"}
        with patch.object(widget_api, "preview_recipe", return_value=changes) as preview, \
                patch.object(widget_api, "update_recipe", return_value="R181") as update, \
                patch.object(widget_api, "delete_recipe", side_effect=["R181", RecipeNotFound]) as delete:
            response = await self.browser.post(path + "/preview", json=changes)
            self.assertEqual((response.status_code, response.json()), (200, {"recipe": changes}))
            preview.assert_called_once_with(changes, recipe_id="R181")
            response = await self.browser.patch(path, json=changes)
            self.assertEqual((response.status_code, response.json()), (200, {"id": "R181"}))
            update.assert_called_once_with("R181", changes)
            response = await self.browser.delete(path)
            self.assertEqual((response.status_code, response.json()), (200, {"id": "R181"}))
            delete.assert_called_once_with("R181")
            self.assertEqual((await self.browser.delete(path)).status_code, 404)

    async def test_delete_product_reports_selection_rule_conflict(self):
        path = "/api/admin/products/SKU-000021"
        with patch.object(widget_api, "delete_product", side_effect=ProductInUse("Zmień regułę.")) as delete:
            response = await self.browser.delete(path)
        delete.assert_called_once_with("SKU-000021")
        self.assertEqual((response.status_code, response.json()), (409, {"message": "Zmień regułę."}))

    async def test_product_form_errors_identify_basis_and_invalid_numeric_fields(self):
        payload = {
            "name_pl": "Sos", "concept_id": "C004", "nutrition_basis": "per_pack",
            "nutrition_form": "as_sold", "is_gluten_free": 0, "is_lactose_free": None,
            "nutrition_per_100": {"kcal": 10, "fat": 1, "protein": True, "carbs": -2},
        }
        with patch("core.admin_products.SessionLocal") as sessions:
            response = await self.browser.post("/api/admin/products", json=payload)
            sessions.begin.assert_not_called()
        self.assertEqual(response.status_code, 422)
        self.assertEqual(set(response.json()["fields"]), {
            "nutrition_basis", "nutrition_per_100.protein", "nutrition_per_100.carbs",
        })

    async def test_product_creation_returns_server_assigned_sku_id(self):
        body = {"name_pl": "Przykładowy sos"}
        with patch.object(widget_api, "add_product", return_value="SKU-000021") as add:
            response = await self.browser.post("/api/admin/products", json=body)
        add.assert_called_once_with(body)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), {"id": "SKU-000021"})

    async def test_product_edit_accepts_single_field_and_preserves_id(self):
        payload = {"nutrition_per_100": {"protein": 2.5}}
        with patch.object(widget_api, "update_product", return_value="SKU-000021") as update:
            response = await self.browser.patch("/api/admin/products/SKU-000021", json=payload)
        update.assert_called_once_with("SKU-000021", payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"id": "SKU-000021"})

    async def test_product_edit_cannot_change_id_or_brand(self):
        for payload in ({"id": "SKU-000008"}, {"client_id": 2}):
            with self.subTest(payload=payload), patch("core.admin_products.SessionLocal") as sessions:
                response = await self.browser.patch("/api/admin/products/SKU-000021", json=payload)
                sessions.begin.assert_not_called()
                self.assertEqual(response.status_code, 422)

    async def test_catalog_recommendations_preserve_ml_and_g_and_empty_search(self):
        response = await self.post("Podaj pięć przepisów na lunch.")
        cards = self.response_body(response, 200, "recommendations")["recommendations"]
        self.assertEqual(len(cards), 5)
        first = cards[0]
        self.assertEqual(first["recipe_id"], "R069")
        self.assertEqual(set(first), {"recipe_id", "title_pl", "time_min", "servings", "nutrition_per_serving",
                                      "ingredients", "steps_pl", "used_skus"})
        self.assertEqual(first["ingredients"][0], {"name_pl": "pomidor", "grams_total": 400})
        self.assertEqual(first["ingredients"][1]["ml_total"], 500)
        self.assertEqual(first["ingredients"][1]["client_sku_id"], first["used_skus"][0]["client_sku_id"])
        self.assertIn("500 ml gotowego wywaru", first["steps_pl"][0])

        body = self.response_body(await self.post("Podaj jeden deser do przygotowania w minutę."), 200, "no_results")
        self.assertEqual(body["message"], main.NO_RESULTS_RESPONSE)
        self.assertNotEqual(body["request_id"], response.json()["request_id"])
        self.sdk.assert_not_called()

    async def test_guards_and_valid_no_tool_stop_before_backend(self):
        self.model.chat.completions.create.return_value = model_response(content="Informacja z modelu")
        with patch("main.run_recommendation_tool") as backend:
            for question, message in (("Mam alergię na mleko.", main.UNSUPPORTED_ALLERGY_RESPONSE),
                                      ("Deser bez nabiału.", main.UNSUPPORTED_EXCLUSION_RESPONSE),
                                      ("Kto napisał powieść «Lalka»?", main.NO_TOOL_RESPONSE)):
                with self.subTest(question=question):
                    body = self.response_body(await self.post(question), 200, "no_search")
                    self.assertEqual(body["message"], message)
            backend.assert_not_called()
        self.sdk.assert_called_once()
        self.assertLessEqual(self.sdk.call_args.kwargs["timeout"], 18)
        self.model.chat.completions.create.assert_called_once()
        self.assertEqual(self.model.chat.completions.create.call_args.kwargs["model"], "gpt-6-sol")

    async def test_pending_question_uses_catalog_selected_before_model_call(self):
        entered = Event()
        release = Event()
        original = widget_api.CATALOG
        updated = replace(original, recipes=[
            dict(row, title_pl="Zmieniony przepis") if row["recipe_id"] == "R069" else row for row in original.recipes
        ])
        active = [(1, original)]

        def model_waits(**kwargs):
            entered.set()
            if not release.wait(5):
                raise TimeoutError
            return model_response(json.dumps(dict(
                diet="none", protein_preference="none", restrictions=[],
                nutrition_goal="standard", category="lunch", top_n=1,
            )))

        self.model.chat.completions.create.side_effect = model_waits
        with patch.object(widget_api, "load_active_publication", side_effect=lambda: active[0]):
            pending = asyncio.create_task(self.post("Podaj przepis"))
            try:
                self.assertTrue(await asyncio.to_thread(entered.wait, 4))
                active[0] = (2, updated)
                newer = self.response_body(await self.post("Podaj jeden przepis na lunch."), 200, "recommendations")
                self.assertEqual(newer["recommendations"][0]["title_pl"], "Zmieniony przepis")
            finally:
                release.set()
                earlier = await pending
        card = self.response_body(earlier, 200, "recommendations")["recommendations"][0]
        self.assertEqual(card["recipe_id"], "R069")
        self.assertNotEqual(card["title_pl"], "Zmieniony przepis")

    async def test_malformed_input_extra_fields_and_unicode_limits(self):
        invalid = (b"{", b"[]", b"{}", b'{"message":null}', b'{"message":17}', b'{"message":" \\t"}',
                   b'{"message":"\\ud800"}', b'{"message":"\xff"}', b'{"message":"a","message":"b"}',
                   b'{"message":"a","brand":"other"}', b'{"message":"a","catalog":"other"}')
        with patch.object(widget_api, "resolve_recommendations",
                          return_value=main.RecommendationAnswer("no_search", main.NO_TOOL_RESPONSE)) as resolve:
            for raw in invalid:
                with self.subTest(raw=raw):
                    response = await self.browser.post(widget_api.ENDPOINT, content=raw,
                                                       headers={"Content-Type": "application/json"})
                    self.response_body(response, 400, "error", "invalid_request")
            self.response_body(await self.post("😀" * 501), 422, "error", "message_too_long")
            resolve.assert_not_called()
            self.response_body(await self.post("\u2002" + "😀" * 500 + "\u3000"), 200, "no_search")
            self.assertEqual(resolve.call_args.args, ("😀" * 500, "Winiary"))

    async def test_body_limit_is_enforced_on_stream_without_content_length(self):
        body = b'{"message":"lunch"}'
        headers = {"Content-Type": "application/json"}

        async def chunks(excess):
            yield body
            yield b" " * (widget_api.MAX_BODY_BYTES - len(body))
            if excess:
                yield b" "

        with patch.object(widget_api, "resolve_recommendations",
                          return_value=main.RecommendationAnswer("no_search", main.NO_TOOL_RESPONSE)) as resolve:
            response = await self.browser.post(widget_api.ENDPOINT, headers=headers, content=chunks(True))
            self.response_body(response, 413, "error", "body_too_large")
            resolve.assert_not_called()
            response = await self.browser.post(widget_api.ENDPOINT, headers=headers, content=chunks(False))
            self.response_body(response, 200, "no_search")
            resolve.assert_called_once()

    async def test_unsupported_media_type_and_http_methods(self):
        response = await self.browser.post(widget_api.ENDPOINT, content=b'{"message":"lunch"}')
        self.response_body(response, 415, "error", "unsupported_media_type")
        response = await self.browser.get(widget_api.ENDPOINT)
        self.assertEqual(response.headers["allow"], "POST")
        self.response_body(response, 405, "error", "method_not_allowed")
        head = await self.browser.head(widget_api.ENDPOINT)
        self.assertEqual((head.status_code, head.headers["allow"], head.content), (405, "POST", b""))
        self.sdk.assert_not_called()

    async def test_model_error_invalid_tool_and_timeout_do_not_start_a_search(self):
        request = httpx.Request("POST", "https://offline.invalid/")
        with patch("main.run_recommendation_tool") as backend:
            for error, response, status, code in (
                (APIConnectionError(request=request), None, 503, "model_unavailable"),
                (None, model_response("{"), 502, "invalid_model_response"),
                (APITimeoutError(request), None, 504, "request_timeout"),
            ):
                with self.subTest(code=code):
                    self.model.chat.completions.create.side_effect = error
                    self.model.chat.completions.create.return_value = response
                    body = self.response_body(await self.post("Podaj przepis"), status, "error", code)
                    self.assertNotIn("offline.invalid", body["message"])
            backend.assert_not_called()

    async def test_invalid_catalog_and_payload_return_only_safe_error(self):
        query = "Podaj pięć przepisów na lunch."
        invalid = deepcopy(main.run_recommendation_tool({"category": "lunch", "top_n": 2}))
        invalid["recommendations"][1]["ingredients"][0]["grams_total"] = -5
        for field in ({"query": {}}, {"query": {}, "recommendations": 7}, invalid):
            with self.subTest(payload_type=type(field.get("recommendations"))), patch("main.get_recommendations", return_value=field):
                self.response_body(await self.post(query), 500, "error", "invalid_recommendation_payload")
        for error, code in ((RecommendationDataError("SECRET_CATALOG"), "catalog_error"),
                            (RuntimeError("SECRET_EXCEPTION"), "internal_error")):
            with self.subTest(code=code), patch("main.get_recommendations", side_effect=error):
                body = self.response_body(await self.post(query), 500, "error", code)
                self.assertNotIn("SECRET", body["message"])

    async def test_deadline_discards_late_model_result_before_lookup(self):
        release = Event()
        finished = Event()
        resolve = widget_api._resolve

        def model_waits(**kwargs):
            release.wait(2)
            return model_response(json.dumps(dict(diet="none", protein_preference="none", restrictions=[],
                                                  nutrition_goal="standard", category="kolacja", top_n=3)))

        def track(*args):
            try:
                return resolve(*args)
            finally:
                finished.set()

        self.model.chat.completions.create.side_effect = model_waits
        with patch("widget_api.REQUEST_TIMEOUT_SECONDS", 0.05), patch("widget_api._resolve", side_effect=track), \
                patch("main.run_recommendation_tool") as backend:
            try:
                self.response_body(await self.post("Podaj przepis"), 504, "error", "request_timeout")
            finally:
                release.set()
            self.assertTrue(await asyncio.to_thread(finished.wait, 2))
            backend.assert_not_called()

    async def test_diagnostics_log_metadata_without_prompt_or_result_text(self):
        question = "SPECIFIC_PRIVATE_QUESTION"
        self.model.chat.completions.create.return_value = model_response(content="SPECIFIC_PRIVATE_RESPONSE")
        with patch.object(widget_api, "load_active_publication", return_value=(None, widget_api.CATALOG)), \
                self.assertLogs(widget_api.LOGGER, level="INFO") as logs:
            body = self.response_body(await self.post(question), 200, "no_search")
        line = logs.output[0]
        for required in (body["request_id"], "route=model", "elapsed_ms=", "status=no_search", widget_api.CATALOG_VERSION):
            self.assertIn(required, line)
        self.assertNotIn("SPECIFIC_PRIVATE", line)
