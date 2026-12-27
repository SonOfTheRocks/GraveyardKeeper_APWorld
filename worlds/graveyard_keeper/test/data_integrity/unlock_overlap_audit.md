# Native grant ownership audit

`test_unlock_duplicates.py` checks the complete shared item grant table, including
all DLC and legacy definitions. Targets are namespaced by native effect: craft,
work, perk, technology, item, buff, relation, research color, flow script and trap.
Secondary unlock fields and every progressive stage participate. Leading `@`
markers are removed for craft/work/perk unlocks, matching the client. Icons and
resource modifier names are metadata, not independent grant targets. Unknown
future grant types fail until an audit policy is added.

`unlock_overlap_exceptions.json` is empty. Any future exception must name the
exact source set and provide a reason and evidence. Added owners, additional
progressive stages, stale exceptions, repeated exceptions and missing evidence
fail. Sources use zero-based JSON array indices. Synthetic fixtures exercise
these checks without allowing overlaps in production data.

The companion checkout is audited when present. Set `GK_CLIENT_CHECKOUT` to its
root to select an isolated or nonstandard checkout explicitly; an invalid
explicit path fails instead of silently skipping the audit.

## Corrected targets

- Progressive Saw grants `mf_wood_builddesk:p:mf_beam_gantry_1_place`, then
  `mf_wood_builddesk:p:mf_saw_1_place`. The native sawhorse construction recipe
  costs 10 sticks. `mf_wood_builddesk:p:mf_timber_1_place` is the timber stockpile
  and remains a separate AP blueprint.
- Ceramic and porcelain urns grant `funeral_urn_1` and `funeral_urn_2` respectively.
  Native `Corpses burning` / `Corpses burning 2` grant these distinct recipes;
  their material inputs are `ceramic_2` / `ceramic_3` plus ash.
- Axeman grants only `p_axeman`. AP deliberately separates the two rewards of
  vanilla `Woodcutter`: Progressive Tree Felling stage 1 grants `t_wood_small`,
  and stage 2 exclusively grants `t_wood_big`. This matches AP resource logic.
  The legacy perk-routing fixture now expects only the perk.

Fixed-target assertions do not require proprietary exports. Native dump checks
run when local exports are available. Both consumers pin the same shared data
version 28 commit. Already received unlocks in existing saves are not revoked.

## Validation

From the APWorld root with its configured Python environment:

```powershell
python ModuleUpdate.py
$env:GK_CLIENT_CHECKOUT = '<companion checkout root>'
python -m pytest worlds/graveyard_keeper/test/data_integrity -q --tb=short
```

On the isolated PR checkout this passed 6,736 tests and 5,262 subtests, with
8 optional export/companion checks skipped. The explicitly selected client
ownership audit ran. The skips cover checks requiring dumps or other default
local paths; no failure was suppressed. Existing `_speedups` and deprecated
`pkg_resources` warnings remain.

From the shared data root:

```powershell
python validate_data.py
python -m unittest discover -s tests -t .
```

Validation passed at version 28 (487 items, 273 locations); all 34 tests passed.
The client PR additionally exercises its embedded and legacy grant paths,
progressive receipts, routing and slot-data contract with the same shared pin.
