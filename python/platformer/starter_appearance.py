"""Cached independent meshes bound to the base's animated common joints."""
import json
from pathlib import Path
import numpy as np
import gltf
from scene import Instance, srgb_hex_to_linear
from .character import validate_appearance
from .inventory import CATALOG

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
            reference=CATALOG.get(name)
            stem=(self.path.parents[1]/reference.model if reference and reference.model else self.path/name)
            m=gltf.Model(str(stem.with_suffix('.glb')))
            meta=json.loads(stem.with_suffix('.json').read_text(encoding='utf-8'))
            if reference:
                for node in m.nodes:
                    if node['name'] in meta['bindings']:node['t']=np.zeros(3)
            self.renderer.upload(m);self.models[name]=(m,meta)
        return self.models[name]

    def apply(self,body,profile):
        look=validate_appearance((profile.get('character') or {}).get('appearance'))
        equipped={slot:CATALOG[id] for slot,id in profile.get('equipped',{}).items() if id in CATALOG}
        key=(tuple(look.items()),tuple(sorted((s,i.id) for s,i in equipped.items())))
        if getattr(body,'_look_key',None)==key:return
        body._look_key=key
        face=look['face']
        if face not in self.faces:
            self.faces[face]=self.renderer.texture(('file',str(self.path/self.manifest['faces'][face])),nearest=True)
        if equipped.get('eyes') and equipped['eyes'].model:
            blank=self.path.parents[1]/'characters/player_base/player_base_albedo.png'
            body.material_textures={('Head',0):self.renderer.texture(('file',str(blank)),nearest=True)}
        else:body.material_textures={('Head',0):self.faces[face]}
        h=self.manifest['hair'][look['hair']];s=self.manifest['shoes'][look['shoes']]
        specs=[(h['model'],dict(Hair=h['color'],HairLight=h['light'])),
               (self.manifest.get('top_models',{}).get(look['top'],'top'),dict(Shirt=self.manifest['top'][look['top']])),
               ('bottom',dict(Pants=self.manifest['bottom'][look['bottom']])),
               (s['model'],dict(Shoe=s['color']))]
        if equipped.get('hair') and equipped['hair'].model:specs=[s for s in specs if s[0]!=h['model']]
        if equipped.get('outfit') and equipped['outfit'].model:
            specs=[s for s in specs if s[0] not in ('top','top_scarf','bottom')]
        if equipped.get('eyes') and equipped['eyes'].model:
            specs.append((self.manifest['mouth_model'],{}))
        body.clothing=[BoundItem(body,*self.model(name),colors) for name,colors in specs]
        for item in equipped.values():
            if item.model:body.clothing.append(BoundItem(body,*self.model(item.id),{}))
            elif item.shape in ('leaf','crown','wings'):
                body.clothing.extend(self.legacy_accessory(body,item))
        tint=np.r_[srgb_hex_to_linear(equipped['color'].color),1] if 'color' in equipped else np.ones(4)
        body.tint=tint
        for part in body.clothing:part.tint=tint.copy()

    def legacy_accessory(self,body,item):
        from .geometry import BoxModel
        if item.shape=='wings':
            specs=[((.32,.52,.08),(side*.34,.02,-.04),'BackSocket') for side in (-1,1)]
        else:
            specs=[((.83,.10,.72),(0,.07,0),'HatSocket')]
            specs += [((.14,.22,.14),((i-1)*.26,.22,0),'HatSocket') for i in range(3)] if item.shape=='crown' else [((.30,.20,.28),(0,.20,0),'HatSocket')]
        parts=[]
        for i,(size,offset,joint) in enumerate(specs):
            key='legacy:'+item.id+':'+str(i)
            if key not in self.models:
                model=BoxModel(size,item.color);model.nodes[0]['t']=np.asarray(offset)
                self.renderer.upload(model);self.models[key]=(model,{'bindings':{'ground':joint}})
            parts.append(BoundItem(body,*self.models[key],{}))
        return parts
