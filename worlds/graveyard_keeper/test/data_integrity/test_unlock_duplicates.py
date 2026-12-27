"""Audit native grant ownership, including secondary unlocks and every stage.

All DLCs and legacy definitions are audited together. Exceptions describe exact
owners, not a blanket exemption for an ID, and must disappear when no longer used.
"""
import json
import os
from collections import defaultdict
from copy import deepcopy
from pathlib import Path

import pytest

from ...data import load_json_data


# Namespace IDs by the effect they identify, not the AP grant wrapper type.
TARGET_FIELDS = {
    "craft_unlock": {"craft_ids": "craft"},
    "work_unlock": {"work_ids": "work", "perk_ids": "perk"},
    "perk_unlock": {"perk_id": "perk", "craft_ids": "craft", "work_ids": "work"},
    "technology_unlock": {"technology_ids": "technology"},
    "game_item": {"item_id": "item"},
    "permanent_buff": {"buff_id": "buff"},
    "relation": {"npc_id": "relation"},
    "research_points": {"color": "research_points"},
    "flow_script": {"script_id": "flow_script"},
    "trap": {"trap_id": "trap"},
}
PROGRESSIVE_TYPES = {"progressive_craft_unlock": "craft", "progressive_work_unlock": "work"}


def unlock_duplicates(grants):
    owners = defaultdict(list)

    def add(kind, native_id, source):
        # Match the client's PlayerUtilities/TechnologyGameChecks handling of
        # invisible native unlock tokens; retain case and other punctuation.
        canonical = native_id.lstrip("@") if kind in {"craft", "work", "perk"} else native_id
        owners[kind, canonical].append(source)

    for key, grant in grants.items():
        kind = grant["type"]
        if kind in PROGRESSIVE_TYPES:
            for stage, ids in enumerate(grant["stages"]):
                for index, native_id in enumerate(ids):
                    add(PROGRESSIVE_TYPES[kind], native_id, f"{key}.stages[{stage}][{index}]")
        else:
            assert kind in TARGET_FIELDS, f"Unreviewed grant type: {kind} ({key})"
            for field, target_type in TARGET_FIELDS[kind].items():
                values = grant[field]
                if isinstance(values, list):
                    for index, native_id in enumerate(values):
                        add(target_type, native_id, f"{key}.{field}[{index}]")
                else:
                    add(target_type, values, f"{key}.{field}")
    return {target: sorted(sources) for target, sources in owners.items() if len(sources) > 1}


def check_unlock_ownership(grants, exceptions):
    allowed = {}
    for entry in exceptions:
        assert set(entry) == {"type", "id", "sources", "reason", "evidence"}
        assert entry["reason"].strip(), "Overlap exception needs a reason"
        assert entry["evidence"] and all(source.strip() for source in entry["evidence"])
        assert len(entry["sources"]) >= 2 and len(set(entry["sources"])) == len(entry["sources"])
        target = entry["type"], entry["id"]
        assert target not in allowed, f"Repeated overlap exception: {target}"
        allowed[target] = sorted(entry["sources"])
    actual = unlock_duplicates(grants)
    unexpected = {target: sources for target, sources in actual.items() if allowed.get(target) != sources}
    stale = {target: sources for target, sources in allowed.items() if actual.get(target) != sources}
    assert not unexpected and not stale, f"Unexpected overlaps: {unexpected}; stale exceptions: {stale}"


def overlap_exceptions():
    return json.loads(Path(__file__).with_name("unlock_overlap_exceptions.json").read_text(encoding="utf-8"))


def example_overlap():
    # Synthetic overlap keeps exception validation covered even when production
    # data has no exceptions. This is not permission for any real grant overlap.
    grants = {
        "ITEM_A": {"type": "progressive_work_unlock", "stages": [["small"], ["large"]]},
        "ITEM_B": {"type": "perk_unlock", "perk_id": "perk", "craft_ids": [], "work_ids": ["large"]},
    }
    exceptions = [{
        "type": "work", "id": "large",
        "sources": ["ITEM_A.stages[1][0]", "ITEM_B.work_ids[0]"],
        "reason": "Synthetic overlap for exception-validation tests only.",
        "evidence": ["Both native targets are explicitly authored in this test fixture."],
    }]
    return grants, exceptions


