"""Reusable decorative tree kit; uses the existing GLB loader and renderer.

kit = BackgroundTrees(renderer)
drawn += kit.assemble((8, -1, -12), mid_count=8, scale=2)
Each module is uploaded once. No collision objects are created.
"""
import json
from pathlib import Path

import numpy as np

import gltf
from camera import rotate_y
from scene import Instance, ROOT


class BackgroundTrees:
    def __init__(self, renderer, assets_root=None):
        self.renderer = renderer
        self.directory = (Path(assets_root) if assets_root else Path(ROOT) / 'assets') / 'models/background'
        self.metadata = json.loads((self.directory / 'tree_kit.json').read_text(encoding='utf-8'))
        self.models = {}

    def instance(self, name, pos=(0, 0, 0), scale=1, heading=0):
        if name not in self.models:
            model = gltf.Model(str(self.directory / self.metadata['modules'][name]['glb']))
            self.renderer.upload(model)
            self.models[name] = model
        return Instance(self.models[name], pos, rot_y_deg=heading, s=scale)

    def assemble(self, pos=(0, 0, 0), mid_count=6, scale=1, heading=0, decorations=True):
        if not isinstance(mid_count, int) or mid_count < 0:
            raise ValueError('mid_count must be a nonnegative integer')
        if not np.isfinite(scale) or scale <= 0:
            raise ValueError('scale must be positive and finite')
        rotation = rotate_y(np.radians(heading))[:3, :3]
        origin = np.asarray(pos, dtype=float)
        base = self.metadata['base_height']
        step = self.metadata['repeat_height']
        def place(name, offset, turn=0):
            return self.instance(name, origin + rotation @ (np.asarray(offset)*scale), scale, heading+turn)
        result = [place('Tree_Base',(0,0,0))]
        result += [place('Tree_Trunk_Mid',(0,base+step*i,0)) for i in range(mid_count)]
        result.append(place('Tree_Top',(0,base+step*mid_count,0)))
        if decorations:
            for i in range(mid_count):
                side = -1 if i%2 else 1
                y = base + step*i + .8
                if i%2 == 0:
                    branch_side = -1 if (i//2)%2 else 1
                    result.append(place('Tree_Branch_Attach',(branch_side*.5,y,0),
                                        180 if branch_side<0 else 0))
                result.append(place('Tree_Vine_Attach',(side*.3,y+.3,.4)))
        return result
