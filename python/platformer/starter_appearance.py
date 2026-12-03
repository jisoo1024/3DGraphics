"""Cached independent meshes bound to the base's animated common joints."""
import json
from pathlib import Path
import numpy as np
import gltf
from scene import Instance, srgb_hex_to_linear
from .character import validate_appearance

BASE_COLORS=dict(Hair='#171b22',HairLight='#56606c',Shirt='#d1edf0',Pants='#946843',Shoe='#baa17d')

class BoundItem(Instance):
    def __init__(self,owner,model,metadata,colors):
        super().__init__(model)
        self.owner=owner
        self.bindings=metadata['bindings']
        self.material_tints={}
        for i,m in enumerate(model.materials):
            if m['name'] in colors:
                self.material_tints[i]=np.r_[np.array(srgb_hex_to_linear(colors[m['name']]))/
                    np.array(srgb_hex_to_linear(BASE_COLORS[m['name']])),1]

    def matrix(self):return self.owner.matrix()

    def node_world(self):
        source=self.owner.node_world()
        return [source[self.owner._socket_indices[self.bindings[n['name']]]] @ self._static_world[i]
                if n['name'] in self.bindings else self._static_world[i]
                for i,n in enumerate(self.model.nodes)]

class StarterAppearance:
    def __init__(self,renderer,root):
        self.renderer=renderer
        self.path=Path(root)/'models/character_items/starter'
        self.manifest=json.loads((self.path/'manifest.json').read_text())
        self.models={}
        self.faces={}

    def model(self,name):
        if name not in self.models:
            m=gltf.Model(str(self.path/(name+'.glb')))
            meta=json.loads((self.path/(name+'.json')).read_text())
            self.renderer.upload(m);self.models[name]=(m,meta)
        return self.models[name]

    def apply(self,body,profile):
        look=validate_appearance((profile.get('character') or {}).get('appearance'))
        key=tuple(look.items())
        if getattr(body,'_look_key',None)==key:return
        body._look_key=key
        face=look['face']
        if face not in self.faces:
            self.faces[face]=self.renderer.texture(('file',str(self.path/self.manifest['faces'][face])),nearest=True)
        body.material_textures={('Head',0):self.faces[face]}
        h=self.manifest['hair'][look['hair']];s=self.manifest['shoes'][look['shoes']]
        specs=[(h['model'],dict(Hair=h['color'],HairLight=h['light'])),
               (self.manifest.get('top_models',{}).get(look['top'],'top'),dict(Shirt=self.manifest['top'][look['top']])),
               ('bottom',dict(Pants=self.manifest['bottom'][look['bottom']])),
               (s['model'],dict(Shoe=s['color']))]
        body.clothing=[BoundItem(body,*self.model(name),colors) for name,colors in specs]
