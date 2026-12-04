"""Replaceable treehouse/bridge/NPC assemblies using existing art and shapes."""
import math
import numpy as np

from .visuals import PlayerVisual
from .village import HOUSES, TREES, FACILITIES
from .portal_visual import portal_instance


class VillageVisual:
    def __init__(self, resources, world):
        self.resources, self.world = resources, world
        self.static, self.residents, self.lights = [], [], []
        self.portals=[]
        kit = resources.forest
        for box in world.stage.boxes:
            if box.name.startswith('collision:'):
                continue
            pieces = resources.precision_platform(box)
            self.static.extend(resources.batch_floor(pieces) if box.name == 'Forest floor' else pieces)
        def box(role, size, color, pos, heading=0):
            instance = resources.instance(role, size, color, pos)
            instance.heading = heading
            self.static.append(instance)
            return instance
        if resources.background:
            for x, y, z, scale, count in TREES:
                self.static.extend(resources.background.assemble((x, y, z), count, scale, decorations=True))
            for x in (-7.5, 7.5):
                self.static.extend(resources.background.assemble((x, -.25, .5), 3, 1.3))
        else:
            box('great_trunk', (4.2, 15, 4.2), '#795c3f', (0, 7.5, -9))
        # Thick roots frame the back of the plaza; the service approach stays open.
        for side in (-1, 1):
            for i in range(3):
                box('root', (5.2-i*.5, .42, .7), '#79563a', (side*(3.2+i*.6), .1, -8+i*1.3), side*.28)
        for house in HOUSES:
            x, y, z = house.pos
            if house.model_role:
                self.static.append(resources.instance(house.model_role, (2.7, 3.2, 2.6), house.color, (x, y+1.6, z)))
                continue
            box('treehouse', (2.7, 2.2, 2), '#946d47', (x, y+1.1, z))
            for side in (-1, 1):
                box('corner_beam', (.16, 2.35, .16), '#59402c', (x+side*1.3, y+1.15, z+1.02))
            for row in range(4):
                box('leaf_roof', (3.4-row*.6, .24, 2.6), house.color, (x, y+2.3+row*.22, z))
            box('door', (.72, 1.5, .06), '#493a30', (x, y+.75, z+1.03))
            if house.id=='salon':
                for stripe in range(7):
                    box('barber_pole',(.18,.16,.18),('#e1e4d5','#bf6667','#7393b9')[stripe%3],(x+1,y+.6+stripe*.16,z+1.18))
            elif house.id=='clinic':
                box('clinic_cross',(.55,.14,.08),'#f0eedc',(x,y+2,z+1.08))
                box('clinic_cross',(.14,.55,.08),'#f0eedc',(x,y+2,z+1.09))
            for side in (-1, 1):
                box('lit_window', (.42, .55, .07), '#c9e8df', (x+side*.9, y+1.3, z+1.04))
                box('window_cross', (.05, .6, .08), '#59402c', (x+side*.9, y+1.3, z+1.06))
        # Non-colliding rope handrails, with a continuous bridge collider beneath.
        for z in (-4.48, -3.12):
            box('bridge_rail', (17, .055, .055), '#d0bc88', (-2, 4.12, z))
            for x in (-10, -7, -4, -1, 2, 5, 6):
                box('rail_post', (.1, .7, .1), '#695139', (x, 3.95, z))
        for rope in world.stage.ropes:
            length = rope.top-rope.bottom+1.4
            if kit:
                parts = kit.rope((rope.x, rope.bottom, rope.z), math.ceil(length))
                parts[-1].fit[1] = length-(math.ceil(length)-1)
                self.static.extend(parts)
            else:
                box('rope', (.1, length, .1), '#c8b178', (rope.x, rope.bottom+length/2, rope.z))
        for facility in FACILITIES:
            x, y, z = facility.pos
            if facility.id == 'challenge':
                if kit:
                    self.portals.append(portal_instance(kit,(x,y,z)))
                continue
            box('sign_post', (.12, 1.7, .12), '#6a4f35', (x+.65, y+.85, z-.3))
            box('signboard', (1.4, .55, .12), facility.color, (x+.65, y+1.5, z-.3))
            if facility.id == 'ranking':
                box('records_board', (1.6, 1.6, .18), '#587681', (x, y+1, z-.7))
                for line in range(4):
                    box('board_lines', (1.05, .055, .05), '#d9dbc0', (x, y+1.48-line*.25, z-.59))
            else:
                native = kit is not None and facility.npc_role == 'Player'
                npc = kit.instance('Player', (x-.45, y, z-.2)) if native else resources.instance(facility.npc_role, (.65, 1.4, .5), facility.color, (x-.45, y+.7, z-.2))
                if native:
                    npc.fit[0] = .8
                    npc.tint = np.array((.8, .95, 1., 1.)) if facility.id == 'rename' else np.array((1., .9, .8, 1.))
                self.residents.append(npc)
                box('wizard_brim', (.85, .09, .7), facility.color, (x-.45, y+1.43, z-.2))
                box('wizard_crown', (.42, .4, .4), facility.color, (x-.45, y+1.67, z-.2))
        for i, (x, y, z) in enumerate(((-3, 2.6, -6), (3, 3.1, -6), (-7, 5.8, -4), (6, 5.8, -4), (-2, 1.7, 2), (2, 1.9, 2))):
            light = resources.instance('fairy_light', (.1, .1, .1), '#d0f6df' if i % 2 else '#d5cbff', (x, y, z))
            self.lights.append((light, np.array((x, y, z))))
        self.static_draw = resources.batch_static(self.static)
        self.player = PlayerVisual(resources, world.player.settings)

    def sync(self, dt, profile):
        drawn = list(self.static_draw)+self.portals
        for npc in self.residents:
            if hasattr(npc, 'update'):
                npc.update(dt)
            drawn.append(npc)
        for i, (light, origin) in enumerate(self.lights):
            light.pos[:] = origin+(0, math.sin(self.world.time*1.3+i)*.12, 0)
            drawn.append(light)
        return drawn+self.player.sync(self.world.player, dt, profile)
