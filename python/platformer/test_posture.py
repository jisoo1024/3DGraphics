"""Behavioural coverage for modifier priority, headroom and per-support drops."""
from dataclasses import replace
import unittest
from unittest.mock import Mock

import numpy as np
import pygame

from .controller import MovementSettings, PlatformerController, StaticBox
from .input import MovementInput
from .platform_asset import course_colliders, tiled_placements
from .resources import Resources
from .save import defaults
from .stages import Rope, Stage, STAGES
from .visuals import PlayerVisual
from .world import StageWorld, Banana


DT = 1/120
FLOOR = StaticBox('floor', (-10, -1, -10), (10, 0, 10))
UPPER = StaticBox('upper', (-2, 3.76, -2), (2, 4, 2), drop_through=True)
LOWER = StaticBox('lower', (-2, 1.76, -2), (2, 2, 2), drop_through=True)
GOAL = StaticBox('goal', (8, 0, 8), (9, 1, 9))


def world(**overrides):
    return StageWorld(replace(Stage('test', (0, 0, 0), (FLOOR,), GOAL, ()), **overrides))


def key(inputs, target, code, down=True):
    inputs.handle(pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=code), target)


class RopeAndPostureTests(unittest.TestCase):
    def test_rope_shift_ctrl_both_neither_and_both_ends(self):
        w = world(ropes=(Rope(0, 0, 0, 3),))
        controls = MovementInput()
        key(controls, w, pygame.K_e)
        self.assertIsNotNone(w.player.rope)
        key(controls, w, pygame.K_LSHIFT)
        w.update(.5, climb=controls.climb)
        self.assertAlmostEqual(w.player.pos[1], 1.4)
        key(controls, w, pygame.K_RCTRL)
        before = w.player.pos.copy()
        w.update(.4, climb=controls.climb)
        np.testing.assert_array_equal(w.player.pos, before)
        self.assertFalse(w.player.crouching)
        key(controls, w, pygame.K_LSHIFT, False)
        w.update(.25, climb=controls.climb)
        self.assertAlmostEqual(w.player.pos[1], .7)
        key(controls, w, pygame.K_RCTRL, False)
        w.update(.3, climb=controls.climb)
        self.assertAlmostEqual(w.player.pos[1], .7)
        key(controls, w, pygame.K_RSHIFT)
        w.update(3, climb=controls.climb)
        self.assertEqual(w.player.pos[1], 3)
        key(controls, w, pygame.K_RSHIFT, False)
        key(controls, w, pygame.K_LCTRL)
        w.update(3, climb=controls.climb)
        self.assertEqual(w.player.pos[1], 0)
        self.assertIsNone(w.player.drop_platform)
        self.assertEqual(w.player.body_height, w.player.settings.height)

    def test_rope_ctrl_space_is_rope_jump_and_never_drop_or_crouch(self):
        w = world(spawn=(0, 4, 0), boxes=(FLOOR, UPPER), ropes=(Rope(0, 0, 0, 5),))
        controls = MovementInput()
        key(controls, w, pygame.K_e)
        key(controls, w, pygame.K_LCTRL)
        key(controls, w, pygame.K_SPACE)
        w.update(DT, climb=controls.climb)
        self.assertIsNone(w.player.rope)
        self.assertGreater(w.player.velocity[1], 0)
        self.assertIsNone(w.player.drop_platform)
        self.assertFalse(w.player.crouching)

    def test_left_right_modifiers_and_focus_clear_do_not_stick(self):
        w = world()
        controls = MovementInput()
        for code in (pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_RSHIFT):
            key(controls, w, code)
        self.assertEqual(controls.climb, 0)
        key(controls, w, pygame.K_LCTRL, False)
        self.assertTrue(w.player.crouch_held)
        key(controls, w, pygame.K_RCTRL, False)
        self.assertFalse(w.player.crouch_held)
        self.assertEqual(controls.climb, 1)
        controls.clear(w.player)
        self.assertEqual(controls.climb, 0)
        self.assertFalse(w.player._jump_pending)

    def test_crouch_and_stand_preserve_feet_and_can_slide_under_low_roof(self):
        roof = StaticBox('roof', (-1, .85, -2), (1, 1.1, 2))
        p = PlatformerController((FLOOR, roof), (2, 0, 0))
        p.set_crouch_held(True)
        for _ in range(20):
            p.advance(DT)
            self.assertEqual(p.pos[1], 0)
        self.assertAlmostEqual(p.body_height, p.settings.crouch_height)
        p.advance(.35, (-1, 0))
        self.assertLess(p.pos[0], 1)
        p.set_crouch_held(False)
        p.advance(.2)
        self.assertTrue(p.crouching)
        self.assertAlmostEqual(p.body_height, p.settings.crouch_height)
        self.assertLessEqual(p.bounds()[1][1], roof.lo[1])
        p.set_jump_held(True)
        p.advance(DT)
        self.assertEqual(p.velocity[1], 0)
        for _ in range(90):
            p.advance(DT, (-1, 0))
            self.assertEqual(p.pos[1], 0)
            lo, hi = p.bounds()
            self.assertFalse(p._overlaps(lo, hi, roof, (0, 1, 2)))
        self.assertFalse(p.crouching)
        self.assertEqual(p.body_height, p.settings.height)

    def test_midair_ctrl_does_not_start_a_new_crouch_and_normal_jump_is_unchanged(self):
        p = PlatformerController((FLOOR,), (0, 0, 0))
        p.set_jump_held(True)
        p.advance(.1)
        p.set_crouch_held(True)
        p.advance(.4)
        self.assertFalse(p.crouching)
        self.assertAlmostEqual(p.pos[1], p.settings.jump_height)
        self.assertAlmostEqual(p.velocity[1], 0)

    def test_crouch_hitbox_applies_to_banana_sweeps(self):
        for crouch in (False, True):
            w = world()
            w.player.set_crouch_held(crouch)
            w.update(.2)
            w.projectiles = [Banana(np.array((-2., 1.1, 0)), np.array((500., 0, 0)))]
            w.update(DT)
            self.assertEqual(w.player.hit_count, 0 if crouch else 1)

    def test_crouch_grab_rope_requires_standing_headroom(self):
        roof = StaticBox('roof', (-1, .9, -1), (1, 1.1, 1))
        w = world(spawn=(2, 0, 0), boxes=(FLOOR, roof), ropes=(Rope(0, 0, 0, 3),))
        p = w.player
        p.set_crouch_held(True)
        w.update(.2)
        w.update(.4, (-1, 0))
        self.assertTrue(p.crouching)
        self.assertFalse(w.grab_rope())
        self.assertTrue(p.crouching)


