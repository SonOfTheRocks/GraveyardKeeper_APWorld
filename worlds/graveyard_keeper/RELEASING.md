# Beta release v0.0.1-beta.1

The `Graveyard Keeper beta release` workflow tests and builds only this APWorld,
then creates a **draft pre-release**. It does not publish the release.
The inherited full Archipelago release workflow excludes tags containing `-`.

1. Commit and push the release changes, including the shared-data submodule pointer.
2. Check the client release uses the same commit of GraveyardKeeperArchipelagoData.
3. Create and push the tag on the intended release commit:

   ```powershell
   git tag -a v0.0.1-beta.1 -m "Graveyard Keeper beta 1"
   git push origin v0.0.1-beta.1
   ```

4. Wait for the workflow to pass. Alternatively, once the tag exists, run the
   workflow manually from Actions. Manual execution always checks out this tag;
   it fails if the tag does not exist. To see the manual button, the workflow
   must also be on the default branch.
5. In GitHub Releases, review the draft, its `.apworld` and `build-info.json`.
   Compare `shared_data_commit` and `data_version` with the client's build info;
   do not publish mismatched builds. Add tested DLC combinations, known issues
   and any save/seed compatibility limitations to the release notes.
6. Smoke-test the downloaded assets together in a fresh seed, then publish both
   drafts with **Set as a pre-release** enabled.

The public tag is `v0.0.1-beta.1`. The APWorld metadata and client runtime version
remain numeric `0.0.1`; this workflow does not change item/location IDs, slot data
or the shared-data version. A later beta needs a new tag and updated workflows.
Published assets must not be replaced under an existing tag. Automatic asset
overwriting is disabled; inspect an existing draft before retrying an upload.
