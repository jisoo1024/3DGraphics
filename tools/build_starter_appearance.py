"""Build independently replaceable starter meshes and face atlases, player_base_v1."""
import json
import struct
from pathlib import Path
import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'assets/models/character_items/starter'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0

def xyz(p):return (p[0],-p[2],p[1])
def linear(c):return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4

# A single reusable pixel palette; material colour variants share geometry.
image=bpy.data.images.new('Starter_PixelAtlas',width=256,height=256,alpha=False)
pixels=[]
for y in range(256):
    for x in range(256):
        c=.97 if (x//4+y//4)%5==0 else 1.
        pixels.extend((c,c,c,1))
image.pixels[:]=pixels
image.filepath_raw=str(OUT/'starter_atlas.png');image.file_format='PNG';image.save();image.pack()

def material(name,color):
    m=bpy.data.materials.new(name);m.use_nodes=True
    rgb=[linear(int(color[i:i+2],16)/255) for i in (1,3,5)]
    m['base_color']=rgb
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=1;p.inputs['Metallic'].default_value=0
    tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.interpolation='Closest'
    # Multiply palette texture by material colour through MixRGB.
    mix=m.node_tree.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
    mix.inputs[2].default_value=(*rgb,1)
    m.node_tree.links.new(tex.outputs['Color'],mix.inputs[1]);m.node_tree.links.new(mix.outputs[0],p.inputs['Base Color'])
    # glTF exports multiplication by a constant as baseColorFactor.
    return m

M={k:material(k,c) for k,c in dict(Hair='#68422f',HairLight='#9a6846',
    Shirt='#53818a',Trim='#e8d9ae',Pants='#485870',Shoe='#62432c',Sole='#302f39').items()}

def mesh(name,joint,rings,mat,center=(0,0,0),cap=True):
    vs=[];fs=[]
    for y,w,d,b in rings:
        for x,z in ((-w+b,-d),(w-b,-d),(w,-d+b),(w,d-b),(w-b,d),(-w+b,d),(-w,d-b),(-w,-d+b)):
            vs.append(xyz((x+center[0],y+center[1],z+center[2])))
    for r in range(len(rings)-1):
        for i in range(8):a=r*8+i;b=r*8+(i+1)%8;fs.append((a,b,b+8,a+8))
    if cap:
        for off in (0,(len(rings)-1)*8):
            fs.extend(tuple(off+i for i in f) for f in ((0,1,2,3),(0,3,4,7),(7,4,5,6)))
    data=bpy.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update()
    bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
    ob=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(ob);ob['bind_joint']=joint
    data.materials.append(M[mat]);uv=data.uv_layers.new()
    for p in data.polygons:
        for k,li in enumerate(p.loop_indices):uv.data[li].uv=((k in (1,2))*.12+.01,(k in (2,3))*.12+.01)
    return ob

def box(name,joint,lo,hi,mat):
    c=[(lo[i]+hi[i])/2 for i in range(3)];w=(hi[0]-lo[0])/2;d=(hi[2]-lo[2])/2
    return mesh(name,joint,[(lo[1],w,d,min(w,d)*.12),(hi[1],w,d,min(w,d)*.12)],mat,(c[0],0,c[2]))

def export(name,objects):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.export_scene.gltf(filepath=str(OUT/(name+'.glb')),export_format='GLB',use_selection=True,
                              export_yup=True,export_animations=False,export_extras=True)
    # Use exactly nearest min/mag, avoiding generated mipmap minification.
    path=OUT/(name+'.glb');raw=path.read_bytes();size=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+size]);binary=raw[28+size:]
    for s in doc.get('samplers',[]):s.update(minFilter=9728,magFilter=9728)
    for material in doc['materials']:
        material['pbrMetallicRoughness']['baseColorFactor']=list(bpy.data.materials[material['name']]['base_color'])+[1]
    enc=json.dumps(doc,separators=(',',':')).encode();enc+=b' '*(-len(enc)%4)
    path.write_bytes(struct.pack('<III',0x46546c67,2,28+len(enc)+len(binary))+struct.pack('<II',len(enc),0x4e4f534a)+enc+struct.pack('<II',len(binary),0x004e4942)+binary)
    data=dict(rig_standard='player_base_v1',bindings={ob.name:ob['bind_joint'] for ob in objects},
              triangles=sum(sum(len(p.vertices)-2 for p in ob.data.polygons) for ob in objects))
    (OUT/(name+'.json')).write_text(json.dumps(data,indent=2),encoding='utf-8')
    source=ROOT/'assets/blender/character_items';source.mkdir(parents=True,exist_ok=True)
    # Keep a separate source per category, without other item meshes.
    for ob in list(bpy.data.objects):
        if ob not in objects:bpy.data.objects.remove(ob,do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(source/(name+'.blend')))
    for ob in objects:bpy.data.objects.remove(ob,do_unlink=True)

