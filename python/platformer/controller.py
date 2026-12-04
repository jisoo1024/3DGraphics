"""Renderer-independent, Y-up kinematic AABB platform controller.

Positions refer to the centre of the feet. Solid boxes must not overlap the
spawn; one-way platforms may overlap the head. Fixed steps plus swept axis clipping prevent tunnelling through boxes;
there is deliberately no step-up, slope handling or moving-platform support.
"""
from .health import init_health,reset_health,take_damage,update_health
from dataclasses import dataclass
import math

import numpy as np
from .tuning import TUNING


@dataclass(frozen=True)
class MovementSettings:
    move_speed: float = TUNING.ground_speed
    jump_height: float = TUNING.metres(TUNING.jump_height_h)
    time_to_apex: float = TUNING.apex_seconds
    fall_gravity_multiplier: float = TUNING.fall_multiplier
    max_fall_speed: float = TUNING.max_fall_speed
    ground_acceleration: float = TUNING.ground_acceleration
    ground_deceleration: float = TUNING.ground_deceleration
    air_acceleration: float = TUNING.air_acceleration
    air_deceleration: float = 0.35  # m/s², released-input drag
    fall_reset_y: float = -12.0
    half_width: float = 0.32
    height: float = TUNING.avatar_height
    fixed_dt: float = 1 / 120
    hit_invulnerability: float = TUNING.hit_invulnerability
    knockback_speed: float = TUNING.knockback_speed  # m/s, horizontal impulse away from the hazard
    knockback_vertical_speed: float = TUNING.knockback_vertical_speed
    knockback_duration: float = TUNING.knockback_duration  # seconds of input/jump lockout
    spike_horizontal_speed: float = TUNING.spike_horizontal_speed
    spike_vertical_speed: float = TUNING.spike_speed
    crouch_height: float = TUNING.avatar_height / 2  # m, half standing height; feet stay fixed
    stance_duration: float = 0.12  # seconds for a full crouch/stand transition

    def __post_init__(self):
        if (not math.isfinite(self.fall_gravity_multiplier) or self.fall_gravity_multiplier < 1
                or not math.isfinite(self.max_fall_speed) or self.max_fall_speed <= 0):
            raise ValueError("Fall multiplier must be >= 1 and terminal speed positive")
        if min(self.jump_height, self.time_to_apex, self.half_width,
               self.height, self.fixed_dt) <= 0 or self.move_speed < 0:
            raise ValueError("Dimensions, jump and fixed_dt must be positive; speed nonnegative")
        if any(not math.isfinite(x) or x < 0 for x in
               (self.ground_acceleration, self.ground_deceleration,
                self.air_acceleration, self.air_deceleration,
                self.knockback_speed, self.knockback_vertical_speed, self.knockback_duration,
                self.hit_invulnerability, self.spike_horizontal_speed,
                self.spike_vertical_speed)):
            raise ValueError("Movement and hit settings must be finite and nonnegative")
        if (not math.isfinite(self.crouch_height) or not 0 < self.crouch_height < self.height
                or not math.isfinite(self.stance_duration) or self.stance_duration <= 0):
            raise ValueError("Crouch height must be below standing height; stance duration positive")

    @property
    def gravity(self):
        return 2 * self.jump_height / self.time_to_apex ** 2

    @property
    def jump_speed(self):
        return 2 * self.jump_height / self.time_to_apex


@dataclass(frozen=True)
class StaticBox:
    name: str
    lo: tuple[float, float, float]
    hi: tuple[float, float, float]
    color: str = "#7cb85a"
    drop_through: bool = False  # one-way top; floors/walls remain solid by default


