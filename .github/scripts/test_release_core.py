import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from check_base import check_base


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True, stderr=subprocess.DEVNULL).strip()


def commit(root):
    git(root, "add", ".")
    git(root, "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "fixture")
    return git(root, "rev-parse", "HEAD")


class DevelopmentBaseTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "repo"
        self.root.mkdir()
        git(self.root, "init", "-q")
        git(self.root, "config", "advice.addEmbeddedRepo", "false")
        (self.root / "Utils.py").write_text('__version__ = "0.6.8"\n')
        (self.root / "BaseClasses.py").write_text("# official core\n")
        self.base = commit(self.root)
        self.configure("0.6.8", self.base)
        shared = self.root / "worlds/graveyard_keeper/data/shared"
        shared.mkdir(parents=True)
        (shared / "manifest.json").write_text('{"data_version": 26}')
        git(shared, "init", "-q")
        self.shared_commit = commit(shared)
        self.source = commit(self.root)

    def configure(self, version, ref):
        for name, value in ((".github/archipelago-base.json", {"version": version, "ref": ref}),
                            ("worlds/graveyard_keeper/archipelago.json", {"minimum_ap_version": version})):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(value))

    def test_checks_current_checkout_without_modifying_it(self):
        self.assertEqual({"source_commit": self.source, "shared_data_commit": self.shared_commit,
                          "archipelago_commit": self.base, "archipelago_version": "0.6.8"}, check_base(self.root))
        self.assertEqual("", git(self.root, "status", "--porcelain"))

    def test_missing_ancestor_is_rejected(self):
        self.configure("0.6.8", "0" * 40)
        with self.assertRaisesRegex(ValueError, "ancestor"):
            check_base(self.root)

    def test_unplanned_version_is_rejected(self):
        (self.root / "Utils.py").write_text('__version__ = "0.6.9"\n')
        with self.assertRaisesRegex(ValueError, "core version"):
            check_base(self.root)

    def test_modified_core_is_rejected(self):
        (self.root / "BaseClasses.py").write_text("# changed\n")
        with self.assertRaisesRegex(ValueError, "Core files"):
            check_base(self.root)

    def test_later_core_history_is_rejected_even_after_restoring_files(self):
        path = self.root / "BaseClasses.py"
        original = path.read_text()
        path.write_text("# later core\n")
        commit(self.root)
        path.write_text(original)
        commit(self.root)
        with self.assertRaisesRegex(ValueError, "Core history"):
            check_base(self.root)

    def test_game_development_keeps_the_same_core(self):
        (self.root / "worlds/graveyard_keeper/feature.py").write_text("# feature\n")
        commit(self.root)
        self.assertEqual(self.base, check_base(self.root)["archipelago_commit"])

    def test_metadata_and_shared_pointer_must_match(self):
        self.configure("0.6.9", self.base)
        with self.assertRaisesRegex(ValueError, "core version"):
            check_base(self.root)
        self.configure("0.6.8", self.base)
        path = self.root / "worlds/graveyard_keeper/archipelago.json"
        path.write_text('{"minimum_ap_version": "0.6.9"}')
        with self.assertRaisesRegex(ValueError, "minimum_ap_version"):
            check_base(self.root)
        self.configure("0.6.8", self.base)
        shared = self.root / "worlds/graveyard_keeper/data/shared"
        (shared / "manifest.json").write_text('{"data_version": 27}')
        commit(shared)
        with self.assertRaisesRegex(ValueError, "submodule pointer"):
            check_base(self.root)

    def test_explicit_upgrade_to_a_new_official_release(self):
        upstream = Path(self.temporary.name) / "upstream"
        git(self.root, "worktree", "add", "--detach", str(upstream), self.base)
        (upstream / "Utils.py").write_text('__version__ = "0.6.9"\n')
        (upstream / "BaseClasses.py").write_text("# next official core\n")
        next_release = commit(upstream)
        git(self.root, "-c", "user.name=Test", "-c", "user.email=test@example.com",
            "merge", "--no-ff", "-m", "Upgrade official base", next_release)
        self.configure("0.6.9", next_release)
        commit(self.root)
        self.assertEqual(next_release, check_base(self.root)["archipelago_commit"])


if __name__ == "__main__":
    unittest.main()
