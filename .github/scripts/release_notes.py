"""Render player-facing release notes. Keep this file in sync with the client repo."""

import argparse
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


WARNING = (
    "> [!WARNING]\n"
    "> This pre-release is intended for testing and may contain bugs that interrupt "
    "progression or prevent completion. Use it only in your own test multiworlds or "
    "in sessions where the host and all players have agreed to test it. Do not use "
    "it in other people's multiworlds without that agreement."
)
TAG = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?")
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")


def parse_tag(tag):
    match = TAG.fullmatch(tag)
    if not match or any(part.isdigit() and len(part) > 1 and part.startswith("0")
                        for part in (match[4] or "").split(".")):
        raise ValueError("Use a tag like v0.0.2 or v0.0.2-beta.1.")
    return ".".join(match.group(1, 2, 3)), bool(match[4])


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def bullets(record, key):
    entries = record.get(key, [])
    if (not isinstance(entries, list) or len(entries) > 5 or
            any(not isinstance(text, str) or not text.strip() or len(text) > 240 or
                "\n" in text or "\r" in text for text in entries)):
        raise ValueError(f"{key} must contain at most five short, non-empty single-line strings.")
    return f"## {key.title()}\n\n" + "\n".join(f"- {text.strip()}" for text in entries) if entries else None


def render(root, component, tag):
    version, prerelease = parse_tag(tag)
    # A missing version record must fail instead of reusing an older release's features.
    record = read_json(root / ".github/release-notes" / f"{tag}.json")
    if not isinstance(record, dict) or set(record) - {"features", "fixes", "minimum_ap_version"}:
        raise ValueError("Release notes support only features, fixes and minimum_ap_version.")
    if component == "apworld":
        product = "Graveyard Keeper APWorld"
        metadata = read_json(root / "worlds/graveyard_keeper/archipelago.json")
        actual_version = metadata["world_version"]
        minimum_ap = metadata["minimum_ap_version"]
        manifest = root / "worlds/graveyard_keeper/data/shared/manifest.json"
        setup = "Install `graveyard_keeper.apworld` using the Archipelago Launcher."
        counterpart = "[GraveyardKeepelago client](https://github.com/SonOfTheRocks/GraveyardKeepelago/releases)"
    elif component == "client":
        product = "GraveyardKeepelago"
        project = ET.parse(root / "GraveyardKeepelago/GraveyardKeepelago.csproj")
        actual_version = project.findtext(".//Version")
        plugin = (root / "GraveyardKeepelago/PluginInfo.cs").read_text(encoding="utf-8-sig")
        if not re.search(r'PLUGIN_VERSION\s*=\s*"' + re.escape(version) + r'"', plugin):
            raise ValueError("The BepInEx plugin version must match the tag's numeric version.")
        minimum_ap = record.get("minimum_ap_version")
        manifest = root / "External/GraveyardKeeperData/manifest.json"
        setup = (
            "1. On Windows, install BepInEx **5.x x86 (32-bit)** into your Graveyard Keeper game folder and start the game once.\n"
            "2. Close the game and put `GraveyardKeepelago.dll` into `BepInEx/plugins`.\n\n"
            "The single DLL includes its Archipelago client dependencies. "
            "Game and BepInEx binaries are not included."
        )
        counterpart = "[Graveyard Keeper APWorld](https://github.com/SonOfTheRocks/GraveyardKeeper_APWorld/releases)"
    else:
        raise ValueError("Unknown release component.")
    if actual_version != version:
        raise ValueError(f"Tag version {version} does not match product version {actual_version}.")
    if not isinstance(minimum_ap, str) or not VERSION.fullmatch(minimum_ap):
        raise ValueError("A numeric minimum_ap_version is required.")
    if component == "apworld" and record.get("minimum_ap_version", minimum_ap) != minimum_ap:
        raise ValueError("minimum_ap_version must match archipelago.json.")
    data_version = read_json(manifest)["data_version"]
    if type(data_version) is not int or data_version < 1:
        raise ValueError("The shared manifest must declare a positive integer data_version.")
    sections = [WARNING if prerelease else None, bullets(record, "features"), bullets(record, "fixes"),
                f"## Downloads and setup\n\n{setup}",
                f"## Compatibility\n\n**Data version: {data_version}**\n\n"
                f"Use a {counterpart} that supports the same data version. "
                "Release versions do not have to match.\n\n"
                f"Requires Archipelago **{minimum_ap} or newer**."]
    body = "\n\n".join(section for section in sections if section) + "\n"
    outputs = {"tag": tag, "version": version, "prerelease": str(prerelease).lower(),
               "title": f"{product} {tag}", "data_version": str(data_version)}
    return body, outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component", choices=("apworld", "client"), required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args()
    body, outputs = render(Path(__file__).resolve().parents[2], args.component, args.tag)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(body, encoding="utf-8")
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as file:
            file.writelines(f"{key}={value}\n" for key, value in outputs.items())


if __name__ == "__main__":
    main()
