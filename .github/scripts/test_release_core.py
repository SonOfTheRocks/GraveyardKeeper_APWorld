import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from prepare_core import prepare_core


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def commit(root):
    git(root, "add", ".")
    git(root, "-c", "user.name=Release Test", "-c", "user.email=test@example.invalid",
        "commit", "-qm", "fixture")
    return git(root, "rev-parse", "HEAD")


class ReleaseCoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.source, self.core = root / "source", root / "core"
        for repository in (self.source, self.core):
            repository.mkdir()
            git(repository, "init", "-q")
            git(repository, "config", "advice.addEmbeddedRepo", "false")
        (self.core / "Utils.py").write_text('__version__ = "0.6.8"\n')
        self.core_commit = commit(self.core)
        self.write(".github/archipelago-base.json", {"version": "0.6.8", "ref": self.core_commit})
        self.write("worlds/graveyard_keeper/archipelago.json", {"minimum_ap_version": "0.6.8"})
        self.write("worlds/graveyard_keeper/data/shared/manifest.json", {"data_version": 26})
        self.write(".github/release-notes/v0.0.1-beta.1.json", {"features": [], "fixes": []})
        scripts = self.source / ".github/scripts"
        scripts.mkdir()
        (scripts / "tool.py").write_text("# release tooling\n")
        shared = self.source / "worlds/graveyard_keeper/data/shared"
        git(shared, "init", "-q")
        self.shared_commit = commit(shared)
        self.source_commit = commit(self.source)

    def write(self, name, value):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    def test_stages_game_without_modifying_official_core_or_copying_git_metadata(self):
        outputs = prepare_core(self.source, self.core)
        self.assertEqual(self.source_commit, outputs["source_commit"])
        self.assertEqual(self.core_commit, outputs["archipelago_commit"])
        self.assertEqual(self.shared_commit, outputs["shared_data_commit"])
        self.assertEqual("0.6.8", outputs["archipelago_version"])
        self.assertFalse((self.core / "worlds/graveyard_keeper/data/shared/.git").exists())
        self.assertTrue((self.core / "worlds/graveyard_keeper/data/shared/manifest.json").is_file())
        self.assertTrue((self.core / ".github/scripts/tool.py").is_file())
        self.assertEqual("", git(self.core, "status", "--porcelain", "--untracked-files=no"))

    def test_wrong_core_commit_is_rejected(self):
        self.write(".github/archipelago-base.json", {"version": "0.6.8", "ref": "0" * 40})
        with self.assertRaisesRegex(ValueError, "pinned official commit"):
            prepare_core(self.source, self.core)

    def test_wrong_core_version_is_rejected(self):
        self.write(".github/archipelago-base.json", {"version": "0.6.9", "ref": self.core_commit})
        with self.assertRaisesRegex(ValueError, "core version"):
            prepare_core(self.source, self.core)

    def test_modified_core_is_rejected(self):
        (self.core / "Utils.py").write_text('__version__ = "0.6.9"\n')
        with self.assertRaisesRegex(ValueError, "tracked modifications"):
            prepare_core(self.source, self.core)

    def test_mismatched_minimum_version_is_rejected(self):
        self.write("worlds/graveyard_keeper/archipelago.json", {"minimum_ap_version": "0.6.9"})
        with self.assertRaisesRegex(ValueError, "minimum_ap_version"):
            prepare_core(self.source, self.core)

    def test_existing_paths_are_not_overwritten(self):
        path = self.core / "worlds/graveyard_keeper"
        path.mkdir(parents=True)
        sentinel = path / "user-file.txt"
        sentinel.write_text("keep this")
        with self.assertRaisesRegex(ValueError, "Refusing to overwrite"):
            prepare_core(self.source, self.core)
        self.assertEqual("keep this", sentinel.read_text())
