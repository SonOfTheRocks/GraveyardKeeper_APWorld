import json
import unittest
from pathlib import Path

from ...data import data, load_json_data
from ...models import BuildDeskRecipeData


class TestBuildDeskData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).with_name("build_desk_evidence.json")
        cls.evidence = json.loads(source.read_text(encoding="utf-8"))

    def test_build_desks_reference_existing_requirements(self):
        desks = load_json_data("logic/build_desks.json")
        technologies = load_json_data("technologies.json")
        self.assertEqual(set(desks), set(self.evidence["desks"].values()))
        for key, fields in desks.items():
            with self.subTest(desk=key):
                self.assertLessEqual(fields.keys(), {
                    "region", "materials_required", "required_item", "required_quests", "required_technologies",
                })
                recipe = data.recipes[key][0]
                self.assertIsInstance(recipe, BuildDeskRecipeData)
                self.assertLessEqual(recipe.regions, data.regions.keys())
                self.assertLessEqual(recipe.required_quests, data.events.keys())
                self.assertLessEqual(recipe.required_technologies, technologies.keys())
                if recipe.required_recipe_item:
                    self.assertIn(recipe.required_recipe_item, data.items)

    def test_audited_recipes_use_exactly_their_native_desk_alternatives(self):
        grants = load_json_data("item_grants.json")
        desks = self.evidence["desks"]
        audited_recipes = self.evidence["recipes"]
        self.assertEqual(set(audited_recipes), {
            key for key, recipes in data.recipes.items() if any(
                recipe.workstations.intersection(desks.values()) for recipe in recipes
            )
        })
        for key, native_ids in audited_recipes.items():
            with self.subTest(recipe=key):
                recipe = data.recipes[key][0]
                expected = {desks[native_id.split(":", 1)[0]] for native_id in native_ids}
                self.assertEqual(expected, recipe.workstations)
                stage = data.progressive_items_reverse.get(recipe.required_recipe_item)
                if stage:
                    granted_ids = grants[stage.key]["stages"][stage.count - 1]
                else:
                    granted_ids = grants[recipe.required_recipe_item]["craft_ids"]
                self.assertLessEqual(set(native_ids), {native_id.lstrip("@") for native_id in granted_ids})
                self.assertLessEqual(recipe.required_stations, data.recipes.keys())

    def test_native_game_dump_matches_audited_builders(self):
        source = Path(__file__).parents[2] / "dumps" / "dicts" / "craft_obj_data.json"
        if not source.exists():
            self.skipTest("local vanilla object craft dump is unavailable")
        native_recipes = json.loads(source.read_text(encoding="utf-8-sig"))
        for native_id in sorted({native_id for ids in self.evidence["recipes"].values() for native_id in ids}):
            with self.subTest(native_id=native_id):
                self.assertIn(native_id.split(":", 1)[0], native_recipes[native_id]["builder_ids"])
