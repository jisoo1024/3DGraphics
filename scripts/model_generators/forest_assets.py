"""Batch-run in live Blender via tools/blender_mcp_call.py.

Voxel union -> exposed faces -> greedy planar merging -> welded triangles.
No pre-existing object, model file, platform or background tree is modified.
"""
import hashlib
import json
import math
from pathlib import Path
import traceback

import bpy
import bmesh

ROOT=Path('C:/Users/jisoo/project/3DGraphics')
BLEND=ROOT/'assets/blender/forest_gameplay_assets.blend'
REPORT=ROOT/'docs/forest-assets-validation'
REPORT.mkdir(parents=True,exist_ok=True)
SPECS=[('Rope_Segment','interactables'),('Banana','obstacles'),('Spear','obstacles'),
       ('Fixed_Spike','obstacles'),('Lupin','characters'),('Player','characters'),
       ('Portal','interactables'),('Goal_Flowers','interactables')]
BUDGET={'Rope_Segment':150,'Banana':100,'Spear':100,'Fixed_Spike':100,
        'Lupin':1000,'Player':1000,'Portal':200,'Goal_Flowers':300}
assert not BLEND.exists(),'Existing source file: refusing overwrite'
assert all(not bpy.data.objects.get(name) for name,_ in SPECS),'Object name conflict'
assert all(not (ROOT/'assets/models'/folder/(name.lower()+ext)).exists()
           for name,folder in SPECS for ext in ('.obj','.mtl','.glb','.json')),'Asset file conflict'
for character in ('lupin','player'):
    assert not (ROOT/'assets/models/characters'/(character+'_parts')).exists(),'Part export conflict'
protected=list((ROOT/'assets/models/platforms').glob('*'))+list((ROOT/'assets/models/background').glob('*'))
protected += [ROOT/'assets/blender/platforms.blend',ROOT/'assets/blender/background_trees.blend']
hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
original={o.name:(o,o.data) for o in bpy.context.scene.objects}
collection=bpy.data.collections.new('Forest_Gameplay_Assets')
bpy.context.scene.collection.children.link(collection)
PALETTE={'brown':'#795034','brown_dark':'#513522','brown_light':'#9b6940',
 'skin':'#e8c99c','skin_light':'#f3dfba','black':'#25302e','white':'#f5f3db',
 'yellow':'#f5cd42','yellow_light':'#ffe67b','rope':'#b18a51','rope_light':'#d3b47a',
 'metal':'#c3d5d5','metal_dark':'#6d929b','green':'#518238','leaf':'#79a648',
 'blue':'#84dbe7','blue_light':'#c6f1ee','shirt':'#53828a','pants':'#48556d',
 'hair':'#60452d','hair_light':'#8a6039','pink':'#de8197','pink_light':'#f2b2bd'}
materials={}
for label,color in PALETTE.items():
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    mat=bpy.data.materials.new('Forest_'+label);mat.diffuse_color=(*rgb,1);mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*rgb,1)
    shader.inputs['Roughness'].default_value=.95
    materials[label]=mat

def coord(p): return (p[0],-p[2],p[1])

def box(c,lo,hi,mat):
    for x in range(lo[0],hi[0]):
        for y in range(lo[1],hi[1]):
            for z in range(lo[2],hi[2]): c[x,y,z]=mat

def rounded(c,lo,hi,mat):
    box(c,lo,hi,mat)
    # One-cell corner cuts preserve the broad pixel-art silhouette.
    for x in (lo[0],hi[0]-1):
        for z in (lo[2],hi[2]-1):
            for y in (lo[1],hi[1]-1): c.pop((x,y,z),None)

