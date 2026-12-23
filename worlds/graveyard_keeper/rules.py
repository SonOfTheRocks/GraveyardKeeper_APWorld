from __future__ import annotations

from BaseClasses import CollectionState
from rule_builder.rules import Has, Rule, And, Or, CanReachRegion, CanReachLocation
from . import logic
from .locations import *
from .logic.custom_rules import (
    build_collection_rule, build_crafting_event_rule, CanBuy, CanGet, HasHappiness, HasPerk, CanComplete, CanCraft,
)
from .models import HappinessData, QuestEventData
from .logic.graveyard_calculator import GraveyardPointCalculator
from .logic.goal_rules import HasGraveyardRating

if TYPE_CHECKING:
    from .world import GraveyardKeeperWorld


def set_all_rules(world: GraveyardKeeperWorld) -> None:
    set_all_entrance_rules(world)
    set_all_location_rules(world)
    set_completion_condition(world)


def set_all_entrance_rules(world: GraveyardKeeperWorld) -> None:
    active_regions = {region.name for region in world.get_regions()}

    def debug_rule(state, mats):
        results = [(m, logic.is_accessible(m, state, world.player)) for m in mats]
        print(results)
        return all(r for _, r in results)

    def _set_entrance_rule(source_key: str, dest_key: str, rule: Rule) -> None:
        assert source_key in data.regions.keys()
        assert dest_key in data.regions.keys()
        source = data.regions[source_key].label
        dest = data.regions[dest_key].label
        if source not in active_regions or dest not in active_regions:
            return
        world.set_rule(world.get_entrance(f"{source} -> {dest}"), rule)
        world.set_rule(world.get_entrance(f"{dest} -> {source}"), rule)

    # rules for blockages
    blockage_rule_1 = CanCraft("BUILDABLE_REMOVE_BLOCKAGE_BASEMENT")
    blockage_rule_2 = CanCraft("BUILDABLE_REMOVE_BLOCKAGE_ALCHEMY_LAB")
    blockage_rule_3 = CanCraft("BUILDABLE_REMOVE_BLOCKAGE_VINEYARD")
    blockage_rule_4 = CanCraft("BUILDABLE_REMOVE_BLOCKAGE_SWAMP")
    _set_entrance_rule("REGION_UNDERGROUND_TUNNEL", "REGION_CELLAR", blockage_rule_1)
    # access to underground tunnel from the village is synchronized to remove the blockage in the cellar
    _set_entrance_rule("REGION_THE_VILLAGE", "REGION_UNDERGROUND_TUNNEL", blockage_rule_1)
    # access to the trade office is blocked at the start, for now synchronize it to the blockage (TODO)
    _set_entrance_rule("REGION_THE_VILLAGE", "REGION_TRADE_OFFICE", blockage_rule_1)
    _set_entrance_rule("REGION_APIARY", "REGION_FOREST_NEAR_RIVER", blockage_rule_1)
    _set_entrance_rule("REGION_SWAMP", "REGION_FOREST_NEAR_RIVER", blockage_rule_1)
    _set_entrance_rule("REGION_ALCHEMY_LAB", "REGION_UNDERGROUND_TUNNEL", blockage_rule_2)
    _set_entrance_rule("REGION_ALCHEMY_LAB", "REGION_MORGUE", blockage_rule_2)
    _set_entrance_rule("REGION_PLAINS", "REGION_VINEYARD", blockage_rule_3)
    _set_entrance_rule("REGION_PLAINS", "REGION_SWAMP", blockage_rule_4)

    # Teleport:142 gates the stairs. The upstairs desk already contains recipe_honey in level3 (253342).
    world.set_rule(world.get_entrance("The Dead Horse -> The Dead Horse Upstairs"),
                   HasHappiness(HappinessData("HORADRIC", 30)))
    _set_entrance_rule(
        "REGION_OLD_GRAVEYARD", "REGION_CHURCH",
        HasPerk("PREACHER")
    )
    _set_entrance_rule(
        "REGION_MORGUE", "REGION_SOULS_ROOM",
        build_collection_rule("EVENT_SOULS_ROOM_OPEN")
    )
    _set_entrance_rule(
        "REGION_SOULS_ROOM", "REGION_EURICS_ROOM",
        build_collection_rule("EVENT_HATCH_REPAIRED")
    )

    technologies = load_json_data("technologies.json")
    research_costs = load_json_data("logic/technology_research_resources.json")
    tool_repairs = CanGet("ITEM_WHETSTONE")
    quarry_stone = And(CanReachRegion(data.regions["REGION_QUARRY"].label), tool_repairs)
    stone_cutting = And(quarry_stone, CanCraft("ITEM_A_PIECE_OF_STONE"))
    resource_rules = {
        # These crafts need a repeatable supply of materials and usable tools.
        "RED": Or(And(tool_repairs, CanCraft("ITEM_FLITCH")), stone_cutting),
        "GREEN": Or(
            # Bread unlocks the cooking-table flour recipe that awards points.
            And(CanReachRegion(data.regions["REGION_TECH_TREE_COOKERY/BREAD"].label),
                CanGet("CRAFTING_STATION_COOKING_TABLE", "ITEM_WHEAT")),
            CanCraft("ITEM_BERRY_JUICE"),
            stone_cutting,
        ),
        "BLUE": Or(
            And(Or(quarry_stone, CanBuy("ITEM_A_PIECE_OF_STONE")), CanCraft("ITEM_STONE_GRAVE_FENCE")),
            And(tool_repairs, Or(CanGet("ITEM_COAL"), CanCraft("ITEM_FIREWOOD")),
                CanCraft("ITEM_CONICAL_FLASKS")),
            CanCraft("ITEM_HEMP_ROPE"),
        ),
        "SOUL_GRATITUDE": CanGet("ITEM_SOUL_GRATITUDE"),
    }
    unlock_sources = load_json_data("logic/technology_unlock_sources.json")
    routes = {technology_id: [] for technology_id in technologies}
    for technology_id in unlock_sources["book_purchases"]:
        routes[technology_id].append(CanBuy(technologies[technology_id]["recipe_item"]))
    campfire = And(
        CanReachRegion(data.regions["REGION_REFUGEE_CAMP"].label),
        CanReachLocation(data.events["EVENT_COMPLETE_GAME_OF_CRONE"].location_label),
    )
    for category, definitions, reach in (
        ("quests", data.events, lambda event: CanReachLocation(event.location_label)),
        ("dialogue_regions", data.regions, lambda region: CanReachRegion(region.label)),
        ("book_regions", data.regions, lambda region: CanReachRegion(region.label)),
        ("book_quests", data.events, lambda event: CanReachLocation(event.location_label)),
    ):
        for source_key, technology_ids in unlock_sources[category].items():
            source_rule = reach(definitions[source_key])
            for technology_id in technology_ids:
                routes[technology_id].append(source_rule)

    reveal_locations = {
        technology_id: data.locations[location_key].label
        for location_key, technology_ids in load_json_data("logic/technology_reveals.json").items()
        for technology_id in technology_ids
    }
    for technology_id, technology in technologies.items():
        tech_region = data.regions[technology["region"]]
        if tech_region.label not in active_regions:
            continue
        tree_region = data.regions[tech_region.connections[0]]
        entrance = world.get_entrance(f"{tree_region.label} -> {tech_region.label}")
        # Camp dialogues and books can award these checks early. Their guaranteed
        # source for item placement is the campfire after the shared finale.
        if technology.get("campfire_research"):
            world.set_rule(entrance, campfire)
            continue
        sources = routes[technology_id]
        if "quest_reward" in technology:
            sources.append(CanReachLocation(technology["quest_reward"]))
        # Reveal, parent and point requirements apply only to manual research.
        if technology.get("manual_research") or not {"quest_unlock", "quest_reward", "recipe_item"} & technology.keys():
            requirements = [CanReachRegion(data.regions[technologies[parent]["region"]].label)
                            for parent in technology["parents"]]
            requirements.extend(resource_rules[resource] for resource in research_costs[technology_id])
            if technology_id in reveal_locations:
                requirements.append(CanReachLocation(reveal_locations[technology_id]))
            sources.append(And(*requirements))
        world.set_rule(entrance, Or(*sources))

    for branch_key, event_key in unlock_sources["branches"].items():
        branch = data.regions[branch_key].label
        if branch in active_regions:
            menu = data.regions["REGION_TECH_TREE_MENU"].label
            world.set_rule(world.get_entrance(f"{menu} -> {branch}"),
                           CanReachLocation(data.events[event_key].location_label))

