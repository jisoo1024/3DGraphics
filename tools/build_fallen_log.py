"""Build a closed, voxel fallen trunk with cut ends and a rope fastening band."""
import json
import math
import struct
from pathlib import Path

OUT=Path(__file__).resolve().parents[1]/'assets/models/background'
PALETTE=[('Bark','#315327'),('Bark_Shadow','#102f1c'),('Bark_Ridge','#648735'),
         ('Cut_Wood','#aa804c'),('Growth_Ring','#745131'),('Moss','#567832'),('Rope_Band','#907246'),
         ('Vine_Deep','#193f20'),('Vine_Green','#4d7c2b'),('Leaf_Light','#85a54b')]
cells={}
for z in range(-22,22):
    for x in range(-3,3):
        for y in range(-3,3):
            if ((x+.5)/3)**2+((y+.5)/3)**2<=1:
                cells[x,y,z]=0
# Short broken branch and a solid fastening collar, unioned without buried faces.
for x in range(2,6):
    for y in (-1,0):
        for z in (13,14):cells[x,y,z]=0
# Raised voxel vines spiral around the trunk, using the upright kit's greens.
for z in range(-21,22):
    angle=z*.35
    x=round(3.1*math.cos(angle));y=round(3.1*math.sin(angle))
    for dz in (0,1):cells[x,y,min(21,z+dz)]=7 if z%5<2 else 8
for z in (-15,-7,8,16):
    for dx,dy,dz in ((0,3,0),(-1,3,0),(-2,3,1),(-1,4,1),(-2,4,2),(-3,3,2)):
        cells[dx,dy,z+dz]=9 if dy==4 else 8
for x in range(-4,4):
    for y in range(-4,4):
        if ((x+.5)/4)**2+((y+.5)/4)**2<=1:
            for z in (-1,0):cells[x,y,z]=6

planes={}
for p,base in cells.items():
    for axis in range(3):
        u,v=(axis+1)%3,(axis+2)%3
        for sign in (-1,1):
            q=list(p);q[axis]+=sign
            if tuple(q) in cells:continue
            mat=base
            if base not in (6,7,8,9):
                if axis==2:
                    r=max(abs(p[0]+.5),abs(p[1]+.5));mat=4 if 1<r<2 else 3
                else:
                    mat=1 if (p[0]+2*p[1])%4==0 else 2 if (p[0]-p[1])%3==0 else 0
                    if axis==1 and sign==1 and p[0]<0 and 4<p[2]<15:mat=5
            planes.setdefault((axis,sign,p[axis]+(sign==1)),{})[p[u],p[v]]=mat

groups={i:[] for i in range(len(PALETTE))}
for (axis,sign,level),mask in planes.items():
    u,v=(axis+1)%3,(axis+2)%3
    while mask:
        a,b=min(mask);mat=mask[a,b];w=h=1
        while mask.get((a+w,b))==mat:w+=1
        while all(mask.get((a+i,b+h))==mat for i in range(w)):h+=1
        for i in range(w):
            for j in range(h):del mask[a+i,b+j]
        quad=[]
        for du,dv in ((0,0),(w,0),(w,h),(0,h)):
            p=[0,0,0];p[axis]=level;p[u]=a+du;p[v]=b+dv;quad.append([round(c*.1,5) for c in p])
        if sign<0:quad.reverse()
        normal=[0,0,0];normal[axis]=sign
        groups[mat].append((quad,normal))

binary=bytearray();views=[];accessors=[]
def accessor(values,kind,component=5126,bounds=False):
    while len(binary)%4:binary.append(0)
    start=len(binary);flat=[c for v in values for c in (v if isinstance(v,list) else [v])]
    binary.extend(struct.pack('<'+('f' if component==5126 else 'I')*len(flat),*flat))
    views.append(dict(buffer=0,byteOffset=start,byteLength=len(binary)-start))
    item=dict(bufferView=len(views)-1,componentType=component,count=len(values),type=kind)
    if bounds:item.update(min=[min(v[i] for v in values) for i in range(3)],max=[max(v[i] for v in values) for i in range(3)])
    accessors.append(item);return len(accessors)-1

primitives=[];all_vertices=[];triangles=0
for mat,faces in groups.items():
    if not faces:continue
    positions=[];normals=[];indices=[]
    for quad,n in faces:
        start=len(positions);positions.extend(quad);normals.extend([n]*4)
        indices.extend(start+i for i in (0,1,2,0,2,3))
    primitives.append(dict(attributes=dict(POSITION=accessor(positions,'VEC3',bounds=True),NORMAL=accessor(normals,'VEC3')),
                           indices=accessor(indices,'SCALAR',5125),material=mat))
    all_vertices.extend(positions);triangles+=len(indices)//3
materials=[]
for name,color in PALETTE:
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials.append(dict(name='Fallen_'+name,pbrMetallicRoughness=dict(baseColorFactor=rgb+[1],metallicFactor=0,roughnessFactor=.95)))
doc=dict(asset=dict(version='2.0',generator='Fallen log voxel surface builder'),scene=0,scenes=[dict(nodes=[0])],
         nodes=[dict(name='Fallen_Log',mesh=0)],meshes=[dict(primitives=primitives)],materials=materials,
         buffers=[dict(byteLength=len(binary))],bufferViews=views,accessors=accessors)
payload=json.dumps(doc,separators=(',',':')).encode();payload+=b' '*((-len(payload))%4)
binary.extend(b'\0'*((-len(binary))%4))
glb=struct.pack('<III',0x46546c67,2,12+8+len(payload)+8+len(binary))+struct.pack('<II',len(payload),0x4e4f534a)+payload+struct.pack('<II',len(binary),0x004e4942)+binary
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'fallen_log.glb').write_bytes(glb)
lo=[min(p[i] for p in all_vertices) for i in range(3)];hi=[max(p[i] for p in all_vertices) for i in range(3)]
(OUT/'fallen_log.json').write_text(json.dumps(dict(name='Fallen_Log',axis='Z',render_bounds=dict(min=lo,max=hi),
    dimensions=[b-a for a,b in zip(lo,hi)],triangle_count=triangles,rope_attachment=[0,-.4,0],length=4.4),indent=2),encoding='utf-8')
print(f'Fallen_Log: {triangles} triangles, closed trunk, cut ends and rope collar')
