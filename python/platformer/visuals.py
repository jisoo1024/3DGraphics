"""Replaceable scene art; collision geometry remains owned by StageWorld."""
import math

import numpy as np

from camera import rotate_y, translate, scale
from scene import Instance, srgb_hex_to_linear
from .inventory import CATALOG
from .hazards import PulseSpike
from .character import appearance_bindings
from .portal_visual import portal_instance


class HeldBanana(Instance):
    """Visual prop following the throwing hand, separate from live projectiles."""
    def __init__(self, owner, model, size):
        super().__init__(model)
        self.owner=owner;self.size=size
        hand=owner.metadata['attachment_points']['banana_hand']
        self.joint=next(i for i,n in enumerate(owner.model.nodes) if n['name']==hand['node'])
        self.local=np.array(hand['local_position'])+(0,.18,0)

    def matrix(self):
        turn=np.array([[0,-1,0,0],[1,0,0,0],[0,0,1,0],[0,0,0,1]],float)
        return (self.owner.matrix() @ self.owner.node_world()[self.joint] @
                translate(*self.local) @ turn @ scale(self.size/self.owner.scale))


class PlayerVisual:
    def __init__(self, resources, settings):
        self.resources = resources
        self.height = settings.height
        self.modular = (resources.root/'models/characters/player_base/player_base.glb').exists()
        if self.modular:
            self.body = resources.base_player(settings)
            self.heading = 0.0
            self.was_grounded = True
            self.land_left = 0.0
            return
        self.native=resources.forest is not None
        self.body = (resources.forest.instance('Player') if self.native else
                     resources.instance("character", (0.64, self.height, 0.64), "#ead59a"))
        if self.native:self.body.fit[0]=2*settings.half_width/.8
        self.was_grounded=True
        self.land_left=0.0
        self.face = resources.instance("face", (0.36, 0.13, 0.025), "#2b3d3c")
        self.hat = resources.instance("hat", (0.83, 0.16, 0.83), "#ffffff")
        self.hat_tops = [resources.instance("hat_tip", (0.18, 0.28, 0.18), "#ffffff") for _ in range(3)]
        self.wings = [resources.instance("back", (0.43, 0.75, 0.14), "#ffffff") for _ in range(2)]
        self.heading = 0.0

    def sync(self, player, dt, profile):
        drawn=self._sync_visual(player,dt,profile)
        return [] if player.invulnerability_left>0 and int(player.invulnerability_left*10)%2==0 else drawn

    def _sync_visual(self, player, dt, profile):
        if self.modular:
            return self._sync_base(player, dt, profile)
        height=player.body_height
        speed = np.linalg.norm(player.velocity[[0, 2]])
        if speed > 0.1:
            self.heading = math.atan2(player.velocity[0], player.velocity[2])
        self.body.pos[:] = player.pos if self.native else player.pos + (0, height / 2, 0)
        self.body.heading = self.heading
        equipped = profile["equipped"]
        color = CATALOG[equipped["color"]].color if "color" in equipped else "#ffffff"
        self.body.tint = np.array([*srgb_hex_to_linear(color), 1])
        if self.native:
            bindings=appearance_bindings(profile)
            if bindings!=getattr(self,'_appearance_key',None):
                self._appearance_key=bindings
                self.body.material_tints={}
                for material_name,hex_color,node_prefix in bindings:
                    for index,material in enumerate(self.body.model.materials):
                        if material['name']!=material_name:continue
                        tint=np.r_[np.asarray(srgb_hex_to_linear(hex_color))/np.maximum(material['color'][:3],1e-6),1.]
                        if node_prefix:
                            for node in self.body.model.nodes:
                                if node['name'].startswith(node_prefix):self.body.material_tints[(node['name'],index)]=tint
                        else:self.body.material_tints[index]=tint
        if self.native:
            if player.grounded and not self.was_grounded:self.land_left=.18
            self.land_left=max(0,self.land_left-dt)
            state=('Crouch' if player.crouching and not player.rope else
                   'Hit' if player.knockback_left>player.EPS else 'Climb' if player.rope else
                   'Jump' if not player.grounded and player.velocity[1]>0 else
                   'Fall' if not player.grounded else 'Land' if self.land_left>0 else
                   'Walk' if speed>.1 else 'Idle')
            self.body.play(state,restart=False)
            self.body.fit[1]=1
            if state=='Crouch':
                self.body.state_time=player.crouch_fraction*self.body.metadata['animation_states']['Crouch']['duration']
                low,high=self.body.animated_bounds()
                self.body.fit[1]=height/max(1e-6,high[1]-low[1])
            else:self.body.update(0 if player.rope and not player.climb_input else dt)
            self.was_grounded=player.grounded
        else:self.body.scale=height/self.height
        model_animation = self.body.animator
        if model_animation is not None:
            clip = "jump" if not player.grounded else "walk" if speed > 0.1 else "idle"
            if not model_animation.has(clip):
                clip = "idle"
            model_animation.play(clip)
            model_animation.update(dt)
        rotation = rotate_y(self.heading)[:3, :3]
        self.face.pos[:] = player.pos + rotation @ np.array((0, height * 0.78, 0.335))
        self.face.heading = self.heading
        drawn = [self.body]
        if not self.native and self.resources.models.get("character") is None:
            drawn.append(self.face)
        if "hat" in equipped:
            item = CATALOG[equipped["hat"]]
            tint = np.array([*srgb_hex_to_linear(item.color), 1])
            self.hat.pos[:] = player.pos + (0, height + 0.08, 0)
            self.hat.heading = self.heading
            self.hat.tint = tint
            drawn.append(self.hat)
            count = 3 if item.shape == "crown" else 1
            for i, tip in enumerate(self.hat_tops[:count]):
                tip.pos[:] = player.pos + rotation @ np.array(((i - (count - 1) / 2) * 0.28,
                                                               height + 0.28, 0))
                tip.tint = tint
                drawn.append(tip)
        if "back" in equipped:
            tint = np.array([*srgb_hex_to_linear(CATALOG[equipped["back"]].color), 1])
            for i, wing in enumerate(self.wings):
                wing.pos[:] = player.pos + rotation @ np.array(((-1 if i == 0 else 1) * 0.43,
                                                                height * 0.6, -0.4))
                wing.heading = self.heading
                wing.tint = tint
                drawn.append(wing)
        return drawn

    def _sync_base(self, player, dt, profile):
        self.body.kit.appearance(self.body,profile)
        speed = np.linalg.norm(player.velocity[[0,2]])
        if speed > .1:
            self.heading = math.atan2(player.velocity[0],player.velocity[2])
        self.body.pos[:] = player.pos
        self.body.heading = self.heading
        self.body.body_height = player.body_height
        if player.grounded and not self.was_grounded:
            self.land_left = .18
        self.land_left = max(0,self.land_left-dt)
        # The base kit has five clips. Existing crouch/rope/hit mechanics keep
        # their controller behavior and use these supported visual poses.
        state = ('Idle' if player.crouching and not player.rope else
                 'Walk' if player.rope else
                 'Fall' if player.knockback_left > player.EPS and not player.grounded else
                 'Jump' if not player.grounded and player.velocity[1] > 0 else
                 'Fall' if not player.grounded else
                 'Land' if self.land_left > 0 else 'Walk' if speed > .1 else 'Idle')
        self.body.play(state,restart=False)
        self.body.update(0 if player.rope and not player.climb_input else dt)
        self.body.fit[:] = (1,1,1)
        if player.body_height < self.height-1e-9:
            low,high = self.body.animated_bounds()
            self.body.fit[1] = player.body_height/max(1e-6,high[1]-low[1])
        self.was_grounded = player.grounded
        return [self.body]+self.body.clothing


