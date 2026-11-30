"""Replace only the five tree-module meshes with thick twisting voxel vines.

Existing names, connector sections, heights and file paths are preserved.
Original source/export files are backed up before any mutation.
"""
import json
import math
import shutil
from pathlib import Path

import bpy
import bmesh

ROOT=Path('C:/Users/jisoo/project/3DGraphics')
OUT=ROOT/'assets/models/background'
BLEND=ROOT/'assets/blender/background_trees.blend'
BACKUP=ROOT/'assets/backups/background_trees_wood_v1'
NAMES=['Tree_Trunk_Mid','Tree_Base','Tree_Top','Tree_Branch_Attach','Tree_Vine_Attach']
assert not BACKUP.exists(), 'Backup already exists: do not overwrite an earlier revision'
assert all(bpy.data.objects.get(name) for name in NAMES), 'Original module objects must be present'
BACKUP.mkdir(parents=True)
shutil.copytree(OUT,BACKUP/'models')
shutil.copy2(BLEND,BACKUP/'background_trees.blend')
shutil.copytree(ROOT/'docs/background-trees-validation',BACKUP/'validation')
manifest=json.loads((OUT/'tree_kit.json').read_text(encoding='utf-8'))
before={o.name:o.data for o in bpy.context.scene.objects if o.type=='MESH' and o.name not in NAMES
        and not o.name.startswith('Tree_Preview_')}
collection=bpy.data.collections['Background_Tree_Modules']
palette=[('Vine_Deep','#203e2b'),('Vine_Groove','#162e24'),('Vine_Ridge','#496c36'),
         ('Vine_Lime','#729148'),('Moss','#536d35'),('Moss_Light','#879e4d'),
         ('Leaf','#376a39'),('Leaf_Light','#7d9b4b'),('Vine_Tendril','#2c5133')]
materials=[]
for label,color in palette:
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    mat=bpy.data.materials.new('BGVine_'+label)
    mat.diffuse_color=(*rgb,1); mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*rgb,1)
    shader.inputs['Roughness'].default_value=.95
    materials.append(mat)

PROFILE={(x,z) for x in range(-6,6) for z in range(-4,4)
         if ((x+.5)/6)**2+((z+.5)/4)**2<=1}

def strand(x,z,phase=0):
    distances=[((x+.5-3*math.cos(phase+k*2*math.pi/3))/4)**2
               +((z+.5-2*math.sin(phase+k*2*math.pi/3))/3)**2 for k in range(3)]
    index=min(range(3),key=lambda k:distances[k])
    return distances[index], index

def connector_mat(x,z):
    return (0,2,3)[strand(x,z)[1]]

def trunk():
    cells={}
    for y in range(15):
        if y in (0,1,13,14):
            for x,z in PROFILE: cells[x,y,z]=connector_mat(x,z)
            continue
        phase=round(y/3)/5*2*math.pi
        for x in range(-7,7):
            for z in range(-5,5):
                d,index=strand(x,z,phase)
                if d<=1 or ((x+.5)/4.5)**2+((z+.5)/3)**2<=1:
                    cells[x,y,z]=(0,2,3)[index]
    return cells

def base():
    cells={}
    for y in range(8):
        if y>=5:
            for x,z in PROFILE: cells[x,y,z]=connector_mat(x,z)
        else:
            radius=1.35 if y<2 else 1.15
            for x in range(-9,9):
                for z in range(-6,6):
                    d,index=strand(x/radius,z/radius,-.4*(5-y))
                    if d<=1:
                        cells[x,y,z]=(0,2,3)[index]
    return cells

