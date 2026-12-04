"""Interior trunks and the actual attachment points of the new hanging logs."""
import math
from pathlib import Path
import unittest
import numpy as np
import gltf
from scene import ROOT
from .stages import STAGES
from .world import StageWorld
from .camera import GameCamera


class CourseTreeTests(unittest.TestCase):
    def test_each_rope_is_fixed_to_a_log_supported_by_two_trees(self):
        stage=STAGES[0]
        self.assertEqual(len(stage.ropes),6)
        self.assertEqual(len(stage.fallen_logs),len(stage.ropes))
        grove=[t for t in stage.interior_trees if t.zone=='grove']
        supports=[t for t in stage.interior_trees if t.zone=='rope_support']
        self.assertEqual(len(grove),2)
        self.assertTrue(all(t.scale<=.5 and t.mid_count<=4 for t in grove))
        self.assertEqual(len(supports),2*len(stage.ropes))
        self.assertGreaterEqual(sum(t.zone=='infill' for t in stage.interior_trees),10)
        for i,(rope,log) in enumerate(zip(stage.ropes,stage.fallen_logs)):
            np.testing.assert_allclose(log.pos,(rope.x,rope.anchor_height+.4,rope.z))
            self.assertGreaterEqual(rope.anchor_height-rope.top,2.8)
            for side,tree in zip((-1,1),supports[i*2:2+i*2]):
                np.testing.assert_allclose(tree.pos,(rope.x+side*2.1*log.length_scale*math.sin(log.heading),0,
                                                   rope.z+side*2.1*log.length_scale*math.cos(log.heading)))
                self.assertGreater((.8+tree.mid_count*1.5)*tree.scale,log.pos[1])

    def test_trunks_are_solid_and_leave_all_four_jump_routes_clear(self):
        stage=STAGES[0];world=StageWorld(stage)
        for tree in stage.interior_trees:
            for route in stage.routes:
                for point in route[:stage.rope_route_start]:
                    self.assertGreater(math.hypot(point[0]-tree.pos[0],point[2]-tree.pos[2]),1.15)
        self.assertEqual(sum(b.name.startswith('collision:course_tree:') for b in world.stage.boxes),len(stage.interior_trees))
        tree=stage.interior_trees[0];p=world.player
        p.pos[:]=(tree.pos[0]-2,0,tree.pos[2]);p.velocity[:]=0
        for _ in range(90):world.update(1/120,(1,0))
        self.assertLess(p.pos[0],tree.pos[0]-.5*tree.scale)

    def test_fallen_model_has_wood_ends_and_rope_band(self):
        model=gltf.Model(str(Path(ROOT)/'assets/models/background/fallen_log.glb'))
        names={m['name'] for m in model.materials}
        self.assertTrue({'Fallen_Cut_Wood','Fallen_Growth_Ring','Fallen_Rope_Band'}<=names)
        self.assertTrue({'Fallen_Vine_Deep','Fallen_Vine_Green','Fallen_Leaf_Light'}<=names)
        self.assertLessEqual(sum(len(p.indices)//3 for mesh in model.meshes for p in mesh),1000)
        np.testing.assert_allclose(model.bounds[0],(-.4,-.4,-2.2),atol=1e-6)

    def test_forward_jumps_separate_the_grove_from_the_rope_forest(self):
        stage=STAGES[0]
        self.assertEqual(stage.rope_route_start,24)
        approach=stage.route[17:stage.rope_route_start]
        self.assertTrue(all(b[2]<a[2]-.9 for a,b in zip(approach,approach[1:])))
        self.assertLess(stage.ropes[0].z,-14)
        np.testing.assert_allclose([approach[-1][0],approach[-1][2]],(stage.ropes[0].x,stage.ropes[0].z))

    def test_original_mouse_direction_with_extended_upward_pitch(self):
        camera=GameCamera();camera.rotate(0,20)
        self.assertGreater(camera.pitch,.5)
        camera.rotate(0,-10000);self.assertAlmostEqual(camera.pitch,-1.05)
        camera.rotate(0,10000);self.assertAlmostEqual(camera.pitch,1.35)
