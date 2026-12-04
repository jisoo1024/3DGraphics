"""Fixed-step stage simulation: periodic straight shots, spikes and ropes."""
from dataclasses import dataclass, replace
import math
import json
from pathlib import Path
from functools import lru_cache

import numpy as np

from .config import DEFAULTS
from .controller import PlatformerController
from .platform_asset import course_colliders
from scene import ROOT
from camera import rotate_y
from gltf import quat_to_mat3
from .forest_assets import quat_xyz


@lru_cache(maxsize=1)
def projectile_art_data():
    root=Path(ROOT)/'assets/models'
    try:
        return (json.loads((root/'characters/lupin.json').read_text(encoding='utf-8')),
                json.loads((root/'obstacles/banana.json').read_text(encoding='utf-8')))
    except OSError:return None


def monkey_hand(monkey,player_pos):
    data=projectile_art_data()
    if data is None:return np.array(monkey.pos,float)
    meta=data[0];hand=meta['attachment_points']['banana_hand'];node=hand['node']
    shoulder=np.asarray(meta['joint_positions'][node]);local=np.asarray(hand['local_position'])
    angles=meta['animation_states']['Attack_Throw']['keys'][1]['rotation'][node]
    offset=shoulder+quat_to_mat3(quat_xyz(angles))@local
    delta=np.asarray(player_pos)-monkey.pos
    heading=math.atan2(delta[0],delta[2])
    return np.asarray(monkey.pos)+DEFAULTS.monkey_scale*(-np.array((0,.2,0))+rotate_y(heading)[:3,:3]@offset)


def sweep_fraction(start, end, lo, hi):
    """First segment/AABB contact, including starting inside; None on a miss."""
    enter, leave = 0.0, 1.0
    for p, d, low, high in zip(start, np.asarray(end) - start, lo, hi):
        if abs(d) < 1e-12:
            if p < low or p > high:
                return None
        else:
            a, b = (low - p) / d, (high - p) / d
            enter, leave = max(enter, min(a, b)), min(leave, max(a, b))
            if enter > leave:
                return None
    return enter


def overlap(a, b):
    return bool(np.all(np.asarray(a[1]) >= b[0]) and np.all(np.asarray(a[0]) <= b[1]))


@dataclass
class Banana:
    pos: np.ndarray
    velocity: np.ndarray
    age: float = 0
    radius: float = DEFAULTS.banana_radius
    distance: float = 0


