import json
import os
import re
import unittest
from pathlib import Path

from ...data import load_json_data


class TestTechnologySources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = Path(__file__).with_name("technology_source_evidence.json")
        cls.evidence = json.loads(fixture.read_text(encoding="utf-8"))
        cls.catalogue = load_json_data("technologies.json")

    def test_each_catalogued_node_has_one_vanilla_source_except_verified_alternatives(self):
        evidence = self.evidence
        kinds = ("manual", "book", "quest")
        surveyed = set().union(*(evidence[kind] for kind in kinds))
        self.assertEqual(set(self.catalogue), surveyed)

        alternatives = {}
        for game_id in sorted(surveyed):
            sources = tuple(kind for kind in kinds if game_id in evidence[kind])
            if len(sources) != 1:
                alternatives[game_id] = sources
        self.assertEqual({
            "Advanced gravestones": ("book", "quest"),
            "Advanced gravestones II": ("book", "quest"),
            "In Lentil We Trust": ("book", "quest"),
            "Journalist": ("manual", "quest"),
            "Milk processing": ("book", "quest"),
            "Vegetable set": ("book", "quest"),
            "tech_bag_farming": ("book", "quest"),
            "tech_bag_fishing": ("book", "quest"),
        }, alternatives)

    def test_catalogue_and_ap_routes_match_the_audited_sources(self):
        evidence = self.evidence
        declared_books = {game_id: technology["recipe_item"]
                          for game_id, technology in self.catalogue.items() if "recipe_item" in technology}
        self.assertEqual(evidence["book"], declared_books)
        self.assertTrue(declared_books.keys().isdisjoint(evidence["unused_books"]))

        declared_quests = {game_id for game_id, node in self.catalogue.items()
                           if node.get("quest_unlock") or "quest_reward" in node}
        self.assertEqual(declared_quests, evidence["quest"].keys())
        self.assertTrue(declared_quests.isdisjoint(evidence["reveal"]))

        manual = {game_id for game_id, node in self.catalogue.items()
                  if node.get("manual_research") or game_id not in declared_quests | declared_books.keys()}
        self.assertEqual(set(evidence["manual"]), manual)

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

    def test_inactive_direct_unlocks_and_visibility_gates_do_not_add_sources(self):
        evidence = self.evidence
        self.assertLessEqual(evidence["reveal"].keys(), set(evidence["manual"]))
        self.assertTrue(evidence["reveal"].keys().isdisjoint(evidence["quest"]))
        inactive_nodes = evidence["inactive_flows"].keys()
        self.assertLessEqual(inactive_nodes, evidence["book"].keys())
        self.assertTrue(inactive_nodes.isdisjoint(evidence["quest"]))

    def test_ending_quest_rewards_share_their_existing_check(self):
        endings = self.evidence["ending_quests"]
        triggers = load_json_data("quest_reward_triggers.json")["LOCATION_GAME_OF_CRONE_REWARD_COMPLETE_STORY"]
        self.assertEqual(set(endings), {trigger["technology_id"] for trigger in triggers})
        self.assertTrue(endings.keys().isdisjoint(self.catalogue))

    def test_audit_covers_every_action_in_the_original_flow_report(self):
        report_path = os.environ.get("GK_TECHNOLOGY_ACTIONS_REPORT")
        if not report_path:
            self.skipTest("Set GK_TECHNOLOGY_ACTIONS_REPORT to the full TECHNOLOGY_ACTIONS.md report")
        report = Path(report_path).read_text(encoding="utf-8-sig")
        actions = set(re.findall(
            r"^## (.+)\n\n- Aktion: .+ \(`(Flow_\w+)`\)\n- Ziel: (.+)",
            report, re.MULTILINE,
        ))
        actions = {(node, kind, target.strip("`")) for node, kind, target in actions}
        evidence = self.evidence
        expected = {(node, "Flow_UnlockTech", target) for target, node in evidence["quest"].items()}
        expected.update((node, "Flow_UnlockTech", target)
                        for target, nodes in evidence["ending_quests"].items() for node in nodes)
        expected.update((node, "Flow_RevealTech", target) for target, node in evidence["reveal"].items())
        expected.update((node, "Flow_UnlockTechBranch", target) for node, target in evidence["branch_unlock"].items())
        expected.update((details["node"], "Flow_UnlockTech", details.get("raw_target", target))
                        for target, details in evidence["inactive_flows"].items())
        self.assertEqual(expected, actions)
