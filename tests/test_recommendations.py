from types import SimpleNamespace
import unittest

from core.llm_tools import RECIPE_TOOLS
from core.recommendation_normalization import (
    normalize_recommendations_output,
    validate_recommendations_output,
)
from core.recommendation_preferences import (
    DIETS,
    PROTEIN_PREFERENCES,
    SUPPORTED_RESTRICTIONS,
    validate_preference_contract,
)
from core.recommendations import (
    choose_sku,
    get_recommendations,
    orchestrate_recipe,
    recipe_matches_preferences,
)


def build_catalog():
    """Build a minimal in-memory catalog used by unit tests.

    Input: no database connection; all recipes, nutrients, SKU and rules are
    declared below.
    Output: object with the same attributes as RecipeCatalog.
    Behavior: isolates recommendation logic from PostgreSQL so edge cases can
    be tested deterministically.
    """
    return SimpleNamespace(
        recipes=[
            {
                "recipe_id": "R_TEST",
                "title_pl": "Testowa zupa",
                "category": "kolacja",
                "dish_type": "Soup",
                "time_min": 20,
                "servings": 2,
                "ingredients": [{"concept_id": "C007", "grams": 100}],
                "steps_pl": ["Podgrzej bulion."],
            },
            {
                "recipe_id": "R_MEAT",
                "title_pl": "Testowe mieso",
                "category": "kolacja",
                "dish_type": "Main",
                "time_min": 30,
                "servings": 1,
                "ingredients": [{"concept_id": "C_MEAT", "grams": 100}],
                "steps_pl": ["Usmaz mieso."],
            },
            {
                "recipe_id": "R_GLUTEN",
                "title_pl": "Testowy makaron",
                "category": "kolacja",
                "dish_type": "Main",
                "time_min": 20,
                "servings": 1,
                "ingredients": [{"concept_id": "C_GLUTEN", "grams": 100}],
                "steps_pl": ["Ugotuj makaron."],
            },
        ],
        diet_policy_by_concept={
            "C007": {
                "is_vegetarian_ok": 1,
                "is_vegan_ok": 1,
                "is_meat": 0,
                "is_fish": 0,
                "is_keto_ok": 1,
                "is_gluten_free": 1,
            },
            "C_MEAT": {
                "is_vegetarian_ok": 0,
                "is_vegan_ok": 0,
                "is_meat": 1,
                "is_fish": 0,
                "is_keto_ok": 1,
                "is_gluten_free": 1,
            },
            "C_GLUTEN": {
                "is_vegetarian_ok": 1,
                "is_vegan_ok": 1,
                "is_meat": 0,
                "is_fish": 0,
                "is_keto_ok": 0,
                "is_gluten_free": 0,
            },
        },
        nutrients_by_concept={
            "C007": {
                "energy_kcal_100g": 10,
                "protein_g_100g": 1,
                "fat_g_100g": 0,
                "carbs_g_100g": 1,
            },
            "C_MEAT": {
                "energy_kcal_100g": 200,
                "protein_g_100g": 25,
                "fat_g_100g": 10,
                "carbs_g_100g": 0,
            },
            "C_GLUTEN": {
                "energy_kcal_100g": 350,
                "protein_g_100g": 10,
                "fat_g_100g": 2,
                "carbs_g_100g": 70,
            },
        },
        skus_by_id={
            "VEG_BROTH": {
                "client_sku_id": "VEG_BROTH",
                "name_pl": "Bulion warzywny",
                "energy_kcal_100": 4,
                "protein_g_100": 0.2,
                "fat_g_100": 0.1,
                "carbs_g_100": 0.6,
                "concept_id": "C007",
                "is_gluten_free": 1,
            },
            "CHICKEN_BROTH": {
                "client_sku_id": "CHICKEN_BROTH",
                "name_pl": "Bulion drobiowy",
                "energy_kcal_100": 6,
                "protein_g_100": 0.2,
                "fat_g_100": 0.3,
                "carbs_g_100": 0.5,
                "concept_id": "C007",
                "is_gluten_free": 0,
            },
        },
        sku_name={
            "VEG_BROTH": "Bulion warzywny",
            "CHICKEN_BROTH": "Bulion drobiowy",
        },
        concept_to_skus={"C007": ["VEG_BROTH", "CHICKEN_BROTH"]},
        rules_by_concept={
            "C007": [
                {
                    "client_id": 1,
                    "concept_id": "C007",
                    "rule_order": 1,
                    "condition_type": "diet",
                    "condition_value": "vegan",
                    "preferred_sku_id": "VEG_BROTH",
                },
                {
                    "client_id": 1,
                    "concept_id": "C007",
                    "rule_order": 2,
                    "condition_type": "diet",
                    "condition_value": "vegetarian",
                    "preferred_sku_id": "VEG_BROTH",
                },
                {
                    "client_id": 1,
                    "concept_id": "C007",
                    "rule_order": 3,
                    "condition_type": "default",
                    "condition_value": "any",
                    "preferred_sku_id": "CHICKEN_BROTH",
                },
            ]
        },
        concept_name={"C007": "bulion", "C_MEAT": "mieso", "C_GLUTEN": "makaron"},
    )


