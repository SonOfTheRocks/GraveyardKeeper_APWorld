import unittest

from ..data import CRAFTING_EVENT_PREFIX, data
from ..logic.custom_rules import CanCraft
from .fakes import FakeState, FakeWorld


def label(key):
    if key in data.items:
        return data.items[key].label
    if key in data.events:
        return data.events[key].item_label
    return data.events[CRAFTING_EVENT_PREFIX + key].item_label


class RegionState(FakeState):
    def __init__(self, items=(), regions=()):
        super().__init__(items)
        self.regions = set(regions)

    def can_reach_region(self, region, player):
        return region in self.regions


class TestBuildDesks(unittest.TestCase):
    def test_apiary_repair_requires_region_research_and_all_materials(self):
        rule = CanCraft("CRAFTING_STATION_APIARY_BUILD_DESK").resolve(FakeWorld())
        regions = {"Apiary", "Bee Domestication"}
        items = {label(key) for key in ("ITEM_WOODEN_PLANK", "ITEM_SIMPLE_IRON_PARTS", "ITEM_CLEAN_PAPER")}
        self.assertTrue(rule(RegionState(items, regions)))
        for region in regions:
            with self.subTest(missing=region):
                self.assertFalse(rule(RegionState(items, regions - {region})))
        for item in items:
            with self.subTest(missing=item):
                self.assertFalse(rule(RegionState(items - {item}, regions)))

    def test_beehive_requires_repaired_desk_in_addition_to_blueprint_and_materials(self):
        rule = CanCraft("CRAFTING_STATION_BEE_HIVE").resolve(FakeWorld())
        materials_and_blueprint = {label(key) for key in ("ITEM_FLITCH", "ITEM_NAILS", "ITEM_BEE", "ITEM_BP_BEEHIVE")}
        repaired_desk = label("CRAFTING_STATION_APIARY_BUILD_DESK")
        self.assertFalse(rule(FakeState(materials_and_blueprint)))
        self.assertTrue(rule(FakeState(materials_and_blueprint | {repaired_desk})))

    def test_kitchen_garden_desk_requires_certificate(self):
        rule = CanCraft("CRAFTING_STATION_KITCHEN_GARDEN_BUILD_DESK").resolve(FakeWorld())
        certificate = label("ITEM_GARDEN_CERTIFICATE")
        self.assertFalse(rule(RegionState(regions={"Kitchen Garden"})))
        self.assertTrue(rule(RegionState({certificate}, {"Kitchen Garden"})))

    def test_vineyard_desk_requires_the_inquisitors_second_burning(self):
        rule = CanCraft("CRAFTING_STATION_VINEYARD_BUILD_DESK").resolve(FakeWorld())
        burning = label("EVENT_INQUISITOR_ATTEND_SECOND_BURNING")
        self.assertFalse(rule(RegionState(regions={"Vineyard"})))
        self.assertFalse(rule(RegionState({burning})))
        self.assertTrue(rule(RegionState({burning}, {"Vineyard"})))

    def test_church_desk_requires_church_open_and_region_access(self):
        rule = CanCraft("CRAFTING_STATION_CHURCH_BUILD_DESK").resolve(FakeWorld())
        opened_church = label("EVENT_CHURCH_OPEN")
        self.assertFalse(rule(RegionState(regions={"Church"})))
        self.assertFalse(rule(RegionState({opened_church})))
        self.assertTrue(rule(RegionState({opened_church}, {"Church"})))

    def test_vine_press_can_use_either_of_its_build_desks(self):
        recipe = data.recipes["CRAFTING_STATION_VINE_PRESS"][0]
        rule = CanCraft(recipe.name).resolve(FakeWorld())
        items = {label(key) for key in recipe.ingredients} | {label("ITEM_BP_VINE_PRESS")}
        self.assertFalse(rule(FakeState(items)))
        for station in ("CRAFTING_STATION_WORKYARD_BUILD_DESK", "CRAFTING_STATION_CELLAR_BUILD_DESK"):
            with self.subTest(station=station):
                self.assertTrue(rule(FakeState(items | {label(station)})))

    def test_soul_healing_extension_requires_both_desk_and_healer(self):
        key = "CRAFTING_STATION_EXTENSION_HEALING_FROM_PRIDE"
        recipe = data.recipes[key][0]
        rule = CanCraft(key).resolve(FakeWorld())
        items = {label(item) for item in (*recipe.ingredients, recipe.required_recipe_item)}
        stations = {label("CRAFTING_STATION_SOUL_HEALER"), label("CRAFTING_STATION_SOULS_ROOM_BUILD_DESK")}
        self.assertTrue(rule(FakeState(items | stations)))
        for station in stations:
            with self.subTest(missing=station):
                self.assertFalse(rule(FakeState(items | (stations - {station}))))

    def test_souls_room_desk_is_unavailable_without_better_save_soul(self):
        rule = CanCraft("CRAFTING_STATION_SOULS_ROOM_BUILD_DESK").resolve(
            FakeWorld({"better_save_soul": False})
        )
        self.assertFalse(rule(RegionState(regions={"Souls Room"})))
