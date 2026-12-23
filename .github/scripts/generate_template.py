"""Generate and validate the player YAML shipped with the APWorld release."""

import argparse
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import yaml

from Generate import roll_settings
from Options import generate_yaml_templates
from worlds.graveyard_keeper import GraveyardKeeperWorld


def validate_template(path):
    settings = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    game = GraveyardKeeperWorld.game
    if settings.get("game") != game:
        raise ValueError("The release template must select Graveyard Keeper.")
    if settings.get("requires", {}).get("game", {}).get(game) != GraveyardKeeperWorld.world_version.as_simple_string():
        raise ValueError("The template's world version must match the released APWorld.")
    # Exercise the actual generator's option parser, not just YAML syntax.
    roll_settings(settings)


def generate_template(output):
    with tempfile.TemporaryDirectory() as directory:
        generate_yaml_templates(directory, generate_hidden=False)
        template = Path(directory) / "Graveyard Keeper.yaml"
        validate_template(template)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(template, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("build/apworlds/graveyard_keeper.yaml"))
    args = parser.parse_args()
    generate_template(args.output)
    print(f"Generated and validated {args.output}")
