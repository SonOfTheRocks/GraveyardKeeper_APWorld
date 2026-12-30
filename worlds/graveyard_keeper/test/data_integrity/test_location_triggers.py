import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from ...data import data, load_json_data
from ...models import QuestEventData
from ...world import GraveyardKeeperWorld


class TestQuestLocationTriggers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw_triggers = load_json_data("quest_reward_triggers.json")

    def test_every_quest_reward_location_has_triggers(self):
        reward_locations = {
            location
            for event in data.events.values()
            if isinstance(event, QuestEventData)
            for location in event.rewards
        }
        incomplete = {
            location
            for location in reward_locations
            if not self.raw_triggers.get(location)
        }
        self.assertFalse(incomplete, f"Quest reward locations without trigger metadata: {incomplete}")

    def test_trigger_metadata_is_only_attached_to_known_locations(self):
        unexpected = {
            location_key
            for location_key in self.raw_triggers
            if location_key not in data.locations
        }
        self.assertFalse(unexpected)


class TestLocationTriggersStayOutOfAPWorldRuntime(unittest.TestCase):
    def test_runtime_location_models_do_not_contain_trigger_metadata(self):
        location = data.locations["LOCATION_BISHOP_REWARD_FIX_THE_GRAVEYARD_1"]
        self.assertFalse(hasattr(location, "triggers"))
        self.assertFalse(hasattr(location, "trigger_todo"))

    def test_slot_data_does_not_contain_location_trigger_metadata(self):
        fake_world = SimpleNamespace(options=MagicMock())
        fake_world.options.as_dict.return_value = {
            "stranger_sins": 0,
            "game_of_crone": 0,
            "better_save_soul": 0,
        }

        slot_data = GraveyardKeeperWorld.fill_slot_data(fake_world)

        fake_world.options.as_dict.assert_called_once_with(
            "goal", "graveyard_goal_rating", "stranger_sins", "game_of_crone", "better_save_soul", "trap_percentage",
            "trap_weights",
        )
        self.assertNotIn("quest_location_triggers", slot_data)
        self.assertIn("graveyard_keeper_data_version", slot_data)
