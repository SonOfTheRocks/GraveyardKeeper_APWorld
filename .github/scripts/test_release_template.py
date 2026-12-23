from pathlib import Path
import tempfile
import unittest

from generate_template import generate_template, validate_template
from Generate import roll_settings
import yaml

from worlds.graveyard_keeper import GraveyardKeeperWorld


class ReleaseTemplateTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.template = Path(self.temporary.name) / "release/graveyard_keeper.yaml"
        generate_template(self.template)

    def test_generated_template_rolls_current_player_options_and_defaults(self):
        text = self.template.read_text(encoding="utf-8-sig")
        self.assertIn("#", text)  # Keep the official option explanations.
        settings = yaml.safe_load(text)
        game = GraveyardKeeperWorld.game
        self.assertEqual(game, settings["game"])
        self.assertEqual(GraveyardKeeperWorld.world_version.as_simple_string(), settings["requires"]["game"][game])
        options = GraveyardKeeperWorld.options_dataclass.type_hints
        for name in ("goal", "graveyard_goal_rating", "vendor_logic", "trap_percentage", "trap_weights",
                     "stranger_sins", "game_of_crone", "better_save_soul"):
            with self.subTest(option=name):
                self.assertIn(name, settings[game])
        rolled = roll_settings(settings)
        for name, option in options.items():
            with self.subTest(default=name):
                self.assertEqual(option.from_any(option.default).value, getattr(rolled, name).value)

    def test_template_for_another_game_is_rejected(self):
        settings = yaml.safe_load(self.template.read_text(encoding="utf-8-sig"))
        settings["game"] = "Another Game"
        self.template.write_text(yaml.safe_dump(settings))
        with self.assertRaisesRegex(ValueError, "must select Graveyard Keeper"):
            validate_template(self.template)

    def test_template_with_stale_world_version_is_rejected(self):
        settings = yaml.safe_load(self.template.read_text(encoding="utf-8-sig"))
        settings["requires"]["game"][GraveyardKeeperWorld.game] = "999.0.0"
        self.template.write_text(yaml.safe_dump(settings))
        with self.assertRaisesRegex(ValueError, "world version must match"):
            validate_template(self.template)
