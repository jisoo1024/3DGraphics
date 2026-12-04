import unittest
import numpy as np
from types import SimpleNamespace
from .tree_visibility import tree_blocks_view,update_tree_visibility

class TreeVisibilityTests(unittest.TestCase):
    def test_obstruction_only_and_restore(self):
        eye=np.array((0,2,8));target=np.array((0,2,0))
        self.assertTrue(tree_blocks_view(eye,target,(-1,0,3),(1,10,4)))
        for lo,hi in (((4,0,3),(5,10,4)),((-1,0,-4),(1,10,-3)),((-1,0,10),(1,10,11))):
            self.assertFalse(tree_blocks_view(eye,target,lo,hi))
        instance=SimpleNamespace(aabb=lambda:(np.array((-1,0,3)),np.array((1,10,4))))
        update_tree_visibility([instance],eye,target);self.assertEqual(instance.opacity,.2)
        update_tree_visibility([instance],eye+(8,0,0),target+(8,0,0));self.assertEqual(instance.opacity,1)
