"""Live Blender MCP builder: periodic voxel tree kit, Y-up exports."""
import json
from pathlib import Path

import bpy
import bmesh

ROOT = Path('C:/Users/jisoo/project/3DGraphics')
OUT = ROOT / 'assets/models/background'
BLEND = ROOT / 'assets/blender/background_trees.blend'
NAMES = ['Tree_Trunk_Mid', 'Tree_Base', 'Tree_Top', 'Tree_Branch_Attach', 'Tree_Vine_Attach']
targets = [OUT / (n.lower()+ext) for n in NAMES for ext in ('.obj','.mtl','.glb','.json')]
targets += [OUT/'tree_kit.json', BLEND]
assert not any(p.exists() for p in targets), 'Output collision; existing files preserved'
assert not any(bpy.data.objects.get(n) for n in NAMES), 'Existing object name collision'
OUT.mkdir(parents=True,exist_ok=True)
BLEND.parent.mkdir(parents=True,exist_ok=True)
before = [o.name for o in bpy.context.scene.objects]
collection = bpy.data.collections.new('Background_Tree_Modules')
bpy.context.scene.collection.children.link(collection)
palette = [('Bark','#795036'),('Bark_Dark','#503624'),('Bark_Light','#a27449'),
           ('Wood','#c09860'),('Moss','#456f36'),('Moss_Light','#749d46'),
           ('Leaf','#467a3d'),('Leaf_Light','#77a653'),('Vine','#365831')]
materials=[]
for label,color in palette:
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    mat=bpy.data.materials.new('BGTree_'+label)
    mat.diffuse_color=(*rgb,1); mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*rgb,1)
    shader.inputs['Roughness'].default_value=.95
    materials.append(mat)

PROFILE={(x,z) for x in range(-6,6) for z in range(-4,4)
         if ((x+.5)/6)**2+((z+.5)/4)**2<=1}

def bark(x,z):
    # Same colour and silhouette at either connector, for every module.
    return 1 if x in (-4,1,4) or z==-2 else 2 if x in (-2,3) else 0

def trunk():
    cells={}
    for y in range(15):
        for x,z in PROFILE:
            mat=bark(x,z)
            # Inset groove and two restrained patches; connector rows untouched.
            if 5<=y<=7 and (x,z)==(-6,-1): continue
            if 3<=y<=7 and x>=3 and z<=-2: mat=4 if y<6 else 5
            if 10<=y<=12 and x<=-3 and z>=1: mat=4
            cells[x,y,z]=mat
    return cells

def base():
    cells={}
    for y in range(8):
        footprint = PROFILE if y>=5 else {
            (x,z) for x in range(-9,9) for z in range(-6,6)
            if ((x+.5)/(9 if y<2 else 7.5))**2+((z+.5)/(6 if y<2 else 5))**2<=1}
        for x,z in footprint:
            mat=bark(x,z)
            if y<2 and (abs(x)>5 or abs(z)>3): mat=4 if (x+z)%4 else 5
            cells[x,y,z]=mat
    return cells

