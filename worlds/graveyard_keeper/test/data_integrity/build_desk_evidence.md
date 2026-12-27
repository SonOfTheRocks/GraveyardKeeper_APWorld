# Build desk audit

The [paired recipe IDs](build_desk_evidence.json) come from the client grants
and the vanilla `craft_obj_data` export's `builder_ids`. The client strips a
leading `@` from grant IDs. Progressive craft grants were compared at the
stage used by each AP recipe. Actions with separate venue recipes, including
the vine press and the first stone cutter, can use either matching desk.

| Desk | Native access or repair evidence |
|---|---|
| Apiary | `beegarden_table_broken` is placed in level3. The `beegarden_table` craft replaces it for 4 `wooden_plank`, 4 `detail_1`, and 2 `paper_clean`. The craft requires an unlock. `The domestication of bees` grants `@beegarden_table`, while the received beehive blueprint grants the separately controlled placement craft. |
| Kitchen Garden | `garden_builddesk_broken`, nodes 15, 36 and 52. The answer priced at one `scroll_garden_prop` replaces the desk. In AP the certificate can arrive from any check. |
| Morgue | `fix_morgue_builddesk` replaces the broken desk present in level3 for 2 `flitch` and 2 `detail_1`. Its native craft has no recipe unlock. |
| Vineyard | Level3 contains the spawn point `gd_vineyard_builddesk`. The Inquisitor's `second_witch_burning` chain reaches node 1081 and spawns the functional desk. The dump contains a repair craft for `vineyard_builddesk_broken`, but level3 has no such instance and node 1152, which would replace the broken desk, has no incoming flow. |
| Quarry | Level3 contains `mining_builddesk_broken` at `gd_enbl_mining_hut_workyard`. The native object has a repair interaction with work HP and yields one point of each research color. The craft and technology lists contain no material recipe or unlock for that desk. The logic assumes ordinary hammer work can be done once the Quarry is accessible. |
| Church | The desk is placed in level3. The Bishop's church-opening quest allows its use; the rule also requires access to the Church region. |
| Souls Room | `activate_souls_zone`, node 22, spawns the desk in the room. The existing room entrance checks the old rusty key quest. Upgrades installed on the Soul Healer or Soul Extractor additionally require the corresponding machine. |
| Alchemy Lab, Cellar, Crematorium, Graveyard, Orchard and Workyard | The functional desks are placed in level3. The rules require access to their work areas. |

`BUILDABLE_LANTERN` supplies graveyard rating. The rating uses
`graveyard_builddesk:p:lantern_3` (Blueprint: Lantern). Blueprint: Place for
lantern grants `mining_builddesk:p:lantern_place`, a Quarry placement.

AP tracks access to renewable materials. The quantities above are native
repair prices. Technology requirements follow the existing technology-region
reachability rules.

The sawhorse placement recipe is `mf_wood_builddesk:p:mf_beam_gantry_1_place`
(10 sticks in the native craft export). `mf_wood_builddesk:p:mf_timber_1_place`
places the timber stockpile and must not be used for the first Progressive Saw
stage. The second stage remains `mf_wood_builddesk:p:mf_saw_1_place` (circular saw).
