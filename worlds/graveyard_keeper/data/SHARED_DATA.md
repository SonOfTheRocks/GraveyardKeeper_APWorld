# Shared APWorld/client data

`shared/` is a Git submodule containing the source data used directly by both
the APWorld and GraveyardKeepelago. It owns item definitions, item grants,
explicit reward locations, reward triggers, and `manifest.json`.

There is no generated aggregate contract. The submodule commit pins the exact
build input. The integer `data_version` in `manifest.json` is copied into slot
data as `graveyard_keeper_data_version`; the client compares that value with its
own bundled manifest and asks the player to update on a mismatch.

Quest requirements, region topology, recipes, vendors, and graph presentation
metadata remain APWorld-private in the surrounding data directory.

Version 10 corrects six native grant targets (clean paper, beehive, lantern
network, water pump, organ-workbench book and Miss Chain). This changes the
client's in-game effects, not AP item names, network IDs, classifications or
pool counts. Use the same current shared commit in both consumers and
regenerate development seeds. The client's versioned-login gate remains closed;
this repin does not claim that the remaining runtime audit or game checks passed.

Version 11 removes the standalone Berserk (Poison) item and its APWorld ID 12.
Only the positive Berserk (Damage) buff remains; surviving IDs are unchanged.
Use matching version-11 consumers and regenerate development seeds. The client
restores native periodic buff updates so permanent Restoring heals normally.

Version 12 fixes Cheese Patty's native recipe ID to `сheese_patty` (U+0441).
Public AP item/location names remain Latin, with existing Latin accents allowed.
Native technology IDs such as `Сomfort of faith` (U+0421) are preserved exactly.
The shared validator and public-name regression tests enforce this boundary.
No AP names, network IDs, classifications or pool counts change. Use matching
version-12 consumers and regenerate development seeds. The login gate stays closed.

Version 13 corrects material recovery for the wooden fence and two stone statues
and removes five nonexistent secondary recipe tokens. Counts, stage positions,
AP names and numeric IDs are unchanged. The shared audit_native_targets.py tool
checks typed references against native catalogs and FlowGraph node/answer IDs.
Use matching version-13 consumers and new development seeds. The client's audit
and controlled game-test checklist live in docs/runtime-contract-audit.md; its
versioned-login gate stays closed until deliberate test access is implemented.
