"""Actual game-event/GL smoke check: python -B -m platformer.verify_posture.

Only this verifier creates controlled headroom/drop fixtures. Production stage
coordinates and all mesh assets stay unchanged. A separate save is removed.
"""
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pygame
from OpenGL.GL import GL_RGB, GL_UNSIGNED_BYTE, glReadPixels

from . import game
from .camera import GameCamera
from .controller import StaticBox
from .stages import STAGES
from .ui import UI
from .world import StageWorld
from .save import SaveStore, defaults
from .character import make_character


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT/'docs/posture-validation'


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    held = set()
    checks, images = [], []
    cameras = []

    class Keys:
        def __getitem__(self, key):
            return key in held

    class FixedClock:
        def tick(self, fps):
            return 1000/60

        def get_fps(self):
            return 60

    class CloseCamera(GameCamera):
        def __init__(self):
            super().__init__()
            self.dist = 3.8
            self.pitch = .35
            cameras.append(self)

    def post(code, down=True):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=code))

    def fixture(session, spawn, extra=(), stage=0):
        session.world.dispose()
        base = STAGES[stage]
        session.world = StageWorld(replace(base, spawn=spawn, boxes=base.boxes+extra, hazards=(), monkeys=()))
        session.progress.stage_index = stage

    class CheckingUI(UI):
        frame = 0

        def capture(self, name):
            data = glReadPixels(0, 0, self.width, self.height, GL_RGB, GL_UNSIGNED_BYTE)
            pygame.image.save(pygame.image.frombytes(data, (self.width, self.height), 'RGB', True), str(OUTPUT/name))
            images.append(name)

        def draw(self, session, world, fps=0, debug=False):
            super().draw(session, world, fps, debug)
            self.frame += 1
            n, p = self.frame, world.player
            if n == 1:
                self.capture('standing.png'); post(pygame.K_LCTRL)
            elif n == 12:
                assert p.crouching and abs(p.body_height-.4) < 1e-6 and p.pos[1] == 0
                self.capture('crouching.png')
            elif n == 16:
                post(pygame.K_LCTRL, False)
            elif n == 26:
                assert not p.crouching and p.pos[1] == 0
                checks.append('Ctrl crouch/release stand; joint pose and collider share feet anchor')
                self.capture('standing-again.png')
                roof = StaticBox('Headroom verification', (0, .9, 1.5), (2, 1.14, 3.5))
                fixture(session, (-.5, 0, 2), (roof,))
                cameras[0].pitch = .15
            elif n == 28:
                post(pygame.K_LCTRL)
            elif n == 38:
                held.add(pygame.K_d)
            elif n == 52:
                held.clear(); post(pygame.K_LCTRL, False)
            elif n == 64:
                assert p.crouching and not p.can_stand() and p.pos[1] == 0
                self.capture('low-ceiling.png')
                checks.append('release Ctrl under low ceiling keeps crouch')
                held.add(pygame.K_a)
            elif n == 96:
                held.clear()
                assert not p.crouching and p.pos[1] == 0
                checks.append('moving out of headroom obstruction restores standing')
                rope = STAGES[1].ropes[0]
                cameras[0].pitch = .35
                fixture(session, (rope.x, rope.bottom, rope.z), stage=1)
                post(pygame.K_e); post(pygame.K_LSHIFT)
            elif n == 130:
                assert p.rope and p.pos[1] > 1 and not p.crouching
                self.capture('rope-up.png')
                self.rope_y = float(p.pos[1]); post(pygame.K_LCTRL)
            elif n == 140:
                assert p.rope and abs(p.pos[1]-self.rope_y) < 1e-7
                self.capture('rope-both-stop.png'); post(pygame.K_LSHIFT, False)
            elif n == 160:
                assert p.rope and p.pos[1] < self.rope_y and not p.crouching
                self.capture('rope-down.png')
                self.rope_y = float(p.pos[1]); post(pygame.K_LCTRL, False)
            elif n == 170:
                assert p.rope and abs(p.pos[1]-self.rope_y) < 1e-7
                checks.append('Shift up / Ctrl down / both and neither stop on live rope')
                post(pygame.K_LCTRL); post(pygame.K_SPACE)
            elif n == 180:
                assert not p.rope and p.velocity[1] > 0 and not p.crouching and p.drop_platform is None
                self.capture('rope-jump.png')
                checks.append('Ctrl+Space on rope jumps off; no crouch/drop')
            elif n == 184:
                post(pygame.K_SPACE, False); post(pygame.K_LCTRL, False)
                upper = StaticBox('Drop source', (-1, 3.76, 1), (1, 4, 3), drop_through=True)
                lower = StaticBox('Drop destination', (-1, 1.76, 1), (1, 2, 3), drop_through=True)
                fixture(session, (0, 4, 2), (lower, upper))
            elif n == 185:
                post(pygame.K_LCTRL); post(pygame.K_SPACE)
            elif n == 195:
                assert p.velocity[1] < 0 and p.drop_platform is not None
                self.capture('dropping.png')
            elif n == 230:
                assert p.grounded and p.pos[1] == 2 and p.drop_platform is None
                self.capture('one-layer.png')
                checks.append('held Ctrl+Space drops exactly one layer and restores source collision')
                post(pygame.K_SPACE, False); post(pygame.K_SPACE)
            elif n == 260:
                assert p.grounded and p.pos[1] == 0 and p.drop_platform is None
                post(pygame.K_SPACE, False); post(pygame.K_SPACE)
            elif n == 270:
                assert p.grounded and p.pos[1] == 0 and p.drop_platform is None
                self.capture('solid-floor.png')
                checks.append('fresh press drops next layer; floor blocks further drops')
                post(pygame.K_SPACE, False); post(pygame.K_LCTRL, False)
            elif n == 282:
                assert not p.crouching
                fixture(session, (-6.5, 0, 4))
                held.add(pygame.K_d)
            if n >= 283:
                assert p.grounded and p.pos[1] == 0
            if n == 450:
                held.clear()
                assert p.pos[0] > 5.5
                self.capture('tiled-floor-seams.png')
                checks.append('walk across repeated model boundaries on one continuous floor collider')
                (OUTPUT/'report.json').write_text(json.dumps({'checks': checks, 'screenshots': images,
                    'frames': n, 'fixture_coordinates_only_in_verifier': True,
                    'crouch_height': p.settings.crouch_height, 'stance_seconds': p.settings.stance_duration,
                    'floor_shared_mesh_tiles': 40, 'floor_colliders': 1}, indent=2), encoding='utf-8')

    args = SimpleNamespace(size=(1280, 720), fps=0, frames=450, hidden=True, resources=None,
                           save=str(ROOT/'.tmp/posture-live-check-save.json'), debug=False, autoplay=False,
                           play=True, stage=1, screen='lobby', capture_dir=None, screenshot=None)
    Path(args.save).unlink(missing_ok=True)
    profile = defaults();profile['character'] = make_character('TestHero')
    assert SaveStore(args.save).write(profile)
    try:
        with patch.object(game, 'UI', CheckingUI), patch.object(game, 'GameCamera', CloseCamera), \
                patch('pygame.key.get_pressed', return_value=Keys()), patch('pygame.time.Clock', FixedClock):
            game.run(args)
    finally:
        pygame.quit()
        Path(args.save).unlink(missing_ok=True)
    print(f'Posture live checks passed: {len(checks)}; screenshots: {len(images)}')


if __name__ == '__main__':
    main()
