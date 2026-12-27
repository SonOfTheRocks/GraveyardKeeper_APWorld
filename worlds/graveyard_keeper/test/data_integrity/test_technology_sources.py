import json
import unittest
from pathlib import Path

from ...data import load_json_data


class TestTechnologySources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = Path(__file__).parents[2] / "data/shared/tests/fixtures/technology_source_evidence.json"
        cls.evidence = json.loads(fixture.read_text(encoding="utf-8"))
        cls.catalogue = load_json_data("technologies.json")

    def test_catalogue_and_ap_routes_match_the_audited_sources(self):
        declared_books = {game_id: technology["recipe_item"]
                          for game_id, technology in self.catalogue.items() if "recipe_item" in technology}
        evidence = self.evidence

        sources = load_json_data("logic/technology_unlock_sources.json")
        book_routes = [game_id for category in ("book_regions", "book_quests", "refugee_books")
                       for group in sources[category].values() for game_id in group]
        book_routes.extend(sources["book_purchases"])
        self.assertCountEqual(declared_books.keys(), book_routes)
        self.assertEqual({key for key, node in self.catalogue.items() if node.get("quest_unlock")},
                         {game_id for category in ("quests", "dialogue_regions")
                          for group in sources[category].values() for game_id in group})
        reveals = load_json_data("logic/technology_reveals.json")
        self.assertEqual(evidence["reveal"].keys(), {game_id for group in reveals.values() for game_id in group})

    def test_miss_chain_books_are_defined_in_vendor_stock(self):
        sources = load_json_data("logic/technology_unlock_sources.json")
        vendor = load_json_data("logic/vendors.json")["VENDOR_MISS_CHAIN"]
        self.assertEqual("REGION_THE_DEAD_HORSE", vendor["region"])
        self.assertCountEqual(vendor["selling"]["level_1"],
                              [self.catalogue[key]["recipe_item"] for key in sources["book_purchases"]])
