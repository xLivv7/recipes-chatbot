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
            "obiad, nie musi być bez laktozy",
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

    def test_preflight_and_locally_recognized_conflicts_never_dispatch(self):
        for query, expected in (
            ("obiad bez laktozy i bez nabiału", main.UNSUPPORTED_EXCLUSION_RESPONSE),
            ("deser bez mleka", main.UNSUPPORTED_EXCLUSION_RESPONSE),
            ("obiad bez glutenu przy alergii", main.UNSUPPORTED_ALLERGY_RESPONSE),
            ("wegański obiad z mięsem", main.NO_TOOL_RESPONSE),
            ("lekka kolacja keto", main.NO_TOOL_RESPONSE),
        ):
            with self.subTest(query=query), patch("main.client.chat.completions.create") as api:
                with patch("main.run_recommendation_tool") as backend:
                    self.assertEqual(main.chat_with_bot(query, "Winiary"), expected)
                    api.assert_not_called()
                    backend.assert_not_called()