def set_all_location_rules(world: GraveyardKeeperWorld) -> None:
    active_locations = {location.name for location in world.get_locations()}

    # quest event rules
    for quest_key, quest_data in data.events.items():
        if not isinstance(quest_data, QuestEventData):
            continue
        if quest_data.location_label not in active_locations:
            continue
        loc = world.get_location(quest_data.location_label)
        world.set_rule(loc, CanComplete(quest_key))
        # make all quest rewards dependent on completion of their quest
        for location_key in quest_data.rewards:
            if data.locations[location_key].label not in active_locations:
                continue
            loc = world.get_location(data.locations[location_key].label)
            world.set_rule(loc, Has(quest_data.item_label))

    # Gunter's conversation enables the cabinet and the buried zombie interactions.
    # His introduction has multiple routes, but reaching Gunter requires Snake to open the gate.
    access_gunter = CanComplete("EVENT_SNAKE_GIVE_ACTIVE_KEY")
    world.set_rule(world.get_location(data.locations["LOCATION_SACRIFICE_ZONE_EXAMINE_BROKEN_CABINET"].label),
                   access_gunter)
    world.set_rule(world.get_location(data.locations["LOCATION_APIARY_DIG_UP_ZOMBIE"].label),
                   And(access_gunter, CanGet("ITEM_NAILS", "ITEM_WOODEN_PLANK", "ITEM_SIMPLE_IRON_PARTS")))
    gerry_return = "EVENT_GERRY_RETURN_FROM_VILLAGE"
    world.set_rule(world.get_location(data.events[gerry_return].location_label),
                   And(CanComplete(gerry_return), CanReachRegion(data.regions["REGION_THE_DEAD_HORSE"].label)))

    # rules for misc stuff
    world.set_rule(
        world.get_location(data.events["EVENT_CORPSE_HATCH_REPAIRED"].location_label),
        CanGet("ITEM_A_PIECE_OF_STONE", "ITEM_SIMPLE_IRON_PARTS")
    )

    '''
    # rules for quests
    world.set_rule(
        world.get_location(data.events["EVENT_EURIC_ARRIVE"].location_label),
        build_collection_rule(
            ["EVENT_CHURCH_OPEN", "EVENT_CORPSE_HATCH_REPAIRED", "ITEM_CORPSE"],
        )
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_GERRY_REWARD_GIVE_BEER_AND_SAND"].label),
        build_collection_rule(
            ["EVENT_EURIC_ARRIVE", "ITEM_A_MUG_OF_BEER_COPPER", "ITEM_RIVER_SAND"],
        )
    )
    world.set_rule(
        world.get_location(data.events["EVENT_SOULS_ROOM_OPEN"].location_label),
        build_collection_rule(["EVENT_EURIC_ARRIVE", "ITEM_OLD_RUSTY_KEY"])
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_EURIC_REWARD_FIRST_HEALING_1"].label),
        build_collection_rule("EVENT_SOULS_ROOM_OPEN")
    )
    world.set_rule(
        world.get_location(data.events["EVENT_SMILER_APPEARS"].location_label),
        build_collection_rule("EVENT_SOULS_ROOM_OPEN")
    )
    world.set_rule(
        world.get_location(data.events["EVENT_HATCH_REPAIRED"].location_label),
        build_collection_rule("ITEM_SEED_OIL")
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_EURIC_REWARD_REPAIR_FURNITURE"].label),
        build_collection_rule([
            "EVENT_HATCH_REPAIRED",
            "ITEM_FLITCH",
            "ITEM_NAILS",
            "ITEM_WOODEN_PLANK",
            "ITEM_WOODEN_STICK",
            "ITEM_WOODEN_BEAM",
            "ITEM_SKIN"
        ])
    )
    world.set_rule(
        world.get_location(data.events["EVENT_GERRY_ASK_ABOUT_THE_TOOTH"].location_label),
        build_collection_rule("ITEM_LOST_TOOTH")
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_SMILER_REWARD_ASK_ABOUT_HUMAN_HEALING"].label),
        build_collection_rule("ITEM_LEARN_CREATE_REMOTE_CRAFT_CONTROL")
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_REWARD_OBTAIN_ODE_FOR_BISHOP"].label),
        build_collection_rule("ITEM_PEN_AND_INK")
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_BISHOP_REWARD_RECITE_ODE"].label),
        build_collection_rule(["ITEM_ODE_FOR_BISHOP", "ITEM_SIN_SHARD"])
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_EURIC_REWARD_FIRST_HEALING_2"].label),
        lambda state: all(
            state.has(label, world.player, count ) for (label, count) in
                resolve_item_labels(["CRAFTING_STATION_EXTENSION_HEALING_FROM_PRIDE",
                                     "ITEM_PRIDE_CHARGED_SHARD"])
            )
            #and get_happiness("EURIC", state, world) >=10
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_CLOTHO_REWARD_GIVE_HONEY"].label),
        lambda state: all([
            True
        ])
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_INQUISITOR_SHOW_ASH"].label),
        build_collection_rule(["ITEM_UNUSUAL_ASH", "ITEM_SIN_SHARD"])
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_CLOTHO_ASK_ABOUT_SAUCE"].label),
        lambda state: all([
            True
        ])
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_MERCHANT_REWARD_GIVE_MYSTERIOUS_FOOD_SAUCE"].label),
        build_collection_rule(["ITEM_MYSTERIOUS_FOOD_SAUCE", "ITEM_SIN_SHARD"])
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_EURIC_REWARD_SECOND_HEALING"].label),
        build_collection_rule([
            "CRAFTING_STATION_EXTENSION_HEALING_FROM_WRATH",
            "CRAFTING_STATION_EXTENSION_HEALING_FROM_GLUTTONY",
            "ITEM_WRATH_CHARGED_SHARD",
            "ITEM_GLUTTONY_CHARGED_SHARD",
        ])
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_ASTROLOGER_REWARD_ASK_ABOUT_HIS_DAY"].label),
        CanComplete("EVENT_ASTROLOGER_CHARGE_SLOTH_SHARD")
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_MS_CHARM_REWARD_PERSUADE_TO_DANCE"].label),
        build_collection_rule("ITEM_SIN_SHARD")
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_SNAKE_GIVE_RUMOR"].label) ,
        build_collection_rule(["ITEM_NOTE_WITH_RUMOR", "ITEM_SIN_SHARD"])
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_EURIC_REWARD_THIRD_HEALING"].label),
        build_collection_rule([
            "CRAFTING_STATION_EXTENSION_HEALING_FROM_SLOTH",
            "CRAFTING_STATION_EXTENSION_HEALING_FROM_LUST",
            "CRAFTING_STATION_EXTENSION_HEALING_FROM_ENVY",
            "ITEM_SLOTH_CHARGED_SHARD",
            "ITEM_LUST_CHARGED_SHARD",
            "ITEM_ENVY_CHARGED_SHARD",
        ])
    )
    world.set_rule(
        world.get_location(data.events["EVENT_EURIC_HEAL_PRIDE"].location_label),
        build_collection_rule([
            #"LOCATION_EURIC_REWARD_FIRST_HEALING_2",
            #"LOCATION_EURIC_REWARD_SECOND_HEALING",
            #"LOCATION_EURIC_REWARD_THIRD_HEALING",
        ])
    )
    world.set_rule(
        world.get_location(data.events["EVENT_REPAIR_VILLAGE"].location_label),
        build_collection_rule([
            "EVENT_EURIC_HEAL_PRIDE",
            "ITEM_WOODEN_PLANK",
            "ITEM_NAILS",
            "ITEM_FLITCH",
            "ITEM_WOODEN_STICK",
            "ITEM_A_PIECE_OF_STONE",
            "ITEM_HEMP_ROPE",
            "ITEM_ASH",
            "ITEM_SIMPLE_IRON_PARTS",
            "ITEM_COMPLEX_IRON_PARTS",
            "ITEM_WOOD_REPAIR_KIT",
            "ITEM_BEE",
            "ITEM_GLASS",
        ])
    )
    world.set_rule(
        world.get_location(data.locations["LOCATION_TRESS_REWARD_FOR_FIXING_THE_VILLAGE"].label),
        build_collection_rule("EVENT_REPAIR_VILLAGE")
    )
    '''

    world.set_rule(
        world.get_location(data.events["EVENT_ENTER_PORTAL"].location_label),
        CanGet("ITEM_PORTAL_EMITTER", "ITEM_PORTAL_BARREL")
    )


def set_completion_condition(world: GraveyardKeeperWorld) -> None:
    if world.options.goal.value == world.options.goal.option_portal:
        world.set_completion_rule(Has(data.events["EVENT_ENTER_PORTAL"].item_label))

    if world.options.goal.value == world.options.goal.option_graveyard:
        world.set_completion_rule(HasGraveyardRating(world.options.graveyard_goal_rating.value))
    return

def get_max_possible_graveyard_points(state, world) -> int:
    return GraveyardPointCalculator(state, world).calculate()

def get_happiness(npc: str, state: CollectionState, world: GraveyardKeeperWorld) -> int:
    character_happiness_items = [
        (key, item) for (key, item) in data.items.items()
        if key.startswith(f"ITEM_{npc}_HAPPINESS_")
    ]
    happiness = 0
    for (key, item_data) in character_happiness_items:
        assert item_data.classification == ItemClassification.progression, \
                f"item {key} requires PROGRESSION classification (every happiness item does)"
        count = state.count(item_data.label, world.player)
        amount = int(key.split("_")[-1])
        happiness += count * amount
    return happiness
