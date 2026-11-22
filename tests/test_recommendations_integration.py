import importlib
import unittest


class RealDatabaseRecommendationTests(unittest.TestCase):
    """Integration tests for recommendation logic running on the real database.

    These tests intentionally do not use fake in-memory data. They verify that
    the PostgreSQL catalog, SKU rules, nutrition values and recommendation code
    work together as one read-only flow.
    """

    @classmethod
    def setUpClass(cls):
        """Input: DATABASE_URL and populated PostgreSQL database from .env.

        Output: imported recommendation modules with a loaded real catalog.
        Behavior: skips the whole integration suite when the local database is
        not available, so unit tests can still run in lightweight environments.
        """
        try:
            cls.recommendations = importlib.import_module("core.recommendations")
            cls.normalization = importlib.import_module("core.recommendation_normalization")
        except Exception as exc:
            raise unittest.SkipTest(f"Real database is not available: {exc}") from exc

        if not cls.recommendations.CATALOG.recipes:
            raise unittest.SkipTest("Real database catalog has no recipes.")

    def test_lunch_recommendations_have_valid_output_shape(self):
        """Input: real lunch query requesting up to three recommendations.

        Output: non-empty, normalized and structurally valid recommendation
        payload.
        Behavior: verifies the main read path on production-like data:
        database catalog -> deterministic recommendation engine -> normalized
        response object that can be safely passed back to the LLM.
        """
        raw_data = self.recommendations.get_recommendations(
            diet="none",
            protein_preference="none",
            restrictions=[],
            nutrition_goal="standard",
            category="lunch",
            top_n=3,
        )

        normalized = self.normalization.normalize_recommendations_output(raw_data)
        errors = self.normalization.validate_recommendations_output(normalized)

        self.assertEqual(errors, [])
        self.assertGreater(len(normalized["recommendations"]), 0)
        self.assertLessEqual(len(normalized["recommendations"]), 3)
        self.assertTrue(
            all(recipe["category"] == "lunch" for recipe in normalized["recommendations"])
        )

    def test_kolacja_recommendations_respect_top_n_and_time_limit(self):
        """Input: real dinner query limited to two recipes and max 30 minutes.

        Output: at most two recommendations, each no longer than 30 minutes.
        Behavior: checks that business filters from the user query are applied
        before the chatbot response is generated.
        """
        raw_data = self.recommendations.get_recommendations(
            diet="none",
            protein_preference="none",
            restrictions=[],
            nutrition_goal="standard",
            category="kolacja",
            time_max=30,
            top_n=2,
        )

        recommendations = raw_data["recommendations"]

        self.assertLessEqual(len(recommendations), 2)
        self.assertTrue(all(recipe["time_min"] <= 30 for recipe in recommendations))

    def test_r069_uses_prepared_broth_and_sauce_volumes_in_per_serving_macros(self):
        result = self.recommendations.orchestrate_recipe("R069")
        volumes = {item["sku_id"]: item["ml"] for item in result["brandified_ingredients"] if "ml" in item}
        self.assertEqual(volumes, {"WINIARY_BULION_DROBIOWY_160G": 500,
                                   "WINIARY_SOS_CZOSNKOWY_BUTELKA_300ML": 30})
        self.assertIn("500 ml gotowego wywaru", result["steps_pl"][0])
        for field, expected in {"kcal": 433.8, "protein": 9.929, "fat": 21.053, "carbs": 52.423}.items():
            self.assertAlmostEqual(result["nutrition_per_serving"][field], expected, places=6)

    def test_r030_graham_roll_blocks_gluten_free_and_never_brands_as_ketchup(self):
        result = self.recommendations.orchestrate_recipe("R030")
        self.assertEqual({item["concept_id"] for item in result["brandified_ingredients"]},
                         {"C377", "C329", "C343"})
        self.assertEqual(result["used_skus"], [])
        with self.assertRaisesRegex(ValueError, "does not satisfy active preferences"):
            self.recommendations.orchestrate_recipe("R030", restrictions=["gluten_free"])

    def test_vegan_recommendations_use_only_vegan_allowed_concepts(self):
        """Input: real vegan dinner query.

        Output: recommendations whose ingredient concepts are vegan-compatible.
        Behavior: verifies that recipe-level diet filtering works against real
        diet_policies rows instead of only mocked flags.
        """
        raw_data = self.recommendations.get_recommendations(
            diet="vegan",
            protein_preference="none",
            restrictions=[],
            nutrition_goal="standard",
            category="kolacja",
            top_n=5,
        )

        self.assertGreater(len(raw_data["recommendations"]), 0)

        for recipe in raw_data["recommendations"]:
            for ingredient in recipe["ingredients"]:
                concept_id = ingredient["concept_id"]
                policy = self.recommendations.CATALOG.diet_policy_by_concept.get(concept_id)
                self.assertIsNotNone(policy, f"Missing diet policy for {concept_id}")
                self.assertEqual(
                    int(policy["is_vegan_ok"]),
                    1,
                    f"{recipe['recipe_id']} contains non-vegan concept {concept_id}",
                )

    def test_keto_recommendations_respect_current_carb_limit(self):
        """Input: real keto dinner query.

        Output: every returned recommendation has max 15 g carbs per serving.
        Behavior: confirms that the current deterministic keto threshold is
        applied after nutrition calculation on real ingredient/SKU data.
        """
        raw_data = self.recommendations.get_recommendations(
            diet="none",
            protein_preference="none",
            restrictions=[],
            nutrition_goal="keto",
            category="kolacja",
            top_n=5,
        )

        for recipe in raw_data["recommendations"]:
            carbs = float(recipe["nutrition_per_serving"]["carbs"])
            self.assertLessEqual(carbs, 15.0, recipe["recipe_id"])


if __name__ == "__main__":
    unittest.main()
