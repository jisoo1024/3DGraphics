import unittest
from .controller import PlatformerController,StaticBox
from .health import update_health
from .stages import STAGES

class HealthTests(unittest.TestCase):
    def player(self):return PlatformerController((StaticBox('floor',(-100,-1,-100),(100,0,100)),),(0,0,0))

    def test_integer_damage_matches_web_and_immunity_does_not_reroll(self):
        p=self.player();amounts=[]
        for _ in range(12):
            p.invulnerability_left=0;before=p.hp
            self.assertTrue(p.damage((0,0,-1)))
            self.assertIn(p.last_damage,range(1,6));self.assertEqual(p.hp,before-p.last_damage)
            state=p.damage_rng;hp=p.hp;amounts.append(p.last_damage)
            self.assertFalse(p.damage((0,0,-1)));self.assertEqual(p.hp,hp);self.assertEqual(p.damage_rng,state)
        self.assertEqual(amounts,[1,3,5,3,3,4,4,2,5,1,5,5])

    def test_fixed_step_regeneration_every_five_seconds(self):
        p=self.player();p.hp=90
        p.advance(599/120);self.assertEqual(p.hp,90)
        p.advance(1/120);self.assertEqual(p.hp,91)
        p.advance(5);self.assertEqual(p.hp,92)
        update_health(p,1000);self.assertEqual(p.hp,100)

    def test_damage_feedback_and_floor_and_respawn(self):
        p=self.player();p.hp=1;p.damage((0,0,-1))
        self.assertEqual(p.hp,0);self.assertEqual(p.damage_age,0)
        self.assertGreater(p.damage_pos[1],p.pos[1]+p.body_height)
        update_health(p,4.999);self.assertEqual(p.hp,0)
        update_health(p,.001);self.assertEqual(p.hp,1)
        p.respawn();self.assertEqual(p.hp,100);self.assertEqual(p.damage_age,1)

    def test_stage_two_trees_are_grounded_and_clear_of_platforms(self):
        stage=STAGES[1];self.assertEqual(len(stage.interior_trees),18)
        for tree in stage.interior_trees:
            self.assertEqual(tree.pos[1],stage.boxes[0].hi[1])
            if tree.zone!='grove':continue
            for box in stage.boxes[1:]:
                self.assertTrue(any(tree.pos[a]<box.lo[a]-1.5 or tree.pos[a]>box.hi[a]+1.5 for a in (0,2)))
