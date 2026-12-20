import unittest

from ...data import load_json_data


class TestTechnologyResearchResources(unittest.TestCase):
    def test_all_technologies_define_their_research_resource_types(self):
        technologies = load_json_data("technologies.json")
        requirements = load_json_data("logic/technology_research_resources.json")
        resource_order = ("RED", "GREEN", "BLUE", "SOUL_GRATITUDE")

        self.assertEqual(set(technologies), set(requirements))
        for game_id, technology in technologies.items():
            with self.subTest(game_id=game_id):
                resources = requirements[game_id]
                self.assertIsInstance(resources, list)
                self.assertEqual(resources, [resource for resource in resource_order if resource in resources])
                if {"recipe_item", "quest_reward", "quest_unlock"} & technology.keys() and not technology.get("manual_research"):
                    self.assertEqual([], resources)

    def test_research_resources_match_observed_purchase_costs(self):
        requirements = load_json_data("logic/technology_research_resources.json")
        # Positive costs from the native TechDefinition.price.ToAtomList() export.
        self.assertEqual(["RED"], requirements["Primitive forging"])
        self.assertEqual(["GREEN"], requirements["Important parts"])
        self.assertEqual(["RED", "GREEN"], requirements["Softspares"])
        self.assertEqual(["RED", "GREEN", "BLUE"], requirements["Advanced smelting"])
        # The tutorial unlocks First Slice directly despite its native listed cost.
        self.assertEqual([], requirements["First slice"])

    def test_soul_gratitude_is_required_by_the_three_paid_healer_technologies(self):
        technologies = load_json_data("technologies.json")
        requirements = load_json_data("logic/technology_research_resources.json")
        gratitude_costs = {game_id: resources for game_id, resources in requirements.items()
                           if "SOUL_GRATITUDE" in resources}
        self.assertEqual(
            {game_id: ["RED", "GREEN", "SOUL_GRATITUDE"]
             for game_id in ("soul_sins_2", "soul_sins_3", "soul_sins_4")},
            gratitude_costs,
        )
        self.assertEqual({"BETTER_SAVE_SOUL"}, {technologies[game_id]["dlc"] for game_id in gratitude_costs})
