# Shared APWorld/client data

`shared/` is a Git submodule containing the source data used directly by the
APWorld and GraveyardKeepelago: item definitions and grants, authored reward
locations and triggers, native technology mappings, and `manifest.json`.

The submodule commit pins the exact build input. Both consumers must use the
same shared revision. The manifest's `data_version` is serialized as
`graveyard_keeper_data_version`; the client requires an exact match with its
embedded manifest. Regenerate development seeds when runtime data changes.
Versioned gameplay is currently blocked by the client even for matching data.

Public AP item and location names use Latin letters, including Latin accents.
Native game IDs retain their exact spelling, including Cyrillic characters;
they must not be transliterated. Shared validation and regression tests enforce
this distinction.

`validate_data.py` validates shared structure and references. The read-only
`audit_native_targets.py` additionally compares typed targets with local native
catalogs and FlowGraph exports, including runtime node and answer indices.

Quest requirements, region topology, recipes, vendors, network item IDs and
graph presentation metadata remain APWorld-private in the surrounding data
directory. Changes to shared runtime data require a manifest version increase
and coordinated consumer updates. Change history belongs in Git and PRs.
