"""Live new-player/relaunch/service verification, using an isolated test save.

python -B -m platformer.verify_village
Funds/record in pass two are TEST FIXTURES ONLY, never a production grant.
"""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pygame
from OpenGL.GL import GL_RGB, GL_UNSIGNED_BYTE, glReadPixels

from . import game
from .progress import Screen
from .save import SaveStore
from .session import Session
from .ui import UI
from .village import FACILITIES


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT/'docs/village-validation'


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = ROOT/'.tmp/village-live-test.json'
    path.unlink(missing_ok=True)
    held, checks, images, finished = set(), [], [], []

    class Keys:
        def __getitem__(self, code):return code in held

    class Clock:
        def tick(self, fps):return 1000/30
        def get_fps(self):return 30

    def key(code, down=True, **extra):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=code, **extra))

    def set_name(value):
        key(pygame.K_a, mod=pygame.KMOD_CTRL)
        pygame.event.post(pygame.event.Event(pygame.TEXTINPUT, text=value))

    def interact():
        key(pygame.K_e);key(pygame.K_e, False)

    def walk(player, target):
        delta = np.asarray(target)[[0, 2]]-player.pos[[0, 2]]
        held.clear()
        if np.linalg.norm(delta) < .55:return True
        desired = delta*5-player.velocity[[0, 2]]*.5
        if desired[0] > .4:held.add(pygame.K_d)
        if desired[0] < -.4:held.add(pygame.K_a)
        if desired[1] > .4:held.add(pygame.K_s)
        if desired[1] < -.4:held.add(pygame.K_w)
        return False

    for pass_index in (0, 1):
        if pass_index == 1:
            # Deliberately inject only into this disposable verifier profile.
            store = SaveStore(path);profile = store.load()
            assert profile['meso'] == 0
            profile['meso'], profile['best_time'] = 2000, 42.25
            assert store.write(profile)

        class CheckingUI(UI):
            phase = 'initial'
            frames = 0

            def click_action(self, action):
                rect = next(r for r, value in self.buttons if value == action)
                for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                    pygame.event.post(pygame.event.Event(kind, pos=rect.center, button=1))

            def capture(self, name):
                image = glReadPixels(0, 0, self.width, self.height, GL_RGB, GL_UNSIGNED_BYTE)
                pygame.image.save(pygame.image.frombytes(image, (self.width, self.height), 'RGB', True), str(OUTPUT/name))
                images.append(name)

            def draw(self, session, world, fps=0, debug=False):
                super().draw(session, world, fps, debug)
                self.frames += 1
                assert self.frames < 1200, ('verification stalled', self.phase)
                screen = session.progress.screen
                if screen==Screen.SELECT:
                    if pass_index==0 and self.phase=='initial' and not session.profile['character']:
                        self.capture('selection-empty.png');self.click_action('create')
                    else:
                        self.capture('character-selection.png');self.click_action('start-selected')
                    return
                if screen==Screen.MODE:
                    self.click_action('town');return
                if self.phase == 'initial':
                    if pass_index == 0:
                        assert screen == Screen.CREATE and session.profile['meso'] == 0
                        self.capture('creation-1280.png')
                        self.click_action('appearance:hair:1');self.click_action('appearance:top:1')
                        pygame.event.post(pygame.event.Event(pygame.TEXTEDITING, text='나', start=0, length=1))
                        key(pygame.K_RETURN)
                        self.phase = 'composition'
                    else:
                        assert screen == Screen.TOWN and session.profile['character']['nickname'] == '나무별01'
                        assert session.profile['character']['appearance']['top'] == 'sky'
                        checks.append('relaunch skips creation and preserves nickname/appearance')
                        self.capture('relaunch-town.png');self.phase = 'walk_shop'
                elif self.phase == 'composition':
                    assert screen == Screen.CREATE and not session.profile['character']
                    pygame.event.post(pygame.event.Event(pygame.TEXTINPUT, text='나무별01'))
                    self.phase = 'create'
                elif self.phase == 'create':
                    self.capture('creation-ready.png')
                    self.click_action('character:create');self.phase = 'town'
                elif self.phase == 'town':
                    assert screen == Screen.TOWN and session.profile['meso'] == 0
                    checks.append('SDL composition cannot submit; valid character saves then enters town for free')
                    self.capture('town-1280.png');self.phase = 'walk_shop'
                elif self.phase == 'walk_shop':
                    assert screen == Screen.TOWN
                    if walk(world.player, FACILITIES[0].pos):
                        assert session.interaction_target().id == 'shop'
                        self.capture(f'shop-entrance-{pass_index}.png')
                        interact();self.phase = 'shop'
                elif self.phase == 'shop':
                    assert screen == Screen.SHOP
                    self.capture('shop-zero.png' if pass_index == 0 else 'shop-funded.png')
                    self.click_action('buy:hat_leaf')
                    if pass_index == 1:self.click_action('buy:hat_leaf')
                    self.phase = 'purchase'
                elif self.phase == 'purchase':
                    if pass_index == 0:
                        assert session.profile['meso'] == 0 and '부족' in session.message
                        self.frozen = world.player.pos.copy();self.freeze_time = world.time
                        held.add(pygame.K_w);interact()
                        self.wait = 0;self.phase = 'freeze'
                    else:
                        assert session.profile['meso'] == 1900 and 'hat_leaf' in session.profile['owned']
                        self.click_action('equip:hat_leaf');self.click_action('buy:cape_mist')
                        self.phase = 'equip'
                elif self.phase == 'equip':
                    assert session.profile['meso'] == 1540
                    self.click_action('equip:cape_mist');self.phase = 'equipped'
                elif self.phase == 'equipped':
                    assert session.profile['equipped'] == {'hat': 'hat_leaf', 'cape': 'cape_mist'}
                    checks.append('purchase/duplicate prevention/equip/placeholder use actual saved item data')
                    self.capture('shop-equipped.png')
                    key(pygame.K_ESCAPE);self.phase = 'walk_ranking'
                elif self.phase == 'freeze':
                    assert screen == Screen.SHOP and world.time == self.freeze_time
                    np.testing.assert_array_equal(world.player.pos, self.frozen)
                    self.wait += 1
                    if self.wait >= 3:
                        checks.append('insufficient purchase leaves zero; E and held movement blocked in modal')
                        held.clear();key(pygame.K_ESCAPE);self.phase = 'walk_ranking'
                elif self.phase == 'walk_ranking':
                    assert screen == Screen.TOWN
                    if walk(world.player, FACILITIES[1].pos):
                        assert session.interaction_target().id == 'ranking'
                        interact();self.phase = 'ranking'
                elif self.phase == 'ranking':
                    assert screen == Screen.RANKING
                    entries = session.ranking_provider.entries(session.profile)
                    assert len(entries) == pass_index
                    self.capture('ranking-empty.png' if pass_index == 0 else 'ranking-local-record.png')
                    checks.append('ranking empty' if pass_index == 0 else 'only actual profile best; clearly labelled local record')
                    if pass_index == 0:
                        pygame.Window.from_display_module().size = (640, 480)
                        self.wait = 0;self.phase = 'small_ranking'
                    else:
                        key(pygame.K_ESCAPE);self.phase = 'walk_rename'
                elif self.phase == 'small_ranking':
                    self.wait += 1
                    if self.width == 640 and self.wait > 2:
                        self.capture('ranking-640.png')
                        key(pygame.K_ESCAPE);self.phase = 'walk_rename'
                elif self.phase == 'walk_rename':
                    assert screen == Screen.TOWN
                    if walk(world.player, FACILITIES[2].pos):
                        assert session.interaction_target().id == 'rename'
                        self.capture('town-640.png' if pass_index == 0 else 'rename-entrance.png')
                        interact();self.phase = 'rename'
                elif self.phase == 'rename':
                    assert screen == Screen.RENAME
                    set_name('틀린 이름!');key(pygame.K_RETURN)
                    self.phase = 'invalid'
                elif self.phase == 'invalid':
                    assert screen == Screen.RENAME
                    self.capture('rename-invalid.png')
                    set_name('달빛나무02');key(pygame.K_RETURN)
                    self.phase = 'poor' if pass_index == 0 else 'confirm'
                elif self.phase == 'poor':
                    assert screen == Screen.RENAME and session.profile['meso'] == 0 and '부족' in session.message
                    checks.append('invalid rename and insufficient funds never change nickname or meso')
                    self.capture('rename-poor.png')
                    key(pygame.K_ESCAPE);self.phase = 'finish'
                elif self.phase == 'confirm':
                    assert screen == Screen.RENAME_CONFIRM and session.profile['meso'] == 1540
                    self.capture('rename-confirm.png')
                    action = 'rename:confirm:'+session.pending_rename['token']
                    self.click_action(action);self.click_action(action)
                    self.phase = 'renamed'
                elif self.phase == 'renamed':
                    assert screen == Screen.TOWN and session.profile['meso'] == 40
                    assert session.profile['character']['nickname'] == '달빛나무02'
                    checks.append('final confirmation consumes 1500 once despite two clicks; live labels updated')
                    self.capture('renamed-town.png');self.phase = 'finish'
                elif self.phase == 'finish':
                    assert screen == Screen.TOWN
                    held.clear();finished.append(pass_index)
                    pygame.event.post(pygame.event.Event(pygame.QUIT))

        args = SimpleNamespace(size=(1280, 720), fps=0, frames=1200, hidden=True, resources=None,
                               save=str(path), debug=False, autoplay=False, play=False, stage=1,
                               screen='lobby', capture_dir=None, screenshot=None)
        with patch.object(game, 'UI', CheckingUI), patch('pygame.time.Clock', Clock), \
                patch('pygame.key.get_pressed', return_value=Keys()):
            game.run(args)
        pygame.quit()
    restored = Session(SaveStore(path))
    assert restored.progress.screen == Screen.SELECT and restored.profile['meso'] == 40
    assert restored.profile['character']['nickname'] == '달빛나무02'
    assert restored.profile['equipped'] == {'hat': 'hat_leaf', 'cape': 'cape_mist'}
    checks.append('final relaunch preserves renamed character, appearance, balance, owned/equipped cosmetics')
    assert finished == [0, 1]
    (OUTPUT/'report.json').write_text(json.dumps({'checks': checks, 'screenshots': images,
        'test_fixture_only': {'pass_two_meso': 2000, 'pass_two_best_time': 42.25},
        'production_starter_meso': 0, 'final_profile': restored.profile}, ensure_ascii=False, indent=2), encoding='utf-8')
    path.unlink(missing_ok=True)
    print(f'Village live checks passed: {len(checks)}; screenshots: {len(images)}')


if __name__ == '__main__':
    try:
        main()
    finally:
        pygame.quit()
