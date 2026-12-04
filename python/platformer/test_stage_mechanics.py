"""Physics contracts for authored rope transfers, shots and boost gates."""
import json
import math
from pathlib import Path
import unittest
from dataclasses import replace
import numpy as np
from .config import DEFAULTS
from .controller import MovementSettings
from .stages import STAGES, Stage, StaticBox, Monkey
from .world import StageWorld, Banana


class StageMechanicsTests(unittest.TestCase):
    def test_stage_two_monkeys_face_the_closest_rope_with_fixed_horizontal_direction(self):
        for monkey in STAGES[1].monkeys:
            rope=min(STAGES[1].ropes,key=lambda r:math.hypot(r.x-monkey.pos[0],r.z-monkey.pos[2]))
            expected=np.array((rope.x-monkey.pos[0],0,rope.z-monkey.pos[2]))
            actual=np.asarray(monkey.direction,dtype=float)
            np.testing.assert_allclose(actual/np.linalg.norm(actual),expected/np.linalg.norm(expected),atol=1e-9)
            self.assertFalse(monkey.aimed)

    def test_legacy_aim_flag_never_redirects_forward_shots(self):
        monkey=Monkey((0,5,0),interval=1,phase=.999,speed=3.6,
                      direction=(2,0,0),aimed=True)
        for position in ((20,0,-10),(-20,10,20)):
            world=self.fixture((monkey,));world.player.pos[:]=position
            world._monkeys(1/120)
            self.assertEqual(len(world.projectiles),1)
            np.testing.assert_allclose(world.projectiles[0].velocity,(3.6,0,0))

    def test_banana_survives_a_long_unobstructed_flight(self):
        world=self.fixture()
        world.projectiles=[Banana(np.array((0.,10.,0.)),np.array((3.6,0.,0.)))]
        world.update(8)
        self.assertEqual(len(world.projectiles),1)
        self.assertGreater(world.projectiles[0].distance,28)
        world.update(3)
        self.assertFalse(world.projectiles)

    def test_each_rope_can_be_hit_without_a_tree_swallowing_the_shot(self):
        stage=STAGES[0]
        for monkey,rope in zip(stage.monkeys,stage.ropes):
            world=StageWorld(replace(stage,monkeys=(replace(monkey,phase=monkey.interval-.01),)))
            p=world.player;p.pos[:]=(rope.x,rope.top,rope.z);p.rope=rope;p.grounded=False
            world.update(1.5)
            self.assertGreaterEqual(p.hit_count,1,(monkey.pos,rope))

    def test_no_checkpoints_change_spawn_or_interrupt_falls(self):
        for stage in STAGES:
            self.assertFalse(stage.checkpoints)
            w=StageWorld(stage);p=w.player
            box=next(b for b in stage.boxes if b.name in ('Rope entry','Section 3 safe'))
            p.pos[:]=[(box.lo[a]+box.hi[a])/2 if a!=1 else box.hi[1] for a in range(3)]
            w.update(1/120)
            np.testing.assert_array_equal(p.spawn,stage.spawn)
            self.assertEqual(p.checkpoint_index,-1)
            p.pos[:]=(20,1,20);w.update(1/120)
            self.assertLess(p.pos[1],1);self.assertEqual(p.respawn_count,0)
            p.pos[1]=-13;w.update(1/120)
            np.testing.assert_array_equal(p.pos,stage.spawn)
            self.assertEqual(p.respawn_count,1)

    def fixture(self,monkeys=()):
        floor=StaticBox('floor',(-100,-1,-100),(100,0,100))
        goal=StaticBox('goal',(90,20,90),(91,21,91))
        return StageWorld(Stage('test',(70,0,70),(floor,),goal,(),monkeys=monkeys))

    def test_far_player_does_not_gate_or_steer_shots(self):
        m=Monkey((0,5,0),interval=1,phase=.25,speed=3.6,direction=(2,0,0),range=0)
        w=self.fixture((m,));w.update(.8)
        self.assertEqual(len(w.projectiles),1)
        banana=w.projectiles[0];before=banana.pos.copy();velocity=banana.velocity.copy()
        w.update(.1)
        np.testing.assert_allclose(banana.pos,before+velocity*.1,atol=1e-9)
        np.testing.assert_array_equal(banana.velocity,(3.6,0,0))

    def test_banana_radius_tracks_scale_and_encloses_visible_mesh(self):
        metadata=json.loads((Path(__file__).resolve().parents[2]/'assets/models/obstacles/banana.json').read_text())
        corners=[(x,y,z) for x in (metadata['render_bounds']['min'][0],metadata['render_bounds']['max'][0])
                 for y in (metadata['render_bounds']['min'][1],metadata['render_bounds']['max'][1])
                 for z in (metadata['render_bounds']['min'][2],metadata['render_bounds']['max'][2])]
        self.assertGreaterEqual(DEFAULTS.banana_radius,max(np.linalg.norm(v) for v in corners)*DEFAULTS.banana_scale)

    def test_banana_grazes_miss_but_fast_direct_hits_still_register(self):
        for z,hit in ((.65,False),(.5,True),(0,True)):
            w=self.fixture();w.player.pos[:]=(0,0,0)
            w.projectiles=[Banana(np.array((-2.,.7,z)),np.array((40.,0.,0.)))]
            w._bananas(.1,w.player.pos.copy())
            self.assertEqual(w.player.hit_count,int(hit))

    def test_distance_and_lifetime_dispose_projectiles(self):
        w=self.fixture()
        for age,distance in ((DEFAULTS.projectile_lifetime-.001,0),(0,DEFAULTS.projectile_max_distance-.001)):
            w.projectiles=[Banana(np.array((0.,10.,0.)),np.array((10.,0.,0.)),age=age,distance=distance)]
            w.update(1/120);self.assertFalse(w.projectiles)

    def test_each_height_barrier_exceeds_normal_jump_from_all_lower_platforms(self):
        s=MovementSettings();stage=STAGES[1]
        for gate in stage.boosts:
            target=stage.route[gate.landing_index][1]
            previous=max(b.hi[1] for b in stage.boxes if b.hi[1]<target-1e-8)
            self.assertGreater(target-previous,s.jump_height)
            self.assertLess(target-previous,s.spike_vertical_speed**2/(2*s.gravity))

    def test_rope_spacing_allows_neighbours_but_cannot_skip_a_rope(self):
        stage=STAGES[0];s=MovementSettings()
        flight=s.time_to_apex*(1+1/math.sqrt(s.fall_gravity_multiplier))
        reach=.5*s.air_acceleration*(flight+s.fixed_dt)**2+DEFAULTS.rope_reach
        for a,b in zip(stage.ropes,stage.ropes[1:]):self.assertLess(math.hypot(b.x-a.x,b.z-a.z),reach)
        for a,b in zip(stage.ropes,stage.ropes[2:]):self.assertGreater(math.hypot(b.x-a.x,b.z-a.z),reach)
        entry=stage.route[stage.rope_route_start-1]
        self.assertGreater(stage.ropes[1].bottom-.2,entry[1]+s.jump_height)
