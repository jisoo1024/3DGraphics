"""Fixed-step regressions for acceleration and controllable spike launches."""
from dataclasses import replace
import math
import unittest

import numpy as np

from .controller import MovementSettings, PlatformerController, StaticBox
from .hazards import PulseSpike
from .stages import jump_metrics


FLOOR = StaticBox('floor', (-30, -1, -30), (30, 0, 30))
SPIKE = PulseSpike('pulse', (0, 0, 0), phase=.9,contact_boost=True,launch_direction=(1,0,0),boost_horizontal=MovementSettings().spike_horizontal_speed,boost_vertical=MovementSettings().spike_vertical_speed)


class MomentumTests(unittest.TestCase):
    def player(self, spawn=(.2, 0, 0), boxes=(FLOOR,), settings=None):
        direction=(float(np.sign(spawn[0])),0,0) if spawn[0] else (0,0,1)
        return PlatformerController(boxes, spawn, settings, hazards=(replace(SPIKE,launch_direction=direction),))

    def test_ground_accelerates_stops_and_reverses_without_sliding(self):
        p = PlatformerController((FLOOR,), (0, 0, 0))
        p.advance(p.settings.fixed_dt, (1, 0))
        self.assertAlmostEqual(p.velocity[0], .5)
        p.advance(.15, (1, 0))
        self.assertEqual(p.velocity[0], p.settings.move_speed)
        p.advance(.1, (-1, 0))
        self.assertLess(p.velocity[0], 0)
        p.advance(.1)
        self.assertEqual(p.velocity[0], 0)

    def test_ground_and_falling_pulse_contact_replace_both_velocities(self):
        for y, vertical in ((0, 0), (.3, 3), (.3, -10)):
            for x in (-.2, .2):
                with self.subTest(y=y, vertical=vertical, x=x):
                    p = self.player((x, y, 0))
                    p.velocity[1] = vertical
                    p.advance(p.settings.fixed_dt)
                    self.assertEqual(p.hit_count, 1)
                    self.assertEqual(p.velocity[1], p.settings.spike_vertical_speed)
                    self.assertAlmostEqual(p.velocity[0], np.sign(x)*p.settings.spike_horizontal_speed)
                    self.assertFalse(p.grounded)

    def test_exact_centre_fallback_is_finite_and_repeatable(self):
        a, b = self.player((0, 0, 0)), self.player((0, 0, 0))
        for p in (a, b):
            p.advance(p.settings.fixed_dt)
            np.testing.assert_allclose(p.velocity, (0, p.settings.spike_vertical_speed,
                                                   p.settings.spike_horizontal_speed))
        np.testing.assert_array_equal(a.velocity, b.velocity)
        p = self.player((0, 0, 0))
        p.velocity[0] = 2
        p.hazards=()
        p.damage(p.pos.copy())
        self.assertLess(p.velocity[0], 0)  # centred contact opposes incoming velocity

    def test_stun_ignores_input_and_jump_then_air_steering_is_bounded(self):
        p = self.player()
        p.advance(p.settings.fixed_dt)
        p.set_jump_held(True)
        speed = p.velocity[0]
        elapsed = math.ceil(p.settings.knockback_duration/p.settings.fixed_dt)*p.settings.fixed_dt
        p.advance(elapsed, (-1, 0))
        self.assertAlmostEqual(p.velocity[0], speed)
        self.assertAlmostEqual(p.pos[1], p.settings.spike_vertical_speed*elapsed-.5*p.settings.gravity*elapsed**2)
        self.assertEqual(p.knockback_left, 0)
        before = p.velocity.copy()
        p.advance(p.settings.fixed_dt, (-1, 0))
        self.assertAlmostEqual(p.velocity[0], before[0]-p.settings.air_acceleration*p.settings.fixed_dt)
        self.assertGreater(p.velocity[0], 0)
        self.assertAlmostEqual(p.velocity[1], before[1]-p.settings.gravity*p.settings.fixed_dt)

    def test_released_air_input_preserves_overspeed_after_stun(self):
        p = self.player()
        p.advance(p.settings.fixed_dt)
        p.advance(.5)
        self.assertFalse(p.grounded)
        self.assertGreater(p.velocity[0], p.settings.spike_horizontal_speed-.2)
        self.assertGreater(p.pos[0], .2+p.settings.spike_horizontal_speed*.5-.1)

    def test_immunity_recontact_does_not_reset_either_velocity_or_stun(self):
        # Stay inside a wide pulse while it remains active.
        pulse = replace(SPIKE, size=(30, 20, 30), holding=2, period=5)
        p = PlatformerController((FLOOR,), (.2, 0, 0), hazards=(pulse, pulse))
        p.advance(p.settings.fixed_dt)
        initial = p.velocity.copy()
        p.advance(.1, (-1, 0))
        self.assertEqual(p.hit_count, 1)
        self.assertAlmostEqual(p.velocity[0], initial[0])
        self.assertAlmostEqual(p.velocity[1], initial[1]-p.settings.gravity*.1)
        self.assertAlmostEqual(p.knockback_left, .08)
        before = p.velocity.copy()
        self.assertFalse(p.damage((-1, 0, 0), spike=True))
        np.testing.assert_array_equal(p.velocity, before)
        p.advance(.91)
        self.assertEqual(p.hit_count, 1)  # continuous spike contact never rearms from immunity alone

    def test_spike_launch_clips_wall_and_ceiling_and_lands_normally(self):
        wall = StaticBox('wall', (.8, 0, -2), (.81, 10, 2))
        roof = StaticBox('roof', (-2, 2, -2), (2, 2.01, 2))
        p = self.player(boxes=(FLOOR, wall, roof))
        p.advance(.18)
        self.assertAlmostEqual(p.pos[0], .8-p.settings.half_width)
        self.assertEqual(p.velocity[0], 0)
        self.assertLessEqual(p.pos[1]+p.settings.height, 2)
        self.assertLessEqual(p.velocity[1], 0)
        p.hazards = ()
        p.advance(.5)
        self.assertTrue(p.grounded)
        self.assertEqual(p.pos[1], 0)

    def test_zero_stun_still_applies_impulse(self):
        p = self.player(settings=MovementSettings(knockback_duration=0))
        p.advance(p.settings.fixed_dt)
        self.assertEqual(p.velocity[0], p.settings.spike_horizontal_speed)
        self.assertEqual(p.velocity[1], p.settings.spike_vertical_speed)

    def test_spike_jump_lands_on_platform_beyond_normal_jump_reach(self):
        start = StaticBox('start', (-1, -1, -2), (1, 0, 2))
        distant = StaticBox('distant', (1, 1.05, -2), (3, 1.25, 2),drop_through=True)
        normal = PlatformerController((start, distant), (.2, 0, 0))
        normal.set_jump_held(True)
        p = self.player(boxes=(start, distant))
        p.advance(p.settings.fixed_dt)
        p.hazards = ()
        for _ in range(180):
            p.advance(p.settings.fixed_dt)
            normal.advance(normal.settings.fixed_dt, (1, 0))
            if p.grounded:
                break
        self.assertTrue(p.grounded)
        self.assertGreater(p.pos[0], distant.lo[0]-p.settings.half_width)
        self.assertLess(normal.pos[1], distant.hi[1])
        self.assertEqual(p.pos[1],distant.hi[1])

    def test_jump_metrics_match_rest_start_and_distinguish_running_takeoff(self):
        s = MovementSettings()
        metrics = jump_metrics((0, 0, 0), (4, 0, 0), s)
        p = PlatformerController((FLOOR,), (0, 0, 0), s)
        p.set_jump_held(True)
        p.advance(metrics['flight_time'], (1, 0))
        self.assertLess(abs(metrics['reach']-p.pos[0]), s.move_speed*s.fixed_dt)
        running = jump_metrics((0, 0, 0), (4, 0, 0), s, initial_speed=s.move_speed)
        self.assertGreater(running['reach'], metrics['reach'])
        self.assertEqual(jump_metrics((0, 0, 0), (1, 3, 0))['edge_to_overlap_margin'], -float('inf'))

    def test_new_tuning_values_reject_negative_and_nonfinite_values(self):
        for name in ('ground_acceleration', 'ground_deceleration', 'air_acceleration',
                     'air_deceleration', 'spike_horizontal_speed', 'spike_vertical_speed',
                     'knockback_duration', 'hit_invulnerability'):
            for value in (-1, float('nan'), float('inf')):
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    MovementSettings(**{name:value})
