"""Jump-through tops share the existing drop-through eligibility flag."""
import unittest
import numpy as np

from .controller import MovementSettings, PlatformerController, StaticBox


FLOOR = StaticBox('floor', (-10, -1, -10), (10, 0, 10))
LOW = StaticBox('low platform', (-2, .76, -2), (2, 1, 2), drop_through=True)
DT = 1/120


class OneWayTests(unittest.TestCase):
    def test_jump_from_under_platform_keeps_full_apex_then_lands_on_top(self):
        p = PlatformerController((FLOOR, LOW), (0, 0, 0))
        self.assertTrue(p.can_stand())  # head starts above the low platform
        p.set_jump_held(True)
        p.advance(p.settings.time_to_apex)
        self.assertAlmostEqual(p.pos[1], p.settings.jump_height)
        self.assertAlmostEqual(p.velocity[1], 0)
        self.assertFalse(p.grounded)
        p.advance(.5)
        self.assertTrue(p.grounded)
        self.assertEqual(p.pos[1], LOW.hi[1])

    def test_jump_too_low_to_clear_top_falls_back_without_snapping(self):
        platform = StaticBox('high', (-2, 2.76, -2), (2, 3, 2), drop_through=True)
        p = PlatformerController((FLOOR, platform), (0, 0, 0))
        p.set_jump_held(True)
        for _ in range(150):
            p.advance(DT)
            self.assertLessEqual(p.pos[1], p.settings.jump_height+1e-8)
        self.assertTrue(p.grounded)
        self.assertEqual(p.pos[1], 0)

    def test_falling_from_below_top_does_not_catch_even_when_head_overlaps(self):
        p = PlatformerController((FLOOR, LOW), (0, .5, 0))
        p.velocity[1] = -1
        p.advance(.5)
        self.assertEqual(p.pos[1], 0)
        self.assertTrue(p.grounded)

    def test_side_of_one_way_platform_does_not_block_air_movement(self):
        p = PlatformerController((FLOOR, LOW), (-3, .4, 0))
        p.velocity[:] = (4.5, 1, 0)
        p.advance(.4, (1, 0))
        self.assertGreater(p.pos[0], -2+p.settings.half_width)

    def test_stacked_tops_catch_the_highest_surface_feet_cleared(self):
        low = StaticBox('lower', (-2, 0, -2), (2, .2, 2), drop_through=True)
        high = StaticBox('upper', (-2, .71, -2), (2, .95, 2), drop_through=True)
        p = PlatformerController((FLOOR, low, high), (0, 0, 0))
        p.set_jump_held(True)
        p.advance(1)
        self.assertEqual(p.pos[1], .95)
        self.assertTrue(p.grounded)

    def test_spike_upward_impulse_also_passes_through_one_way_top(self):
        wide = StaticBox('wide', (-20, .76, -2), (20, 1, 2), drop_through=True)
        p = PlatformerController((FLOOR, wide), (0, 0, 0))
        p.damage((-1, 0, 0), spike=True)
        p.advance(.35)
        apex_time=p.settings.spike_vertical_speed/p.settings.gravity
        height=p.settings.spike_vertical_speed**2/(2*p.settings.gravity)
        self.assertAlmostEqual(p.pos[1], height-.5*p.settings.gravity*p.settings.fall_gravity_multiplier*(.35-apex_time)**2)
        p.advance(.9)
        self.assertTrue(p.grounded)
        self.assertEqual(p.pos[1], 1)

    def test_solid_ceiling_still_stops_jump_and_blocks_standing(self):
        roof = StaticBox('roof', (-2, 2, -2), (2, 2.2, 2))
        p = PlatformerController((FLOOR, LOW, roof), (0, 0, 0))
        p.set_jump_held(True)
        highest = 0
        for _ in range(100):
            p.advance(DT)
            highest = max(highest, p.pos[1])
            self.assertLessEqual(p.bounds()[1][1], roof.lo[1]+1e-8)
        self.assertAlmostEqual(highest, .6)
        self.assertEqual(p.pos[1], 0)

    def test_drop_then_release_stand_and_fresh_jump_back_through_same_platform(self):
        p = PlatformerController((FLOOR, LOW), (0, 1, 0))
        p.set_crouch_held(True);p.set_jump_held(True)
        p.advance(.7)
        self.assertEqual(p.pos[1], 0)
        self.assertIsNone(p.drop_platform)
        p.set_jump_held(False);p.set_crouch_held(False)
        p.advance(.2)
        self.assertFalse(p.crouching)
        p.set_jump_held(True)
        p.advance(1)
        self.assertEqual(p.pos[1], 1)
        self.assertTrue(p.grounded)

    def test_thin_one_way_landing_at_extreme_fall_speed_and_render_rate_consistency(self):
        thin = StaticBox('thin', (-2, .999, -2), (2, 1, 2), drop_through=True)
        p = PlatformerController((FLOOR, thin), (0, 10, 0), MovementSettings(max_fall_speed=10000))
        p.velocity[1] = -10000
        p.advance(DT)
        self.assertEqual(p.pos[1], 1)
        players = [PlatformerController((FLOOR, LOW), (0, 0, 0)) for _ in range(2)]
        for p in players:p.set_jump_held(True)
        players[0].advance(1)
        for _ in range(120):players[1].advance(DT)
        np.testing.assert_allclose(players[0].pos, players[1].pos)
        np.testing.assert_allclose(players[0].velocity, players[1].velocity)