for style in ('short','wave'):
    objects=[]
    # Open shell: back and sides stop below the crown, front remains clear.
    objects.append(mesh('HairCrown','HeadJoint',[(.46,.392,.294,.085),(.60,.345,.267,.075),(.70,.255,.20,.06)],'Hair',cap=False))
    objects.append(mesh('HairTop','HeadJoint',[(.69,.257,.202,.06),(.735,.19,.145,.05)],'Hair'))
    for side in (-1,1):
        objects.append(box('HairSide'+str(side),'HeadJoint',(side*.365-.038,.23,-.19),(side*.365+.038,.49,.19),'Hair'))
    objects.append(box('HairBack','HeadJoint',(-.30,.22,-.302),(.30,.49,-.274),'Hair'))
    # Stepped bangs: four clean locks; wave has a longer side sweep.
    for i,(x,bottom) in enumerate(((-.25,.38),(-.09,.34),(.08,.40),(.24,.44))):
        bottom+=.04
        if style=='wave':bottom-=.045 if i<2 else -.015
        objects.append(box('Fringe'+str(i),'HeadJoint',(x-.085,bottom,.274),(x+.085,.57,.316),'HairLight' if i==2 else 'Hair'))
    export('hair_'+style,objects)

objects=[mesh('TopTorso','TorsoJoint',[(.005,.177,.124,.035),(.07,.211,.143,.04),(.27,.222,.148,.04),(.355,.175,.12,.035)],'Shirt')]
for side in ('Left','Right'):
    objects.append(mesh('Top'+side+'Sleeve',side+'ArmJoint',[(-.19,.096,.11,.027),(-.04,.098,.11,.027),(.012,.069,.087,.02)],'Shirt'))
objects.append(box('ShirtPlacket','TorsoJoint',(-.012,.10,.144),(.012,.28,.157),'Trim'))
objects.append(box('ShirtCollar','TorsoJoint',(-.135,.28,.105),(.135,.31,.155),'Trim'))
export('top',objects)
objects=[]
for side in ('Left','Right'):
    objects.append(mesh('Bottom'+side,side+'LegJoint',[(-.255,.098,.118,.026),(-.05,.096,.116,.027),(.009,.085,.108,.023)],'Pants',center=(0,0,.025)))
export('bottom',objects)
for style in ('shoes','boots'):
    objects=[]
    for side in ('Left','Right'):
        # Exactly at floor level; shoes add width/depth without changing height.
        objects.append(mesh(style+side,side+'LegJoint',[(-.348,.099,.15,.028),(-.30,.105,.15,.03),(-.18 if style=='boots' else -.25,.093,.125,.025)],'Shoe',center=(0,0,.04)))
        objects.append(mesh('Sole'+side,side+'LegJoint',[(-.35,.103,.153,.027),(-.318,.106,.153,.027)],'Sole',center=(0,0,.04)))
    export(style,objects)

# Face atlases reuse the base Head UV, without overlay meshes or extra polygons.
base=bpy.data.images.load(str(ROOT/'assets/models/characters/player_base/player_base_albedo.png'),check_existing=False)
for style in ('clear','gentle'):
    pix=list(base.pixels[:])
    def rect(x0,y0,x1,y1,color):
        for y in range(y0,y1):
            for x in range(x0,x1):
                j=((255-y)*256+x)*4;pix[j:j+4]=[c/255 for c in color]+[1]
    ink=(57,43,46);brown=(91,61,47)
    for x in (37,83):
        if style=='clear':
            rect(x,57,x+9,75,ink);rect(x+2,58,x+5,63,(255,250,235));rect(x+2,71,x+7,74,(123,84,58))
        else:
            rect(x-1,65,x+2,69,ink);rect(x+1,62,x+7,66,ink);rect(x+6,65,x+10,69,ink)
        rect(x-1,49,x+9,51,brown)
    rect(62,77,65,80,(202,143,115))
    rect(59,87,68,89,ink);rect(61,89,66,90,ink)
    if style=='gentle':
        for x in (28,92):rect(x,78,x+8,81,(230,145,132))
    face=bpy.data.images.new('Face_'+style,width=256,height=256,alpha=False);face.pixels[:]=pix
    face.filepath_raw=str(OUT/('face_'+style+'.png'));face.file_format='PNG';face.save()

manifest=dict(rig_standard='player_base_v1',directory='assets/models/character_items/starter',
    models=['hair_short','hair_wave','top','bottom','shoes','boots'],
    hair=dict(brown=dict(model='hair_short',color='#68422f',light='#9a6846'),silver=dict(model='hair_short',color='#9eafc2',light='#d8e1ed'),wave=dict(model='hair_wave',color='#795034',light='#ac774e')),
    top=dict(forest='#53818a',sky='#82c7ec',rose='#df95ac'),bottom=dict(navy='#485870',sand='#b99f75'),
    shoes=dict(brown=dict(model='shoes',color='#62432c'),blue=dict(model='shoes',color='#405e88'),boots=dict(model='boots',color='#64816b')),
    faces=dict(clear='face_clear.png',gentle='face_gentle.png'))
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('STARTER_APPEARANCE_COMPLETE')