def test_axeman_grants_only_its_perk_and_big_trees_belong_only_to_stage_two():
    grants = load_json_data("item_grants.json")
    assert grants["ITEM_PERK_AXEMAN"] == {
        "type": "perk_unlock", "perk_id": "p_axeman", "craft_ids": [], "work_ids": [],
    }
    tree = "ITEM_LEARN_GATHERING_PROGRESSIVE_TREE_FELLING"
    assert grants[tree]["stages"] == [["t_wood_small"], ["t_wood_big"]]
    owners = []
    for key, grant in grants.items():
        if "t_wood_big" in [native_id.lstrip("@") for native_id in grant.get("work_ids", [])]:
            owners.append((key, None))
        if grant["type"] == "progressive_work_unlock":
            for stage, ids in enumerate(grant["stages"], 1):
                if "t_wood_big" in [native_id.lstrip("@") for native_id in ids]:
                    owners.append((key, stage))
    assert owners == [(tree, 2)]


def test_native_grants_only_have_audited_overlaps():
    check_unlock_ownership(load_json_data("item_grants.json"), overlap_exceptions())


def test_companion_client_grants_only_have_audited_overlaps():
    explicit_root = os.environ.get("GK_CLIENT_CHECKOUT")
    root = Path(explicit_root) if explicit_root else Path(__file__).resolve().parents[6] / "RiderProjects/GraveyardKeepelago"
    path = root / "External/GraveyardKeeperData/item_grants.json"
    if not path.exists():
        assert not explicit_root, f"GK_CLIENT_CHECKOUT has no shared grants: {path}"
        pytest.skip("Companion client checkout is not available")
    check_unlock_ownership(json.loads(path.read_text(encoding="utf-8-sig")), overlap_exceptions())


@pytest.mark.parametrize("grant_type,field,target_type", [
    (grant_type, field, target_type)
    for grant_type, fields in TARGET_FIELDS.items() for field, target_type in fields.items()
])
def test_every_direct_target_field_detects_duplicates(grant_type, field, target_type):
    grant = {"type": grant_type, **{name: [] for name in TARGET_FIELDS[grant_type]}}
    grant[field] = ["native"] if field.endswith("_ids") else "native"
    duplicates = unlock_duplicates({"ITEM_A": grant, "ITEM_B": deepcopy(grant)})
    assert set(duplicates) == {(target_type, "native")}
    with pytest.raises(AssertionError, match="Unexpected overlaps"):
        check_unlock_ownership({"ITEM_A": grant, "ITEM_B": grant}, [])


@pytest.mark.parametrize("kind", PROGRESSIVE_TYPES)
def test_all_progressive_stages_are_checked_against_each_other_and_direct_grants(kind):
    namespace = PROGRESSIVE_TYPES[kind]
    direct = {"type": f"{namespace}_unlock", f"{namespace}_ids": ["native"]}
    if namespace == "work":
        direct["perk_ids"] = []
    progressive = {"type": kind, "stages": [["other"], ["@native"], ["native"]]}
    duplicates = unlock_duplicates({"ITEM_A": progressive, "ITEM_B": direct})
    assert len(duplicates[namespace, "native"]) == 3
    assert "ITEM_A.stages[2][0]" in duplicates[namespace, "native"]


@pytest.mark.parametrize("namespace", ["craft", "work", "perk"])
def test_native_namespaces_are_distinct_but_invisible_unlock_tokens_are_aliases(namespace):
    grants = {
        "ITEM_C": {"type": "craft_unlock", "craft_ids": ["native"]},
        "ITEM_W": {"type": "work_unlock", "work_ids": ["native"], "perk_ids": []},
        "ITEM_P": {"type": "perk_unlock", "perk_id": "native", "craft_ids": [], "work_ids": []},
    }
    assert unlock_duplicates(grants) == {}
    alias = deepcopy(grants[{"craft": "ITEM_C", "work": "ITEM_W", "perk": "ITEM_P"}[namespace]])
    alias["perk_id" if namespace == "perk" else f"{namespace}_ids"] = "@native" if namespace == "perk" else ["@native"]
    grants["ITEM_ALIAS"] = alias
    assert set(unlock_duplicates(grants)) == {(namespace, "native")}


