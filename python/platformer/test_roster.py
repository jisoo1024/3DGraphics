import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from .save import SaveStore, defaults
from .character import make_character
from .session import Session
from .progress import Screen

class RosterTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=SaveStore(Path(self.tmp.name)/'save.json')

    def test_migrate_create_switch_delete_restore_and_shared_options(self):
        old=defaults();old.update(character=make_character('Legacy01',dict(hair='silver')),meso=947,owned=['hat_leaf'],equipped={'hat':'hat_leaf'},best_time=77.5)
        old['options']['bgm']=.7;self.store.write(old)
        game=Session(self.store);self.assertEqual(game.profile,old);self.assertEqual(game.progress.screen,Screen.SELECT)
        self.assertEqual(json.loads(self.store.path.with_name('save.before-roster.json').read_text()),old)
        self.assertTrue(game.create_character('NewHero',dict(top='scarf')));second=game.roster['selected_id']
        self.assertEqual(game.progress.screen,Screen.SELECT);self.assertEqual(game.profile['meso'],0)
        game.profile['meso']=120;game.save();game.action('option:sfx:-.45')
        game.action('select-character:legacy');self.assertEqual(game.profile['meso'],947);self.assertAlmostEqual(game.profile['options']['sfx'],.2)
        restored=Session(self.store);self.assertEqual(restored.roster['selected_id'],'legacy');self.assertEqual(restored.profile['equipped'],{'hat':'hat_leaf'})
        restored.action('select-character:'+second);self.assertEqual(restored.profile['meso'],120)
        restored.action('delete-request');self.assertEqual(restored.pending_delete['name'],'NewHero');restored.action('delete-cancel');self.assertEqual(len(restored.roster['characters']),2)
        restored.action('delete-request');token=restored.pending_delete['token']
        self.assertFalse(restored.action('delete-confirm:stale'));self.assertTrue(restored.action('delete-confirm:'+token));self.assertFalse(restored.action('delete-confirm:'+token))
        self.assertEqual(Session(self.store).roster['selected_id'],'legacy')
        restored.action('delete-request');restored.action('delete-confirm:'+restored.pending_delete['token']);self.assertIsNone(restored.profile['character'])
        self.assertFalse(restored.action('start-selected'))

    def test_failed_create_select_delete_and_options_leave_disk_and_memory_untouched(self):
        game=Session(self.store);game.create_character('First01');first=game.roster['selected_id'];game.create_character('Second02')
        before=deepcopy(game.roster);disk=self.store.path.read_bytes()
        with patch('platformer.save.os.replace',side_effect=OSError('full')):
            self.assertFalse(game.create_character('Third03'))
            self.assertFalse(game.action('select-character:'+first))
            game.action('delete-request');self.assertFalse(game.action('delete-confirm:'+game.pending_delete['token']))
            self.assertFalse(game.action('option:bgm:.1'))
        self.assertEqual(game.roster,before);self.assertEqual(self.store.path.read_bytes(),disk)

    def test_front_flow_and_music_scene(self):
        game=Session(self.store);self.assertEqual(game.music_scene,'login')
        game.action('create');self.assertEqual(game.music_scene,'login');game.create_character('Hero01')
        game.action('start-selected');self.assertEqual(game.progress.screen,Screen.MODE);self.assertEqual(game.music_scene,'login')
        game.action('settings');self.assertEqual(game.music_scene,'login');game.action('back')
        game.action('town');self.assertEqual(game.progress.screen,Screen.TOWN);self.assertEqual(game.music_scene,'lobby')
        game.start();self.assertEqual(game.music_scene,'stage1');game.action('character-select')
        self.assertEqual(game.music_scene,'login');self.assertIsNone(game.world)

    def test_login_continues_across_front_screens_and_map_continues_across_stages(self):
        from .audio import Audio
        audio=object.__new__(Audio);audio.enabled=True;audio.current_music=None;audio.current_track=None
        audio.root=Path(self.tmp.name);audio.music_root=Path(__file__).resolve().parents[2]/'assets/sounds'
        with patch('pygame.mixer.stop'),patch('pygame.mixer.music.stop'),patch('pygame.mixer.music.load') as load,patch('pygame.mixer.music.play') as play:
            for scene in ('login','login','login','lobby','stage1','stage2','login'):audio.music(scene)
        self.assertEqual([Path(c.args[0]).name for c in load.call_args_list],['login.wav','map.wav','login.wav'])
        self.assertEqual(play.call_count,3)
