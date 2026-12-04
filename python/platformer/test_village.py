"""First-run flow, local transactions, IME isolation and village playability."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np
import pygame

from .character import APPEARANCE, default_appearance, make_character, nickname
from .input import MovementInput
from .inventory import CATALOG
from .progress import Screen
from .save import SaveStore, defaults, validate
from .session import Session, RENAME_COST
from .town_ui import NameEditor
from .ui import UI
from .village import VILLAGE, BRANCHES, FACILITIES, Facility, nearest_interaction
from .world import StageWorld
from .resources import Resources
from .village_visual import VillageVisual
from .camera import GameCamera


class VillageTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.store = SaveStore(Path(self.directory.name)/'profile.json')

    def character_session(self, meso=0, name='Tester01'):
        profile = defaults()
        profile['character'] = make_character(name)
        profile['meso'] = meso
        self.assertTrue(self.store.write(profile))
        session=Session(self.store);session.enter_town();return session

    def test_first_start_create_select_save_then_relaunch_enters_town_without_grant(self):
        session = Session(self.store)
        self.assertEqual(session.progress.screen, Screen.SELECT)
        self.assertFalse(session.start())
        self.assertIsNone(session.world)
        appearance = {k: values[-1].id for k, values in APPEARANCE.items()}
        self.assertTrue(session.create_character('  별빛나무01  ', appearance))
        self.assertEqual(session.progress.screen, Screen.SELECT)
        self.assertIsNone(session.world)
        self.assertEqual(session.profile['meso'], 0)
        self.assertEqual(session.profile['character']['nickname'], '별빛나무01')
        restored = Session(SaveStore(self.store.path))
        self.assertEqual(restored.progress.screen, Screen.SELECT)
        self.assertEqual(restored.profile, session.profile)
        self.assertEqual(restored.profile['character']['appearance'], appearance)

    def test_version_one_migrates_money_items_equipment_best_and_options(self):
        legacy = {'version': 1, 'meso': 987, 'owned': ['hat_leaf'], 'equipped': {'hat': 'hat_leaf'},
                  'best_time': 48.25, 'options': {'bgm': .2, 'sfx': .4, 'sensitivity': 2, 'shadows': False}}
        self.store.path.write_text(json.dumps(legacy))
        session = Session(self.store)
        self.assertEqual(session.progress.screen, Screen.SELECT)
        self.assertTrue(session.create_character('새이름'))
        for key in ('meso', 'owned', 'equipped', 'best_time', 'options'):
            self.assertEqual(session.profile[key], legacy[key])
        self.assertEqual(self.store.load()['version'], 2)

    def test_nickname_rules_trim_normalize_and_reject_invalid_input(self):
        for value in ('', ' ', 'a', 'abcdefghijklmn', 'ab cd', 'aa!', '가🙂', 'ㄱㄴ', None):
            with self.subTest(value=value):
                self.assertTrue(nickname(value)[1])
        for value, expected in (('  한글12 ', '한글12'), ('abcDEF12', 'abcDEF12'), ('가나', '가나')):
            self.assertEqual(nickname(value), (expected, ''))

    def test_invalid_or_failed_creation_does_not_transition_or_mutate(self):
        session = Session(self.store)
        session.action('create')
        original = deepcopy(session.profile)
        self.assertFalse(session.create_character('!'))
        with patch.object(self.store, 'write', return_value=False):
            self.assertFalse(session.create_character('Valid01'))
        self.assertEqual(session.profile, original)
        self.assertEqual(session.progress.screen, Screen.CREATE)
        self.assertIsNone(session.world)
        self.assertFalse(self.store.path.exists())

    def test_additional_character_does_not_reset_the_existing_wallet(self):
        session = self.character_session(140)
        before = deepcopy(session.profile)
        first=session.roster['selected_id']
        self.assertTrue(session.create_character('Other02'))
        self.assertEqual(session.profile['meso'],0)
        session.action('select-character:'+first)
        self.assertEqual(session.profile, before)

    def test_shop_insufficient_purchase_duplicate_equipment_and_placeholder_persistence(self):
        session = self.character_session()
        session.action('shop')
        self.assertFalse(session.action('buy:hat_leaf'))
        self.assertEqual(session.profile['meso'], 0)
        session = self.character_session(1000)
        session.action('shop')
        self.assertTrue(session.action('buy:hat_leaf'))
        self.assertEqual(session.profile['meso'], 900)
        self.assertFalse(session.action('buy:hat_leaf'))
        self.assertEqual(session.profile['meso'], 900)
        self.assertTrue(session.action('equip:hat_leaf'))
        self.assertTrue(session.action('buy:cape_mist'))
        self.assertTrue(session.action('equip:cape_mist'))
        restored = Session(self.store)
        self.assertEqual(restored.profile['meso'], 540)
        self.assertEqual(restored.profile['equipped'], {'hat': 'hat_leaf', 'cape': 'cape_mist'})
        self.assertEqual(CATALOG['cape_mist'].shape, 'pending')
        restored.action('shop')
        self.assertTrue(restored.action('equip:cape_mist'))
        self.assertNotIn('cape', self.store.load()['equipped'])

    def test_purchase_and_equip_disk_failures_roll_back_memory_and_file(self):
        session = self.character_session(1000)
        session.action('shop')
        before = deepcopy(session.profile)
        disk = self.store.path.read_bytes()
        with patch('platformer.save.os.replace', side_effect=OSError('disk full')):
            self.assertFalse(session.action('buy:hat_leaf'))
        self.assertEqual(session.profile, before)
        self.assertEqual(self.store.path.read_bytes(), disk)
        session.action('buy:hat_leaf')
        before = deepcopy(session.profile)
        with patch.object(self.store, 'write', return_value=False):
            self.assertFalse(session.action('equip:hat_leaf'))
        self.assertEqual(session.profile, before)

    def test_rename_validates_same_name_bad_input_and_insufficient_balance(self):
        session = self.character_session(1499)
        session.action('rename')
        for value in ('Tester01', ' Tester01 ', 'a', 'bad name', 'Valid02'):
            self.assertFalse(session.prepare_rename(value))
            self.assertIsNone(session.pending_rename)
            self.assertEqual(session.profile['meso'], 1499)
            self.assertEqual(session.profile['character']['nickname'], 'Tester01')

    def test_rename_confirmation_single_use_and_relaunch_persist_all_fields(self):
        session = self.character_session(2000)
        session.action('shop'); session.action('buy:color_sky'); session.action('equip:color_sky'); session.action('back')
        appearance = deepcopy(session.profile['character']['appearance'])
        session.action('rename')
        self.assertTrue(session.prepare_rename('  새닉네임  '))
        token = session.pending_rename['token']
        self.assertEqual(session.profile['meso'], 1920)
        self.assertTrue(session.confirm_rename(token))
        self.assertFalse(session.confirm_rename(token))
        self.assertEqual(session.profile['meso'], 420)
        restored = Session(self.store)
        self.assertEqual(restored.profile['character']['nickname'], '새닉네임')
        self.assertEqual(restored.profile['character']['appearance'], appearance)
        self.assertEqual(restored.profile['equipped'], {'color': 'color_sky'})
        self.assertEqual(restored.profile['meso'], 420)

    def test_rename_save_failure_cancel_and_changed_balance_do_not_charge(self):
        session = self.character_session(2000)
        session.action('rename'); session.prepare_rename('New01')
        token = session.pending_rename['token']
        session.action('back')
        self.assertFalse(session.confirm_rename(token))
        session.prepare_rename('New01'); token = session.pending_rename['token']
        original = deepcopy(session.profile)
        with patch('platformer.save.os.replace', side_effect=OSError('disk full')):
            self.assertFalse(session.confirm_rename(token))
        self.assertEqual(session.profile, original)
        self.assertEqual(self.store.load(), original)
        self.assertFalse(session.confirm_rename(token))
        session.prepare_rename('New01'); token = session.pending_rename['token']
        session.profile['meso'] = 1499
        self.assertFalse(session.confirm_rename(token))
        self.assertEqual(session.profile['meso'], 1499)
        self.assertEqual(session.profile['character']['nickname'], 'Tester01')

    def test_ranking_is_empty_or_actual_local_record_and_tracks_rename(self):
        session = self.character_session(2000)
        self.assertEqual(session.ranking_provider.entries(session.profile), [])
        session.profile['best_time'] = 42.125
        entries = session.ranking_provider.entries(session.profile)
        self.assertEqual(len(entries), 1)
        self.assertTrue(entries[0].current_player)
        self.assertEqual(entries[0].seconds, 42.125)
        self.assertIn('서버 랭킹 아님', session.ranking_provider.source)
        session.action('rename'); session.prepare_rename('New01')
        session.confirm_rename(session.pending_rename['token'])
        self.assertEqual(session.ranking_provider.entries(session.profile)[0].nickname, 'New01')

    def test_three_facilities_are_reachable_from_spawn_by_movement_only(self):
        for facility in FACILITIES[:3]:
            session = self.character_session()
            p = session.world.player
            target = np.array(facility.pos)[[0, 2]]
            for _ in range(400):
                delta = target-p.pos[[0, 2]]
                session.update(1/120, delta*5/p.settings.move_speed)
                self.assertTrue(p.grounded)
                if np.linalg.norm(delta) < .1:break
            self.assertLess(np.linalg.norm(p.pos[[0, 2]]-target), .15)
            self.assertEqual(session.interaction_target().id, facility.id)
            self.assertEqual(session.progress.elapsed, 0)

    def test_e_is_one_shot_modal_freezes_world_and_close_restores_controls(self):
        session = self.character_session()
        p = session.world.player
        p.pos[:] = FACILITIES[0].pos
        controls = MovementInput()
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)
        with patch.object(session, 'interact', wraps=session.interact) as interaction:
            controls.handle(event, session.world, session.interact)
            controls.handle(event, session.world, session.interact)
            self.assertEqual(interaction.call_count, 1)
        self.assertEqual(session.progress.screen, Screen.SHOP)
        before, clock = p.pos.copy(), session.world.time
        session.update(5, (1, 1), 1)
        np.testing.assert_array_equal(p.pos, before)
        self.assertEqual(session.world.time, clock)
        self.assertFalse(session.interact())
        session.action('back')
        self.assertEqual(session.progress.screen, Screen.TOWN)
        session.update(.1, (1, 0))
        self.assertGreater(p.pos[0], before[0])
        controls.clear(p)
        with patch.object(session, 'interact') as interaction:
            controls.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e, repeat=True), session.world, session.interact)
            interaction.assert_not_called()

    def test_nearest_valid_interaction_uses_3d_distance_and_disappears_out_of_range(self):
        session = self.character_session()
        p = session.world.player
        p.pos[:] = (0, 0, 0)
        targets = (Facility('far', 'Far', 'Far', 'shop', (.5, 0, 0), '#fff'),
                   Facility('near', 'Near', 'Near', 'ranking', (.2, 0, 0), '#fff'),
                   Facility('upper', 'Upper', 'Upper', 'rename', (0, 4, 0), '#fff'))
        with patch('platformer.village.FACILITIES', targets):
            self.assertEqual(nearest_interaction(session.world).id, 'near')
            p.pos[:] = (0, 0, 10)
            self.assertIsNone(nearest_interaction(session.world))

    def test_village_portal_requires_shift_and_keeps_existing_challenge_and_return(self):
        session = self.character_session()
        session.world.player.pos[:] = FACILITIES[3].pos
        session.update(.1)
        self.assertFalse(session.world.completed)
        self.assertEqual(session.progress.screen, Screen.TOWN)
        self.assertFalse(session.interact())
        self.assertTrue(session.portal())
        self.assertEqual(session.progress.screen, Screen.PLAYING)
        self.assertEqual(session.world.stage.kind, 'challenge')
        session.action('town')
        self.assertEqual(session.progress.screen, Screen.TOWN)
        session.progress.pause(); session.progress.resume()
        self.assertEqual(session.progress.screen, Screen.TOWN)

    def test_resident_dialogue_uses_facility_data_and_modal_rules(self):
        session = self.character_session()
        resident = FACILITIES[-1]
        session.world.player.pos[:] = resident.pos
        self.assertTrue(session.interact())
        self.assertEqual(session.progress.screen, Screen.DIALOGUE)
        self.assertEqual(session.dialogue, (resident.name, resident.dialogue))
        before = session.world.player.pos.copy()
        session.update(1, (1, 1))
        np.testing.assert_array_equal(session.world.player.pos, before)
        session.action('back')
        self.assertEqual(session.progress.screen, Screen.TOWN)

    def test_town_ropes_clear_platform_undersides_and_jump_to_bridge(self):
        for rope in VILLAGE.ropes:
            w = StageWorld(replace(VILLAGE, spawn=(rope.x, rope.bottom, rope.z)))
            self.assertTrue(w.grab_rope())
            w.update(2, climb=1)
            self.assertAlmostEqual(w.player.pos[1], rope.top)
            w.player.set_jump_held(True)
            target = np.array((-10, -3.8) if rope.x < 0 else (6, -3.8))
            for _ in range(150):
                delta = target-w.player.pos[[0, 2]]
                w.update(1/120, (delta*6-w.player.velocity[[0, 2]]*.5)/4.5)
                if w.player.grounded:break
            self.assertTrue(w.player.grounded)
            self.assertAlmostEqual(w.player.pos[1], 3.6)

    def test_town_crouch_drop_and_solid_floor_preserve_physics(self):
        source = BRANCHES[0]
        w = StageWorld(replace(VILLAGE, spawn=(-10, 1.2, 0)))
        p = w.player
        p.set_crouch_held(True);p.set_jump_held(True)
        w.update(1)
        self.assertEqual(p.pos[1], 0)
        self.assertTrue(p.grounded)
        self.assertIsNone(p.drop_platform)
        self.assertTrue(p.crouching)
        p.set_jump_held(False);p.set_jump_held(True);w.update(.2)
        self.assertEqual(p.pos[1], 0)
        self.assertFalse(VILLAGE.boxes[0].drop_through)

    def test_bridge_and_decks_join_without_overlapping_drop_surfaces(self):
        upper = [b for b in BRANCHES if b.hi[1] == 3.6]
        for i, box in enumerate(upper):
            for other in upper[i+1:]:
                overlap = np.minimum(box.hi, other.hi)-np.maximum(box.lo, other.lo)
                self.assertFalse(np.all(overlap[[0, 2]] > 1e-8))
        w = StageWorld(replace(VILLAGE, spawn=(0, 3.6, -3.8)))
        self.assertEqual(len(w.player.supports()), 1)
        w.player.set_crouch_held(True);w.player.set_jump_held(True)
        w.update(1)
        self.assertTrue(w.player.grounded)
        self.assertEqual(w.player.pos[1], 0)
        self.assertIsNone(w.player.drop_platform)

    def test_treehouse_roof_is_solid_instead_of_landing_inside_visual_roof(self):
        w = StageWorld(replace(VILLAGE, spawn=(-7.5, 6, 1.8)))
        w.update(1)
        self.assertTrue(w.player.grounded)
        self.assertAlmostEqual(w.player.pos[1], 3.08)
        w.player.set_crouch_held(True);w.player.set_jump_held(True)
        w.update(.5)
        self.assertAlmostEqual(w.player.pos[1], 3.08)

    def test_base_model_preserves_saved_choices_without_changing_collision(self):
        session = self.character_session()
        session.profile['character']['appearance']['top'] = 'sky'
        resources = Resources(Mock())
        visual = VillageVisual(resources, session.world)
        p = session.world.player
        before = p.bounds()
        visual.sync(0, session.profile)
        self.assertTrue(visual.player.modular)
        self.assertEqual(visual.player.body.model.materials[0]['name'], 'PlayerBase_SkinAtlas')
        self.assertEqual(session.profile['character']['appearance']['top'], 'sky')
        self.assertEqual(len(visual.player.sync(p, 0, session.profile)), 5)
        np.testing.assert_array_equal(p.bounds(), before)


class VillageFormTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.session = Session(SaveStore(Path(self.directory.name)/'profile.json'))
        self.session.action('create')
        self.ui = UI(None, 1280, 720)
        self.mouse = patch('pygame.mouse.get_pos', return_value=(-1, -1));self.mouse.start();self.addCleanup(self.mouse.stop)

    def test_sdl_ime_composition_does_not_submit_and_text_does_not_become_game_input(self):
        self.ui.handle_text(pygame.event.Event(pygame.TEXTEDITING, text='한', start=0, length=1), self.session)
        self.assertTrue(self.ui.handle_text(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), self.session))
        self.assertEqual(self.session.progress.screen, Screen.CREATE)
        self.ui.handle_text(pygame.event.Event(pygame.TEXTINPUT, text='한글이름'), self.session)
        self.assertEqual(self.ui.editor.text, '한글이름')
        for key in (pygame.K_e, pygame.K_w, pygame.K_SPACE):
            self.assertTrue(self.ui.handle_text(pygame.event.Event(pygame.KEYDOWN, key=key), self.session))
        self.assertIsNone(self.session.world)
        self.ui.handle_text(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), self.session)
        self.assertEqual(self.session.progress.screen, Screen.SELECT)

    def test_option_selectors_persist_all_categories_and_placeholder_choices(self):
        self.ui.draw(self.session, None)
        for category in APPEARANCE:
            self.ui.activate(self.session, f'appearance:{category}:1')
        chosen = deepcopy(self.ui.creation_appearance)
        self.ui.editor.text = 'Options01'
        self.ui.activate(self.session, 'character:create')
        self.assertEqual(self.session.store.load()['character']['appearance'], chosen)

    def test_editor_navigation_selection_and_backspace(self):
        editor = NameEditor('한글ABC')
        editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_HOME))
        editor.handle(pygame.event.Event(pygame.TEXTINPUT, text='새'))
        self.assertEqual(editor.text, '새한글ABC')
        editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, mod=pygame.KMOD_CTRL))
        editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE))
        self.assertEqual(editor.text, '')

    def test_creation_and_service_controls_fit_small_wide_windows(self):
        for size in ((480, 360), (640, 480), (1280, 720), (900, 400)):
            self.ui.resize(*size)
            self.session.progress.screen = Screen.CREATE
            self.ui.draw(self.session, self.session.world)
            for rect, _ in self.ui.buttons:self.assertTrue(self.ui.surface.get_rect().contains(rect), (size, rect))
            for i, (rect, action) in enumerate(self.ui.buttons):
                for other, target in self.ui.buttons[i+1:]:
                    self.assertFalse(rect.colliderect(other), (size, action, target))

    def test_renamed_profile_and_head_label_update_without_reloading_scene(self):
        self.session.create_character('Before01')
        self.session.enter_town()
        self.session.profile['meso'] = 2000
        self.session.action('rename');self.session.prepare_rename('After02')
        self.session.confirm_rename(self.session.pending_rename['token'])
        camera = GameCamera();camera.target[:] = self.session.world.player.pos+(0, .9, 0)
        self.ui.projection = (camera.view(), camera.proj(1280/720))
        with patch.object(self.ui, 'text', wraps=self.ui.text) as text:
            self.ui.draw(self.session, self.session.world)
        names = [str(call.args[0]) for call in text.call_args_list]
        self.assertGreaterEqual(names.count('After02'), 2)
        self.assertNotIn('Before01', names)