class DropTests(unittest.TestCase):
    def player(self, settings=None, boxes=(FLOOR, LOWER, UPPER)):
        return PlatformerController(boxes, (0, 4, 0), settings)

    def start_drop(self, p):
        p.set_crouch_held(True)
        p.set_jump_held(True)
        p.advance(DT)

    def test_drop_one_layer_hold_does_not_repeat_then_new_press_drops_again(self):
        p = self.player()
        self.start_drop(p)
        self.assertIs(p.drop_platform, UPPER)
        self.assertLess(p.velocity[1], 0)
        self.assertNotIn('jump', p.events)
        for _ in range(150):
            p.set_jump_held(True)
            p.advance(DT)
        self.assertTrue(p.grounded)
        self.assertEqual(p.pos[1], 2)
        self.assertIsNone(p.drop_platform)
        p.set_jump_held(False)
        p.set_jump_held(True)
        p.advance(1)
        self.assertEqual(p.pos[1], 0)
        self.assertTrue(p.grounded)
        self.assertIsNone(p.drop_platform)
        p.set_jump_held(False)
        p.set_jump_held(True)
        p.advance(.5)
        self.assertEqual(p.pos[1], 0)  # solid floor cannot be dropped or jumped through
        self.assertEqual(p.events.count('drop'), 2)

    def test_collision_restores_only_after_entire_head_is_below_source(self):
        p = self.player(MovementSettings(time_to_apex=2))
        self.start_drop(p)
        p.advance(.8)
        self.assertIs(p.drop_platform, UPPER)  # no arbitrary 0.2s/0.5s timer
        self.assertGreater(p.bounds()[1][1], UPPER.lo[1])
        previous = p.pos[1]
        for _ in range(200):
            source = p.drop_platform
            p.advance(DT)
            self.assertLessEqual(p.pos[1], previous)
            previous = p.pos[1]
            if source is not None and p.drop_platform is None:
                self.assertLess(p.bounds()[1][1], source.lo[1])
                break
        self.assertIsNone(p.drop_platform)
        p.advance(1)
        self.assertEqual(p.pos[1], 2)

    def test_release_ctrl_inside_platform_cannot_grow_back_into_underside(self):
        p = self.player()
        self.start_drop(p)
        p.advance(.14)
        p.set_crouch_held(False)
        for _ in range(120):
            ignored = p.drop_platform
            p.advance(DT)
            if ignored is not None and p.drop_platform is None:
                self.assertLess(p.bounds()[1][1], UPPER.lo[1])
            self.assertLess(p.pos[1], UPPER.hi[1])
        self.assertTrue(p.grounded)
        self.assertEqual(p.pos[1], 2)
        self.assertFalse(p.crouching)

    def test_other_walls_and_platforms_stay_solid_during_drop(self):
        wall = StaticBox('wall', (.6, 0, -3), (.7, 6, 3))
        p = self.player(boxes=(FLOOR, LOWER, UPPER, wall))
        self.start_drop(p)
        p.advance(.3, (1, 0))
        self.assertAlmostEqual(p.pos[0], .6-p.settings.half_width)
        self.assertEqual(p.velocity[0], 0)
        self.assertLess(p.pos[1], 4)
        p.advance(.6)
        self.assertEqual(p.pos[1], 2)

    def test_solid_co_support_blocks_drop_and_respawn_cleans_ignored_collider(self):
        solid = replace(UPPER, name='solid', drop_through=False)
        p = self.player(boxes=(FLOOR, UPPER, solid))
        self.start_drop(p)
        p.advance(.3)
        self.assertEqual(p.pos[1], 4)
        self.assertIsNone(p.drop_platform)
        p = self.player()
        self.start_drop(p)
        p.respawn()
        self.assertIsNone(p.drop_platform)
        self.assertFalse(p.crouching)
        self.assertFalse(p._drop_pending)

    def test_ctrl_must_be_down_at_new_space_press_including_no_tick_frames(self):
        p = self.player()
        p.set_crouch_held(True)
        p.set_jump_held(True)
        p.advance(.001)
        p.set_jump_held(False)
        p.set_crouch_held(False)  # the sampled combo still initiates a safe drop
        p.advance(.01)
        self.assertIs(p.drop_platform, UPPER)
        p = self.player()
        p.set_jump_held(True)
        p.advance(.001)
        p.set_crouch_held(True)
        p.advance(.01)
        self.assertIsNone(p.drop_platform)
        self.assertGreater(p.velocity[1], 0)

    def test_live_lowest_steps_fully_clear_before_floor_collision_is_restored(self):
        for stage in STAGES:
            source = stage.boxes[1]
            spawn = ((source.lo[0]+source.hi[0])/2, source.hi[1], (source.lo[2]+source.hi[2])/2)
            p = PlatformerController(course_colliders(stage.boxes), spawn)
            p.set_crouch_held(True)
            p.set_jump_held(True)
            p.set_crouch_held(False)
            p.advance(1)
            self.assertEqual(p.pos[1], 0)
            self.assertTrue(p.grounded)
            self.assertIsNone(p.drop_platform)
            # After restoring the one-way top, standing through its underside
            # is allowed; it is no longer a solid low ceiling.
            self.assertTrue(p.can_stand())
            self.assertFalse(p.crouching)

    def test_exiting_sideways_also_restores_source_without_a_permanent_ghost(self):
        source = STAGES[0].boxes[1]
        p = PlatformerController((STAGES[0].boxes[0], source), (0, source.hi[1], 0))
        self.start_drop(p)
        p.advance(.3, (1, 0))
        p.set_crouch_held(False)
        p.advance(.3, (1, 0))
        self.assertIsNone(p.drop_platform)
        self.assertFalse(p.crouching)
        self.assertEqual(p.pos[1], 0)

    def test_falling_does_not_buffer_a_drop_until_landing_and_render_rates_match(self):
        players = [self.player(), self.player()]
        for p in players:
            p.set_crouch_held(True)
            p.set_jump_held(True)
        for _ in range(120):
            players[0].advance(DT)
        for _ in range(30):
            players[1].advance(1/30)
        np.testing.assert_allclose(players[0].pos, players[1].pos)
        np.testing.assert_allclose(players[0].velocity, players[1].velocity)
        p = self.player()
        self.start_drop(p)
        p.set_jump_held(False)
        p.set_jump_held(True)  # new airborne press is discarded
        p.advance(1)
        self.assertEqual(p.pos[1], 2)


