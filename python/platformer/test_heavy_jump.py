"""Behavioral contracts for the retuned jump; independent of course pilots."""
import math
import unittest
from dataclasses import replace
from .controller import MovementSettings, PlatformerController, StaticBox, vertical_step


class HeavyJumpTests(unittest.TestCase):
    floor=StaticBox('floor',(-100,-1,-100),(100,0,100))

    def test_apex_fall_time_terminal_speed_and_ground_response(self):
        p=PlatformerController((self.floor,),(0,0,0));s=p.settings
        p.advance(.2,(1,0));self.assertEqual(p.velocity[0],4.5)
        p.set_jump_held(True);p.advance(s.time_to_apex,(1,0))
        self.assertAlmostEqual(p.pos[1],s.jump_height);self.assertAlmostEqual(p.velocity[1],0)
        falling=0
        while not p.grounded:
            p.advance(s.fixed_dt,(1,0));falling+=s.fixed_dt
        self.assertLess(falling,s.time_to_apex)
        self.assertLessEqual(abs(falling-math.sqrt(2*s.jump_height/(s.gravity*s.fall_gravity_multiplier))),s.fixed_dt)
        q=PlatformerController((self.floor,),(0,100,0));q.advance(2)
        self.assertEqual(q.velocity[1],-s.max_fall_speed)

    def test_air_reverse_and_release_preserve_running_momentum(self):
        for direction,minimum in (((-1,0),3.6),((0,0),4.4)):
            p=PlatformerController((self.floor,),(0,0,0))
            p.advance(.2,(1,0));p.set_jump_held(True);p.advance(p.settings.fixed_dt,(1,0))
            p.advance(.2,direction);self.assertGreater(p.velocity[0],minimum)

    def test_apex_split_and_terminal_split_equal_small_steps(self):
        s=MovementSettings()
        for velocity,dt in ((.1,.02),(-17.9,.02),(s.jump_speed,2)):
            displacement,next_velocity=vertical_step(velocity,dt,s)
            total=0;v=velocity
            for _ in range(100):
                dy,v=vertical_step(v,dt/100,s);total+=dy
            self.assertAlmostEqual(displacement,total)
            self.assertAlmostEqual(next_velocity,v)

    def test_fall_settings_reject_invalid_values(self):
        for name,values in (('max_fall_speed',(0,-1,float('inf'),float('nan'))),
                            ('fall_gravity_multiplier',(.9,-1,float('inf'),float('nan')))):
            for value in values:
                with self.subTest(name=name,value=value),self.assertRaises(ValueError):
                    MovementSettings(**{name:value})

    def test_goal_requires_feet_on_the_goal_level(self):
        from .stages import STAGES
        from .world import StageWorld
        stage=STAGES[0];x=(stage.goal.lo[0]+stage.goal.hi[0])/2
        z=(stage.goal.lo[2]+stage.goal.hi[2])/2
        for height,expected in ((stage.goal.lo[1]-1.3,False),(stage.goal.lo[1],True)):
            floor=StaticBox('floor',(x-2,height-1,z-2),(x+2,height,z+2))
            world=StageWorld(replace(stage,boxes=(floor,),spawn=(x,height,z),hazards=(),monkeys=()))
            world.update(1/120)
            self.assertFalse(world.completed)
            self.assertEqual(world.activate_goal('SHIFT'),expected)
            self.assertEqual(world.completed,expected)