class LegacyStageVisual:
    def __init__(self, resources, world):
        self.resources = resources
        self.world = world
        stage = world.stage
        self.static = []
        for box in stage.boxes:
            self.static.append(resources.platform(box))
        self.movers = [resources.instance("obstacle", h.size, h.color) for h in stage.hazards]
        self.monkeys, self.warning_art = [], []
        for monkey in stage.monkeys:
            pos = np.array(monkey.pos)
            self.static.append(resources.instance("perch", (1.3, 0.3, 1.3), "#75634e", pos - (0, 0.9, 0)))
            self.monkeys.append(resources.instance("monkey", (0.8, 1, 0.7), "#956a45", pos - (0, 0.2, 0)))
            for side in (-1, 1):
                self.static.append(resources.instance("ear", (0.26, 0.3, 0.22), "#c19970",
                                                      pos + (side * 0.48, 0.05, 0)))
            self.static.append(resources.instance("monkey_face", (0.52, 0.35, 0.05), "#e5c38e", pos + (0, 0, 0.37)))
            self.warning_art.append(resources.instance("warning", (0.2, 0.55, 0.2), "#ffd650", pos + (0, 0.95, 0)))
        for spike in stage.spikes:
            lo, hi = np.array(spike.lo), np.array(spike.hi)
            self.static.append(resources.instance("spike", hi - lo, spike.color, (lo + hi) / 2))
            # Several pointed-looking teeth distinguish the optional boost tile.
            for x in np.linspace(lo[0] + 0.05, hi[0] - 0.05, 3):
                self.static.append(resources.instance("spike_tip", (0.1, 0.25, (hi[2] - lo[2]) * 0.6),
                                                      "#f7c1ac", (x, hi[1], (hi[2] + lo[2]) / 2)))
        for rope in stage.ropes:
            self.static.append(resources.instance("rope", (0.09, rope.top - rope.bottom + 1.4, 0.09),
                                                  "#e2c07e", (rope.x, (rope.top + rope.bottom + 1.4) / 2, rope.z)))
        goal = stage.goal
        cx, cz = (goal.lo[0] + goal.hi[0]) / 2, (goal.lo[2] + goal.hi[2]) / 2
        for side in (-1, 1):
            self.static.append(resources.instance("goal", (0.2, 2.4, 0.2), "#ffdb74",
                                                  (cx + side * 1, goal.lo[1] + 1.2, cz)))
        self.static.append(resources.instance("goal", (2.2, 0.25, 0.25), "#ffdb74", (cx, goal.lo[1] + 2.4, cz)))
        # Decorative trees outside the route, so they cannot obscure landing spots.
        for i in range(12):
            x = (-1 if i % 2 else 1) * (8 + (i % 3))
            z = 4 - i * 2.7
            y = max(-1, -z * 0.12)
            self.static.append(resources.instance("tree", (2.4, 3.5, 2.4), "#3b7659", (x, y + 3, z)))
            self.static.append(resources.instance("trunk", (0.4, 2.2, 0.4), "#805e44", (x, y + 0.8, z)))
        self.bananas = [resources.instance("banana", (0.42, 0.16, 0.2), "#ffdb58")
                        for _ in range(world.settings.projectile_limit)]
        self.player = PlayerVisual(resources, world.player.settings)

    def sync(self, dt, profile):
        world = self.world
        drawn = list(self.static) + self.monkeys
        for hazard, instance in zip(world.stage.hazards, self.movers):
            instance.pos[:] = hazard.position(world.player.simulation_time)
            drawn.append(instance)
        for warning, instance in zip(world.warnings, self.warning_art):
            if warning:
                drawn.append(instance)
        for banana, instance in zip(world.projectiles, self.bananas):
            instance.pos[:] = banana.pos
            instance.scale=world.settings.banana_scale
            instance.heading = world.time * 10
            drawn.append(instance)
        drawn += self.player.sync(world.player, dt, profile)
        return drawn