class ModelAndFloorTests(unittest.TestCase):
    def test_original_joints_animate_and_mesh_feet_and_height_match_transition(self):
        p = PlatformerController((FLOOR,), (0, 0, 0))
        art = PlayerVisual(Resources(Mock()), p.settings)
        rest = np.array(art.body.node_world())
        p.set_crouch_held(True)
        for down in (True, False):
            p.set_crouch_held(down)
            for _ in range(18):
                p.advance(DT)
                art.sync(p, DT, defaults())
                if p.crouching:
                    self.assertEqual(art.body.state, 'Crouch')
                    self.assertGreater(np.max(abs(np.array(art.body.node_world())-rest)), .001)
                    low, high = art.body.animated_bounds()
                    self.assertAlmostEqual(low[1]*art.body.fit[1], 0, places=6)
                    self.assertAlmostEqual(high[1]*art.body.fit[1], p.body_height, places=6)
                self.assertEqual(p.pos[1], 0)
        self.assertFalse(p.crouching)
        self.assertEqual(art.body.fit[1], 1)

    def test_floor_tiles_share_actual_model_and_cover_exact_bounds_without_overlap(self):
        resources = Resources(Mock())
        for stage in STAGES:
            floor = stage.boxes[0]
            tiles = resources.precision_platform(floor)
            art, _ = resources.precision_platform(stage.boxes[1])
            self.assertGreater(len(tiles), 2)
            cap = tiles[-1]
            np.testing.assert_allclose(cap.aabb()[0][[0, 2]], np.array(floor.lo)[[0, 2]])
            np.testing.assert_allclose(cap.aabb()[1], floor.hi)
            bounds = []
            for tile in tiles[:-1]:
                self.assertIs(tile.model, art.model)
                lo, hi = tile.aabb()
                self.assertAlmostEqual(hi[1], floor.hi[1]-.04)
                bounds.append((lo, hi))
            area = sum(np.prod((hi-lo)[[0, 2]]) for lo, hi in bounds)
            self.assertAlmostEqual(area, np.prod((np.array(floor.hi)-floor.lo)[[0, 2]]), places=5)
            for i, (lo, hi) in enumerate(bounds):
                self.assertTrue(np.all(lo[[0, 2]] >= np.array(floor.lo)[[0, 2]]-1e-6))
                self.assertTrue(np.all(hi[[0, 2]] <= np.array(floor.hi)[[0, 2]]+1e-6))
                for low, high in bounds[i+1:]:
                    overlap = np.minimum(hi, high)-np.maximum(lo, low)
                    self.assertFalse(np.all(overlap[[0, 2]] > 1e-6))

    def test_tile_placement_honours_off_centre_pivot(self):
        bounds = (np.array((2, -3, 5)), np.array((4, -2, 6)))
        tiles = tiled_placements(FLOOR, bounds)
        boxes = [(origin+bounds[0]*fit, origin+bounds[1]*fit) for fit, origin in tiles]
        np.testing.assert_allclose(np.min([b[0] for b in boxes], 0)[[0, 2]], np.array(FLOOR.lo)[[0, 2]])
        np.testing.assert_allclose(np.max([b[1] for b in boxes], 0)[[0, 2]], np.array(FLOOR.hi)[[0, 2]])
        self.assertTrue(all(abs(hi[1]+.04) < 1e-8 for _, hi in boxes))

    def test_floor_batch_keeps_every_original_triangle_material_and_tile_placement(self):
        resources = Resources(Mock())
        pieces = resources.precision_platform(STAGES[0].boxes[0])
        batch, cap = resources.batch_floor(pieces)
        source = pieces[0].model
        self.assertIs(batch.model.source_model, source)
        self.assertIs(batch.model.materials, source.materials)
        self.assertIs(cap, pieces[-1])
        count = lambda model: sum(len(p.indices) for mesh in model.meshes for p in mesh)
        self.assertEqual(count(batch.model), count(source)*(len(pieces)-1))
        lows, highs = zip(*(p.aabb() for p in pieces[:-1]))
        np.testing.assert_allclose(batch.aabb(), (np.min(lows, axis=0), np.max(highs, axis=0)), atol=1e-6)
        again, _ = resources.batch_floor(resources.precision_platform(STAGES[1].boxes[0]))
        self.assertIs(again.model, batch.model)

    def test_floor_collision_is_single_solid_and_walking_across_visual_seams_never_falls(self):
        for stage in STAGES:
            boxes = course_colliders(stage.boxes)
            self.assertFalse(boxes[0].drop_through)
            self.assertTrue(all(b.drop_through for b in boxes[1:]))
            self.assertEqual(len(boxes), len(stage.boxes))
            p = PlatformerController(boxes, (-6.5, 0, 4))
            for _ in range(360):
                p.advance(DT, (1, 0))
                self.assertTrue(p.grounded)
                self.assertEqual(p.pos[1], 0)
                if p.pos[0] > 6.5:
                    break
            self.assertGreater(p.pos[0], 6.5)