class StageWorld:
    def __init__(self, stage, movement=None, settings=DEFAULTS):
        stage = replace(stage, boxes=course_colliders(stage.boxes)+stage.scenery_colliders,scenery_colliders=())
        self.stage, self.settings = stage, settings
        self.player = PlatformerController(stage.boxes, stage.spawn, movement, stage.hazards)
        self.projectiles = []
        self.monkey_clocks = [m.phase for m in stage.monkeys]
        self.warnings = [False] * len(stage.monkeys)
        self.accumulator = 0.0
        self.time = 0.0
        self.events = []
        self.completed = False
        self.highest_y = self.player.pos[1]

    def dispose(self):
        self.projectiles.clear()
        self.monkey_clocks.clear()
        self.warnings.clear()
        self.events.clear()
        self.player.events.clear()
        self.player.rope = None
        self.player.drop_platform = None

    def near_rope(self):
        p = self.player
        if p.rope_regrab_left>p.EPS:return None
        for rope in self.stage.ropes:
            if rope is p.released_rope:continue
            if (np.hypot(p.pos[0] - rope.x, p.pos[2] - rope.z) <= self.settings.rope_reach
                    and rope.bottom - 0.2 <= p.pos[1] <= rope.top + 0.2):
                return rope
        return None

    def grab_rope(self):
        p = self.player
        rope = self.near_rope()
        if (rope is None or p.knockback_left > p.EPS or p.rope is not None
                or p.drop_platform is not None or p.rope_regrab_left>p.EPS or not p.can_stand()):
            return False
        # Sweep sideways into alignment so a nearby wall cannot be crossed.
        old = p.pos.copy()
        p._move_axis(0, rope.x - p.pos[0])
        p._move_axis(2, rope.z - p.pos[2])
        if np.hypot(p.pos[0] - rope.x, p.pos[2] - rope.z) > 0.01 or not p.can_stand():
            p.pos[:] = old
            return False
        p.rope = rope
        p.released_rope = None
        p.body_height = p.settings.height
        p.velocity[:] = 0
        p.grounded = False
        p._jump_pending = False
        p._drop_pending = False
        return True

    def update(self, dt, move=(0, 0), climb=0):
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("dt must be finite and nonnegative")
        self.accumulator += dt
        step = self.player.settings.fixed_dt
        while self.accumulator + 1e-9 >= step and not self.completed:
            self.accumulator = max(0, self.accumulator - step)
            self.fixed_update(step, move, climb)

    def fixed_update(self, dt, move, climb):
        p = self.player
        old = p.pos.copy()
        resets = p.respawn_count
        p.climb_input = climb
        p.advance(dt, move)
        self.highest_y=max(self.highest_y,float(p.pos[1]))
        # Inside the tower all falls remain physical, including to the floor.
        # Only complete horizontal escape uses the current stage's bottom spawn.
        if self.stage.precision:
            floor=self.stage.boxes[0]
            if any(p.pos[a]<floor.lo[a]-4 or p.pos[a]>floor.hi[a]+4 for a in (0,2)):
                p.respawn()
        self.time += dt
        if p.respawn_count != resets:
            old = p.pos.copy()  # respawn is not a damage sweep across the map
            self.projectiles.clear()
        self._monkeys(dt)
        self._bananas(dt, old)
        contacts=set()
        for index,spike in enumerate(self.stage.spikes):
            size = np.array((p.settings.half_width, p.body_height / 2, p.settings.half_width))
            center0 = old + (0, size[1], 0)
            center1 = p.pos + (0, size[1], 0)
            if sweep_fraction(center0, center1, np.array(spike.lo) - size,
                              np.array(spike.hi) + size) is not None:
                origin = (np.array(spike.lo) + spike.hi) / 2
                contacts.add(index)
                if index not in p.static_spike_contacts:p.damage(origin, "가시", spike=True)
        p.static_spike_contacts=contacts
        self.events.extend(p.events)
        p.events.clear()

    def at_goal(self):
        p = self.player
        return (self.stage.kind == 'challenge' and p.grounded and p.rope is None
                and p.knockback_left <= p.EPS
                and (not self.stage.precision or abs(p.pos[1]-self.stage.goal.lo[1])<1e-6)
                and overlap(p.bounds(), (self.stage.goal.lo, self.stage.goal.hi)))

    def activate_goal(self, key):
        expected = 'SHIFT' if self.stage.goal.name == 'Portal' else 'E'
        if self.completed or key != expected or not self.at_goal():
            return False
        self.completed = True
        return True

    def _monkeys(self, dt):
        for i, monkey in enumerate(self.stage.monkeys):
            self.monkey_clocks[i] += dt
            clock = self.monkey_clocks[i]
            self.warnings[i] = clock >= monkey.interval - self.settings.warning_seconds
            if clock >= monkey.interval:
                self.monkey_clocks[i] %= monkey.interval
                if len(self.projectiles) < self.settings.projectile_limit:
                    direction=np.asarray(monkey.direction,float);direction/=np.linalg.norm(direction)
                    source=(monkey_hand(monkey,np.asarray(monkey.pos)+direction) if self.stage.precision
                            else np.array(monkey.pos,float))
                    self.projectiles.append(Banana(source,direction*monkey.speed,radius=self.settings.banana_radius))
                    self.events.append("throw")

    def _bananas(self, dt, player_before):
        p = self.player
        alive = []
        half = np.array((p.settings.half_width, p.body_height / 2, p.settings.half_width))
        offset = np.array((0, half[1], 0))
        for banana in self.projectiles:
            before = banana.pos.copy()
            banana.age += dt
            banana.pos += banana.velocity * dt
            banana.distance += float(np.linalg.norm(banana.velocity))*dt
            terrain_hit = 2.0
            for box in self.stage.boxes:
                fraction = sweep_fraction(before, banana.pos, np.array(box.lo) - banana.radius,
                                          np.array(box.hi) + banana.radius)
                if fraction is not None:
                    terrain_hit = min(terrain_hit, fraction)
            relative_start = before - (player_before + offset)
            relative_end = banana.pos - (p.pos + offset)
            hit_radius=banana.radius*self.settings.banana_hitbox_scale
            player_hit = sweep_fraction(relative_start, relative_end, -half - hit_radius,
                                        half + hit_radius)
            if player_hit is not None and player_hit <= terrain_hit:
                origin = before + (banana.pos - before) * player_hit
                p.damage(origin, "바나나")
                continue
            if (terrain_hit <= 1 or banana.age >= self.settings.projectile_lifetime
                    or banana.distance >= self.settings.projectile_max_distance):
                continue
            alive.append(banana)
        self.projectiles = alive
