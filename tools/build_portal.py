"""Build an airy, volumetric blue-white warp plume with a radial light crown."""
import json
import math
import struct
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]/'assets/models/interactables'
PALETTE=[('Pearl','#edf7ff'),('Ice','#b9d6ff'),('Veil','#b8c9e5'),('Spark','#ffffff'),('Foot','#daeaff')]
ALPHAS=[.55,.22,.035,.95,.4]
cells={}
# Concentric, elliptical filaments enclose a genuinely three-dimensional volume.
# Rounded tops and uneven lengths produce the reference's arched light plume.
for layer,radius in enumerate((7,10,13)):
 for i in range(24):
  angle=2*math.pi*i/24+.13*layer
  x=round(radius*math.cos(angle));z=round(radius*.68*math.sin(angle))
  height=round(50-13*math.cos(angle)**2+3*math.sin(i*2.7+layer))
  for y in range(2,height):
   cells[x,y,z]=0 if y<5 else 1 if y<19 and (i+layer)%3==0 else 2
# Soft central strands; no solid wall across the opening.
for x,z in ((-5,-2),(-2,3),(0,0),(3,-3),(5,2)):
 for y in range(3,50-abs(x)):
  cells[x,y,z]=2
# Radial crown of upturned light at the base, visible from every heading.
for i in range(40):
 angle=2*math.pi*i/40
 for r in range(4,22):
  y=round(1+((r-8)/14)**2*7) if r>8 else 1
  cells[round(r*math.cos(angle)),y,round(r*.7*math.sin(angle))]=0 if r<15 else 4
for r in (7,11,15):
 for i in range(64):
  angle=i*math.pi/32
  cells[round(r*math.cos(angle)),1,round(r*.7*math.sin(angle))]=0
# Deterministic small flecks spiral through the full depth of the column.
for i in range(30):
 angle=i*2.39996;r=5+(i*7)%12;y=5+(i*13)%42
 cells[round(r*math.cos(angle)),y,round(r*.7*math.sin(angle))]=3

planes={}
for p,base in cells.items():
    for axis in range(3):
        u,v=(axis+1)%3,(axis+2)%3
        for sign in (-1,1):
            q=list(p);q[axis]+=sign
            if tuple(q) in cells:continue
            mat=base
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
            p=[0,0,0];p[axis]=level;p[u]=a+du;p[v]=b+dv;quad.append([round(c*.05,5) for c in p])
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
for mat_index,(name,color) in enumerate(PALETTE):
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    materials.append(dict(name='Portal_'+name,pbrMetallicRoughness=dict(baseColorFactor=rgb+[ALPHAS[mat_index]],metallicFactor=0,roughnessFactor=1),alphaMode='BLEND',doubleSided=True,emissiveFactor=[c*.9 for c in rgb]))
doc=dict(asset=dict(version='2.0',generator='Volumetric voxel portal builder'),scene=0,scenes=[dict(nodes=[0])],
         nodes=[dict(name='Portal',mesh=0)],meshes=[dict(primitives=primitives)],materials=materials,
         buffers=[dict(byteLength=len(binary))],bufferViews=views,accessors=accessors)
payload=json.dumps(doc,separators=(',',':')).encode();payload+=b' '*((-len(payload))%4)
binary.extend(b'\0'*((-len(binary))%4))
glb=struct.pack('<III',0x46546c67,2,12+8+len(payload)+8+len(binary))+struct.pack('<II',len(payload),0x4e4f534a)+payload+struct.pack('<II',len(binary),0x004e4942)+binary

OUT.mkdir(parents=True,exist_ok=True)
(OUT/'portal.glb').write_bytes(glb)
obj=['mtllib portal.mtl'];offset=1
for mat,faces in groups.items():
    if not faces:continue
    obj.append('usemtl Portal_'+PALETTE[mat][0])
    for quad,normal in faces:
        obj.extend('v '+' '.join(map(str,p)) for p in quad)
        for tri in ((0,1,2),(0,2,3)):obj.append('f '+' '.join(str(offset+i) for i in tri))
        offset+=4
(OUT/'portal.obj').write_text('\n'.join(obj)+'\n',encoding='utf-8')
mtl=[]
for index,(name,color) in enumerate(PALETTE):
    rgb=' '.join(str(int(color[i:i+2],16)/255) for i in (1,3,5))
    mtl.extend(['newmtl Portal_'+name,'Kd '+rgb,'Ke '+rgb,'d '+str(ALPHAS[index]),'illum 1'])
(OUT/'portal.mtl').write_text('\n'.join(mtl)+'\n',encoding='utf-8')
lo=[min(p[i] for p in all_vertices) for i in range(3)];hi=[max(p[i] for p in all_vertices) for i in range(3)]
meta=json.loads((OUT/'portal.json').read_text(encoding='utf-8'))
meta.update(render_bounds=dict(min=lo,max=hi),dimensions=[round(b-a,4) for a,b in zip(lo,hi)],triangle_count=triangles,vertex_count=len(all_vertices),triangle_budget=12000,budget_met=triangles<=12000,voxel_size=.05)
meta['materials']=materials
(OUT/'portal.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
print(f'Portal: {triangles} triangles, bounds {lo} to {hi}')
