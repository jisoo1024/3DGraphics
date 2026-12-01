"""Live GL/event/resize smoke check: python -B -m platformer.verify_hud.

Uses a separate save and writes screenshots/report to docs/hud-validation.
Physics, maps and renderer code are exercised without replacement.
"""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pygame
from OpenGL.GL import *  # noqa: F401,F403

from . import game
from .input import MouseLook
from .progress import Screen
from .ui import UI
from .save import SaveStore, defaults
from .character import make_character


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT/'docs/hud-validation'


def gl_snapshot():
    keys = (GL_CURRENT_PROGRAM, GL_VERTEX_ARRAY_BINDING, GL_VIEWPORT, GL_ACTIVE_TEXTURE,
            GL_BLEND_SRC_RGB, GL_BLEND_DST_RGB, GL_BLEND_SRC_ALPHA, GL_BLEND_DST_ALPHA,
            GL_BLEND_EQUATION_RGB, GL_BLEND_EQUATION_ALPHA)
    result = {str(key): tuple(glGetIntegerv(key).reshape(-1)) for key in keys}
    result['enabled'] = tuple(bool(glIsEnabled(k)) for k in (GL_DEPTH_TEST, GL_CULL_FACE, GL_BLEND, GL_SCISSOR_TEST))
    active = int(glGetIntegerv(GL_ACTIVE_TEXTURE))
    glActiveTexture(GL_TEXTURE0)
    result['texture0'] = int(glGetIntegerv(GL_TEXTURE_BINDING_2D))
    glActiveTexture(active)
    return result


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    checks = []
    captures = []

    class RecordingMouse(MouseLook):
        def handle(self, event):
            assert not getattr(event, 'ui_probe', False), 'HUD event leaked to MouseLook'
            return super().handle(event)

    class CheckingUI(UI):
        frame = 0

        def capture(self, name):
            pixels = glReadPixels(0, 0, self.width, self.height, GL_RGB, GL_UNSIGNED_BYTE)
            path = OUTPUT/name
            pygame.image.save(pygame.image.frombytes(pixels, (self.width, self.height), 'RGB', True), str(path))
            captures.append(name)

        def post_click(self, action, release=True):
            rect = next(rect for rect, value in self.buttons if value == action)
            pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=rect.center, button=1, ui_probe=True))
            if release:
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=rect.center, button=1, ui_probe=True))

        def draw(self, session, world, fps=0, debug=False):
            # Exercise preservation of a nondefault blend function as well.
            original_blend = tuple(int(glGetIntegerv(k)) for k in
                                   (GL_BLEND_SRC_RGB, GL_BLEND_DST_RGB, GL_BLEND_SRC_ALPHA, GL_BLEND_DST_ALPHA))
            glBlendFuncSeparate(GL_ONE, GL_ZERO, GL_ZERO, GL_ONE)
            before = gl_snapshot()
            super().draw(session, world, fps, debug)
            assert before == gl_snapshot(), 'UI changed GL render state'
            glBlendFuncSeparate(*original_blend)
            self.frame += 1
            n = self.frame
            if n == 1:
                self.capture('game-1280.png')
                self.post_click('hud:minimap')
            elif n == 2:
                assert not self.hud.minimap_open
                self.post_click('hud:quest')
            elif n == 3:
                assert not self.hud.quest_open and not self.hud.minimap_open
                self.capture('folded-1280.png')
                self.post_click('hud:minimap')
            elif n == 4:
                assert self.hud.minimap_open and not self.hud.quest_open
                self.post_click('hud:quest')
            elif n == 5:
                assert self.hud.minimap_open and self.hud.quest_open
                checks.append('independent fold/unfold via game event loop')
                self.post_click('hud:sound')
            elif n == 6:
                assert session.profile['options']['bgm'] == session.profile['options']['sfx'] == 0
                self.post_click('hud:sound')
            elif n == 7:
                assert session.profile['options']['bgm'] > 0 and session.profile['options']['sfx'] > 0
                checks.append('mute/restore existing audio options')
                self.post_click('settings')
            elif n == 8:
                assert session.progress.screen == Screen.SETTINGS
                self.capture('settings-1280.png')
                self.post_click('option:bgm:0.1')
            elif n == 9:
                assert session.profile['options']['bgm'] > .35
                self.post_click('back')
            elif n == 10:
                assert session.progress.screen == Screen.PLAYING
                self.post_click('help')
            elif n == 11:
                assert session.progress.screen == Screen.HELP
                self.capture('help-1280.png')
                self.post_click('back')
            elif n == 12:
                self.post_click('hud:menu')
            elif n == 13:
                assert session.progress.screen == Screen.PAUSED
                self.capture('menu-1280.png')
                self.post_click('resume')
            elif n == 14:
                assert session.progress.screen == Screen.PLAYING
                checks.append('settings/help/menu and return to gameplay')
                position = self.layout['minimap_inner'].center
                for event in (pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=position, button=1, ui_probe=True),
                              pygame.event.Event(pygame.MOUSEMOTION, pos=position, rel=(40, 20), ui_probe=True)):
                    pygame.event.post(event)
            elif n == 15:
                checks.append('HUD background click/motion blocked before MouseLook')
                pygame.Window.from_display_module().size = (640, 480)
            elif n == 17:
                assert (self.width, self.height) == (640, 480)
                self.capture('game-640.png')
                checks.append('live SDL resize to 640x480 with GL texture reallocation')
                self.post_click('hud:minimap', release=False)
            elif n == 18:
                assert self.pressed == 'hud:minimap'
                rect = next(r for r, a in self.buttons if a == 'hud:minimap')
                pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=rect.center, button=1, ui_probe=True))
            elif n == 19:
                assert not self.hud.minimap_open
                self.capture('folded-640.png')
                self.post_click('hud:minimap')
            elif n == 20:
                self.post_click('settings')
            elif n == 21:
                assert session.progress.screen == Screen.SETTINGS
                self.capture('settings-640.png')
                self.post_click('back')
            elif n == 22:
                self.post_click('help')
            elif n == 23:
                self.capture('help-640.png')
                self.post_click('back')
            elif n == 24:
                pygame.Window.from_display_module().size = (480, 360)
            elif n == 26:
                assert (self.width, self.height) == (480, 360)
                self.capture('game-480.png')
                checks.append('live resize to minimum 480x360')
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
            elif n == 27:
                assert session.progress.screen == Screen.PAUSED
                self.capture('menu-480.png')
                self.post_click('resume')
            elif n == 29:
                pygame.Window.from_display_module().size = (1280, 720)
            elif n == 31:
                assert (self.width, self.height) == (1280, 720)
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
            elif n == 32:
                pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_SPACE))
            elif n == 42:
                assert world.player.pos[1] > 0
                self.capture('jump-1280.png')
            elif n == 74:
                assert world.highest_y > 2
                self.capture('height-1280.png')
                checks.append('current/best height responds to real jump physics')
                checks.append(f'GL state preserved for {n} successive frames')
                (OUTPUT/'report.json').write_text(json.dumps({'checks': checks, 'screenshots': captures,
                    'fonts': self.font_path, 'text_cache': len(self.text_cache), 'panel_cache': len(self.panel_cache),
                    'status_preview': {'level': 1, 'hp': 100, 'mp': 100, 'connected': False}}, indent=2), encoding='utf-8')

    args = SimpleNamespace(size=(1280, 720), fps=60, frames=74, hidden=True, resources=None,
                           save=str(ROOT/'.tmp/hud-live-check-save.json'), debug=False, autoplay=False,
                           play=True, stage=2, screen='lobby', capture_dir=None, screenshot=None)
    # This filename belongs only to the verifier; every run starts identically.
    Path(args.save).unlink(missing_ok=True)
    profile = defaults();profile['character'] = make_character('TestHero')
    assert SaveStore(args.save).write(profile)
    try:
        with patch.object(game, 'UI', CheckingUI), patch.object(game, 'MouseLook', RecordingMouse):
            game.run(args)
    finally:
        pygame.quit()
        Path(args.save).unlink(missing_ok=True)
    print(f'HUD live checks passed: {len(checks)}; screenshots: {len(captures)}')


if __name__ == '__main__':
    main()
