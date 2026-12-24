import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from release_notes import WARNING, parse_tag, render


class ReleaseNotesTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.write("worlds/graveyard_keeper/archipelago.json", {
            "world_version": "0.0.2", "minimum_ap_version": "0.6.9"})
        self.write("worlds/graveyard_keeper/data/shared/manifest.json", {"data_version": 31})
        self.write("External/GraveyardKeeperData/manifest.json", {"data_version": 31})
        project = self.root / "GraveyardKeepelago"
        project.mkdir()
        (project / "GraveyardKeepelago.csproj").write_text(
            "<Project><PropertyGroup><Version>0.0.2</Version></PropertyGroup></Project>")
        (project / "PluginInfo.cs").write_text('const string PLUGIN_VERSION = "0.0.2";')

    def write(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def notes(self, component="apworld", tag="v0.0.2-beta.1", **changes):
        record = {"features": ["Player-facing feature."], "fixes": [],
                  "minimum_ap_version": "0.6.9"} | changes
        self.write(f".github/release-notes/{tag}.json", record)
        return render(self.root, component, tag)

    def test_client_setup_specifies_windows_x86(self):
        body, _ = self.notes("client")
        self.assertIn("On Windows, install BepInEx **5.x x86 (32-bit)**", body)
        self.assertNotIn("x64", body)

    def test_prereleases_warn_before_all_other_content(self):
        for component in ("apworld", "client"):
            for suffix in ("alpha.1", "beta.2", "rc.1"):
                with self.subTest(component=component, suffix=suffix):
                    body, outputs = self.notes(component, f"v0.0.2-{suffix}")
                    self.assertTrue(body.startswith(WARNING + "\n\n"))
                    self.assertIn("host and all players have agreed", body)
                    self.assertEqual("true", outputs["prerelease"])

    def test_stable_releases_have_no_prerelease_warning(self):
        for component in ("apworld", "client"):
            with self.subTest(component=component):
                body, outputs = self.notes(component, "v0.0.2")
                self.assertNotIn("WARNING", body)
                self.assertEqual("false", outputs["prerelease"])

    def test_empty_sections_are_omitted_independently(self):
        for features in ([], ["A new feature."]):
            for fixes in ([], ["A corrected behavior."]):
                with self.subTest(features=features, fixes=fixes):
                    body, _ = self.notes(features=features, fixes=fixes)
                    self.assertEqual(bool(features), "## Features" in body)
                    self.assertEqual(bool(fixes), "## Fixes" in body)

    def test_section_order_and_player_facing_body(self):
        for component in ("apworld", "client"):
            with self.subTest(component=component):
                body, outputs = self.notes(component, fixes=["A correction."])
                positions = [body.index(text) for text in (
                    "## Features", "## Fixes", "## Downloads and setup", "## Compatibility")]
                self.assertEqual(sorted(positions), positions)
                self.assertNotIn(outputs["title"], body)
                self.assertNotIn("\n# ", body)
                self.assertNotIn("Validation", body)
                self.assertNotIn("build-info.json", body)

    def test_data_version_comes_from_shared_manifest_and_is_not_repeated(self):
        for component in ("apworld", "client"):
            with self.subTest(component=component):
                body, outputs = self.notes(component)
                self.assertIn("**Data version: 31**", body)
                self.assertEqual(1, body.count("31"))
                self.assertEqual("31", outputs["data_version"])
                self.assertIn("supports the same data version", body)
                self.assertIn("Release versions do not have to match", body)
                self.assertNotIn("releases/tag/", body)

    def test_invalid_data_versions_are_rejected(self):
        for value in (0, -1, True, "31", 31.0):
            with self.subTest(value=value):
                self.write("External/GraveyardKeeperData/manifest.json", {"data_version": value})
                with self.assertRaises(ValueError):
                    self.notes("client")

    def test_missing_version_notes_do_not_reuse_previous_notes(self):
        self.notes()
        with self.assertRaises(FileNotFoundError):
            render(self.root, "apworld", "v0.0.2-beta.2")

    def test_release_and_plugin_version_must_match_tag(self):
        for component in ("apworld", "client"):
            with self.subTest(component=component), self.assertRaises(ValueError):
                self.notes(component, "v0.0.3-beta.1")
        (self.root / "GraveyardKeepelago/PluginInfo.cs").write_text('PLUGIN_VERSION = "0.0.1";')
        with self.assertRaises(ValueError):
            self.notes("client")

    def test_short_bullet_lists_are_required(self):
        for entries in ("not a list", [""], ["\n## Validation"], ["x" * 241], ["item"] * 6):
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                self.notes(features=entries)

    def test_invalid_tags_and_paths_are_rejected(self):
        for tag in ("main", "../v0.0.2", "v0.0.2\nextra=value", "v00.0.2", "v0.0.2-beta.01", "v0.0.2-"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                parse_tag(tag)

    def test_minimum_ap_version_uses_metadata_or_explicit_client_requirement(self):
        with self.assertRaises(ValueError):
            self.notes(minimum_ap_version="0.6.8")
        with self.assertRaises(ValueError):
            self.notes("client", minimum_ap_version="latest")
        body, _ = self.notes("client", minimum_ap_version="0.7.0")
        self.assertIn("Archipelago **0.7.0 or newer**", body)

    def test_cli_writes_markdown_and_github_metadata_separately(self):
        self.notes("client")
        scripts = self.root / ".github/scripts"
        scripts.mkdir()
        shutil.copyfile(Path(__file__).with_name("release_notes.py"), scripts / "release_notes.py")
        body_path, output_path = self.root / "out/notes.md", self.root / "github-output"
        result = subprocess.run([sys.executable, str(scripts / "release_notes.py"), "--component", "client",
                                 "--tag", "v0.0.2-beta.1", "--output", str(body_path),
                                 "--github-output", str(output_path)], capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("title=GraveyardKeepelago v0.0.2-beta.1\n", output_path.read_text())
        self.assertIn("prerelease=true\n", output_path.read_text())
        self.assertNotIn("GraveyardKeepelago v0.0.2-beta.1", body_path.read_text())


if __name__ == "__main__":
    unittest.main()
