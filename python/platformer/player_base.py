"""Default modular player on the game's existing GLB/rigid-part pipeline.

This asset does not overwrite the legacy dressed Player or saved appearances.
Physics is owned by PlatformerController, never by model.aabb().
"""
import json
from pathlib import Path

import numpy as np

import gltf
from scene import ROOT
from .controller import MovementSettings
from .forest_assets import ForestInstance


class PlayerBaseInstance(ForestInstance):
    def __init__(self, model, metadata, pos=(0,0,0), settings=None):
        super().__init__(model, metadata, pos)
        # ForestInstance evaluates metadata clips, so do not advance a second
        # glTF animator through legacy PlayerVisual code.
        self.animator = None
        self.settings = settings or MovementSettings()
        self.body_height = self.settings.height
        self._socket_indices = {n['name']:i for i,n in enumerate(model.nodes)}

    def collider(self):
        """World-aligned controller box; independent of heading, pose and items."""
        half = self.settings.half_width
        return (self.pos+(-half,0,-half), self.pos+(half,self.body_height,half))

    def aabb(self):
        return self.collider()

    def socket_matrix(self, name):
        if name not in self.metadata['attachment_points']:
            raise ValueError(f'Unknown socket: {name}')
        return self.matrix() @ self.node_world()[self._socket_indices[name]]

    def attachment(self, name):
        return self.socket_matrix(name)[:3,3].copy()


class PlayerBaseAssets:
    """One model/atlas upload shared by all instances; no cosmetic drawables."""
    def __init__(self, renderer, assets_root=None):
        self.renderer = renderer
        root = Path(assets_root) if assets_root else Path(ROOT)/'assets'
        stem = root/'models/characters/player_base/player_base'
        self.metadata = json.loads(stem.with_suffix('.json').read_text(encoding='utf-8'))
        self.model = gltf.Model(str(stem.with_suffix('.glb')))
        renderer.upload(self.model)
        self.root = root

    def instance(self, pos=(0,0,0), settings=None):
        body = PlayerBaseInstance(self.model, self.metadata, pos, settings)
        body.kit = self
        return body

    def appearance(self,body,profile):
        if not hasattr(self,'starter'):
            from .starter_appearance import StarterAppearance
            self.starter = StarterAppearance(self.renderer,self.root)
        self.starter.apply(body,profile)