class StageVisual(LegacyStageVisual):
    """Actual precision stages: exported models, exact landing caps, timed art."""
    def __init__(self,resources,world):
        self.precision=world.stage.precision
        if not self.precision:
            super().__init__(resources,world);return
        self.resources=resources;self.world=world;stage=world.stage
        self.kit=resources.forest
        self.static=[]
        for box in stage.boxes:
            if box.name=='collision:trap_wall':
                self.static.append(resources.instance('trap_wall',np.array(box.hi)-box.lo,box.color,(np.array(box.lo)+box.hi)/2))
            if box.name.startswith('collision:'):continue
            pieces=resources.precision_platform(box)
            self.static.extend(resources.batch_floor(pieces) if box.name=='Forest floor' else pieces)
        self.monkeys=[];self.warning_art=[];self.held_bananas=[]
        for monkey in stage.monkeys:
            pos=np.array(monkey.pos)
            art=(self.kit.instance('Lupin',pos-(0,.2*world.settings.monkey_scale,0)) if self.kit else
                 resources.instance('monkey',(.8,1.1,.8),'#956a45',pos+(0,.35,0)))
            art.scale=world.settings.monkey_scale
            self.monkeys.append(art)
            if self.kit:
                self.held_bananas.append(HeldBanana(art,self.kit.instance('Banana').model,world.settings.banana_scale*.75))
            self.static.append(resources.instance('perch',(1,.2,.7),'#795034',pos-(0,.3,0)))
            self.warning_art.append(resources.instance('monkey_warning',(.13,.25,.13),'#ffcc52',pos+(0,1.15,0)))
        self.movers=[];self.spike_warnings=[]
        for hazard in stage.hazards:
            if self.kit and isinstance(hazard,PulseSpike) and hazard.axis==1:
                art=self.kit.instance(hazard.model_role,hazard.base)
            else:
                from .resources import FittedInstance
                primitive=resources.instance('obstacle',hazard.size,hazard.color)
                art=FittedInstance(primitive.model,hazard.size,hazard.position(0))
            art.base_fit=art.fit.copy() if hasattr(art,'fit') else np.ones(3)
            self.movers.append(art)
            pos=np.array(hazard.base) if isinstance(hazard,PulseSpike) else hazard.position(0)
            self.spike_warnings.append(resources.instance('spike_warning',(.16,.09,.16),'#ffd24a',pos+(0,.85,0)))
        for h in stage.hazards:
            if getattr(h,'contact_boost',False):
                d=np.asarray(h.launch_direction);d=d/max(np.linalg.norm(d),1e-9)
                for j in range(3):
                    self.static.append(resources.instance('boost_direction',(.10,.035,.10),'#ffd25e',np.asarray(h.base)+d*(.28+j*.16)+(0,.025,0)))
        for rope in stage.ropes:
            length=(rope.anchor_height if rope.anchor_height is not None else rope.top+1.4)-rope.bottom
            if self.kit:
                pieces=self.kit.rope((rope.x,rope.bottom,rope.z),int(math.ceil(length)))
                pieces[-1].fit[1]=length-math.floor(length) if length%1 else 1
                self.static.extend(pieces)
            else:self.static.append(resources.instance('rope',(.1,length,.1),'#b18a51',
                  (rope.x,rope.bottom+length/2,rope.z)))
        goal=stage.goal;center=(np.array(goal.lo)+goal.hi)/2
        self.portals=[]
        if self.kit:
            role='Portal' if stage.goal.name=='Portal' else 'Goal_Flowers'
            pos=(center[0],goal.lo[1],center[2])
            if role=='Portal':self.portals.append(portal_instance(self.kit,pos))
            else:self.static.append(self.kit.instance(role,pos))
        else:self.static.append(resources.instance('goal',(1,1.5,.15),'#a4e4e5',center))
        if resources.background:
            self.view_trees=[]
            def add_tree(pos,mid_count,scale,decorations=True):
                parts=resources.background.assemble(pos,mid_count=mid_count,scale=scale,decorations=decorations)
                if stage.fallen_logs:self.view_trees.extend(resources.batch_static(parts))
                else:self.static.extend(parts)
            for tree in stage.interior_trees:
                add_tree(tree.pos,tree.mid_count,tree.scale,False)
            for x,z,scale in ((-28,-18,1.1),(28,-18,1.2),(-28,12,1.1),(28,12,1.2),
                              (-12,-32,1.05),(12,-32,1.15),(-12,26,1.05),(12,26,1.15),
                              (-29,-3,1.15),(29,-3,1.1),(-22,-29,1.05),(22,-29,1.2),
                              (0,-34,1.1),(-23,24,1.15),(23,24,1.05),(0,29,1.2)):
                add_tree((x,-.8,z),13,scale)
        for log in stage.fallen_logs:
            if self.kit:
                art=self.kit.instance('Fallen_Log',log.pos,math.degrees(log.heading));art.fit[2]=log.length_scale
                if hasattr(self,'view_trees'):self.view_trees.extend(resources.batch_static([art]))
                else:self.static.append(art)
        self.bananas=[self.kit.instance('Banana') if self.kit else
                      resources.instance('banana',(.4,.25,.1),'#f5cd42') for _ in range(world.settings.projectile_limit)]
        self.static_draw=resources.batch_static(self.static)
        self.player=PlayerVisual(resources,world.player.settings)

    def sync(self,dt,profile):
        if not self.precision:return super().sync(dt,profile)
        world=self.world;drawn=list(self.static_draw)+getattr(self,'view_trees',[])+self.portals
        for i,(monkey,art) in enumerate(zip(world.stage.monkeys,self.monkeys)):
            delta=np.asarray(monkey.direction)
            art.heading=math.atan2(delta[0],delta[2])
            warning_active=i<len(world.warnings) and world.warnings[i]
            if self.kit:
                clock=world.monkey_clocks[i] if i<len(world.monkey_clocks) else world.time%monkey.interval
                if clock<.08:state,t='Attack_Throw',.14+clock
                elif clock<.38:state,t='Attack_Recover',clock-.08
                elif warning_active:state,t='Attack_Prepare',min(.35,clock-(monkey.interval-world.settings.warning_seconds))
                else:state,t='Idle',clock%1.2
                art.play(state,restart=False);art.state_time=max(0,t)
                if clock>=.38:drawn.append(self.held_bananas[i])
            drawn.append(art)
            if warning_active:drawn.append(self.warning_art[i])
        for hazard,art,warning in zip(world.stage.hazards,self.movers,self.spike_warnings):
            if isinstance(hazard,PulseSpike):
                state,exposure=hazard.state(world.time)
                if state=='warning':drawn.append(warning)
                if exposure>1e-5:
                    if hazard.axis==0:
                        art.pos[:]=hazard.position(world.time)
                        art.fit=art.base_fit*np.array((exposure,1,1))
                    elif self.kit:
                        size=np.asarray(art.metadata['dimensions'])
                        art.fit=np.asarray(hazard.size)/size*np.array((1,exposure,1))
                    else:
                        art.pos[:]=hazard.position(world.time)
                        art.fit=art.base_fit*np.array((1,exposure,1))
                    drawn.append(art)
            else:
                art.pos[:]=hazard.position(world.time);drawn.append(art)
        for banana,art in zip(world.projectiles,self.bananas):
            art.pos[:]=banana.pos;art.heading=world.time*5
            art.scale=world.settings.banana_scale
            drawn.append(art)
        drawn+=self.player.sync(world.player,dt,profile)
        return drawn
