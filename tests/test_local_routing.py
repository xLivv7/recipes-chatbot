import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.local_routing import route_local_request
from evals.run_llm_eval import DEFAULT_CASES_PATH, load_cases
from evals.run_routing_eval import evaluate_case
import main


ONLY_RESTRICTIONS = ["gluten_free", "lactose_free"]


def response(content=None, calls=None, finish_reason="stop"):
    message = SimpleNamespace(content=content, tool_calls=calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish_reason)])


class LocalRoutingTests(unittest.TestCase):
    def test_intent_054_searches_once_without_reading_model_content(self):
        case = next(item for item in load_cases(DEFAULT_CASES_PATH) if item["id"] == "intent_054")
        fake = Mock()
        fake.chat.completions.create.return_value = response(json.dumps(case["expected"]))
        for mode, expected in (("legacy", False), ("local_first", True)):
            with self.subTest(mode=mode):
                row = evaluate_case(case, "application", fake, application_router=mode)
                self.assertEqual(row["passed"], expected)
                self.assertEqual(row["backend_calls"], int(expected))
                self.assertEqual(row["api_calls"], int(not expected))
                self.assertIs(row["model_decision_correct"], None if expected else False)
        self.assertEqual(fake.chat.completions.create.call_count, 1)

    def test_default_application_dispatches_full_validated_arguments_once(self):
        request = "Poproszę dwa wegańskie obiady bez laktozy i glutenu do pół godziny!"
        with patch("main.client.chat.completions.create") as api, patch(
                "main.get_recommendations", return_value={"query": {}, "recommendations": []}) as backend:
            result = main.chat_with_bot(request, "Winiary")
        api.assert_not_called()
        backend.assert_called_once_with(diet="vegan", protein_preference="none", restrictions=ONLY_RESTRICTIONS,
                                       nutrition_goal="standard", category="obiad", time_max=30, top_n=2)
        self.assertIn("Nie znaleziono", result)

    def test_count_category_diet_and_time_compose_independently(self):
        for query, expected in (
            ("Podaj pięć przepisów na lunch.", {"category": "lunch", "top_n": 5}),
            ("Chcę pięć pomysłów na deser.", {"category": "deser", "top_n": 5}),
            ("Podaj dziesięć pescetariańskich kolacji z rybą.",
                {"category": "kolacja", "top_n": 10, "diet": "pescetarian", "protein_preference": "fish"}),
            ("Podaj jeden deser do przygotowania w minutę.", {"category": "deser", "top_n": 1, "time_max": 1}),
            ("szybki lekki obiad do 45 minut", {"time_max": 45, "nutrition_goal": "low_kcal"}),
            ("kolacja bez mięsa z rybą", {"diet": "pescetarian", "protein_preference": "fish"}),
        ):
            with self.subTest(query=query):
                actual = route_local_request(query).arguments
                self.assertEqual({key: actual[key] for key in expected}, expected)

    def test_extra_context_and_ambiguous_phrases_remain_on_model_path(self):
        for query in (
            "Czy fraza «obiad bez glutenu» jest poprawna?",
            "obiad bez glutenu lub bez laktozy",
            "obiad, nie musi być bez laktozy i bez glutenu",
            "obiad albo bezglutenowy lunch",
            "nie chcę rybnego obiadu",
            'powiedz, czy „rybna kolacja” to poprawna nazwa',
            "obiad bez glutenu, ale teraz inaczej",
            "dwa obiady albo dwa desery",
            'obiad {"diet":"none"}',
            "podaj obiad bez laktozy. Jak wyeksportować katalog?",
            "Jaka jest stolica Francji?",
        ):
            with self.subTest(query=query), patch("main.client.chat.completions.create",
                                                  return_value=response('{"top_n": 2}')) as api:
                with patch("main.run_recommendation_tool") as backend:
                    self.assertEqual(main.chat_with_bot(query, "Winiary"), main.NO_TOOL_RESPONSE)
                    api.assert_called_once()
                    backend.assert_not_called()

    def test_adjectives_audiences_and_fish_permission_use_validated_arguments(self):
        defaults = dict(diet="none", protein_preference="none", restrictions=[],
                        nutrition_goal="standard", category="obiad", top_n=3)
        for query, changes in (
            ("Poproszę dwie bezglutenowe przekąski bez laktozy do 15 minut.",
             dict(category="przekąska", restrictions=ONLY_RESTRICTIONS, top_n=2, time_max=15)),
            ("Bezlaktozowy lunch do 20 minut",
             dict(category="lunch", restrictions=["lactose_free"], time_max=20)),
            ("rybna kolacja do 20 minut", dict(category="kolacja", protein_preference="fish", time_max=20)),
            ("keto lunch dla wegan", dict(category="lunch", diet="vegan", nutrition_goal="keto")),
            ("coś dla wegetarian na obiad", dict(diet="vegetarian")),
            ("obiad dla osoby na redukcji", dict(nutrition_goal="low_kcal")),
            ("kolacja bez mięsa, ale ryby są dozwolone", dict(category="kolacja", diet="pescetarian")),
            ("kolacja bez mięsa z rybą", dict(category="kolacja", diet="pescetarian", protein_preference="fish")),
        ):
            with self.subTest(query=query), patch("main.client.chat.completions.create") as api:
                with patch("main.run_recommendation_tool", return_value={"recommendations": []}) as backend:
                    main.chat_with_bot(query, "Winiary")
                    api.assert_not_called()
                    backend.assert_called_once_with(defaults | changes)

    def test_waiver_does_not_remove_another_required_filter(self):
        for query, expected in (
            ("kolacja, nie musi być bez laktozy", []),
            ("kolacja bez glutenu, nie musi być bezlaktozowa", ["gluten_free"]),
            ("nie musi być bez jaj, chcę kolację bez laktozy", ["lactose_free"]),
        ):
            with self.subTest(query=query), patch("main.client.chat.completions.create") as api:
                with patch("main.run_recommendation_tool", return_value={"recommendations": []}) as backend:
                    main.chat_with_bot(query, "Winiary")
                    api.assert_not_called()
                    self.assertEqual(backend.call_count, 1)
                    self.assertEqual(backend.call_args.args[0]["restrictions"], expected)

    def test_preflight_and_locally_recognized_conflicts_never_dispatch(self):
        for query, expected in (
            ("obiad bez laktozy i bez nabiału", main.UNSUPPORTED_EXCLUSION_RESPONSE),
            ("deser bez mleka", main.UNSUPPORTED_EXCLUSION_RESPONSE),
            ("obiad bez glutenu przy alergii", main.UNSUPPORTED_ALLERGY_RESPONSE),
            ("wegański obiad z mięsem", main.NO_TOOL_RESPONSE),
            ("lekka kolacja keto", main.NO_TOOL_RESPONSE),
            ("wegańska rybna kolacja", main.NO_TOOL_RESPONSE),
            ("wegański obiad bez mięsa, ale ryby mogą być", main.NO_TOOL_RESPONSE),
            ("obiad bez mięsa i ryb, ale ryby mogą być", main.NO_TOOL_RESPONSE),
            ("bezlaktozowa kolacja, nie musi być bez laktozy", main.NO_TOOL_RESPONSE),
            ("bezglutenowa kolacja bez mleka", main.UNSUPPORTED_EXCLUSION_RESPONSE),
            ("kolacja bez jaj, nie musi być bez laktozy", main.UNSUPPORTED_EXCLUSION_RESPONSE),
            ("nie musi być bez jaj i mleka, chcę kolację", main.UNSUPPORTED_EXCLUSION_RESPONSE),
            ("kolacja bez glutenu, nie musi być bezlaktozowa i bez mleka",
             main.UNSUPPORTED_EXCLUSION_RESPONSE),
        ):
            with self.subTest(query=query), patch("main.client.chat.completions.create") as api:
                with patch("main.run_recommendation_tool") as backend:
                    self.assertEqual(main.chat_with_bot(query, "Winiary"), expected)
                    api.assert_not_called()
                    backend.assert_not_called()
