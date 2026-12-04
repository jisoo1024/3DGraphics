"""Headless projection, rendering and cache contracts."""
from dataclasses import replace
from types import SimpleNamespace
import unittest

import pygame

from .minimap import Minimap, iso, corners, map_boxes, SELF, NPC, OTHER, PORTAL, MONKEY
from .stages import STAGES
from .village import VILLAGE, FACILITIES
from .world import StageWorld


class MinimapTests(unittest.TestCase):
    def setUp(self):
        self.map = Minimap()
        self.target = pygame.Surface((320, 240), pygame.SRCALPHA)
        self.rect = pygame.Rect(10, 10, 280, 200)
        self.world = StageWorld(STAGES[0])

    def draw(self):
        self.map.draw(self.target, self.rect, self.world)

    def test_isometric_axes_equal_and_height_goes_up(self):
        import math
        lengths = [math.hypot(*iso(p)) for p in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
        self.assertAlmostEqual(lengths[0], lengths[1])
        self.assertAlmostEqual(lengths[1], lengths[2])
        self.assertLess(iso((0, 1, 0))[1], 0)

    def test_all_stages_fit_box_corners_ropes_and_markers(self):
        for stage in (*STAGES, VILLAGE):
            self.world = StageWorld(stage)
            self.draw()
            stage = self.world.stage
            points = [p for b in (*map_boxes(stage), stage.goal) for p in corners(b)]
            points += [stage.spawn]+[p for p, _ in self.map.markers(self.world)]
            points += [(x, y+dy, z) for x, y, z in stage.route for dy in (0, 3)]
            points += [(r.x, y, r.z) for r in stage.ropes
                       for y in (r.bottom, max(r.top+1.4, r.anchor_height or r.top))]
            for p in points:
                x, y = self.map.project(p)
                self.assertTrue(3 <= x < self.rect.width-3, (stage.name, p, x))
                self.assertTrue(3 <= y < self.rect.height-3, (stage.name, p, y))

    def test_cache_movement_resize_stage_and_fixed_marker_radius(self):
        self.draw()
        static = self.map.static
        scale = self.map.scale
        self.world.player.pos[:] = (1000, 1000, -1000)
        self.draw()
        self.assertIs(static, self.map.static)
        self.assertEqual(scale, self.map.scale)
        x, y = self.rect.right-4, self.rect.top+3
        self.assertEqual(self.target.get_at((x, y))[:3], SELF)
        self.assertEqual(self.target.get_at((x-3, y))[:3], SELF)
        self.rect.size = (140, 100)
        self.draw()
        self.assertEqual(self.map.builds, 2)
        self.world = StageWorld(replace(STAGES[0], name='new stage'))
        self.draw()
        self.assertEqual(self.map.builds, 3)

    def test_marker_sources_and_overlay_order(self):
        self.world = StageWorld(VILLAGE)
        self.assertFalse(hasattr(self.world, 'players'))
        other = SimpleNamespace(pos=(1, 0, 0))
        self.world.players = {'self': self.world.player, 'other': other}
        dots = self.map.markers(self.world)
        self.assertEqual(sum(c == NPC for _, c in dots), sum(f.action != 'start' for f in FACILITIES))
        self.assertEqual(sum(c == OTHER for _, c in dots), 1)
        self.assertEqual(sum(c == PORTAL for _, c in dots), 1+sum(f.action == 'start' for f in FACILITIES))
        self.world = StageWorld(STAGES[0])
        self.assertEqual(sum(c == MONKEY for _, c in self.map.markers(self.world)), len(self.world.stage.monkeys))
        self.draw()
        x, y = self.map.project(self.world.player.pos)
        self.assertEqual(self.target.get_at((self.rect.x+x, self.rect.y+y))[:3], SELF)

    def test_clip_restored_and_outside_region_untouched(self):
        self.target.fill((12, 34, 56))
        clip = pygame.Rect(0, 0, 300, 220)
        self.target.set_clip(clip)
        self.draw()
        self.assertEqual(self.target.get_clip(), clip)
        self.assertEqual(self.target.get_at((0, 0))[:3], (12, 34, 56))

    def test_challenge_safety_floor_does_not_affect_bounds_or_pixels(self):
        self.draw()
        scale = self.map.scale
        pixels = pygame.image.tobytes(self.map.static, 'RGBA')
        stage = self.world.stage
        floor = next(b for b in stage.boxes if b.name == 'Forest floor')
        enormous = replace(floor, lo=(-10000, -10000, -10000), hi=(10000, 0, 10000))
        self.world.stage = replace(stage, boxes=tuple(enormous if b is floor else b for b in stage.boxes))
        self.draw()
        self.assertEqual(scale, self.map.scale)
        self.assertEqual(pixels, pygame.image.tobytes(self.map.static, 'RGBA'))
        self.assertTrue(any(b.name == 'Forest floor' for b in map_boxes(VILLAGE)))

    def test_goal_marker_only_for_portal_and_challenge_facility_is_blue(self):
        for stage in STAGES:
            self.world = StageWorld(stage)
            self.assertEqual(sum(c == PORTAL for _, c in self.map.markers(self.world)),
                             int(stage.goal.name == 'Portal'))
        self.world = StageWorld(VILLAGE)
        dots = self.map.markers(self.world)
        for facility in FACILITIES:
            self.assertIn((facility.pos, PORTAL if facility.action == 'start' else NPC), dots[:-1])

    def test_collision_boxes_ignored_in_town_and_challenge(self):
        for stage in (STAGES[0], VILLAGE):
            self.world = StageWorld(stage)
            self.draw()
            scale, pixels = self.map.scale, pygame.image.tobytes(self.map.static, 'RGBA')
            hidden = replace(stage.boxes[0], name='collision:test',
                             lo=(-10000, -10000, -10000), hi=(10000, 10000, 10000))
            self.world.stage = replace(self.world.stage, boxes=self.world.stage.boxes+(hidden,))
            self.draw()
            self.assertEqual(scale, self.map.scale)
            self.assertEqual(pixels, pygame.image.tobytes(self.map.static, 'RGBA'))
