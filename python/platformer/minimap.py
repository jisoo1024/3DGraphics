"""Cached, camera-independent orthographic isometric HUD map (Y is up)."""
import math
from collections.abc import Mapping

import pygame


SELF = (182, 245, 106)
NPC = (207, 173, 255)
OTHER = (255, 100, 100)
PORTAL = (88, 155, 255)
MONKEY = (255, 225, 106)
RADIUS = 3


def iso(point):
    x, y, z = point
    return ((x-z)*math.sqrt(.5), (x+z)/math.sqrt(6)-y*math.sqrt(2/3))


def corners(box):
    return [(x, y, z) for x in (box.lo[0], box.hi[0])
            for y in (box.lo[1], box.hi[1]) for z in (box.lo[2], box.hi[2])]


def map_boxes(stage):
    """The challenge's safety floor hides the route and inflates its bounds."""
    return tuple(b for b in stage.boxes
                 if not b.name.startswith('collision:')
                 and (stage.kind == 'town' or b.name != 'Forest floor'))


class Minimap:
    def __init__(self):
        self.stage = None
        self.size = None
        self.static = None
        self.builds = 0

    def markers(self, world):
        stage = world.stage
        goal = tuple((a+b)/2 for a, b in zip(stage.goal.lo, stage.goal.hi))
        dots = [(goal, PORTAL)] if stage.goal.name == 'Portal' else []
        if stage.kind == 'town':
            from .village import FACILITIES
            dots.extend((f.pos, PORTAL if f.action == 'start' else NPC) for f in FACILITIES)
        dots.extend((m.pos, MONKEY) for m in stage.monkeys)
        players = getattr(world, 'players', ())
        if isinstance(players, Mapping):
            players = players.values()
        dots.extend((p.pos, OTHER) for p in players if p is not world.player)
        dots.append((world.player.pos, SELF))
        return dots

    def project(self, point):
        u, v = iso(point)
        return (round(self.offset[0]+u*self.scale), round(self.offset[1]+v*self.scale))

    def rebuild(self, world, size, background):
        stage = world.stage
        boxes = map_boxes(stage)
        points = [p for b in (*boxes, stage.goal) for p in corners(b)]
        points.append(stage.spawn)
        for x, y, z in stage.route:
            points.extend(((x, y, z), (x, y+3, z)))
        for rope in stage.ropes:
            points.extend(((rope.x, rope.bottom, rope.z),
                           (rope.x, max(rope.top+1.4, rope.anchor_height or rope.top), rope.z)))
        points.extend(p for p, _ in self.markers(world))
        projected = [iso(p) for p in points]
        low = [min(p[i] for p in projected) for i in (0, 1)]
        high = [max(p[i] for p in projected) for i in (0, 1)]
        margin = RADIUS+4
        self.scale = min(max(1, size[i]-1-2*margin)/max(high[i]-low[i], 1e-6) for i in (0, 1))
        self.offset = tuple((size[i]-1)/2-(low[i]+high[i])*self.scale/2 for i in (0, 1))
        self.static = pygame.Surface(size, pygame.SRCALPHA)
        self.static.fill(background)
        # Painter order along the fixed (1, 1, 1) viewing direction.
        faces = []
        for box in boxes:
            vertices = corners(box)
            color = pygame.Color(getattr(box, 'color', '#82936a'))
            for indices, shade in (((4, 5, 7, 6), .68), ((1, 3, 7, 5), .82), ((2, 6, 7, 3), 1.12)):
                face = [vertices[i] for i in indices]
                depth = sum(sum(p) for p in face)/4
                faces.append((depth, face, tuple(min(255, round(c*shade)) for c in color[:3])))
        for _, face, color in sorted(faces, key=lambda f: f[0]):
            pygame.draw.polygon(self.static, color, [self.project(p) for p in face])
        for rope in stage.ropes:
            pygame.draw.line(self.static, (218, 189, 124),
                             self.project((rope.x, rope.bottom, rope.z)),
                             self.project((rope.x, max(rope.top+1.4, rope.anchor_height or rope.top), rope.z)), 1)
        self.stage, self.size, self.background = stage, size, background
        self.builds += 1

    def draw(self, target, rect, world, background=(34, 43, 48)):
        rect = pygame.Rect(rect)
        if rect.width <= 0 or rect.height <= 0:
            return
        if self.stage is not world.stage or self.size != rect.size or self.background != background:
            self.rebuild(world, rect.size, background)
        target.blit(self.static, rect)
        old_clip = target.get_clip()
        target.set_clip(old_clip.clip(rect))
        try:
            for pos, color in self.markers(world):
                x, y = self.project(pos)
                # Keep moving markers visible without moving or zooming the map.
                x = max(RADIUS, min(rect.width-1-RADIUS, x))
                y = max(RADIUS, min(rect.height-1-RADIUS, y))
                pygame.draw.circle(target, color, (rect.x+x, rect.y+y), RADIUS)
        finally:
            target.set_clip(old_clip)
