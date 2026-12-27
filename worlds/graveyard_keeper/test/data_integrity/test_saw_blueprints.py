import unittest

from ...data import load_json_data


class TestSawBlueprints(unittest.TestCase):
    def test_progressive_saw_unlocks_sawhorse_then_circular_saw(self):
        grants = load_json_data("item_grants.json")
        # Native construction recipes: mf_timber_1_place is the timber stockpile,
        # whereas the sawhorse (built from 10 sticks) is mf_beam_gantry_1_place.
        self.assertEqual(
            {
                "type": "progressive_craft_unlock",
                "stages": [
                    ["mf_wood_builddesk:p:mf_beam_gantry_1_place"],
                    ["mf_wood_builddesk:p:mf_saw_1_place"],
                ],
            },
            grants["ITEM_BP_PROGRESSIVE_SAW"],
        )
        self.assertEqual(
            {"type": "craft_unlock", "craft_ids": ["mf_wood_builddesk:p:mf_timber_1_place"]},
            grants["ITEM_BP_TIMBER_STOCKPILE"],
        )
