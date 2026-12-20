from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Location, Region
from .data import *
from .items import GraveyardKeeperItem
from .regions import enabled_dlcs

if TYPE_CHECKING:
    from .world import GraveyardKeeperWorld

class GraveyardKeeperLocation(Location):
    game: str = "Graveyard Keeper"


def create_all_locations(world: GraveyardKeeperWorld, regions: dict[str, Region]) -> None:

    allowed_dlcs = enabled_dlcs(world)
    disabled_rewards = {
        reward for event in data.events.values()
        if isinstance(event, QuestEventData) and event.dlc not in allowed_dlcs
        for reward in event.rewards
    }
    for region_data_name, region_data in data.regions.items():
        region: Region | None = regions.get(region_data_name)

        for location_key in region_data.locations:
            location_data = data.locations[location_key]

            if region is None or location_key in disabled_rewards:
                continue

            location = GraveyardKeeperLocation(
                world.player,
                location_data.label,
                world.location_name_to_id[location_data.label],
                region,
            )
            region.locations.append(location)


        for event_key in region_data.events:
            if region is None:
                continue
            if event_key.startswith(CRAFTING_EVENT_PREFIX):
                # Instantiated on demand by the per-world progression analysis.
                continue
            event_data = data.events[event_key]
            if isinstance(event_data, QuestEventData) and event_data.dlc not in allowed_dlcs:
                continue
            region.add_event(
                event_data.location_label,
                event_data.item_label,
                location_type=GraveyardKeeperLocation,
                item_type=GraveyardKeeperItem,
            )


def create_location_name_to_id_dict() -> dict[str, int]:
    # Assign new IDs in the registry so removing or reordering checks preserves existing addresses.
    ids = load_json_data("location_ids.json")
    location_keys = {key for region in data.regions.values() for key in region.locations}
    if ids.keys() != location_keys:
        raise ValueError(f"Location ID registry mismatch: {sorted(ids.keys() ^ location_keys)}")
    if any(type(address) is not int or address <= 0 for address in ids.values()) or len(set(ids.values())) != len(ids):
        raise ValueError("Location IDs must be unique positive integers")
    return {data.locations[key].label: address for key, address in ids.items()}
