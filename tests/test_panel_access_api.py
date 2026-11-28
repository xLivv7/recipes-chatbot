import unittest
from collections import OrderedDict
from unittest.mock import patch

import httpx

from core.admin_access import AccessError, PanelUser
from core.catalog_brand import Brand
from core.widget_access import AccessSettings
import panel_api
import widget_api


class PanelAccessApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.enterContext(patch.object(panel_api, "LOCAL_DEMO", False))
        self.enterContext(patch.object(panel_api, "_attempts", OrderedDict()))
        self.browser = httpx.AsyncClient(transport=httpx.ASGITransport(app=widget_api.app),
                                         base_url="https://panel.test", headers={"Origin": "https://panel.test"})
        self.addAsyncCleanup(self.browser.aclose)

    async def test_requires_session_on_old_and_new_paths(self):
        self.assertEqual((await self.browser.get("/")).headers["location"], "/panel-admina")
        self.assertEqual((await self.browser.get("/admin")).headers["location"], "/panel-admina")
        self.assertEqual((await self.browser.get("/panel-admina/knorr")).headers["location"], "/panel-admina")
        self.assertEqual((await self.browser.get("/api/admin/recipes")).status_code, 404)
        paths = [("GET", "/recipes"), ("GET", "/catalog/history"), ("POST", "/catalog/publish"),
                 ("DELETE", "/products/SKU-000001"), ("PUT", "/widget-theme"), ("GET", "/team")]
        for method, path in paths:
            with self.subTest(path=path):
                response = await self.browser.request(method, "/api/panel-admina/winiary" + path)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.headers["cache-control"], "no-store")

    async def test_checks_origin_before_authentication_and_keeps_secure_cookie(self):
        path = "/api/panel-admina/login"
        with patch.object(panel_api.access, "login", return_value="opaque-session") as login:
            response = await self.browser.post(path, headers={"Origin": "https://foreign.test"}, json={})
            self.assertEqual(response.status_code, 403)
            login.assert_not_called()
            response = await self.browser.post(path, json={"email": "a@example.test", "password": "test"})
            self.assertEqual(response.status_code, 200)
            cookie = response.headers["set-cookie"]
            for attribute in ("__Host-recipes_panel", "HttpOnly", "Secure", "SameSite=strict", "Path=/"):
                self.assertIn(attribute, cookie)

    async def test_uses_authorized_brand_over_local_configuration_and_query(self):
        user = PanelUser(1, "knorr@example.test", False)
        brand = Brand(2, "knorr", "Knorr")
        with patch.object(panel_api.access, "current_user", return_value=user), \
                patch.object(panel_api.access, "brand_access", return_value=brand) as authorize, \
                patch.object(widget_api, "ADMIN_BRAND_SLUG", "winiary"), \
                patch.object(widget_api, "preview_recipe", return_value={}) as preview:
            response = await self.browser.post("/api/panel-admina/knorr/recipes/R181/preview?client_id=1", json={})
            self.assertEqual(response.status_code, 200)
            authorize.assert_called_once_with(user, "knorr", operator_allowed=False)
            preview.assert_called_once_with({}, recipe_id="R181", brand_slug="knorr")

    async def test_foreign_write_does_not_reach_catalog_and_operator_history_is_scoped(self):
        user = PanelUser(2, "operator@example.test", True)
        brand = Brand(2, "knorr", "Knorr")
        with patch.object(panel_api.access, "current_user", return_value=user), \
                patch.object(panel_api.access, "brand_access", side_effect=[AccessError("Forbidden", 403), brand]) as authorize, \
                patch.object(widget_api, "update_product") as update, \
                patch.object(widget_api, "publish_catalog", return_value=19) as publish:
            forbidden = await self.browser.patch("/api/panel-admina/winiary/products/SKU-000001", json={})
            self.assertEqual(forbidden.status_code, 403)
            update.assert_not_called()
            response = await self.browser.post("/api/panel-admina/knorr/catalog/publish", json={})
            self.assertEqual(response.json(), {"version_id": 19})
            authorize.assert_called_with(user, "knorr", operator_allowed=True)
            publish.assert_called_once_with(brand_slug="knorr")

    async def test_legacy_demo_is_limited_to_loopback(self):
        with patch.object(panel_api, "LOCAL_DEMO", True):
            response = await self.browser.get("/api/admin/recipes")
            self.assertEqual(response.status_code, 404)

    async def test_only_operator_can_change_widget_access(self):
        path = "/api/panel-admina/knorr/widget-access"
        data = {"enabled": True, "allowed_origins": ["https://example.test"], "expires_at": None}
        enabled = AccessSettings(True, allowed_origins=("https://example.test",))
        with patch.object(panel_api, "_widget_access_client", return_value=2) as brand, \
                patch.object(panel_api, "save_access_settings", return_value=enabled) as save:
            with patch.object(panel_api.access, "current_user", return_value=PanelUser(1, "admin@example.test", False)):
                self.assertEqual((await self.browser.get(path)).status_code, 403)
                self.assertEqual((await self.browser.put(path, json=data)).status_code, 403)
            brand.assert_not_called()
            save.assert_not_called()
            with patch.object(panel_api.access, "current_user", return_value=PanelUser(2, "op@example.test", True)):
                self.assertEqual((await self.browser.put(path, json=data, headers={"Origin": "https://other.test"}))
                                 .status_code, 403)
                response = await self.browser.put(path, json=data)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["state"], "active")
            brand.assert_called_once_with("knorr")
            save.assert_called_once_with(2, data, allow_local=False)

    async def test_client_website_read_and_write_use_the_authorized_brand(self):
        path = "/api/panel-admina/knorr/website"
        url = "https://example.test/przepisy?typ=lunch#przepis"
        manager = PanelUser(1, "knorr@example.test", False)
        operator = PanelUser(2, "operator@example.test", True)
        brand = Brand(2, "knorr", "Knorr")
        with patch.object(panel_api.access, "brand_access", return_value=brand) as authorize, \
                patch.object(panel_api, "read_website", return_value=url) as read, \
                patch.object(panel_api, "save_website", return_value=url) as save:
            with patch.object(panel_api.access, "current_user", return_value=operator):
                self.assertEqual((await self.browser.get(path)).json(), {"url": url})
                self.assertEqual((await self.browser.put(path, json={"url": url})).status_code, 403)
            save.assert_not_called()
            read.assert_called_once_with(2)
            with patch.object(panel_api.access, "current_user", return_value=manager):
                self.assertEqual((await self.browser.put(path + "?client_id=1", json={"url": url})).json(), {"url": url})
                authorize.assert_called_with(manager, "knorr", operator_allowed=True)
                save.assert_called_once_with(2, url)
                authorize.side_effect = AccessError("No access", 403)
                self.assertEqual((await self.browser.put(path, json={"url": url})).status_code, 403)
                save.assert_called_once()

    async def test_embed_tab_is_available_to_brand_administrators(self):
        brand = Brand(2, "knorr", "Knorr")
        path = "/panel-admina/knorr?brand=winiary"
        with patch.object(panel_api.access, "brand_access", return_value=brand), \
                patch.object(widget_api, "_configured_brand", return_value=brand):
            manager = PanelUser(1, "knorr@example.test", False)
            with patch.object(panel_api.access, "current_user", return_value=manager):
                response = await self.browser.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertRegex(response.text, r'<a href="#osadzenie"\s*>Osadzenie widgetu</a>')
            section = response.text.split('<section id="osadzenie"', 1)[1].split("</section>", 1)[0]
            self.assertIn('src="https://asystent.example/assets/embed.js" data-brand="knorr"', section)
            self.assertIn("Kopiuj przykład", section)
            self.assertNotIn("localhost", section)
            self.assertNotIn("127.0.0.1", section)
            self.assertNotIn("prób lokalnych", section)

            operator = PanelUser(2, "operator@example.test", True)
            with patch.object(panel_api.access, "current_user", return_value=operator):
                response = await self.browser.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn('<a href="#osadzenie" hidden>', response.text)