def top():
    cells={}
    for y in range(14):
        if y<3:
            for x,z in PROFILE: cells[x,y,z]=connector_mat(x,z)
            continue
        # Split into rising green fingers: no horizontal tree canopy.
        tips=[(-3+max(0,y-7)//3,-1,13),(2+max(0,y-6)//3,1,11),(0,-2,14)]
        for i,(cx,cz,end) in enumerate(tips):
            if y>=end: continue
            radius=3 if y<7 else 2 if y<10 else 1
            for x in range(cx-radius,cx+radius+1):
                for z in range(cz-radius,cz+radius+1):
                    if ((x-cx)/radius)**2+((z-cz)/max(1,radius-1))**2<=1:
                        cells[x,y,z]=(0,2,3)[i]
    # Compact leaves on the curled tips, rather than a crown.
    for x in range(-5,-2):
        for z in (-1,0): cells[x,10,z]=7
    for x in (4,5):
        for y in (8,9): cells[x,y,1]=6
    return cells

def branch():
    cells={}
    # Thick outward shoot which bends upwards and hooks back.
    for step in range(11):
        cx=min(step,7); cy=max(0,step-4)
        if step>=9: cx=7-(step-8)
        for x in (cx,cx+1):
            for y in (cy,cy+1):
                for z in (-1,0): cells[x,y,z]=2 if x%3 else 0
    for x in range(3,6):
        for y in (3,4): cells[x,y,1]=7
    return cells

def vine():
    cells={}
    for y in range(-12,0):
        cx=round(1.5*math.sin((y+12)/12*math.pi*2))
        for x in (cx,cx+1):
            for z in (0,1): cells[x,y,z]=8 if x==cx else 2
    for y,side in ((-3,-1),(-7,1),(-10,-1)):
        cx=round(1.5*math.sin((y+12)/12*math.pi*2))
        for dx,dy in ((side,0),(2*side,0),(side,-1)):
            cells[cx+dx,y+dy,0]=7 if side<0 else 6
    return cells

def build(name,cells,open_bottom=False,open_top=False):
    lo_y=min(p[1] for p in cells); hi_y=max(p[1] for p in cells)+1
    vertices=[]; faces=[]; ids=[]; lookup={}
    def vertex(p):
        q=(round(p[0]*.1,6),round(-p[2]*.1,6),round(p[1]*.1,6))
        if q not in lookup: lookup[q]=len(vertices); vertices.append(q)
        return lookup[q]
    for axis in range(3):
        u,v=(axis+1)%3,(axis+2)%3
        for sign in (-1,1):
            planes={}
            for p,mat in cells.items():
                neighbor=list(p); neighbor[axis]+=sign
                if tuple(neighbor) in cells: continue
                layer=p[axis]+(sign==1)
                if axis==1 and ((open_bottom and layer==lo_y) or (open_top and layer==hi_y)): continue
                planes.setdefault(layer,{})[p[u],p[v]]=mat
            for layer,mask in planes.items():
                while mask:
                    a,b=min(mask); mat=mask[a,b]; w=h=1
                    while mask.get((a+w,b))==mat: w+=1
                    while all(mask.get((a+i,b+h))==mat for i in range(w)): h+=1
                    for i in range(w):
                        for j in range(h): del mask[a+i,b+j]
                    face=[]
                    for du,dv in ((0,0),(w,0),(w,h),(0,h)):
                        p=[0,0,0]; p[axis]=layer; p[u]=a+du; p[v]=b+dv
                        face.append(vertex(p))
                    if sign<0: face.reverse()
                    faces.append(face); ids.append(mat)
    mesh=bpy.data.meshes.new(name+'_ThickVine_Mesh'); mesh.from_pydata(vertices,[],faces); mesh.update()
    for mat in materials: mesh.materials.append(mat)
    for poly,mat in zip(mesh.polygons,ids): poly.material_index=mat; poly.use_smooth=False
    bm=bmesh.new(); bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj=bpy.data.objects[name]; old_mesh=obj.data
    # Update linked previews along with the source without deleting any object.
    for other in bpy.data.objects:
        if other.type=='MESH' and other.data is old_mesh: other.data=mesh
    saved_location=obj.location.copy(); obj.location=(0,0,0)
    for other in bpy.context.selected_objects: other.select_set(False)
    obj.select_set(True); bpy.context.view_layer.objects.active=obj
    stem=name.lower()
    bpy.ops.wm.obj_export(filepath=str(OUT/(stem+'.obj')),export_selected_objects=True,
        forward_axis='NEGATIVE_Z',up_axis='Y',export_materials=True,
        export_triangulated_mesh=True,path_mode='RELATIVE')
    bpy.ops.export_scene.gltf(filepath=str(OUT/(stem+'.glb')),export_format='GLB',
        use_selection=True,export_yup=True,export_animations=False)
    obj.location=saved_location
    info=manifest['modules'][name]
    points=[(v.co.x,v.co.z,-v.co.y) for v in mesh.vertices]
    lower=[round(min(p[i] for p in points),6) for i in range(3)]
    upper=[round(max(p[i] for p in points),6) for i in range(3)]
    info.update({'style':'Thick intertwined fantasy vines',
        'bounds':{'min':lower,'max':upper},'dimensions':[round(b-a,6) for a,b in zip(lower,upper)],
        'vertex_count':len(mesh.vertices),'triangle_count':len(mesh.polygons),
        'materials':[{'name':m.name,'base_color_linear':list(m.diffuse_color),'texture':None} for m in mesh.materials]})
    (OUT/(stem+'.json')).write_text(json.dumps(info,indent=2),encoding='utf-8')
    obj['style']='Thick intertwined fantasy vines'
    print(json.dumps({k:info[k] for k in ('name','dimensions','vertex_count','triangle_count')}))

for spec in [('Tree_Trunk_Mid',trunk(),True,True),('Tree_Base',base(),False,True),
             ('Tree_Top',top(),True,False),('Tree_Branch_Attach',branch(),False,False),
             ('Tree_Vine_Attach',vine(),False,False)]: build(*spec)
manifest['style']='Thick intertwined green fantasy vines; compatible tree module names'
manifest['revision']=2
manifest['previous_version_backup']='assets/backups/background_trees_wood_v1'
(OUT/'tree_kit.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
assert all(bpy.data.objects[name].data is mesh for name,mesh in before.items())
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
print('Updated all five modules and linked previews; wood version backed up; unrelated objects unchanged.')
