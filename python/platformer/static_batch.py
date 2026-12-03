"""Bake immutable scene props into spatial/material batches, retaining every triangle.

Positions, UVs, materials and inverse-transpose normals are identical to the
individual draws. Chunk bounds are used separately by view and shadow cameras.
"""
import numpy as np
import gltf


class StaticSceneBatch(gltf.Model):
    def __init__(self,instances,chunk_size=8):
        self.path='';self.name='static-scene-batch'
        self.materials=[];material_ids={};groups={};one=np.ones(4)
        for inst in instances:
            model=inst.model
            if model.skins:raise ValueError('Static batches cannot contain skinned meshes')
            base=inst.matrix();world=inst.node_world()
            for ni,node in enumerate(model.nodes):
                if node['mesh'] is None:continue
                matrix=base@world[ni];normal_matrix=np.linalg.inv(matrix[:3,:3])
                for source in model.meshes[node['mesh']]:
                    mat=model.materials[source.material]
                    tint=getattr(inst,'tint',one)
                    palette=getattr(inst,'material_tints',{})
                    tint=tint*palette.get((node['name'],source.material),palette.get(source.material,one))
                    image=mat.get('image')
                    image_key=None if image is None else (image[0],image[1] if image[0]=='file' else id(image[1]))
                    color=np.asarray(mat['color']*tint,dtype=np.float32)
                    key=(image_key,mat.get('metallic',0),mat.get('roughness',.45),mat.get('nearest',False))
                    if key not in material_ids:
                        material_ids[key]=len(self.materials)
                        copied=dict(mat);copied['color']=np.ones(4,dtype=np.float32);self.materials.append(copied)
                    material=material_ids[key]
                    position=(source.position@matrix[:3,:3].T+matrix[:3,3]).astype(np.float32)
                    # Do not normalize before interpolation: match the original shader.
                    normal=(source.normal@normal_matrix).astype(np.float32)
                    triangles=source.indices.reshape(-1,3)
                    cells=np.floor(position[triangles].mean(axis=1)[:,[0,2]]/chunk_size).astype(np.int32)
                    regions,which=np.unique(cells,axis=0,return_inverse=True)
                    for index,cell in enumerate(regions):
                        ids,remapped=np.unique(triangles[which==index].ravel(),return_inverse=True)
                        group=groups.setdefault((tuple(cell),material),[[],[],[],[],0,[]])
                        group[0].append(position[ids]);group[1].append(normal[ids]);group[2].append(source.uv[ids])
                        group[3].append(remapped.astype(np.uint32)+group[4]);group[4]+=len(ids)
                        group[5].append(np.broadcast_to(color,(len(ids),4)).copy())
        regions={}
        for (cell,material),parts in groups.items():
            p=gltf.Primitive();p.position=np.concatenate(parts[0]);p.normal=np.concatenate(parts[1])
            p.uv=np.concatenate(parts[2]);p.indices=np.concatenate(parts[3]);p.material=material
            p.vertex_colors=np.concatenate(parts[5])
            regions.setdefault(cell,[]).append(p)
        self.nodes=[];self.meshes=[];corners=[];all_bounds=[]
        for cell,primitives in sorted(regions.items()):
            index=len(self.nodes);self.meshes.append(primitives)
            self.nodes.append(dict(name=f'static:{cell}',children=[],mesh=index,skin=None,parent=None,
                t=np.zeros(3),r=np.array((0.,0,0,1)),s=np.ones(3)))
            low=np.min([p.position.min(0) for p in primitives],axis=0)
            high=np.max([p.position.max(0) for p in primitives],axis=0)
            corners.append([[x,y,z,1] for x in (low[0],high[0]) for y in (low[1],high[1]) for z in (low[2],high[2])])
            all_bounds.append((low,high))
        self.cull_corners=np.asarray(corners,dtype=np.float64)
        self.bounds=(np.min([b[0] for b in all_bounds],axis=0),np.max([b[1] for b in all_bounds],axis=0))
        self.roots=list(range(len(self.nodes)));self.order=self.roots;self.skins=[];self.clips={}
