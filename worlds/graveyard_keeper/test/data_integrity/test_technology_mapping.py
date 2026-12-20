import json
import unittest
from pathlib import Path

from ...data import data, load_json_data, active_research_locations


class TestTechnologyMapping(unittest.TestCase):
    def test_all_research_regions_have_exactly_their_existing_locations(self):
        technologies = load_json_data("technologies.json")
        regions = {key: value for key, value in data.regions.items()
                   if key.startswith("REGION_TECH_TREE") and "/" in key}
        self.assertEqual(set(regions), {value["region"] for value in technologies.values()})
        self.assertEqual(184, len(technologies))
        all_locations = []
        for game_id, technology in technologies.items():
            with self.subTest(game_id=game_id):
                region = regions[technology["region"]]
                expected = [data.locations[key].label for key in region.locations]
                self.assertEqual(expected, technology["locations"])
                self.assertEqual(3, len(expected))
                self.assertEqual(region.dlc.name, technology["dlc"])
                all_locations.extend(expected)
        self.assertEqual(len(all_locations), len(set(all_locations)))
        self.assertEqual(552, len(all_locations))

    def test_tutorial_technologies_have_three_unlocks_and_a_separate_quest_reward(self):
        for game_id in ("First slice", "Grave plate", "Iron"):
            technology = load_json_data("technologies.json")[game_id]
            self.assertEqual(3, len(technology["locations"]))
            self.assertNotIn(technology["quest_reward"], technology["locations"])
            self.assertIn(technology["quest_reward"], {value.label for value in data.locations.values()})

    def test_each_recipe_item_has_three_active_checks(self):
        technologies = load_json_data("technologies.json")
        books = {key: value for key, value in technologies.items() if "recipe_item" in value}
        self.assertEqual(26, len(books))
        self.assertEqual(26, len({value["recipe_item"] for value in books.values()}))
        active = active_research_locations()
        self.assertEqual(552, len(active))
        for technology in books.values():
            self.assertEqual(3, len(set(technology["locations"]) & active))
        self.assertEqual("recipe_2min", books["2min"]["recipe_item"])
        self.assertIn("Advanced gravestones", books)
        self.assertNotIn("tech_bag_alchemy", books)

    def test_self_researched_technologies_keep_three_checks(self):
        ordinary = [technology for technology in load_json_data("technologies.json").values()
                    if technology.get("manual_research")
                    or not {"recipe_item", "quest_reward", "quest_unlock"} & technology.keys()]
        self.assertEqual(132, len(ordinary))
        self.assertTrue(all(len(technology["locations"]) == 3 for technology in ordinary))

    def test_direct_quest_unlocks_keep_the_existing_research_checks(self):
        technologies = load_json_data("technologies.json")
        for game_id, prefix in (
            ("Jelly", "Jelly"), ("Vegetable dishes", "Vegetable Dishes"),
            ("Fish", "Fish Dishes"), ("French cuisine", "Egg Dishes"),
            ("Honey cake", "Honey Cake"), ("tech_bag_alchemy", "Alchemists Bag"),
        ):
            with self.subTest(game_id=game_id):
                technology = technologies[game_id]
                self.assertTrue(technology["quest_unlock"])
                self.assertEqual([f"{prefix} - Unlock {index}" for index in range(1, 4)],
                                 technology["locations"])

    def test_native_parent_ids_exist_and_do_not_form_a_cycle(self):
        technologies = load_json_data("technologies.json")
        def visit(game_id, path):
            self.assertNotIn(game_id, path)
            for parent in technologies[game_id]["parents"]:
                self.assertIn(parent, technologies)
                visit(parent, path | {game_id})
        for game_id in technologies:
            visit(game_id, set())

    def test_root_technologies_declare_a_source_or_branch_unlock(self):
        sources = load_json_data("logic/technology_unlock_sources.json")
        reveals = load_json_data("logic/technology_reveals.json")
        mapped = {game_id for group in (reveals, *(sources[category] for category in
                  ("quests", "quest_locations", "book_regions", "book_quests", "refugee_books")))
                  for game_ids in group.values() for game_id in game_ids}
        mapped.update(sources["book_purchases"])
        technologies = load_json_data("technologies.json")
        self.assertLessEqual(mapped, set(technologies))
        missing = [game_id for game_id, technology in technologies.items()
                   if not technology["parents"] and "quest_reward" not in technology and game_id not in mapped
                   and technology["region"].split("/", 1)[0] not in sources["branches"]]
        self.assertEqual([], missing)

    def test_spiritualism_labels_keep_existing_special_case(self):
        technologies = load_json_data("technologies.json")
        self.assertNotEqual(technologies["Stone gravestones"]["locations"],
                            technologies["soul_stone_fences"]["locations"])

    def test_client_shared_copy_matches_when_checkout_is_available(self):
        client_copy = Path(__file__).resolve().parents[6] / "RiderProjects" / "GraveyardKeepelago" / "External" / "GraveyardKeeperData" / "technologies.json"
        if not client_copy.exists():
            self.skipTest("Companion client checkout is not available")
        self.assertEqual(load_json_data("technologies.json"), json.loads(client_copy.read_text(encoding="utf-8-sig")))
