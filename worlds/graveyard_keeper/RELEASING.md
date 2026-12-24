# APWorld releases

The `Graveyard Keeper APWorld release` workflow (in `graveyard-keeper-beta.yml`)
handles `vX.Y.Z` and `vX.Y.Z-beta.N` / `-rc.N` / other prerelease tags. Every run
creates or updates a **draft**. Publication remains manual. The inherited full
Archipelago distribution workflow does not handle these v-prefixed tags.

## Supported Archipelago base

Development on `codex/development` starts directly at the official Archipelago
0.6.8 tag (`54803be064fc7e80c4628777ed0b46a9390f255f`). The previous `main`
branch is retained for reference; do not merge its later upstream history back.

Tests, package builds and template generation use this same checkout. The release
workflow checks out the Graveyard Keeper release tag once; it never substitutes
another core or overlays game files onto a separate checkout.

`.github/archipelago-base.json` records the selected official version and commit.
The baseline check verifies ancestry, unchanged upstream core files and history,
the matching `minimum_ap_version`, and the committed shared-data submodule. The
release workflow also verifies that the configured commit belongs to the official
published release. Internal build information records source, shared-data and
baseline commits separately.

A Graveyard Keeper release does not upgrade Archipelago. To deliberately upgrade
later, fetch upstream tags, merge the chosen official release tag into the current
development branch, and update the baseline JSON and `minimum_ap_version`
together. Resolve any game API changes and run the full tests before merging the
upgrade. From that point, development and the next Graveyard Keeper release use
the new baseline. Never merge upstream `main` or choose the latest core at build time.

## Prepare a version

1. Update `worlds/graveyard_keeper/archipelago.json` if the numeric version changes.
   For example, both `v0.0.2` and `v0.0.2-beta.1` require `world_version: 0.0.2`.
2. Add `.github/release-notes/<tag>.json`, using short player-facing bullets:

   ```json
   {
     "features": ["A new feature players can use."],
     "fixes": ["A problem that no longer occurs."]
   }
   ```

   Use `[]` or omit a key when there is nothing to report. Empty Features/Fixes
   headings are omitted. Each list allows at most five single-line entries of
   at most 240 characters. A missing version file fails the workflow instead of
   reusing an older release summary. No validation results belong in these notes.
3. Initialize shared data (`git submodule update --init`) and commit all intended
   changes, including the notes and submodule pointer. A compatible client must
   support the same **data version**; its release version need not match.
4. Commit/push the release commit, then tag it, for example:

   ```powershell
   git tag -a v0.0.2-beta.1 -m "Graveyard Keeper beta"
   git push origin v0.0.2-beta.1
   ```

The tag must include the release scripts and its notes file. Existing older tags
are not moved or retrofitted. For a manual run, enter an existing tag in the
workflow's `tag` input; the selected branch is never used as the release source.
The workflow must be on the default branch for the manual button to be available.

## Generated release notes and downloads

Notes are generated in this order:

1. Testing warning for prereleases only: use them in your own test multiworlds or
   sessions where the host and all players agreed to test.
2. Features and Fixes, each omitted when empty.
3. Downloads and setup.
4. Compatibility, naming the data version once and requiring a counterpart that
   supports the same data version. The Archipelago minimum comes from `archipelago.json`.

The release title belongs only in GitHub's title field. There is no Validation
section. Prerelease flags are inferred from the tag suffix; stable tags receive
neither a prerelease flag nor a testing warning.

The release downloads are `graveyard_keeper.apworld` and `graveyard_keeper.yaml`.
The YAML is generated with Archipelago's template generator from the tagged
world's options, including the official option descriptions. Its game and world
version are checked, and the generator's option parser verifies it before upload.
Players can set their name and options in this file and submit it for multiworld
generation. The template is generated anew for each release, not copied from an
older version.

`build-info.json` and generated notes stay in the internal Actions artifact (14-day retention), not in
the release's assets. Item/location IDs, slot data and data versions are unchanged
by release formatting. The shared manifest is the source of the data version.

## Review and publish

Wait for tests and package checks, test the downloaded package with a compatible
client in a fresh seed, and review the draft before publishing. Reruns regenerate
the description from the version's JSON, so keep intended edits in that file.
Published releases cannot be rebuilt; existing assets are never overwritten.

Formatting regression tests (after the required `python ModuleUpdate.py --yes`):

```powershell
python -m unittest discover -s .github/scripts -p 'test_release_*.py'
```

The formatter and its tests are mirrored in the companion client repository;
keep them synchronized when changing these conventions.