def top():
    cells={}
    for y in range(14):
        if y<3:
            footprint=PROFILE
        elif y<7:
            footprint={(x,z) for x,z in PROFILE if abs(x+.5)<=4 and abs(z+.5)<=3}
        else:
            rx,rz = ((10,7) if y<10 else (8,6) if y<12 else (5,4))
            footprint={(x,z) for x in range(-rx,rx) for z in range(-rz,rz)
                       if ((x+.5)/rx)**2+((z+.5)/rz)**2<=1}
        for x,z in footprint:
            cells[x,y,z] = bark(x,z) if y<7 else (7 if (x//3+z//2+y//2)%4==0 else 6)
    return cells

def branch():
    cells={}
    for x in range(10):
        level=max(0,(x-2)//3)
        for y in range(level,level+2):
            for z in (-1,0): cells[x,y,z]=3 if x==9 else bark(x,z)
    for x in range(6,11):
        for y in (4,5):
            for z in (-2,-1,0,1):
                if abs(x-8)+abs(z+.5)<4: cells[x,y,z]=7 if x%3==0 else 6
    return cells

def vine():
    cells={}
    for y in range(-12,0):
        x=0 if y>=-4 else 1 if y>=-8 else 0
        cells[x,y,0]=8
        if y in (-4,-8): cells[0,y,0]=8; cells[1,y,0]=8
    for y,side in ((-3,-1),(-6,1),(-10,-1)):
        x=0 if y>=-4 or y<-8 else 1
        for dx,dy in ((side,0),(2*side,0),(side,-1)):
            cells[x+dx,y+dy,0]=7 if side<0 else 6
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
    mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(vertices,[],faces); mesh.update()
    obj=bpy.data.objects.new(name,mesh); collection.objects.link(obj)
    for mat in materials: mesh.materials.append(mat)
    for poly,mat in zip(mesh.polygons,ids): poly.material_index=mat; poly.use_smooth=False
    bm=bmesh.new(); bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
    # Open connector surfaces: retain the already outward-wound voxel normals.
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free(); mesh.update()
    for other in bpy.context.selected_objects: other.select_set(False)
    obj.select_set(True); bpy.context.view_layer.objects.active=obj
    bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
    stem=name.lower()
    bpy.ops.wm.obj_export(filepath=str(OUT/(stem+'.obj')),export_selected_objects=True,
        forward_axis='NEGATIVE_Z',up_axis='Y',export_materials=True,
        export_triangulated_mesh=True,path_mode='RELATIVE')
    bpy.ops.export_scene.gltf(filepath=str(OUT/(stem+'.glb')),export_format='GLB',
        use_selection=True,export_yup=True,export_animations=False)
    points=[(v.co.x,v.co.z,-v.co.y) for v in mesh.vertices]
    lower=[round(min(p[i] for p in points),6) for i in range(3)]
    upper=[round(max(p[i] for p in points),6) for i in range(3)]
    info={'name':name,'glb':stem+'.glb','obj':stem+'.obj','mtl':stem+'.mtl',
          'coordinate_system':'Y-up, metres; Blender source Z-up',
          'origin':'attachment anchor at top' if name=='Tree_Vine_Attach' else 'bottom centre / branch attachment anchor',
          'bounds':{'min':lower,'max':upper},'dimensions':[round(b-a,6) for a,b in zip(lower,upper)],
          'vertex_count':len(mesh.vertices),'triangle_count':len(mesh.polygons),
          'open_bottom':open_bottom,'open_top':open_top,'collision':None,
          'materials':[{'name':m.name,'base_color_linear':list(m.diffuse_color),'texture':None} for m in mesh.materials],
          'connector_profile_xz':[[round(x*.1,6),round(z*.1,6)] for x,z in sorted(PROFILE)] if open_bottom or open_top else None,
          'connector_cell_size':.1,'repeat_height':1.5 if name=='Tree_Trunk_Mid' else None}
    (OUT/(stem+'.json')).write_text(json.dumps(info,indent=2),encoding='utf-8')
    obj['background_only']=True
    obj['repeat_height']=info['repeat_height'] or 0
    print(json.dumps({k:info[k] for k in ('name','dimensions','vertex_count','triangle_count')}))
    return obj,info

# Required build order: repeat module, base, top, then independent attachments.
specs=[('Tree_Trunk_Mid',trunk(),True,True),('Tree_Base',base(),False,True),
       ('Tree_Top',top(),True,False),('Tree_Branch_Attach',branch(),False,False),
       ('Tree_Vine_Attach',vine(),False,False)]
objects={}; records={}
for name,cells,ob,ot in specs:
    objects[name],records[name]=build(name,cells,ob,ot)

# Demonstrate stacking using linked meshes, in a separate preview collection.
preview=bpy.data.collections.new('Background_Tree_Stack_Preview')
bpy.context.scene.collection.children.link(preview)
def copy_at(name,label,pos):
    obj=objects[name].copy(); obj.data=objects[name].data; obj.name=label
    preview.objects.link(obj)
    obj.location=(pos[0],-pos[2],pos[1])
    return obj
copy_at('Tree_Base','Tree_Preview_Base',(4,0,0))
for i in range(5): copy_at('Tree_Trunk_Mid',f'Tree_Preview_Mid_{i+1}',(4,.8+1.5*i,0))
copy_at('Tree_Top','Tree_Preview_Top',(4,.8+1.5*5,0))
for i in range(4):
    side=1 if i%2 else -1
    part=copy_at('Tree_Branch_Attach',f'Tree_Preview_Branch_{i+1}',(4+side*.5,1.5+i*1.6,0))
    if side<0: part.rotation_euler.z=3.141592653589793
    copy_at('Tree_Vine_Attach',f'Tree_Preview_Vine_{i+1}',(4+side*.35,2+i*1.6,.4))
# Lay independent source modules beside the assembled preview; exports stay local.
for name,pos in [('Tree_Base',(-3,0,0)),('Tree_Trunk_Mid',(-1,0,0)),
                 ('Tree_Top',(-3,2,0)),('Tree_Branch_Attach',(-1,2,0)),('Tree_Vine_Attach',(-1,4,0))]:
    objects[name].location=(pos[0],-pos[2],pos[1])
manifest={'name':'Modular_Background_Tree_Kit','axis':'Y','units':'metres',
          'base_height':.8,'repeat_height':1.5,'top_height':1.4,
          'assembly':'base at y=0; mid i at y=0.8+1.5*i; top at y=0.8+1.5*mid_count',
          'connector_policy':'Open matching end rings: no hidden coincident caps when stacked. Mid rotation must remain unchanged.',
          'attachments':'Branch extends +X; rotate about Y by pi for left. Vine hangs along -Y; anchor just outside trunk surface.',
          'materials_require_textures':False,'collision':None,
          'reference':'User text; reference image not present in conversation',
          'modules':records,'preexisting_objects_preserved':before}
(OUT/'tree_kit.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
assert all(bpy.data.objects.get(name) is not None for name in before)
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
print('Saved five modules and linked-mesh stack preview; previous objects preserved.')
