"""HUD interaction and responsive layout tests; no OpenGL context required."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pygame

from .hud import HUDState, THEME, height_progress
from .progress import Screen
from .save import SaveStore
from .session import Session
from .ui import UI


class HUDTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.session = Session(SaveStore(Path(self.directory.name)/'save.json'))
        self.session.create_character('Tester01')
        self.session.start()
        self.mouse = patch('pygame.mouse.get_pos', return_value=(-1, -1))
        self.mouse.start()
        self.addCleanup(self.mouse.stop)
        self.ui = UI(None, 1280, 720)

    def draw(self):
        self.ui.draw(self.session, self.session.world)

    def click(self, action):
        self.draw()
        rect = next(r for r, a in self.ui.buttons if a == action)
        consumed, activated = self.ui.handle_pointer(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.assertTrue(consumed)
        self.assertIsNone(activated)
        self.assertEqual(self.ui.pressed, action)
        consumed, activated = self.ui.handle_pointer(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=rect.center))
        self.assertTrue(consumed)
        self.assertEqual(activated, action)
        self.ui.activate(self.session, activated)

    def test_minimap_renders_and_both_windows_fold_independently(self):
        self.draw()
        inner = self.ui.layout['minimap_inner'].inflate(-2, -2)
        pixels = pygame.surfarray.array3d(self.ui.surface.subsurface(inner))
        self.assertGreater(len(np.unique(pixels.reshape(-1, 3), axis=0)), 5)
        self.assertEqual(self.ui.minimap.builds, 1)
        self.click('hud:minimap')
        self.draw()
        self.assertNotIn('minimap_inner', self.ui.layout)
        self.assertEqual(self.ui.layout['minimap'].height, THEME.title_height)
        self.assertTrue(self.ui.hud.quest_open)
        self.click('hud:quest')
        self.draw()
        self.assertEqual(self.ui.layout['quest'].height, THEME.title_height)
        self.click('hud:minimap')
        self.assertTrue(self.ui.hud.minimap_open)
        self.assertFalse(self.ui.hud.quest_open)

    def test_actual_goal_coordinates_current_and_highest_are_distinct_and_clamped(self):
        world = self.session.world
        goal = world.stage.goal.lo[1]
        world.player.pos[1] = goal*.25
        world.highest_y = goal*.75
        current, highest, target, fraction = height_progress(world)
        self.assertEqual(current, goal*.25)
        self.assertEqual(highest, goal*.75)
        self.assertEqual(target, goal)
        self.assertEqual(fraction, .25)
        for y, expected in ((-10, 0), (100, 1)):
            world.player.pos[1] = y
            self.assertEqual(height_progress(world)[3], expected)

    def test_events_log_once_expire_are_bounded_and_survive_stage_disposal(self):
        state = HUDState()
        state.observe(self.session, 0)
        self.assertEqual(len(state.messages), 1)
        p = self.session.world.player
        p.damage(p.pos-(1, 0, 0), '바나나')
        for _ in range(100):
            state.observe(self.session, 1)
        self.assertEqual([kind for _, kind, _ in state.messages], ['info', 'hit'])
        p.respawn()
        state.observe(self.session, 2)
        self.assertIn('복귀', state.messages[-1][2])
        self.session.world.completed = True
        self.session.progress.stage_index = 1
        self.session.load_stage()
        state.observe(self.session, 3)
        self.assertEqual([kind for _, kind, _ in state.messages][-2:], ['complete', 'info'])
        for i in range(100):
            self.session.world.player.hit_count += 1
            state.observe(self.session, i+4)
        self.assertEqual(len(state.messages), THEME.log_limit)
        self.assertEqual(state.recent(200), [])

    def test_menu_settings_help_sound_and_restart_use_actual_actions(self):
        options = self.session.profile['options']
        original = (options['bgm'], options['sfx'])
        self.click('hud:sound')
        self.assertEqual((options['bgm'], options['sfx']), (0, 0))
        self.click('hud:sound')
        self.assertEqual((options['bgm'], options['sfx']), original)
        self.click('settings')
        self.assertEqual(self.session.progress.screen, Screen.SETTINGS)
        before = options['bgm']
        self.click('option:bgm:0.1')
        self.assertAlmostEqual(options['bgm'], before+.1)
        self.click('back')
        self.assertEqual(self.session.progress.screen, Screen.PLAYING)
        self.click('help')
        self.assertEqual(self.session.progress.screen, Screen.HELP)
        self.click('back')
        self.click('hud:menu')
        self.assertEqual(self.session.progress.screen, Screen.PAUSED)
        before_world = self.session.world
        self.click('start')
        self.assertEqual(self.session.progress.screen, Screen.PLAYING)
        self.assertIsNot(self.session.world, before_world)
        self.assertEqual(self.session.progress.stage_index, 0)

    def test_background_click_wheel_and_drag_are_consumed_but_play_space_is_free(self):
        self.draw()
        rect = self.ui.layout['minimap']
        for event in (pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(rect.x+5, rect.y+40), button=1),
                      pygame.event.Event(pygame.MOUSEMOTION, pos=rect.center, rel=(20, 10)),
                      pygame.event.Event(pygame.MOUSEWHEEL, pos=rect.center, y=1)):
            self.assertEqual(self.ui.handle_pointer(event), (True, None))
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(640, 360), button=1)
        self.assertEqual(self.ui.handle_pointer(event), (False, None))
        button = next(r for r, a in self.ui.buttons if a == 'hud:menu')
        self.ui.handle_pointer(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=button.center, button=1))
        self.assertEqual(self.ui.handle_pointer(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(640, 360), button=1)), (True, None))
        self.assertIsNone(self.ui.pressed)

    def test_buttons_have_distinct_hover_and_pressed_pixels(self):
        self.draw()
        rect = next(r for r, a in self.ui.buttons if a == 'hud:menu')
        # The new bevel keeps border pixels fixed; compare the button interior.
        interior = rect.inflate(-10, -10)
        normal = pygame.image.tobytes(self.ui.surface.subsurface(interior), 'RGBA')
        with patch('pygame.mouse.get_pos', return_value=rect.center):
            self.draw()
            hover = pygame.image.tobytes(self.ui.surface.subsurface(interior), 'RGBA')
            self.ui.pressed = 'hud:menu'
            self.draw()
            down = pygame.image.tobytes(self.ui.surface.subsurface(interior), 'RGBA')
        self.assertEqual(len({normal, hover, down}), 3)

    def test_layout_buttons_and_text_stay_inside_small_wide_and_tall_windows(self):
        for width, height in ((1280, 720), (640, 480), (480, 360), (1920, 600), (600, 900)):
            self.ui.resize(width, height)
            bounds = self.ui.surface.get_rect()
            self.session.progress.screen = Screen.PLAYING
            drawn_text = []
            real_text = self.ui.text
            def track(*args, **kwargs):
                rect = real_text(*args, **kwargs)
                if rect.width:
                    drawn_text.append(rect)
                return rect
            with patch.object(self.ui, 'text', side_effect=track):
                self.draw()
                for name in ('minimap', 'quest', 'bar', 'messages'):
                    self.assertTrue(bounds.contains(self.ui.layout[name]), (width, height, name))
                self.assertFalse(self.ui.layout['minimap'].colliderect(self.ui.layout['quest']))
                self.assertFalse(self.ui.layout['quest'].colliderect(self.ui.layout['bar']))
                # The centre remains completely transparent for play.
                self.assertEqual(self.ui.surface.get_at((width//2, height//2)).a, 0)
                for screen in Screen:
                    self.session.progress.screen = screen
                    self.draw()
                    for i, (rect, _) in enumerate(self.ui.buttons):
                        self.assertTrue(bounds.contains(rect), (width, height, screen, rect))
                        for other, _ in self.ui.buttons[i+1:]:
                            self.assertFalse(rect.colliderect(other), (width, height, screen))
                for rect in drawn_text:
                    self.assertTrue(bounds.contains(rect), (width, height, rect))

    def test_health_display_does_not_change_player_and_caches_are_reused(self):
        p = self.session.world.player
        p.hp = 73
        position, velocity = p.pos.copy(), p.velocity.copy()
        self.draw()
        panels = {key: id(value) for key, value in self.ui.panel_cache.items()}
        fonts = dict(self.ui.fonts)
        self.draw()
        self.assertEqual(fonts, self.ui.fonts)
        self.assertEqual(panels, {key:id(value) for key, value in self.ui.panel_cache.items()})
        np.testing.assert_array_equal(p.pos, position)
        np.testing.assert_array_equal(p.velocity, velocity)
        self.assertEqual(self.ui.hud.preview.hp, 100)
        self.assertEqual(p.hp, 73)
        self.assertIn('assets', self.ui.font_path)
        self.assertTrue(all(metric is not None for metric in self.ui.font(14).metrics('한글 표시')))
        for i in range(600):
            self.ui.text(str(i), (0, 0))
        self.assertLessEqual(len(self.ui.text_cache), THEME.text_cache_limit)
