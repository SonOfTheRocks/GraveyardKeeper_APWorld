# APWorld releases

The `Graveyard Keeper APWorld release` workflow (in `graveyard-keeper-beta.yml`)
handles `vX.Y.Z` and `vX.Y.Z-beta.N` / `-rc.N` / other prerelease tags. Every run
creates or updates a **draft**. Publication remains manual. The inherited full
Archipelago distribution workflow does not handle these v-prefixed tags.

## Supported Archipelago base

`.github/archipelago-base.json` pins the official release core used for tests,
package builds and template generation (currently Archipelago 0.6.8). The workflow
checks out that exact upstream commit separately and stages only this APWorld
and its release tooling onto it. It refuses modified core files, mismatched
minimum versions and existing destination paths. The fork's development history
does not need to be rewritten or its `Utils.__version__` changed.

The published-core compatibility workflow also tests APWorld changes and release
tooling changes on this base for pull requests and development branches. This
catches use of unsupported development-core APIs before a release tag is created.

Both `archipelago.json` and the generated YAML therefore describe the tested
published version. Internal build information records the APWorld source commit,
shared-data commit and official core commit separately. When changing the target,
update the pin and minimum together and run the complete compatibility checks
against that official core before replacing any release asset.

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
