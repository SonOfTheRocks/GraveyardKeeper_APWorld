"""Stage the tagged APWorld on its pinned, unmodified official Archipelago core."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def prepare_core(source, core):
    source, core = source.resolve(), core.resolve()
    if source == core or source in core.parents or core in source.parents:
        raise ValueError("Release source and core must be separate, non-nested checkouts.")
    base = json.loads((source / ".github/archipelago-base.json").read_text(encoding="utf-8-sig"))
    if not re.fullmatch(r"[0-9a-f]{40}", base["ref"]):
        raise ValueError("The Archipelago base must be pinned to a full commit SHA.")
    core_commit = git(core, "rev-parse", "HEAD")
    if core_commit != base["ref"]:
        raise ValueError("Core checkout does not match the pinned official commit.")
    if git(core, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("The official core must have no tracked modifications.")
    version = re.search(r'^__version__ = [\'"]([^\'"]+)[\'"]',
                        (core / "Utils.py").read_text(encoding="utf-8-sig"), re.MULTILINE)
    if not version or version[1] != base["version"]:
        raise ValueError("The official core version does not match the configured base.")
    world = source / "worlds/graveyard_keeper"
    metadata = json.loads((world / "archipelago.json").read_text(encoding="utf-8-sig"))
    if metadata["minimum_ap_version"] != base["version"]:
        raise ValueError("minimum_ap_version must match the tested Archipelago base.")
    if git(source, "status", "--porcelain", "--untracked-files=no", "--", "worlds/graveyard_keeper"):
        raise ValueError("APWorld source and shared data must be committed before staging.")
    shared = world / "data/shared"
    outputs = {
        "source_commit": git(source, "rev-parse", "HEAD"),
        "shared_data_commit": git(shared, "rev-parse", "HEAD"),
        "archipelago_commit": core_commit,
        "archipelago_version": base["version"],
    }
    paths = ("worlds/graveyard_keeper", ".github/scripts", ".github/release-notes",
             ".github/archipelago-base.json")
    for relative in paths:
        if (core / relative).exists():
            raise ValueError(f"Refusing to overwrite an existing core path: {relative}")
    for relative in paths:
        original, destination = source / relative, core / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if original.is_dir():
            shutil.copytree(original, destination,
                            ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
        else:
            shutil.copyfile(original, destination)
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--core", type=Path, required=True)
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args()
    outputs = prepare_core(args.source, args.core)
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as file:
            file.writelines(f"{key}={value}\n" for key, value in outputs.items())
    print(json.dumps(outputs, indent=2))
