from BaseClasses import CollectionState, MultiWorld, Region
from unittest.mock import patch

from .bases import GraveyardKeeperTestBase
from .fakes import FakeWorld
from .rule_evaluation import make_all_items_state
from .test_progression import generate_worlds
from ..data import CRAFTING_EVENT_PREFIX, data, load_json_data, active_research_locations
from ..logic.custom_rules import CanComplete
from ..locations import create_all_locations


class TestResearchSources(GraveyardKeeperTestBase):
    run_default_tests = False
    options = {'stranger_sins': True, 'game_of_crone': True, 'better_save_soul': True}

    def test_created_checks_use_the_public_address_map(self):
        region_key, region_data = next(
            (key, region) for key, region in data.regions.items() if region.locations
        )
        region = Region(region_data.label, self.player, MultiWorld(1))
        addresses = {name: code + 1000 for name, code in self.world.location_name_to_id.items()}
        with patch.object(self.world, "location_name_to_id", addresses):
            create_all_locations(self.world, {region_key: region})

        checks = {location.name: location.address for location in region.locations if location.address is not None}
        self.assertEqual({data.locations[key].label: addresses[data.locations[key].label]
                          for key in region_data.locations}, checks)

    def test_only_active_checks_are_generated_and_pool_still_fits(self):
        locations = [location for location in self.multiworld.get_locations(self.player)
                     if location.address is not None]
        names = {location.name for location in locations}
        self.assertEqual(825, len(locations))
        self.assertEqual(len(locations), len(self.multiworld.itempool))
        for technology in load_json_data('technologies.json').values():
            expected = set(technology['locations']) & active_research_locations()
            self.assertEqual(expected, set(technology['locations']) & names)
        self.assertEqual(26, sum('recipe_item' in value for value in load_json_data('technologies.json').values()))


    def test_public_location_definitions_match_the_actual_checks(self):
        generated = {location.name for location in self.multiworld.get_locations(self.player)
                     if location.address is not None}
        self.assertEqual(generated, set(self.world.location_name_to_id))
        for location in self.multiworld.get_locations(self.player):
            if location.address is not None:
                self.assertEqual(self.world.location_name_to_id[location.name], location.address)
        self.assertFalse(any(name.startswith('Use Scroll - ') for name in generated))

    def test_quest_roots_and_descendants_require_the_native_quest_source(self):
        technologies = load_json_data('technologies.json')
        # Steel also requires blue points, so use a red-only child to isolate Iron.
        for root, descendant, quest in (
            ('First slice', 'Hardspares', 'EVENT_TUTORIAL_ENTER_MORGUE_WITH_CORPSE'),
            ('Iron', 'Primitive forging', 'EVENT_KREZVOLD_ASK_ABOUT_METAL_ORE'),
        ):
            with self.subTest(root=root):
                source = data.events[quest].location_label
                region = data.regions[technologies[descendant]['region']].label
                all_items = self.multiworld.get_all_state()
                self.assertTrue(all_items.can_reach(region, 'Region', self.player))
                state = CollectionState(self.multiworld)
                state.prog_items = {player: items.copy() for player, items in all_items.prog_items.items()}
                original_reach = state.can_reach_location
                with patch.object(state, 'can_reach_location',
                                  side_effect=lambda name, player: name != source and original_reach(name, player)):
                    self.assertFalse(state.can_reach(region, 'Region', self.player))


    def test_recipe_books_are_not_gated_by_obsolete_group_items(self):
        state = CollectionState(self.multiworld)
        state.collect(self.world.create_item('Extract: Flesh'), prevent_sweep=True)
        state.sweep_for_advancements()
        self.assertTrue(state.can_reach('Simple and Tasty - Unlock 1', 'Location', self.player))
        self.assertFalse(any(item.name.startswith('Unlock: ') for item in self.multiworld.itempool))

    def test_gunter_research_requires_reaching_the_source_actions(self):
        all_items = self.multiworld.get_all_state()
        missing_key = all_items.copy()
        missing_key.remove(self.world.create_item('Active key'))
        technologies = load_json_data('technologies.json')
        reveals = load_json_data('logic/technology_reveals.json')
        for source_key in ('LOCATION_SACRIFICE_ZONE_EXAMINE_BROKEN_CABINET', 'LOCATION_APIARY_DIG_UP_ZOMBIE'):
            source = self.world.get_location(data.locations[source_key].label)
            self.assertFalse(source.can_reach(missing_key), source.name)
            self.assertTrue(source.can_reach(all_items), source.name)
            for tech_id in reveals[source_key]:
                for name in technologies[tech_id]['locations']:
                    with self.subTest(source=source.name, check=name):
                        location = self.world.get_location(name)
                        self.assertFalse(location.can_reach(missing_key))
                        self.assertTrue(location.can_reach(all_items))

    def test_bishop_research_waits_for_the_first_sermon(self):
        all_items = self.multiworld.get_all_state()
        missing_prayer = all_items.copy()
        missing_prayer.remove(self.world.create_item('Casual prayer'))
        for name in ('Research - Unlock 1', 'Writing - Unlock 1'):
            with self.subTest(check=name):
                location = self.world.get_location(name)
                self.assertFalse(location.can_reach(missing_prayer))
                self.assertTrue(location.can_reach(all_items))

    def test_starting_tools_do_not_supply_repeatable_research_points(self):
        state = CollectionState(self.multiworld)
        state.collect(self.world.create_item('Extract: Flesh'), prevent_sweep=True)
        state.sweep_for_advancements()
        self.assertTrue(self.world.get_location('First Slice - Unlock 1').can_reach(state))
        self.assertFalse(self.world.get_location('Softspares - Unlock 1').can_reach(state))
        self.assertFalse(self.world.get_location('Anatomy 2 - Unlock 1').can_reach(state))


    def test_red_and_green_research_each_require_their_own_repeatable_source(self):
        state = self.multiworld.get_all_state().copy()
        stone_cutting = data.items['ITEM_LEARN_CREATE_A_PIECE_OF_STONE'].label
        state.remove(self.world.create_item(stone_cutting))
        wheat = self.world.get_location(data.events[CRAFTING_EVENT_PREFIX + 'ITEM_WHEAT'].location_label).item
        repairs = self.world.get_location(data.events[CRAFTING_EVENT_PREFIX + 'ITEM_WHETSTONE'].location_label).item
        red_check = self.world.get_location('Primitive Forging - Unlock 1')
        green_check = self.world.get_location('Decay - Unlock 1')

        self.assertTrue(red_check.can_reach(state))
        self.assertTrue(green_check.can_reach(state))
        without_repairs = state.copy()
        without_repairs.remove(repairs)
        self.assertFalse(red_check.can_reach(without_repairs))
        self.assertTrue(green_check.can_reach(without_repairs))
        state.remove(wheat)
        self.assertTrue(red_check.can_reach(state))
        self.assertTrue(green_check.can_reach(state))
        berries = self.world.get_location(data.events[CRAFTING_EVENT_PREFIX + 'ITEM_BERRY'].location_label).item
        state.remove(berries)
        self.assertFalse(green_check.can_reach(state))

    def test_blue_research_requires_repeatable_production_after_its_quest(self):
        state = self.multiworld.get_all_state().copy()
        workbench_event = data.events[CRAFTING_EVENT_PREFIX + 'CRAFTING_STATION_CHURCH_WORKBENCH']
        workbench = self.world.get_location(workbench_event.location_label).item
        state.remove(workbench)
        glass = self.world.create_item(data.items['ITEM_LEARN_CREATE_PROGRESSIVE_GLASS'].label)
        fence = self.world.create_item(data.items['ITEM_LEARN_CREATE_PROGRESSIVE_STONE_GRAVE_FENCE'].label)
        for item in (glass, fence):
            while state.has(item.name, self.player):
                state.remove(item)

        research = self.world.get_location('Writing - Unlock 1')
        free_research = self.world.get_location('Research - Unlock 1')
        sermon = self.world.get_location(data.events['EVENT_BISHOP_HOLD_FIRST_SERMON'].location_label)
        # Supply study materials and finished rope even if their acquisition events are pruned.
        for key in ('ITEM_FAITH', 'ITEM_SCIENCE', 'ITEM_HEMP_ROPE'):
            event = data.events[CRAFTING_EVENT_PREFIX + key]
            state.add_item(event.item_label, self.player)
        self.assertTrue(sermon.can_reach(state))
        self.assertTrue(free_research.can_reach(state))
        self.assertFalse(research.can_reach(state))
        for source in (workbench, fence):
            with self.subTest(source=source.name):
                with_source = state.copy()
                with_source.collect(source, prevent_sweep=True)
                self.assertTrue(research.can_reach(with_source))
        state.collect(glass, prevent_sweep=True)
        self.assertFalse(research.can_reach(state))
        state.collect(glass, prevent_sweep=True)
        self.assertTrue(research.can_reach(state))

    def test_paid_healer_technologies_require_healing_before_releasing_a_soul(self):
        state = CollectionState(self.multiworld)
        skin = self.world.create_item(data.items['ITEM_LEARN_EXTRACT_SKIN'].label)
        for item in self.multiworld.itempool:
            if item.name != skin.name:
                state.collect(item, prevent_sweep=True)
        state.sweep_for_advancements()

        for key in ('ITEM_HARMED_SOUL', 'CRAFTING_STATION_SOUL_PORTAL'):
            event = data.events[CRAFTING_EVENT_PREFIX + key]
            self.assertTrue(state.has(event.item_label, self.player), key)
        self.assertTrue(self.world.get_location('Beginner Healer - Unlock 1').can_reach(state))
        locations = [self.world.get_location(f'{name} - Unlock 1')
                     for name in ('Healer Enthusiast', 'Experienced Healer', 'Professional Healer')]
        for location in locations:
            self.assertFalse(location.can_reach(state), location.name)

        state.collect(skin, prevent_sweep=True)
        state.sweep_for_advancements()
        for location in locations:
            self.assertTrue(location.can_reach(state), location.name)

        flesh = self.world.get_location(data.events[CRAFTING_EVENT_PREFIX + 'ITEM_FLESH'].location_label)
        healing = self.world.get_location(data.events[CRAFTING_EVENT_PREFIX + 'ITEM_HEALED_SOUL'].location_label)
        self.assertTrue(healing.can_reach(state))
        state.remove(flesh.item)
        self.assertFalse(healing.can_reach(state))

    def test_spiritualism_requires_eurics_souls_room_conversation(self):
        all_items = self.multiworld.get_all_state()
        missing_key = all_items.copy()
        missing_key.remove(self.world.create_item('Old rusty key'))
        branch = self.world.get_region('Spiritualism')
        for spot in (branch, self.world.get_location('Beginner Healer - Unlock 1'),
                     self.world.get_location('Healer Enthusiast - Unlock 1')):
            with self.subTest(spot=spot.name):
                self.assertFalse(spot.can_reach(missing_key))
                self.assertTrue(spot.can_reach(all_items))

    def test_clotho_recipe_requires_the_garden_certificate(self):
        all_items = self.multiworld.get_all_state()
        missing_certificate = all_items.copy()
        certificate = data.items['ITEM_GARDEN_CERTIFICATE'].label
        missing_certificate.remove(self.world.create_item(certificate))
        location = self.world.get_location('Soups - Unlock 1')
        self.assertFalse(location.can_reach(missing_certificate))
        self.assertTrue(location.can_reach(all_items))

    def test_base_game_recipe_and_quest_sources(self):
        state = CollectionState(self.multiworld)
        state.collect(self.world.create_item('Extract: Flesh'), prevent_sweep=True)
        state.sweep_for_advancements()
        self.assertTrue(self.world.get_location('Simple and Tasty - Unlock 1').can_reach(state))
        for name in ('Jelly - Unlock 1', 'Nectar of the Gods - Unlock 1'):
            with self.subTest(check=name):
                location = self.world.get_location(name)
                self.assertFalse(location.can_reach(state))
                self.assertTrue(location.can_reach(self.multiworld.get_all_state()))

    def test_jelly_requires_a_usable_sword_and_accepts_the_first_craftable_sword(self):
        state = CollectionState(self.multiworld)
        jelly = self.world.get_location('Jelly - Unlock 1')
        slime_quest = self.world.get_location(data.events['EVENT_KREZVOLD_COMPLETE_SLIME_QUEST'].location_label)
        letter = self.world.get_location(data.events['EVENT_KREZVOLD_GIVE_BLACKSMITH_LETTER'].location_label)
        purchase = self.world.get_location(data.events[CRAFTING_EVENT_PREFIX + 'ITEM_RUSTY_SWORD'].location_label)
        sword = data.items['ITEM_LEARN_CREATE_PROGRESSIVE_SWORD'].label
        # Isolate sword crafting while leaving the church available for hemp rope.
        events = [location for location in self.multiworld.get_locations(self.player)
                  if location is not purchase]
        for item in self.multiworld.itempool:
            if item.name != sword:
                state.collect(item, prevent_sweep=True)
        state.sweep_for_advancements(events)

        self.assertTrue(letter.can_reach(state))
        self.assertFalse(slime_quest.can_reach(state))
        self.assertFalse(jelly.can_reach(state))
        state.collect(self.world.create_item(sword), prevent_sweep=True)
        state.sweep_for_advancements(events)
        self.assertTrue(slime_quest.can_reach(state))
        self.assertTrue(jelly.can_reach(state))

    def test_jelly_accepts_a_bought_sword_without_progressive_sword(self):
        multiworld = generate_worlds({'vendor_logic': 'always_available'})
        world = multiworld.worlds[1]
        state = CollectionState(multiworld)
        state.collect(world.create_item('Extract: Flesh'), prevent_sweep=True)
        jelly = world.get_location('Jelly - Unlock 1')
        church = world.get_location(data.events['EVENT_CHURCH_OPEN'].location_label)
        events = [location for location in multiworld.get_locations(world.player)
                  if location is not church]
        state.sweep_for_advancements(events)
        self.assertFalse(jelly.can_reach(state))
        letter = data.items['ITEM_LETTER_TO_THE_BLACKSMITH'].label
        state.collect(world.create_item(letter), prevent_sweep=True)
        state.sweep_for_advancements(events)
        self.assertFalse(state.has(data.events['EVENT_CHURCH_OPEN'].item_label, world.player))
        self.assertTrue(jelly.can_reach(state))

    def test_gerrys_return_checks_require_bishop_tutorial_and_tavern(self):
        gerry = data.events['EVENT_GERRY_RETURN_FROM_VILLAGE']
        event = self.world.get_location(gerry.location_label)
        checks = [self.world.get_location(name) for tech_id in ('Gathering', 'Bread')
                  for name in load_json_data('technologies.json')[tech_id]['locations']]
        tavern = data.regions['REGION_THE_DEAD_HORSE'].label

        for can_extract, visited_tavern in ((False, False), (False, True), (True, False), (True, True)):
            with self.subTest(can_extract=can_extract, tavern=visited_tavern):
                state = CollectionState(self.multiworld)
                if can_extract:
                    state.collect(self.world.create_item('Extract: Flesh'), prevent_sweep=True)
                original_reach = state.can_reach_region
                with patch.object(state, 'can_reach_region', side_effect=lambda name, player:
                                  visited_tavern if name == tavern else original_reach(name, player)):
                    state.sweep_for_advancements()
                    expected = can_extract and visited_tavern
                    self.assertEqual(expected, event.can_reach(state))
                    for check in checks:
                        self.assertEqual(expected, check.can_reach(state), check.name)


    def test_horadric_can_discuss_the_stamp_and_give_the_letter_before_first_flesh(self):
        state = CollectionState(self.multiworld)
        state.sweep_for_advancements()
        self.assertFalse(state.has('Extract: Flesh', self.player))
        letter = data.locations['LOCATION_HORADRIC_REWARD_GET_BLACKSMITH_LETTER'].label
        self.assertTrue(self.world.get_location(letter).can_reach(state))
        for technology in ('Gathering', 'Bread'):
            for name in load_json_data('technologies.json')[technology]['locations']:
                self.assertFalse(self.world.get_location(name).can_reach(state))


    def test_cellar_trunk_checks_are_available_before_gerrys_introduction(self):
        # TutorialAccessPolicy bypasses the client's key_to_cellar door check.
        state = CollectionState(self.multiworld)
        state.sweep_for_advancements()
        gerry = data.events['EVENT_GERRY_RETURN_FROM_VILLAGE']
        self.assertFalse(state.has(gerry.item_label, self.player))
        self.assertTrue(self.world.get_region('Cellar').can_reach(state))
        for name in load_json_data('technologies.json')['2min']['locations']:
            self.assertTrue(self.world.get_location(name).can_reach(state), name)
        self.assertFalse(self.world.get_location('Bread - Unlock 1').can_reach(state))

    def test_tutorial_unlocks_garden_dialogue_and_weekly_quest_checks(self):
        state = CollectionState(self.multiworld)
        catalogue = load_json_data('technologies.json')
        names = [
            data.locations['LOCATION_HORADRIC_REWARD_ASK_ABOUT_KITCHEN_GARDEN'].label,
            *catalogue['Garden beds']['locations'],
            data.locations['LOCATION_INQUISITOR_REWARD_ATTEND_FIRST_BURNING'].label,
            data.locations['LOCATION_MERCHANT_REWARD_ACCEPT_LOAN'].label,
        ]
        state.sweep_for_advancements()
        for name in names:
            self.assertFalse(self.world.get_location(name).can_reach(state), name)
        self.assertTrue(self.world.get_region('The Dead Horse').can_reach(state))

        state.collect(self.world.create_item('Extract: Flesh'), prevent_sweep=True)
        state.sweep_for_advancements()
        for name in names:
            self.assertTrue(self.world.get_location(name).can_reach(state), name)


    def test_citizenship_and_loan_repayment_need_a_money_source(self):
        state = CollectionState(self.multiworld)
        state.collect(self.world.create_item('Extract: Flesh'), prevent_sweep=True)
        state.sweep_for_advancements()
        accepted = data.locations['LOCATION_MERCHANT_REWARD_ACCEPT_LOAN'].label
        self.assertTrue(self.world.get_location(accepted).can_reach(state))
        paid_checks = [
            data.locations[key].label for key in
            ('LOCATION_ROYAL_SERVICES_REWARD_BUY_CITIZENSHIP', 'LOCATION_MERCHANT_REWARD_REPAY_LOAN')
        ]
        all_items = self.multiworld.get_all_state()
        for name in paid_checks:
            self.assertFalse(self.world.get_location(name).can_reach(state), name)
            self.assertTrue(self.world.get_location(name).can_reach(all_items), name)

    def test_miss_chain_recipe_checks_follow_vendor_logic(self):
        catalogue = load_json_data('technologies.json')
        checks = [name for key in ('Sweet baking', 'Pies', 'Vegetable bowl', 'Fish delicous')
                  for name in catalogue[key]['locations']]
        for option in ('out_of_logic', 'require_money_source', 'always_available'):
            with self.subTest(vendor_logic=option):
                multiworld = generate_worlds({'vendor_logic': option})
                world = multiworld.worlds[1]
                state = CollectionState(multiworld)
                self.assertTrue(world.get_region('The Dead Horse').can_reach(state))
                for name in checks:
                    self.assertEqual(option == 'always_available', world.get_location(name).can_reach(state), name)
                if option != 'always_available':
                    church = world.get_location(data.events['EVENT_CHURCH_OPEN'].location_label)
                    state.collect(church.item, prevent_sweep=True)
                    for name in checks:
                        self.assertTrue(world.get_location(name).can_reach(state), name)

    def test_nectar_requires_horadric_happiness_and_can_precede_the_beer_quest(self):
        state = CollectionState(self.multiworld)
        nectar = self.world.get_location('Nectar of the Gods - Unlock 1')
        happiness = data.items['ITEM_HORADRIC_HAPPINESS_10'].label
        for _ in range(2):
            state.collect(self.world.create_item(happiness), prevent_sweep=True)
        self.assertFalse(nectar.can_reach(state))
        state.collect(self.world.create_item(happiness), prevent_sweep=True)
        self.assertTrue(nectar.can_reach(state))
        beer_quest = data.events['EVENT_HORADRIC_GIVE_GOLD_BEER'].location_label
        self.assertFalse(self.world.get_location(beer_quest).can_reach(state))

    def test_game_of_crone_technologies_only_generate_with_the_dlc(self):
        catalogue = load_json_data('technologies.json')
        technologies = {tech_id for tech_id, definition in catalogue.items()
                        if definition['dlc'] == 'GAME_OF_CRONE'}
        self.assertEqual(22, len(technologies))
        without_dlc = generate_worlds({'game_of_crone': False}).worlds[1]
        enabled = {location.name for location in self.world.get_locations()}
        disabled = {location.name for location in without_dlc.get_locations()}
        all_items = self.multiworld.get_all_state()
        for tech_id in technologies:
            with self.subTest(technology=tech_id):
                self.assertEqual('GAME_OF_CRONE', catalogue[tech_id]['dlc'])
                checks = set(catalogue[tech_id]['locations'])
                self.assertTrue(checks <= enabled)
                self.assertTrue(checks.isdisjoint(disabled))
                for check in checks:
                    self.assertTrue(self.world.get_location(check).can_reach(all_items), check)


    def test_journalist_can_be_bought_or_researched_by_vagner(self):
        rule = self.world.get_entrance('Book Writing -> Journalist').access_rule
        vagner = data.events['EVENT_VAGNER_MEET'].location_label
        for dialogue_available in (True, False):
            state = CollectionState(self.multiworld)
            with patch.object(state, 'can_reach_location',
                              side_effect=lambda name, player: dialogue_available and name == vagner):
                self.assertEqual(dialogue_available, rule(state))
        all_items = self.multiworld.get_all_state().copy()
        original_reach_location = all_items.can_reach_location
        with patch.object(all_items, 'can_reach_location',
                          side_effect=lambda name, player: name != vagner and original_reach_location(name, player)):
            self.assertTrue(rule(all_items))

    def test_human_soul_healing_requires_native_research_access(self):
        technology = load_json_data('technologies.json')['soul_sins_2']
        region = data.regions[technology['region']].label
        # Use the uncached rule adapter so a previous full-state reachability sweep
        # cannot mask the intentionally unavailable research region in this case.
        state = make_all_items_state()
        rule = CanComplete('EVENT_SMILER_UNLOCK_HUMAN_SOUL_HEALING').resolve(FakeWorld())
        with patch.object(state, 'can_reach_region', side_effect=lambda name, player: name != region):
            self.assertFalse(rule(state))
        with patch.object(state, 'can_reach_region', return_value=True):
            self.assertTrue(rule(state))

    def test_missable_camp_research_is_only_in_logic_after_the_ending(self):
        catalogue = load_json_data('technologies.json')
        sources = load_json_data('logic/technology_unlock_sources.json')
        optional_camp_sources = {
            tech_id for category in ('quests', 'refugee_books')
            for event, tech_ids in sources[category].items()
            if event.startswith('EVENT_REFUGEE_') for tech_id in tech_ids
        }
        marked = {tech_id for tech_id, definition in catalogue.items() if definition.get('campfire_research')}
        self.assertEqual(optional_camp_sources, marked)
        self.assertEqual(20, len(marked))

        ending = data.events['EVENT_COMPLETE_GAME_OF_CRONE'].location_label
        camp = data.regions['REGION_REFUGEE_CAMP'].label
        early_sources = {
            data.events[event].location_label for category in ('quests', 'refugee_books')
            for event, tech_ids in sources[category].items() if marked.intersection(tech_ids)
        }
        early_sources.add(data.events['EVENT_TEODORO_RECEIVE_RESEARCH_BOOKS'].location_label)
        for tech_id in marked:
            definition = catalogue[tech_id]
            region = data.regions[definition['region']]
            tree = data.regions[region.connections[0]]
            rule = self.world.get_entrance(f'{tree.label} -> {region.label}').access_rule
            self.assertEqual(3, len(definition['locations']))
            for in_camp, reachable, expected in (
                (True, early_sources, False),
                (False, {ending}, False),
                (True, {ending}, True),
            ):
                with self.subTest(technology=tech_id, in_camp=in_camp, reachable=reachable):
                    state = CollectionState(self.multiworld)
                    with patch.object(state, 'can_reach_location', side_effect=lambda name, player: name in reachable), \
                         patch.object(state, 'can_reach_region', side_effect=lambda name, player: in_camp and name == camp):
                        self.assertEqual(expected, rule(state))

    def test_mandatory_camp_recipe_books_remain_in_logic_before_the_ending(self):
        catalogue = load_json_data('technologies.json')
        ending = data.events['EVENT_COMPLETE_GAME_OF_CRONE'].location_label
        for tech_id, quest in (
            ('tech_bag_universal', 'EVENT_TEODORO_GROW_CAMP_TO_ELEVEN_RESIDENTS'),
            ('tech_bag_universal_big', 'EVENT_TEODORO_BUILD_OBSERVATION_TOWER'),
        ):
            source = data.events[quest].location_label
            region = data.regions[catalogue[tech_id]['region']]
            tree = data.regions[region.connections[0]]
            rule = self.world.get_entrance(f'{tree.label} -> {region.label}').access_rule
            for reachable, expected in ((source, True), (ending, False)):
                with self.subTest(technology=tech_id, reachable=reachable):
                    state = CollectionState(self.multiworld)
                    with patch.object(state, 'can_reach_location', side_effect=lambda name, player: name == reachable):
                        self.assertEqual(expected, rule(state))

    def test_research_only_dialogues_generate_just_their_three_checks(self):
        catalogue = load_json_data('technologies.json')
        for tech_id, dialogue, region_key, event_key in (
            ('Vegetable dishes', 'Farmer - Ask about farming', 'REGION_WHEAT_FARM', None),
            ('Fish', 'Lighthouse Keeper - Ask about fish dishes', 'REGION_LIGHTHOUSE', None),
            ('French cuisine', 'The Village - Look at Eggs', 'REGION_THE_VILLAGE', None),
            ('Gathering', 'Gerry Reward - Come back from the village (1)', None, 'EVENT_GERRY_RETURN_FROM_VILLAGE'),
            ('Bread', 'Gerry Reward - Come back from the village (2)', None, 'EVENT_GERRY_RETURN_FROM_VILLAGE'),
            ('First slice', 'Tutorial - Enter Morgue with Corpse', None, 'EVENT_TUTORIAL_ENTER_MORGUE_WITH_CORPSE'),
            ('Grave plate', 'Tutorial - Talk to Bishop (1)', None, 'EVENT_BISHOP_MEET'),
            ('Iron', 'Krezvold Reward - Ask about metal ore', None, 'EVENT_KREZVOLD_ASK_ABOUT_METAL_ORE'),
        ):
            with self.subTest(technology=tech_id):
                self.assertNotIn(dialogue, self.world.location_name_to_id)
                definition = catalogue[tech_id]
                self.assertEqual(3, len(definition['locations']))
                for name in definition['locations']:
                    self.assertIsNotNone(self.world.get_location(name).address)
                region = data.regions[definition['region']]
                tree = data.regions[region.connections[0]]
                rule = self.world.get_entrance(f'{tree.label} -> {region.label}').access_rule
                source_region = data.regions[region_key].label if region_key else None
                source_event = data.events[event_key].location_label if event_key else None
                for reachable in (False, True):
                    state = CollectionState(self.multiworld)
                    with patch.object(state, 'can_reach_region', side_effect=lambda name, player: reachable and name == source_region), \
                         patch.object(state, 'can_reach_location', side_effect=lambda name, player: reachable and name == source_event):
                        self.assertEqual(reachable, rule(state))

    def test_astrologer_turn_ins_require_introduction_and_the_keepers_journal(self):
        state = CollectionState(self.multiworld)
        tools = data.items['ITEM_RESTORATION_TOOLS'].label
        state.collect(self.world.create_item(tools), prevent_sweep=True)
        state.sweep_for_advancements()
        skull_check = self.world.get_location(data.events['EVENT_ASTROLOGER_GET_ASTROLOGER_SKULL'].location_label)
        tools_check = self.world.get_location(data.events['EVENT_ASTROLOGER_GET_RESTORATION_TOOLS'].location_label)
        self.assertFalse(skull_check.can_reach(state))
        self.assertFalse(tools_check.can_reach(state))

        # A fresh state with every AP item except the journal still cannot
        # reach the acid or restoration-tools dialogues.
        journal = data.items['ITEM_KEEPERS_JOURNAL'].label
        state = CollectionState(self.multiworld)
        for item in self.multiworld.itempool:
            if item.name != journal:
                state.collect(item, prevent_sweep=True)
        state.sweep_for_advancements()
        self.assertTrue(skull_check.can_reach(state))
        for quest in ('EVENT_ASTROLOGER_GET_RESTORATION_TOOLS', 'EVENT_ASTROLOGER_GET_ASTROLOGER_ACID'):
            check = self.world.get_location(data.events[quest].location_label)
            self.assertFalse(check.can_reach(state), quest)
            self.assertTrue(check.can_reach(self.multiworld.get_all_state()), quest)

    def test_hiccup_cure_requires_access_to_the_grass_in_the_swamp(self):
        swamp = data.regions['REGION_SWAMP'].label
        pickup = self.world.get_location(data.events[CRAFTING_EVENT_PREFIX + 'ITEM_HICCUP_GRASS'].location_label)
        reward = self.world.get_location(data.locations['LOCATION_MERCHANT_REWARD_HICCUP_CURE'].label)
        for access in (False, True):
            with self.subTest(swamp_access=access):
                state = CollectionState(self.multiworld)
                for item in self.multiworld.itempool:
                    state.collect(item, prevent_sweep=True)
                original_reach = state.can_reach_region
                with patch.object(state, 'can_reach_region', side_effect=lambda name, player:
                                  access if name == swamp else original_reach(name, player)):
                    state.sweep_for_advancements()
                    self.assertEqual(access, pickup.can_reach(state))
                    self.assertEqual(access, reward.can_reach(state))
