"""Optional GLB replacement, bounds fitting, cached procedural fallbacks."""
import json
import logging
from pathlib import Path

import numpy as np

import gltf
from camera import rotate_y, translate
from scene import Instance, ROOT
from .geometry import BoxModel
from .platform_asset import load_platform, placement, tiled_placements
from .forest_assets import ForestAssets
from .background_trees import BackgroundTrees
from .player_base import PlayerBaseAssets
from .platform_patterns import landing_model, decorate_bark, ground_model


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


class TiledFloorBatch(gltf.Model):
    """Static draw batch of the ORIGINAL triangles/materials, not a proxy mesh.

    Forty identical tiles still have forty copies of their geometry; only the
    draw calls are grouped by material. No collider or authored asset changes.
    """
    def __init__(self, tiles):
        source = tiles[0].model
        self.name, self.path = 'tiled-original-platforms', source.path
        self.source_model, self.tile_count = source, len(tiles)
        self.materials = source.materials
        self.nodes = [dict(name=self.name, children=[], mesh=0, skin=None, parent=None,
                           t=np.zeros(3), r=np.array((0., 0, 0, 1)), s=np.ones(3))]
        self.roots, self.order, self.skins, self.clips = [0], [0], [], {}
        groups = {}
        for tile in tiles:
            assert tile.model is source
            for index, node in enumerate(source.nodes):
                if node['mesh'] is None:continue
                matrix = tile.matrix() @ tile.node_world()[index]
                for primitive in source.meshes[node['mesh']]:
                    positions, normals, uvs, indices, offset = groups.setdefault(primitive.material, [[], [], [], [], 0])
                    positions.append(primitive.position @ matrix[:3, :3].T + matrix[:3, 3])
                    normal = primitive.normal @ np.linalg.inv(matrix[:3, :3])
                    normals.append(normal/np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12))
                    uvs.append(primitive.uv)
                    indices.append(primitive.indices+offset)
                    groups[primitive.material][4] += len(primitive.position)
        primitives = []
        for material, (positions, normals, uvs, indices, _) in groups.items():
            primitive = gltf.Primitive()
            primitive.position = np.concatenate(positions).astype(np.float32)
            primitive.normal = np.concatenate(normals).astype(np.float32)
            primitive.uv = np.concatenate(uvs).astype(np.float32)
            primitive.indices = np.concatenate(indices).astype(np.uint32)
            primitive.material = material
            primitives.append(primitive)
        self.meshes = [primitives]
        vertices = np.concatenate([p.position for p in primitives])
        self.bounds = vertices.min(0), vertices.max(0)


class Resources:
    def base_player(self, settings):
        if not hasattr(self, '_player_base'):
            self._player_base = PlayerBaseAssets(self.renderer, self.root)
        return self._player_base.instance(settings=settings)

    def __init__(self, renderer, root=None):
        self.renderer = renderer
        self.root = Path(root) if root else Path(ROOT) / "assets"
        self.models = {}
        self.primitives = {}
        self.floor_batches = {}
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
        if box.name=='Forest floor':
            key=('continuous_ground',tuple(size))
            if key not in self.primitives:
                model=ground_model(size,self.root)
                self.renderer.upload(model);self.primitives[key]=model
            return [Instance(self.primitives[key],center)]
        cap_size=(size[0],.04,size[2])
        surface='top'
        cap_key=('wood_ivy_landing',surface,tuple(cap_size))
        if cap_key not in self.primitives:
            model=landing_model(cap_size,self.root,surface)
            self.renderer.upload(model);self.primitives[cap_key]=model
        cap=Instance(self.primitives[cap_key],(center[0],hi[1]-.02,center[2]))
        path=self.root/'models/platforms/platform_single.glb'
        if not path.exists():
            body_size=size.copy();body_size[1]=max(.001,size[1]-.04)
            body_center=center.copy();body_center[1]-=.02
            return [self.instance('landing_body',body_size,'#795034',body_center),cap]
        role='precision_log'
        if role not in self.models:
            model=gltf.Model(str(path));decorate_bark(model,self.root)
            self.renderer.upload(model);self.models[role]=model
        model=self.models[role];low,high=model.bounds
        fit=size/np.maximum(high-low,.001)
        fit[1]=max(.001,size[1]-.04)/max(high[1]-low[1],.001)
        origin=lo-np.asarray(low)*fit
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

    def batch_static(self, instances):
        """Cache immutable props across restarts; keep dynamic actors separate."""
        if not instances:return []
        from .static_batch import StaticSceneBatch
        if not hasattr(self,'scene_batches'):self.scene_batches={}
        key=tuple((id(i.model),i.matrix().tobytes(),getattr(i,'state',None),getattr(i,'state_time',0),
                   np.asarray(getattr(i,'tint',()),dtype=np.float32).tobytes(),
                   tuple(sorted((repr(k),np.asarray(v,dtype=np.float32).tobytes())
                                for k,v in getattr(i,'material_tints',{}).items()))) for i in instances)
        if key not in self.scene_batches:
            batch=StaticSceneBatch(instances);self.renderer.upload(batch);self.scene_batches[key]=batch
        return [Instance(self.scene_batches[key])]

    def batch_floor(self, pieces):
        if len(pieces) <= 2:return pieces  # existing missing-resource fallback
        key = tuple((tuple(p.pos), tuple(p.fit)) for p in pieces[:-1])
        if key not in self.floor_batches:
            model = TiledFloorBatch(pieces[:-1])
            self.renderer.upload(model)
            self.floor_batches[key] = model
        return [Instance(self.floor_batches[key]), pieces[-1]]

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