def mesh(name,cells,pivot=(0,0,0),step=.1,open_y=()):
    vertices=[];faces=[];ids=[];lookup={};labels=list(materials)
    def vertex(p):
        q=coord(tuple(round(p[i]*step-pivot[i],6) for i in range(3)))
        if q not in lookup: lookup[q]=len(vertices);vertices.append(q)
        return lookup[q]
    for axis in range(3):
        u,v=(axis+1)%3,(axis+2)%3
        for sign in (-1,1):
            planes={}
            for p,mat in cells.items():
                n=list(p);n[axis]+=sign
                if tuple(n) in cells:continue
                layer=p[axis]+(sign==1)
                if axis==1 and layer in open_y:continue
                planes.setdefault(layer,{})[p[u],p[v]]=mat
            for layer,mask in planes.items():
                while mask:
                    a,b=min(mask);mat=mask[a,b];w=h=1
                    while mask.get((a+w,b))==mat:w+=1
                    while all(mask.get((a+i,b+h))==mat for i in range(w)):h+=1
                    for i in range(w):
                        for j in range(h):del mask[a+i,b+j]
                    f=[]
                    for du,dv in ((0,0),(w,0),(w,h),(0,h)):
                        p=[0,0,0];p[axis]=layer;p[u]=a+du;p[v]=b+dv;f.append(vertex(p))
                    if sign<0:f.reverse()
                    faces.append(f);ids.append(labels.index(mat))
    data=bpy.data.meshes.new(name+'_Mesh');data.from_pydata(vertices,[],faces);data.update()
    for mat in materials.values():data.materials.append(mat)
    for poly,mat in zip(data.polygons,ids):poly.material_index=mat;poly.use_smooth=False
    bm=bmesh.new();bm.from_mesh(data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
    bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free();data.update()
    obj=bpy.data.objects.new(name,data);collection.objects.link(obj);obj.location=coord(pivot)
    return obj

def root(name):
    obj=bpy.data.objects.new(name,None);collection.objects.link(obj);return obj

def pointed_tip(obj,base_y,tip_y):
    """Four flat triangular facets terminate the stepped voxel taper."""
    bm=bmesh.new();bm.from_mesh(obj.data)
    cap=[f for f in bm.faces if all(abs(v.co.z-base_y)<1e-5 for v in f.verts)]
    corners=list({v for f in cap for v in f.verts})
    assert len(corners)==4,'Expected a rectangular tip cap'
    cx=sum(v.co.x for v in corners)/4;cy=sum(v.co.y for v in corners)/4
    corners.sort(key=lambda v:math.atan2(v.co.y-cy,v.co.x-cx))
    material=cap[0].material_index
    bmesh.ops.delete(bm,geom=cap,context='FACES_ONLY')
    apex=bm.verts.new((cx,cy,tip_y))
    for i in range(4):
        face=bm.faces.new((corners[i],corners[(i+1)%4],apex));face.material_index=material
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(obj.data);bm.free();obj.data.update()

def part(name,c,pivot,parent,step=.1):
    obj=mesh(name,c,pivot,step);obj.parent=parent;return obj

def rope():
    c={}
    for y in range(20):
        for x in (-1,0):
            for z in (-1,0):c[x,y,z]='rope_light' if (x+z+y//2)%3==0 else 'rope'
    # Connector colours are periodic over the same 20-cell interval.
    for x in (-1,0):
        for z in (-1,0):c[x,19,z]=c[x,0,z]
    return [mesh('Rope_Segment',c,step=.05,open_y=(0,20))],{}

def banana():
    c={}
    for x,y in ((-4,1),(-3,0),(-2,-1),(-1,-2),(0,-2),(1,-1),(2,0),(3,1)):
        box(c,(x,y,-1),(x+1,y+2,1),'brown_dark' if x in (-4,3) else 'yellow')
    obj=mesh('Banana',c,pivot=(0,.025,0),step=.05);obj.location=(0,0,0)
    return [obj],{}

def spear():
    c={};box(c,(-1,0,-1),(1,14,1),'brown')
    box(c,(-2,13,-1),(2,15,1),'metal_dark')
    for y,w in ((15,3),(16,2),(17,1)):
        box(c,(-w,y,-1),(w,y+1,1),'white' if y==17 else 'metal')
    obj=mesh('Spear',c,step=.1);pointed_tip(obj,1.8,2.0)
    return [obj],{}

def spike():
    c={};box(c,(-3,0,-2),(3,1,2),'metal_dark')
    box(c,(-2,1,-1),(2,2,1),'metal');box(c,(-1,2,-1),(1,4,1),'white')
    obj=mesh('Fixed_Spike',c);pointed_tip(obj,.4,.5)
    return [obj],{}

def lupin():
    r=root('Lupin');parts=[];joints={}
    def add(suffix,c,p):
        name='Lupin_'+suffix;parts.append(part(name,c,p,r));joints[name]=list(p)
    c={};rounded(c,(-2,2,-2),(2,6,2),'brown')
    box(c,(-1,3,1),(1,5,2),'skin');add('Body',c,(0,.35,0))
    c={};rounded(c,(-3,6,-2),(3,11,2),'brown_light')
    box(c,(-2,7,1),(2,10,3),'skin_light')
    box(c,(-4,7,-1),(-3,9,1),'skin');box(c,(3,7,-1),(4,9,1),'skin')
    # 0.1m eyes and muzzle create a readable expression at game distance.
    c[-2,9,2]='black';c[1,9,2]='black';box(c,(-1,7,2),(1,8,3),'brown_dark')
    add('Head',c,(0,.65,0))
    for side,label in ((-1,'L'),(1,'R')):
        x=-4 if side<0 else 2;c={};box(c,(x,2,-1),(x+2,6,1),'brown')
        box(c,(x,1,0),(x+2,3,2),'skin');add('Arm_'+label,c,(side*.25,.55,0))
        x=-2 if side<0 else 0;c={};box(c,(x,0,-1),(x+2,2,2),'brown_dark')
        add('Leg_'+label,c,(side*.1,.22,0))
    c={}
    for z,y in ((-3,3),(-4,3),(-5,4),(-5,5),(-4,6),(-3,6)):
        box(c,(0,y,z),(1,y+1,z+1),'brown_light')
    add('Tail',c,(0,.35,-.15))
    return [r]+parts,{'joint_positions':joints,'banana_spawn_point':[-.3,.2,.2],
        'attachment_points':{'banana_hand':{'node':'Lupin_Arm_L','local_position':[-.05,-.35,.2]}},
        'animation_states':{
            'Idle':{'duration':1.2,'loop':True,'keys':[{'time':0,'rotation':{}},{'time':.6,'rotation':{'Lupin_Head':[0,.06,0]}},{'time':1.2,'rotation':{}}]},
            'Attack_Prepare':{'duration':.35,'loop':False,'keys':[{'time':0,'rotation':{}},{'time':.35,'rotation':{'Lupin_Arm_L':[-2.2,0,-.2],'Lupin_Head':[-.12,0,0]}}]},
            'Attack_Throw':{'duration':.22,'loop':False,'keys':[{'time':0,'rotation':{'Lupin_Arm_L':[-2.2,0,-.2]}},{'time':.14,'rotation':{'Lupin_Arm_L':[-.7,0,.1]}},{'time':.22,'rotation':{'Lupin_Arm_L':[-.3,0,0]}}],'events':[{'time':.14,'name':'spawn_banana','attachment':'banana_hand'}]},
            'Attack_Recover':{'duration':.3,'loop':False,'keys':[{'time':0,'rotation':{'Lupin_Arm_L':[-.3,0,0]}},{'time':.3,'rotation':{}}]}}}

def player():
    r=root('Player');parts=[];joints={}
    def add(suffix,c,p):
        name='Player_'+suffix;parts.append(part(name,c,p,r));joints[name]=list(p)
    c={};box(c,(-2,3,-1),(2,8,2),'shirt');box(c,(-2,3,-1),(2,4,2),'pants')
    add('Body',c,(0,.55,0))
    c={};rounded(c,(-3,8,-2),(3,14,3),'skin')
    box(c,(-3,12,-2),(3,14,3),'hair');box(c,(-3,9,-2),(3,12,-1),'hair')
    box(c,(-3,10,2),(-2,13,3),'hair_light');box(c,(1,11,2),(3,13,3),'hair')
    c[-2,10,2]='black';c[1,10,2]='black';c[0,9,2]='pink'
    add('Head',c,(0,.85,0))
    for side,label in ((-1,'L'),(1,'R')):
        x=-4 if side<0 else 2;c={};box(c,(x,4,0),(x+2,7,2),'skin')
        box(c,(x,6,0),(x+2,8,2),'shirt');add('Arm_'+label,c,(side*.25,.75,.05))
        x=-2 if side<0 else 0;c={};box(c,(x,0,-1),(x+2,3,2),'pants')
        box(c,(x,0,-1),(x+2,1,3),'brown_dark');add('Leg_'+label,c,(side*.1,.3,0))
    states={}
    for name,duration,poses in [
        ('Idle',1.4,[{}, {'Player_Head':[0,.04,0]},{}]),
        ('Walk',.6,[{'Player_Arm_L':[.45,0,0],'Player_Arm_R':[-.45,0,0],'Player_Leg_L':[-.55,0,0],'Player_Leg_R':[.55,0,0]},
                    {'Player_Arm_L':[-.45,0,0],'Player_Arm_R':[.45,0,0],'Player_Leg_L':[.55,0,0],'Player_Leg_R':[-.55,0,0]},
                    {'Player_Arm_L':[.45,0,0],'Player_Arm_R':[-.45,0,0],'Player_Leg_L':[-.55,0,0],'Player_Leg_R':[.55,0,0]}]),
        ('Jump',.35,[{}, {'Player_Arm_L':[-1,0,-.25],'Player_Arm_R':[-1,0,.25],'Player_Leg_L':[-.35,0,0],'Player_Leg_R':[.2,0,0]}]),
        ('Fall',.5,[{'Player_Arm_L':[0,0,-.65],'Player_Arm_R':[0,0,.65],'Player_Leg_L':[.1,0,0]}, {'Player_Arm_L':[0,0,-.8],'Player_Arm_R':[0,0,.8],'Player_Leg_L':[-.1,0,0]}]),
        ('Land',.2,[{'Player_Body':[.15,0,0],'Player_Leg_L':[-.25,0,0],'Player_Leg_R':[-.25,0,0]},{}]),
        ('Climb',.8,[{'Player_Arm_L':[-2.6,0,0],'Player_Arm_R':[-1.8,0,0],'Player_Leg_L':[-.35,0,0]},
                     {'Player_Arm_L':[-1.8,0,0],'Player_Arm_R':[-2.6,0,0],'Player_Leg_R':[-.35,0,0]},
                     {'Player_Arm_L':[-2.6,0,0],'Player_Arm_R':[-1.8,0,0],'Player_Leg_L':[-.35,0,0]}]),
        ('Hit',.4,[{'Player_Body':[-.3,0,0],'Player_Head':[-.2,0,0],'Player_Arm_L':[0,0,-.8],'Player_Arm_R':[0,0,.8]},{}])]:
        states[name]={'duration':duration,'loop':name in ('Idle','Walk','Fall','Climb'),
                      'keys':[{'time':i*duration/(len(poses)-1),'rotation':p} for i,p in enumerate(poses)]}
    return [r]+parts,{'joint_positions':joints,'character_height':1.4,'animation_states':states}

def portal():
    c={}
    # Opaque stepped arch and sparse white motes, no unsupported alpha shader.
    for y in range(17):
        x=5 if y<12 else 4 if y<15 else 3
        for side in (-1,1):box(c,(side*x,y,-1),(side*x+1,y+1,1),'blue')
    box(c,(-3,17,-1),(4,18,1),'white')
    box(c,(-4,0,-2),(5,1,2),'blue_light')
    for x,y in ((-2,5),(1,10),(-1,14)):
        box(c,(x,y,0),(x+1,y+1,1),'white')
    return [mesh('Portal',c)],{}

def flowers():
    c={};box(c,(-4,0,-2),(4,1,2),'green')
    for x,h,z in ((-3,4,0),(0,5,0),(3,3,0)):
        box(c,(x,1,z),(x+1,h,z+1),'green')
        # Anthurium-like pink stepped spathes with yellow central spadices.
        for dx,dy in ((-1,0),(0,0),(1,0),(0,1)):
            box(c,(x+dx,h+dy,z),(x+dx+1,h+dy+1,z+1),'pink_light' if dx<0 else 'pink')
        box(c,(x,h,z+1),(x+1,h+2,z+2),'yellow')
    return [mesh('Goal_Flowers',c)],{}

FACTORIES={'Rope_Segment':rope,'Banana':banana,'Spear':spear,'Fixed_Spike':spike,
           'Lupin':lupin,'Player':player,'Portal':portal,'Goal_Flowers':flowers}
results={};failures={}

def select(objects):
    for scene in bpy.data.scenes:
        for layer in scene.view_layers:
            for other in layer.objects:other.select_set(False,view_layer=layer)
    for obj in objects:obj.select_set(True)
    bpy.context.view_layer.objects.active=next(o for o in objects if o.type=='MESH')

def export(name,folder,objects,extra):
    directory=ROOT/'assets/models'/folder;directory.mkdir(parents=True,exist_ok=True)
    stem=name.lower();select(objects)
    bpy.ops.wm.obj_export(filepath=str(directory/(stem+'.obj')),export_selected_objects=True,
        forward_axis='NEGATIVE_Z',up_axis='Y',export_materials=True,export_triangulated_mesh=True,path_mode='RELATIVE')
    bpy.ops.export_scene.gltf(filepath=str(directory/(stem+'.glb')),export_format='GLB',
        use_selection=True,use_active_scene=True,export_yup=True,export_animations=False)
    mesh_objects=[o for o in objects if o.type=='MESH']
    points=[(o.matrix_world@v.co) for o in mesh_objects for v in o.data.vertices]
    points=[(p.x,p.z,-p.y) for p in points]
    lo=[round(min(p[i] for p in points),6) for i in range(3)]
    hi=[round(max(p[i] for p in points),6) for i in range(3)]
    vertices=sum(len(o.data.vertices) for o in mesh_objects);triangles=sum(len(o.data.polygons) for o in mesh_objects)
    data={'name':name,'model_path':str((directory/(stem+'.glb')).relative_to(ROOT)).replace('\\','/'),
          'obj_path':str((directory/(stem+'.obj')).relative_to(ROOT)).replace('\\','/'),
          'dimensions':[round(b-a,6) for a,b in zip(lo,hi)],'render_bounds':{'min':lo,'max':hi},
          'origin':[0,0,0],'vertex_count':vertices,'triangle_count':triangles,
          'collider_min':lo,'collider_max':hi,'collider_type':'AABB','forward_axis':'+Z','up_axis':'+Y',
          'attachment_points':{},'voxel_size':.05 if name in ('Rope_Segment','Banana') else .1,
          'triangle_budget':BUDGET[name],'budget_met':triangles<=BUDGET[name],
          'materials':[{'name':m.name,'base_color_linear':list(m.diffuse_color),'texture':None} for m in materials.values()
                       if any(p.material_index==list(materials.values()).index(m) for o in mesh_objects for p in o.data.polygons)],
          'collision_is_separate_from_render_geometry':True}
    data.update(extra)
    if name=='Rope_Segment':data.update({'segment_height':hi[1]-lo[1],'repeat_offset':[0,hi[1]-lo[1],0],
        'collider_type':'climb_AABB','climb_bounds':{'min':[-.28,lo[1],-.28],'max':[.28,hi[1],.28]},
        'collider_min':[-.28,lo[1],-.28],'collider_max':[.28,hi[1],.28],
        'open_connectors':True,'origin_description':'bottom centre'})
    if name=='Banana':data.update({'collider_type':'sphere','collider_radius':max(math.sqrt(sum(v*v for v in p)) for p in points),
        'rotation_speed':5.0,'origin_description':'centre of full render bounds'})
    if name=='Spear':data.update({'forward_axis':'+Y','extend_direction':[0,1,0],'max_extension':hi[1],
        'length':hi[1],'hitbox':{'min':lo,'max':hi},'movement_states':['Retracted','Extending','Extended','Retracting'],
        'origin_description':'shaft bottom centre','housing_status':'omitted: no distinct housing visible in reference',
        'retracted_visibility':'hide instance when fully retracted; use clipping or host occlusion during travel'})
    if name=='Fixed_Spike':data['origin_description']='bottom centre'
    if name in ('Portal','Goal_Flowers'):
        data.update({'collider_type':'trigger_AABB','collider_min':[lo[0]-.2,0,-.4],
                     'collider_max':[hi[0]+.2,max(hi[1],1),.4]})
    if name=='Player':data.update({'collider_min':[-.32,0,-.32],'collider_max':[.32,1.4,.32]})
    if name in ('Lupin','Player'):
        data['animation_source']='JSON rigid part rotations in radians; evaluated by Python node_world'
        data['parts']={}
        partdir=directory/(stem+'_parts');partdir.mkdir()
        for obj in mesh_objects:
            select([obj]);position=obj.location.copy();obj.location=(0,0,0)
            bpy.context.view_layer.update()
            path=partdir/(obj.name.lower()+'.obj')
            bpy.ops.wm.obj_export(filepath=str(path),export_selected_objects=True,forward_axis='NEGATIVE_Z',up_axis='Y',
                export_materials=True,export_triangulated_mesh=True,path_mode='RELATIVE')
            obj.location=position;bpy.context.view_layer.update()
            data['parts'][obj.name]={'obj_path':str(path.relative_to(ROOT)).replace('\\','/'),
                'pivot':data['joint_positions'][obj.name],'parent':name}
    if name=='Lupin':
        jp=data['joint_positions']['Lupin_Arm_L'];local=data['attachment_points']['banana_hand']['local_position']
        data['banana_spawn_point']=[round(a+b,6) for a,b in zip(jp,local)]
    (directory/(stem+'.json')).write_text(json.dumps(data,indent=2),encoding='utf-8')
    print(json.dumps({k:data[k] for k in ('name','dimensions','vertex_count','triangle_count','budget_met')}))
    return data

for index,(name,folder) in enumerate(SPECS):
    try:
        objects,extra=FACTORIES[name]()
        bpy.context.view_layer.update()
        data=export(name,folder,objects,extra);results[name]=data
        # All export roots retain local origin. Only gallery placement is offset.
        roots=[o for o in objects if o.parent is None]
        for obj in roots:obj.location.x+=(index%4)*2.5;obj.location.y+=(index//4)*3
    except Exception:
        failures[name]=traceback.format_exc();print('ASSET FAILED '+name+' '+failures[name])

assert all(bpy.data.objects.get(n) is obj and obj.data is data for n,(obj,data) in original.items())
after={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
assert hashes==after,'Protected asset changed'
gallery=bpy.data.scenes.new('Forest_Gameplay_Asset_Gallery');gallery.collection.children.link(collection)
bpy.context.window.scene=gallery
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.shading.color_type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
summary={'models':results,'failures':failures,'omitted':{'Spear_Housing':'No distinct housing visible in supplied article screenshots; no invented decoration'},
    'source_article':'https://www.inven.co.kr/webzine/news/?news=276012&site=maple',
    'reference_images':'docs/forest-assets-validation/reference/',
    'protected_asset_sha256_before':hashes,'protected_asset_sha256_after':after,
    'original_scene_objects_preserved':True,'blender_file':str(BLEND.relative_to(ROOT)).replace('\\','/'),
    'notes':['No separate attached reference image was available. Article screenshots were downloaded and inspected.',
             'Spear head uses stepped voxel taper, opaque materials. Portal is an opaque stylized arch.',
             'Animation and attack timing are controlled by Python; main gameplay logic unchanged.']}
(REPORT/'generation.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print('BATCH_RESULT '+json.dumps({'models':len(results),'failures':failures,'omitted':summary['omitted']}))