class PlatformerController:
    EPS = 1e-9

    def __init__(self, boxes, spawn=(0, 0, 3), settings=None, hazards=()):
        self.settings = settings or MovementSettings()
        self.boxes = tuple(boxes)
        self.spawn = np.array(spawn, dtype=float)
        self.pos = self.spawn.copy()
        self.velocity = np.zeros(3)
        self.move_direction = np.zeros(2)
        self.grounded = False
        self._accumulator = 0.0
        self.jump_active = False
        self._jump_down = False
        self._jump_pending = False
        self.respawn_count = 0
        self.hazards = tuple(hazards)
        self.simulation_time = 0.0
        self.hit_count = 0
        self.invulnerability_left = 0.0
        self.last_hit = None
        self.knockback_left = 0.0
        self.rope = None
        self.released_rope = None
        self.climb_input = 0.0
        self.crouch_held = False
        self.body_height = self.settings.height
        self._drop_pending = False
        self.drop_platform = None
        self.events = []
        self.spike_contacts = set()
        self.static_spike_contacts = set()
        self.checkpoint_index = -1
        self.rope_regrab_left = 0.0
        self.grounded = self._supported()
        init_health(self)

    def bounds(self):
        s = self.settings
        return (self.pos + (-s.half_width, 0, -s.half_width),
                self.pos + (s.half_width, self.body_height, s.half_width))

    @property
    def crouching(self):
        return self.body_height < self.settings.height - self.EPS

    @property
    def crouch_fraction(self):
        s = self.settings
        return (s.height-self.body_height)/(s.height-s.crouch_height)

    def set_crouch_held(self, held):
        self.crouch_held = bool(held)

    def can_stand(self):
        """Only solid ceilings constrain posture; one-way tops allow heads through."""
        s = self.settings
        lo = self.pos + (-s.half_width, 0, -s.half_width)
        hi = self.pos + (s.half_width, s.height, s.half_width)
        return not any(not b.drop_through and self._overlaps(lo, hi, b, (0, 1, 2)) for b in self.boxes)

    def _update_posture(self, dt):
        s = self.settings
        wants_crouch = (self.drop_platform is not None
                        or (self._drop_pending and self._jump_pending and self.grounded)
                        or (self.crouch_held and (self.grounded or self.crouching)))
        if self.crouching and not self.can_stand():
            wants_crouch = True
        target = s.crouch_height if wants_crouch else s.height
        if target>self.body_height and not self.can_stand():target=self.body_height
        amount = (s.height-s.crouch_height)*dt/s.stance_duration
        self.body_height += max(-amount, min(amount, target-self.body_height))

    def _overlaps(self, lo, hi, box, axes):
        return all(hi[a] > box.lo[a] + self.EPS and
                   lo[a] < box.hi[a] - self.EPS for a in axes)

    def supports(self):
        lo, hi = self.bounds()
        return tuple(b for b in self.boxes if b is not self.drop_platform
                     and abs(lo[1]-b.hi[1]) <= self.EPS and self._overlaps(lo, hi, b, (0, 2)))

    def _supported(self):
        return bool(self.supports())

    def set_jump_held(self, held):
        """Sample button transitions, including frames with no physics step.

        Airborne presses are discarded, never buffered until landing. A held
        button stays latched across respawn until released.
        """
        if (held and not self._jump_down and self.knockback_left <= self.EPS
                and (self.grounded or self.rope is not None)):
            self._jump_pending = True
            # Sample Ctrl at the new press, including frames without a tick.
            self._drop_pending = self.crouch_held and self.rope is None
        self._jump_down = bool(held)

    def respawn(self):
        reset_health(self)
        self.jump_active = False
        self.pos[:] = self.spawn
        self.velocity[:] = 0
        self.grounded = False
        self._jump_pending = False
        self._accumulator = 0.0
        self.knockback_left = 0.0
        self.invulnerability_left = 0.0
        self.last_hit = None
        self.rope = None
        self.released_rope = None
        self.climb_input = 0.0
        self.crouch_held = False
        self.body_height = self.settings.height
        self._drop_pending = False
        self.drop_platform = None
        self.spike_contacts.clear()
        self.static_spike_contacts.clear()
        self.rope_regrab_left = 0.0
        self.events.append("respawn")
        self.respawn_count += 1

    @property
    def state(self):
        if self.rope is not None:
            return "rope"
        if self.knockback_left > self.EPS:
            return "stunned"
        if self.crouching:
            return "crouching"
        return "grounded" if self.grounded else "airborne"

    def damage(self, origin, name="장애물", *, spike=False):
        if self.invulnerability_left > self.EPS:
            return False
        away = (self.pos - np.asarray(origin))[[0, 2]]
        if np.linalg.norm(away) <= self.EPS:
            away = -self.velocity[[0, 2]]
        if np.linalg.norm(away) <= self.EPS:
            away = -self.move_direction.copy()
        if np.linalg.norm(away) <= self.EPS:
            away = np.array((0.0, 1.0))
        self._apply_hit(away, name, spike=spike)
        return True

    def _apply_hit(self, away, name, *, spike=False):
        s = self.settings
        self.jump_active = False
        take_damage(self)
        self.hit_count += 1
        self.last_hit = name
        self.invulnerability_left = s.hit_invulnerability
        self.knockback_left = s.knockback_duration
        if self.rope is not None:
            self.released_rope=self.rope
            from .config import DEFAULTS
            self.rope_regrab_left=DEFAULTS.rope_regrab_delay
        self.rope = None
        speed = s.spike_horizontal_speed if spike else s.knockback_speed
        length = np.linalg.norm(away)
        self.velocity[[0, 2]] = away / length * speed if length > self.EPS else 0
        self.velocity[1] = s.spike_vertical_speed if spike else s.knockback_vertical_speed
        self.grounded = False
        self._jump_pending = False
        self._drop_pending = False
        self.events.append("hit")

    def _take_hit(self, hazard, before, start_time):
        # Use the side from which contact began, even when a fast obstacle has
        # already crossed to the other side by the end of this physics tick.
        away = (before - hazard.position(start_time))[[0, 2]]
        if np.linalg.norm(away) <= self.EPS:
            away = -self.velocity[[0, 2]]
        if np.linalg.norm(away) <= self.EPS:
            away = -self.move_direction.copy()
        if np.linalg.norm(away) <= self.EPS:
            away = np.array((0.0, 1.0))
        from .hazards import PulseSpike
        boost = (isinstance(hazard, PulseSpike) and hazard.axis==1 and self.jump_active
                 and not self.grounded and self.velocity[1] > self.EPS
                 and hazard.hits(before, self.pos,
                     (2*self.settings.half_width, self.body_height, 2*self.settings.half_width),
                     start_time, self.simulation_time, rising_only=True))
        if getattr(hazard,"contact_boost",False):
            boost=True
            away=np.asarray(hazard.launch_direction)[[0,2]]
        elif boost:
            away = self.velocity[[0, 2]].copy()
        vertical,grounded=self.velocity[1],self.grounded
        self._apply_hit(away, hazard.name, spike=boost)
        if isinstance(hazard,PulseSpike) and hazard.axis==1 and not boost:
            self.velocity[1]=vertical;self.grounded=grounded
        if getattr(hazard,"contact_boost",False):
            self.velocity[[0,2]]=away/np.linalg.norm(away)*hazard.boost_horizontal
            self.velocity[1]=hazard.boost_vertical
        # The next fixed steps resolve both impulse axes against terrain.

    def _move_axis(self, axis, distance):
        if distance == 0:
            return False
        lo, hi = self.bounds()
        other = tuple(a for a in range(3) if a != axis)
        allowed = distance
        hit = False
        for box in self.boxes:
            if box is self.drop_platform:
                continue
            if box.drop_through:
                # One-way surfaces only catch feet crossing their top from
                # above. Rising, side entry and falling back from an incomplete
                # jump must never hit the underside or snap onto the top.
                if axis != 1 or distance >= 0 or lo[1] < box.hi[1]-self.EPS:
                    continue
            if not self._overlaps(lo, hi, box, other):
                continue
            if distance > 0 and hi[axis] <= box.lo[axis] + self.EPS:
                gap = max(0.0, box.lo[axis] - hi[axis])
                if gap <= allowed:
                    allowed, hit = gap, True
            elif distance < 0 and lo[axis] >= box.hi[axis] - self.EPS:
                gap = min(0.0, box.hi[axis] - lo[axis])
                if gap >= allowed:
                    allowed, hit = gap, True
        self.pos[axis] += allowed
        if hit:
            self.velocity[axis] = 0
        return hit

    def advance(self, dt, move=(0, 0)):
        """Consume elapsed seconds without dropping slow frames. move is (x,z)."""
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("dt must be finite and nonnegative")
        direction = np.array(move, dtype=float)
        length = float(np.linalg.norm(direction))
        if length > 1:
            direction /= length
        self.move_direction=direction.copy()
        self._accumulator += dt
        step = self.settings.fixed_dt
        while self._accumulator + self.EPS >= step:
            self._accumulator = max(0, self._accumulator - step)
            update_health(self,step)
            before = self.pos.copy()
            self.rope_regrab_left=max(0,self.rope_regrab_left-step)
            start_time = self.simulation_time
            self._step(step, direction)
            self.simulation_time += step
            self.invulnerability_left = max(0, self.invulnerability_left - step)
            s = self.settings
            from .hazards import PulseSpike
            contacts=set()
            for index,hazard in enumerate(self.hazards):
                touching=hazard.hits(before,self.pos,(2*s.half_width,self.body_height,2*s.half_width),
                                     start_time,self.simulation_time)
                spike=isinstance(hazard,PulseSpike)
                jumping_rise=(spike and self.jump_active and not self.grounded
                    and self.velocity[1]>self.EPS and hazard.hits(before,self.pos,
                        (2*s.half_width,self.body_height,2*s.half_width),
                        start_time,self.simulation_time,rising_only=True))
                if not touching and not jumping_rise:continue
                if spike:contacts.add(index)
                if self.invulnerability_left<=self.EPS and (not spike or index not in self.spike_contacts):
                    self._take_hit(hazard,before,start_time)
            self.spike_contacts=contacts
            if self.pos[1] < self.settings.fall_reset_y:
                self.respawn()
                break

    def _step(self, dt, direction):
        s = self.settings
        rope_jump = False
        if self.rope is not None:
            if self._jump_pending:
                from .config import DEFAULTS
                self.rope_regrab_left=DEFAULTS.rope_regrab_delay
                self.released_rope=self.rope
                self.rope = None
                self.velocity[1] = s.jump_speed
                self._jump_pending = False
                self._drop_pending = False
                rope_jump = True
                self.jump_active = True
                self.events.append("jump")
            else:
                from .config import DEFAULTS
                delta = max(-1, min(1, self.climb_input)) * DEFAULTS.rope_speed * dt
                y = np.clip(self.pos[1] + delta, self.rope.bottom, self.rope.top)
                self._move_axis(1, y - self.pos[1])
                self.velocity[:] = 0
                self.grounded = False
                return
        was_grounded = self.grounded
        self.grounded = self.velocity[1] <= 0 and self._supported()
        self._update_posture(dt)
        knocked_back = self.knockback_left > self.EPS
        if knocked_back:
            # Briefly retain the hit impulse; normal input must not immediately
            # overwrite it, especially while grounded. Wall clipping still wins.
            self.knockback_left = max(0, self.knockback_left - dt)
        else:
            target = direction * s.move_speed
            active = np.linalg.norm(direction) > self.EPS
            rate = ((s.ground_acceleration if active else s.ground_deceleration)
                    if self.grounded else
                    (s.air_acceleration if active else s.air_deceleration))
            delta = target - self.velocity[[0, 2]]
            length = float(np.linalg.norm(delta))
            if length > 0:
                self.velocity[[0, 2]] += delta * min(1, rate * dt / length)
        if self._jump_pending and self.grounded and not knocked_back:
            if self._drop_pending:
                supports = self.supports()
                # A solid co-support (e.g. the floor) always wins. Only one
                # actual supporting collider is ignored, never all platforms.
                if len(supports) == 1 and supports[0].drop_through and self.drop_platform is None:
                    self.drop_platform = supports[0]
                    self.velocity[1] = 0
                    self.grounded = False
                    self.events.append("drop")
            elif self.can_stand():
                self.body_height = s.height
                self.velocity[1] = s.jump_speed
                self.grounded = False
                self.jump_active = True
                self.events.append("jump")
        self._jump_pending = False
        self._drop_pending = False

        self._move_axis(0, self.velocity[0] * dt)
        self._move_axis(2, self.velocity[2] * dt)
        dy, self.velocity[1] = vertical_step(self.velocity[1], dt, s)
        hit = self._move_axis(1, dy)
        self.grounded = bool(hit and dy < 0)
        if self.grounded:
            self.released_rope=None
            self.jump_active=False
        if self.drop_platform is not None:
            lo, hi = self.bounds()
            if (hi[1] < self.drop_platform.lo[1]-self.EPS or self.grounded
                    or not self._overlaps(lo, hi, self.drop_platform, (0, 2))):
                self.drop_platform = None
        if self.grounded and not was_grounded and not rope_jump:
            self.events.append("land")
        # Side and ceiling hits never mark the character as grounded.


def vertical_step(velocity, dt, settings):
    """Integrate exactly across the apex and terminal-speed boundary."""
    s = settings
    rise_time = min(dt, max(0.0, velocity / s.gravity))
    displacement = velocity * rise_time - .5 * s.gravity * rise_time ** 2
    velocity -= s.gravity * rise_time
    remaining = dt - rise_time
    if remaining > 0:
        velocity = max(-s.max_fall_speed, velocity)
        gravity = s.gravity * s.fall_gravity_multiplier
        accelerating = min(remaining, max(0, (velocity + s.max_fall_speed) / gravity))
        displacement += velocity * accelerating - .5 * gravity * accelerating ** 2
        velocity -= gravity * accelerating
        displacement += velocity * (remaining - accelerating)
    return displacement, velocity