class RecommendationTests(unittest.TestCase):
    def setUp(self):
        self.catalog = build_catalog()

    def test_volume_variant_and_generic_fallback_have_independent_amounts(self):
        sku = "WINIARY_BULION_DROBIOWY_160G"
        self.catalog.skus_by_id[sku] = self.catalog.skus_by_id.pop("CHICKEN_BROTH")
        self.catalog.rules_by_concept["C007"][-1]["preferred_sku_id"] = sku
        ingredient = self.catalog.recipes[0]["ingredients"][0]
        for ml, expected_kcal in [(None, 5), (250, 7.5)]:
            with self.subTest(ml=ml):
                if ml is not None:
                    ingredient["sku_ml"] = ml
                result = orchestrate_recipe("R_TEST", catalog=self.catalog)
                self.assertEqual(result["nutrition_per_serving"]["kcal"], expected_kcal)
                item = result["brandified_ingredients"][0]
                if ml is None:
                    self.assertEqual(item, {"concept_id": "C007", "grams": 100})
                else:
                    self.assertEqual(item, {"concept_id": "C007", "sku_id": sku, "ml": ml})
        restricted = orchestrate_recipe("R_TEST", restrictions=["gluten_free"], catalog=self.catalog)
        self.assertEqual(restricted["brandified_ingredients"], [{"concept_id": "C007", "grams": 100}])
        self.assertEqual(restricted["steps_pl"], ["Podgrzej bulion."])

    def test_volume_only_recipe_uses_sku_basis_and_form_from_catalog(self):
        recipe = self.catalog.recipes[0]
        recipe["ingredients"] = [{"concept_id": "C007", "sku_ml": 125, "sku_form": "prepared"}]
        sku = self.catalog.skus_by_id["CHICKEN_BROTH"]
        sku.update(nutrition_basis="per_100_ml", nutrition_form="prepared", energy_kcal_100=40)
        result = orchestrate_recipe("R_TEST", catalog=self.catalog)
        self.assertEqual(result["nutrition_total"]["kcal"], 50)
        self.assertEqual(result["nutrition_per_serving"]["kcal"], 25)
        self.assertEqual(result["brandified_ingredients"], [
            {"concept_id": "C007", "sku_id": "CHICKEN_BROTH", "ml": 125},
        ])
        restricted = get_recommendations(restrictions=["gluten_free"], catalog=self.catalog)
        self.assertNotIn("R_TEST", [row["recipe_id"] for row in restricted["recommendations"]])
        recipe["ingredients"][0]["sku_form"] = "as_sold"
        self.assertFalse(recipe_matches_preferences(recipe, catalog=self.catalog))
        recipe["ingredients"][0]["grams"] = 100
        result = orchestrate_recipe("R_TEST", catalog=self.catalog)
        self.assertEqual(result["brandified_ingredients"], [{"concept_id": "C007", "grams": 100}])

    def test_supported_preferences_match_tool_contract(self):
        properties = RECIPE_TOOLS[0]["function"]["parameters"]["properties"]

        self.assertEqual(set(properties["diet"]["enum"]), set(DIETS))
        self.assertEqual(set(properties["protein_preference"]["enum"]), set(PROTEIN_PREFERENCES))
        self.assertEqual(list(SUPPORTED_RESTRICTIONS), ["gluten_free", "lactose_free"])
        self.assertEqual(properties["restrictions"]["items"]["enum"], list(SUPPORTED_RESTRICTIONS))
        self.assertEqual(properties["restrictions"]["maxItems"], 2)

    def test_preference_contract_rejects_unsupported_restriction(self):
        with self.assertRaises(ValueError):
            validate_preference_contract("none", "none", ["nut_free"])

    def test_preference_contract_rejects_conflicting_diet_and_protein(self):
        with self.assertRaises(ValueError):
            validate_preference_contract("vegan", "meat", [])

    def test_vegan_pref_selects_vegetable_broth(self):
        """Input: C007 broth concept with diet=vegan.

        Output: vegetable broth SKU id.
        Behavior: confirms that diet-specific SKU rules are evaluated before
        the default chicken broth fallback.
        """
        selected = choose_sku(
            "C007",
            diet="vegan",
            protein_preference="none",
            restrictions=[],
            nutrition_goal="standard",
            catalog=self.catalog,
        )

        self.assertEqual(selected, "VEG_BROTH")

    def test_default_pref_uses_default_broth(self):
        """Input: C007 broth concept with no diet preference.

        Output: default chicken broth SKU id.
        Behavior: confirms that the default rule is still used when no
        diet-specific rule matches the request.
        """
        selected = choose_sku(
            "C007",
            diet="none",
            protein_preference="none",
            restrictions=[],
            nutrition_goal="standard",
            catalog=self.catalog,
        )

        self.assertEqual(selected, "CHICKEN_BROTH")

    def test_vegan_filter_rejects_meat_recipe(self):
        """Input: recipe containing a concept marked as meat and diet=vegan.

        Output: False.
        Behavior: verifies that recipe filtering rejects recipes that violate
        a vegan dietary preference.
        """
        meat_recipe = self.catalog.recipes[1]

        self.assertFalse(recipe_matches_preferences(meat_recipe, diet="vegan", catalog=self.catalog))

    def test_gluten_free_filter_rejects_gluten_concept(self):
        gluten_recipe = self.catalog.recipes[2]

        self.assertFalse(
            recipe_matches_preferences(
                gluten_recipe,
                restrictions=["gluten_free"],
                catalog=self.catalog,
            )
        )

    def test_gluten_free_request_skips_unverified_default_sku(self):
        selected = choose_sku(
            "C007",
            diet="none",
            protein_preference="none",
            restrictions=["gluten_free"],
            nutrition_goal="standard",
            catalog=self.catalog,
        )

        self.assertIsNone(selected)

    def test_gluten_free_orchestration_keeps_safe_concept_generic(self):
        result = orchestrate_recipe(
            "R_TEST",
            diet="none",
            protein_preference="none",
            restrictions=["gluten_free"],
            nutrition_goal="standard",
            catalog=self.catalog,
        )

        self.assertEqual(result["used_skus"], [])
        self.assertNotIn("sku_id", result["brandified_ingredients"][0])
        self.assertAlmostEqual(result["nutrition_total"]["kcal"], 10.0)

    def test_orchestrate_recipe_uses_selected_sku_nutrition(self):
        """Input: test soup with C007 broth and diet=vegan.

        Output: brandified recipe using vegetable broth and its nutrition.
        Behavior: verifies the full deterministic path: choose SKU, attach it
        to ingredients, calculate total kcal, then calculate kcal per serving.
        """
        result = orchestrate_recipe(
            "R_TEST",
            diet="vegan",
            protein_preference="none",
            restrictions=[],
            nutrition_goal="standard",
            catalog=self.catalog,
        )

        self.assertEqual(result["used_skus"], ["VEG_BROTH"])
        self.assertEqual(result["brandified_ingredients"][0]["sku_id"], "VEG_BROTH")
        self.assertAlmostEqual(result["nutrition_total"]["kcal"], 4.0)
        self.assertAlmostEqual(result["nutrition_per_serving"]["kcal"], 2.0)


