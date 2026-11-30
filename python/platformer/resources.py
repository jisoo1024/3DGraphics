"""Optional GLB replacement, bounds fitting, cached procedural fallbacks."""
import json
import logging
from pathlib import Path

import numpy as np

import gltf
from camera import rotate_y, translate
from scene import Instance, ROOT
from .geometry import BoxModel
from .platform_asset import load_platform, placement
from .forest_assets import ForestAssets
from .background_trees import BackgroundTrees


class FittedInstance(Instance):
    def __init__(self, model, size, pos):
        super().__init__(model, pos)
        lo, hi = model.bounds
        self.fit = np.array(size) / np.maximum(hi - lo, 0.001)
        self.center = (lo + hi) / 2

    def matrix(self):
        return (translate(*self.pos) @ rotate_y(self.heading)
                @ np.diag([*self.fit, 1]) @ translate(*(-self.center)))


class LandingInstance(Instance):
    """Keep the authored landing origin while scaling the collider to the course."""
    def __init__(self, model, scale, origin):
        super().__init__(model, origin)
        self.fit = np.asarray(scale)

    def matrix(self):
        return translate(*self.pos) @ rotate_y(self.heading) @ np.diag([*self.fit, 1])


class Resources:
    def __init__(self, renderer, root=None):
        self.renderer = renderer
        self.root = Path(root) if root else Path(ROOT) / "assets"
        self.models = {}
        self.primitives = {}
        self.manifest = {}
        self.forest = (ForestAssets(renderer,self.root)
                       if (self.root/'models/characters/player.glb').exists() else None)
        self.background = (BackgroundTrees(renderer,self.root)
                           if (self.root/'models/background/tree_kit.json').exists() else None)
        manifest = self.root / "platformer" / "models.json"
        if manifest.exists():
            try:
                value = json.loads(manifest.read_text(encoding="utf-8"))
                if isinstance(value, dict):
                    self.manifest = value
            except (ValueError, OSError) as error:
                logging.warning("Invalid model manifest: %s", error)

    def precision_platform(self,box):
        """An exact rectangular landing cap; original log art stays below it.

        The old authored collider is intentionally inset from the log silhouette.
        For precision play fit art by render bounds and cover it with a matching
        solid top. The visible landing square and the physics AABB agree exactly.
        """
        lo,hi=np.asarray(box.lo),np.asarray(box.hi)
        size=hi-lo;center=(lo+hi)/2
        cap=self.instance('landing_cap',(size[0],.04,size[2]),box.color,
                          (center[0],hi[1]-.02,center[2]))
        if box.name=='Forest floor':
            return [self.instance('forest_floor',size,box.color,center)]
        path=self.root/'models/platforms/platform_single.glb'
        if not path.exists():
            return [self.instance('landing_body',size,'#795034',center),cap]
        role='precision_log'
        if role not in self.models:
            model=gltf.Model(str(path));self.renderer.upload(model);self.models[role]=model
        model=self.models[role];low,high=model.bounds
        fit=size/np.maximum(high-low,.001)
        origin=np.array((center[0],hi[1]-.04,center[2]))
        # Scale the entire original silhouette inside the visible landing square.
        art=LandingInstance(model,fit,origin)
        return [art,cap]

    def platform(self, box):
        data = load_platform(str(self.root))
        if data is None or not box.name.isdecimal():
            lo, hi = np.asarray(box.lo), np.asarray(box.hi)
            return self.instance('platform', hi - lo, box.color, (lo + hi) / 2)
        role = 'platform_single'
        if role not in self.models:
            model = gltf.Model(str(self.root / 'models/platforms/platform_single.glb'))
            self.renderer.upload(model)
            self.models[role] = model
        scale, origin = placement(box, data)
        return LandingInstance(self.models[role], scale, origin)

    def instance(self, role, size, color, pos=(0, 0, 0)):
        path = self.manifest.get(role)
        if isinstance(path, str) and role not in self.models:
            try:
                model = gltf.Model(str(self.root / "models" / path))
                if any(len(skin["joints"]) > 32 for skin in model.skins):
                    raise ValueError("At most 32 joints per skin are supported")
                self.renderer.upload(model)
                self.models[role] = model
            except Exception as error:
                logging.warning("Model %s (%s): using primitive fallback: %s", role, path, error)
                self.models[role] = None
        model = self.models.get(role)
        if model is not None:
            return FittedInstance(model, size, pos)
        key = (tuple(size), color)
        if key not in self.primitives:
            self.primitives[key] = BoxModel(size, color)
            self.renderer.upload(self.primitives[key])
        return Instance(self.primitives[key], pos)
