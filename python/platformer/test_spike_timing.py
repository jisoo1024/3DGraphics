"""Timed jumps, rather than any contact, activate emerging spike boosts."""
import unittest
from dataclasses import replace
import numpy as np
from .controller import PlatformerController, StaticBox
from .hazards import PulseSpike

class SpikeTimingTests(unittest.TestCase):
    def player(self, time=None):
        p=PlatformerController((StaticBox('floor',(-20,-1,-20),(20,0,20)),),(0,0,0))
        p.hazards=(PulseSpike('spike',(0,0,0),period=4,warning=.8,extending=.15,
                     holding=.45,retracting=.2,size=(.4,.4,.4),launch_direction=(1,0,0)),)
        p.simulation_time=.8-p.settings.fixed_dt/2 if time is None else time
        return p

    def test_timed_jump_follows_travel_instead_of_authored_direction(self):
        for move in ((-1,0),(0,-1),(1,1)):
            p=self.player();p.velocity[[0,2]]=np.array(move)*2
            p.set_jump_held(True);p.advance(p.settings.fixed_dt,move)
            self.assertEqual(p.velocity[1],p.settings.spike_vertical_speed)
            self.assertGreater(np.dot(p.velocity[[0,2]],move),0)
            self.assertFalse(p.jump_active)

    def test_standing_collision_does_not_launch(self):
        p=self.player();p.advance(p.settings.fixed_dt)
        self.assertEqual(p.hit_count,1);self.assertEqual(p.velocity[1],0)
        self.assertTrue(p.grounded)

    def test_stationary_jump_has_no_horizontal_assistance(self):
        p=self.player();p.set_jump_held(True);p.advance(p.settings.fixed_dt)
        np.testing.assert_array_equal(p.velocity,(0,p.settings.spike_vertical_speed,0))

    def test_falling_and_nonjump_ascent_do_not_boost(self):
        for vy,active in ((-1,True),(2,False)):
            p=self.player();p.pos[1]=.1;p.velocity[1]=vy;p.grounded=False;p.jump_active=active
            p.advance(p.settings.fixed_dt)
            self.assertNotEqual(p.velocity[1],p.settings.spike_vertical_speed)

    def test_held_and_retracting_spikes_only_damage(self):
        for time in (.98,1.41):
            p=self.player(time);p.set_jump_held(True);p.advance(p.settings.fixed_dt,(1,0))
            self.assertEqual(p.hit_count,1)
            self.assertLess(p.velocity[1],p.settings.jump_speed)

    def test_jump_above_spike_is_out_of_reach(self):
        p=self.player();p.pos[1]=.7;p.velocity[1]=2;p.grounded=False;p.jump_active=True
        p.advance(p.settings.fixed_dt)
        self.assertEqual(p.hit_count,0)

    def test_respawn_clears_jump_eligibility(self):
        p=self.player();p.jump_active=True;p.respawn();self.assertFalse(p.jump_active)

    def test_permanent_roots_expose_and_collide_at_all_times(self):
        from .stages import STAGES
        for stage in STAGES:
            for root in (h for h in stage.hazards if h.permanent):
                self.assertTrue(root.permanent)
                self.assertEqual(root.model_role,'Root_Thorn')
                for t in (0,.8,1.1,2.8,9,37):
                    self.assertEqual(root.state(t),('extended',1.0))
                    self.assertTrue(root.hits(root.base,root.base,(.64,1.4,.64),t,t+.01))

    def test_permanent_root_jump_boost_has_no_timing_requirement(self):
        for t in (0,.98,1.41,3.2):
            p=self.player(t);p.hazards=(replace(p.hazards[0],permanent=True),)
            p.set_jump_held(True);p.advance(p.settings.fixed_dt,(-1,0))
            self.assertEqual(p.velocity[1],p.settings.spike_vertical_speed)
            self.assertLess(p.velocity[0],0)
            q=self.player(t);q.hazards=p.hazards;q.advance(q.settings.fixed_dt)
            self.assertEqual(q.hit_count,1);self.assertEqual(q.velocity[1],0)

    def test_root_rims_leave_a_full_character_sized_safe_landing(self):
        from .stages import STAGES
        stage=STAGES[1]
        for gate in stage.boosts:
            root=stage.hazards[gate.spike_index]
            center=np.asarray(stage.route[gate.takeoff_index])
            pad=next(b for b in stage.boxes if abs(b.hi[1]-center[1])<1e-8 and all(b.lo[a]<=center[a]<=b.hi[a] for a in (0,2)))
            direction=np.asarray(root.launch_direction)
            self.assertGreater(np.dot(np.asarray(root.base)-center,direction),.3)
            landing=center-direction*.22
            for axis in (0,2):
                self.assertGreaterEqual(root.base[axis]-root.size[axis]/2,pad.lo[axis]-1e-6)
                self.assertLessEqual(root.base[axis]+root.size[axis]/2,pad.hi[axis]+1e-6)
                self.assertGreaterEqual(landing[axis]-.32,pad.lo[axis]-1e-6)
                self.assertLessEqual(landing[axis]+.32,pad.hi[axis]+1e-6)
            p=PlatformerController(stage.boxes,landing,hazards=stage.hazards)
            p.advance(.5)
            self.assertEqual(p.hit_count,0)
            self.assertTrue(p.grounded)