class RecommendationNormalizationTests(unittest.TestCase):
    def test_normalized_recommendation_output_is_valid(self):
        """Input: raw recommendation payload with unrounded nutrition values.

        Output: normalized recommendation payload with no structural errors.
        Behavior: confirms that the object passed back to the LLM has required
        fields and stable rounded nutrition/ingredient values.
        """
        raw_data = {
            "query": {
                "diet": "vegan",
                "protein_preference": "none",
                "restrictions": [],
                "nutrition_goal": "standard",
                "category": "kolacja",
                "time_max": None,
                "top_n": 1,
            },
            "recommendations": [
                {
                    "rank": 1,
                    "recipe_id": "R_TEST",
                    "title_pl": "Testowa zupa",
                    "category": "kolacja",
                    "dish_type": "Soup",
                    "time_min": 20,
                    "servings": 2,
                    "nutrition_per_serving": {
                        "kcal": 2.234,
                        "protein": 0.1,
                        "fat": 0.05,
                        "carbs": 0.3,
                    },
                    "nutrition_total": {
                        "kcal": 4.468,
                        "protein": 0.2,
                        "fat": 0.1,
                        "carbs": 0.6,
                    },
                    "used_skus": [{"client_sku_id": "VEG_BROTH", "name_pl": "Bulion warzywny"}],
                    "ingredients": [
                        {
                            "concept_id": "C007",
                            "name_pl": "bulion",
                            "grams_total": 100.0,
                            "grams_per_serving": 50.0,
                        }
                    ],
                    "steps_pl": ["Podgrzej bulion."],
                }
            ],
        }

        normalized = normalize_recommendations_output(raw_data)

        self.assertEqual(validate_recommendations_output(normalized), [])
        self.assertEqual(normalized["recommendations"][0]["nutrition_total"]["kcal"], 4.5)
        self.assertEqual(normalized["recommendations"][0]["ingredients"][0]["grams_total"], 100.0)


if __name__ == "__main__":
    unittest.main()
