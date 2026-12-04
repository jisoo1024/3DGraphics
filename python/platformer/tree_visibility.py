"""Only scenery intersecting the camera-to-player corridor becomes transparent."""
import numpy as np
from .world import sweep_fraction

TREE_OCCLUDED_OPACITY=.2

def tree_blocks_view(eye,target,lo,hi):
    return sweep_fraction(np.asarray(eye),np.asarray(target),np.asarray(lo)-.65,np.asarray(hi)+.65) is not None

def update_tree_visibility(instances,eye,target):
    for instance in instances:
        lo,hi=instance.aabb()
        instance.opacity=TREE_OCCLUDED_OPACITY if tree_blocks_view(eye,target,lo,hi) else 1.0
