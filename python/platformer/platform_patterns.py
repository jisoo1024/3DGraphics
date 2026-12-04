"""Shared painted surface assets; decoration has no collision geometry."""
import numpy as np
from .geometry import BoxModel


def landing_model(size, root, surface='top'):
    model = BoxModel(size, '#ffffff')
    p = model.meshes[0][0]
    half = np.asarray(size)/2
    # Project every face, including the thin rim, without changing its bounds.
    for axis in range(3):
        u,v = (axis+1)%3,(axis+2)%3
        rows = slice(axis*8,axis*8+8)
        p.uv[rows] = ((p.position[rows][:,[u,v]]+half[[u,v]])/np.asarray(size)[[u,v]]
                      *np.maximum(1,np.asarray(size)[[u,v]]/2.8))
    model.materials[0].update(image=('file',str(root/f'textures/platforms/wood-ivy-{surface}.png')),roughness=.95,nearest=False)
    if surface=='top':
        # Short voxel turf hangs down from the rim, inside the landing footprint.
        positions=[p.position];normals=[p.normal];uvs=[p.uv];indices=[p.indices];offset=len(p.position)
        for axis in (0,2):
            along=2-axis
            for side in (-1,1):
                for i in range(7):
                    length=.06+.018*((i*3+axis)%4)
                    dims=np.array((.065,length,.065));dims[along]=min(.10,size[along]/14)
                    center=np.zeros(3);center[axis]=side*(half[axis]-dims[axis]/2)
                    center[along]=(i-3)*size[along]/8;center[1]=half[1]-length/2
                    blade=BoxModel(dims,'#ffffff').meshes[0][0]
                    positions.append(blade.position+center);normals.append(blade.normal)
                    uvs.append(np.full_like(blade.uv,.4));indices.append(blade.indices+offset);offset+=len(blade.position)
        p.position=np.concatenate(positions).astype(np.float32);p.normal=np.concatenate(normals);p.uv=np.concatenate(uvs)
        p.indices=np.concatenate(indices).astype(np.uint32)
        model.bounds=(p.position.min(0),p.position.max(0))
    return model


def ground_model(size, root):
    """A separate closed six-face ground block; no tiled logs or landing overlay."""
    import gltf
    model=BoxModel(size,'#ffffff');model.name='continuous-ground-block'
    source=model.meshes[0][0]
    size=np.asarray(size)
    for axis in range(3):
        u,v=((2,1) if axis==0 else (0,2) if axis==1 else (0,1))
        rows=slice(axis*8,axis*8+8)
        source.uv[rows]=((source.position[rows][:,[u,v]]+size[[u,v]]/2)/6).astype(np.float32)
    model.materials=[dict(name='ground-grain',color=np.ones(4,dtype=np.float32),
                          image=('file',str(root/'textures/platforms/wood-ivy-ground.png')),roughness=.95),
                     dict(name='ground-bark',color=np.ones(4,dtype=np.float32),
                          image=('file',str(root/'textures/platforms/wood-ivy-bark.png')),roughness=.95)]
    pieces=[]
    for material,mask in [(0,[3]),(1,[0,1,2,4,5])]:
        p=gltf.Primitive();p.position=source.position;p.normal=source.normal;p.uv=source.uv
        p.indices=np.concatenate([source.indices[i*6:(i+1)*6] for i in mask])
        p.material=material;pieces.append(p)
    model.meshes=[pieces]
    return model


def decorate_bark(model, root):
    low,high = model.bounds
    extent = np.maximum(high-low,.001)
    for material in model.materials:
        if not material['name'].startswith('Platform_Bark'):
            continue
        material.update(image=('file',str(root/'textures/platforms/wood-ivy-bark.png')),
                        color=np.ones(4,dtype=np.float32),roughness=.95,nearest=False)
    for mesh in model.meshes:
        for p in mesh:
            if not model.materials[p.material]['name'].startswith('Platform_Bark'):
                continue
            axis = np.where(np.abs(p.normal[:,0])>.5,2,0)
            rows = np.arange(len(p.position))
            p.uv = np.column_stack(((p.position[rows,axis]-low[axis])/extent[axis],
                                    (p.position[:,1]-low[1])/extent[1])).astype(np.float32)