def test_secondary_unlocks_collide_across_different_grant_types():
    grants = {
        "ITEM_C": {"type": "craft_unlock", "craft_ids": ["craft"]},
        "ITEM_W": {"type": "work_unlock", "work_ids": ["work"], "perk_ids": ["perk"]},
        "ITEM_P": {"type": "perk_unlock", "perk_id": "perk", "craft_ids": ["@craft"], "work_ids": ["@work"]},
    }
    assert set(unlock_duplicates(grants)) == {("craft", "craft"), ("work", "work"), ("perk", "perk")}


def test_saw_stockpile_regression_is_rejected_by_the_general_check():
    grants = deepcopy(load_json_data("item_grants.json"))
    grants["ITEM_BP_PROGRESSIVE_SAW"]["stages"][0] = ["mf_wood_builddesk:p:mf_timber_1_place"]
    with pytest.raises(AssertionError, match="mf_timber_1_place"):
        check_unlock_ownership(grants, overlap_exceptions())


def test_exceptions_cannot_hide_new_owners_or_later_stages_and_cannot_go_stale():
    grants, exceptions = example_overlap()
    check_unlock_ownership(grants, exceptions)
    for mutation in ("owner", "stage", "removed"):
        changed = deepcopy(grants)
        if mutation == "owner":
            changed["ITEM_EXTRA"] = {"type": "work_unlock", "work_ids": ["large"], "perk_ids": []}
        elif mutation == "stage":
            changed["ITEM_A"]["stages"].append(["large"])
        else:
            changed["ITEM_B"]["work_ids"] = []
        with pytest.raises(AssertionError, match="stale exceptions"):
            check_unlock_ownership(changed, exceptions)


def test_unknown_grant_types_require_an_explicit_audit_policy():
    with pytest.raises(AssertionError, match="Unreviewed grant type"):
        unlock_duplicates({"ITEM_NEW": {"type": "new_unlock", "ids": ["native"]}})


@pytest.mark.parametrize("mutation", ["reason", "evidence", "duplicate", "owners"])
def test_exceptions_require_unique_precise_owners_and_documented_evidence(mutation):
    grants, exceptions = example_overlap()
    if mutation == "duplicate":
        exceptions.append(deepcopy(exceptions[0]))
    elif mutation == "owners":
        exceptions[0]["sources"] *= 2
    else:
        exceptions[0][mutation] = "" if mutation == "reason" else []
    with pytest.raises(AssertionError):
        check_unlock_ownership(grants, exceptions)


def test_urns_unlock_their_distinct_native_recipes():
    grants = load_json_data("item_grants.json")
    assert grants["ITEM_LEARN_CREATE_CERAMIC_FUNERAL_URN"]["craft_ids"] == ["funeral_urn_1"]
    assert grants["ITEM_LEARN_CREATE_PORCELAIN_FUNERAL_URN"]["craft_ids"] == ["funeral_urn_2"]


def test_local_native_export_supports_the_urn_correction():
    root = Path(__file__).parents[2] / "dumps/raw"
    if not (root / "techs_data.json").exists() or not (root / "craft_data.json").exists():
        pytest.skip("Local native technology/craft exports are unavailable")
    technologies = {row["id"]: row for row in json.loads((root / "techs_data.json").read_text(encoding="utf-8-sig"))}
    assert "funeral_urn_1" in technologies["Corpses burning"]["crafts"]
    assert "funeral_urn_2" in technologies["Corpses burning 2"]["crafts"]
    crafts = {row["id"]: row for row in json.loads((root / "craft_data.json").read_text(encoding="utf-8-sig"))}
    for recipe, material in (("funeral_urn_1", "ceramic_2"), ("funeral_urn_2", "ceramic_3")):
        assert {need["id"] for need in crafts[recipe]["needs"]} == {material, "ash"}
        assert recipe in {item["id"] for item in crafts[recipe]["output"]}
