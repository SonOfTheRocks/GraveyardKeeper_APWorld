import unittest

from ...data import data, load_json_data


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

    def test_root_technologies_declare_a_source_or_branch_unlock(self):
        sources = load_json_data("logic/technology_unlock_sources.json")
        reveals = load_json_data("logic/technology_reveals.json")
        mapped = {game_id for group in (reveals, *(sources[category] for category in
                  ("quests", "dialogue_regions", "book_regions", "book_quests", "refugee_books")))
                  for game_ids in group.values() for game_id in game_ids}
        mapped.update(sources["book_purchases"])
        technologies = load_json_data("technologies.json")
        self.assertLessEqual(mapped, set(technologies))
        missing = [game_id for game_id, technology in technologies.items()
                   if not technology["parents"] and "quest_reward" not in technology and game_id not in mapped
                   and technology["region"].split("/", 1)[0] not in sources["branches"]]
        self.assertEqual([], missing)
