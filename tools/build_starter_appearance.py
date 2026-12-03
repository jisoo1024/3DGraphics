"""Build independently replaceable starter meshes and face atlases, player_base_v1."""
import json
import struct
from pathlib import Path
import bpy
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from voxel_surface import GRID, box as cells_box, bands, surface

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
        c=.60 if x<64 else 1.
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

def mesh(name,joint,cells,mat,offset=(0,0,0)):
    vs,fs=surface(cells)
    vs=[xyz(tuple(p[i]+offset[i] for i in range(3))) for p in vs]
    data=bpy.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update()
    ob=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(ob);ob['bind_joint']=joint
    data.materials.append(M[mat]);uv=data.uv_layers.new()
    for p in data.polygons:
        p.use_smooth=False
        y=p.center.z-offset[1]
        # Limited readable trim: sole/cuff and a few broad shadow bands.
        dark=(mat=='Shoe' and y<.04) or (mat=='Pants' and y<-.22)
        for li in p.loop_indices:uv.data[li].uv=(.125 if dark else .5,.5)
    return ob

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
              triangles=sum(sum(len(p.vertices)-2 for p in ob.data.polygons) for ob in objects),voxel_grid=GRID,draw_calls=len(objects))
    (OUT/(name+'.json')).write_text(json.dumps(data,indent=2),encoding='utf-8')
    source=ROOT/'assets/blender/character_items';source.mkdir(parents=True,exist_ok=True)
    # Keep a separate source per category, without other item meshes.
    for ob in list(bpy.data.objects):
        if ob not in objects:bpy.data.objects.remove(ob,do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(source/(name+'.blend')))
    for ob in objects:bpy.data.objects.remove(ob,do_unlink=True)

# One closed voxel union per joint, including collar/cuffs/toe details.
for style in ('short','bob','wave'):
    outer=bands([(.24,.42,.32,.10),(.48,.42,.32,.10),
                 (.56,.38,.30,.10),(.64,.32,.26,.08),(.70,.24,.18,.06),(.74,.24,.18,.06)])
    # One cell of scalp clearance, then a cell-thick shell. Interior faces
    # never share a plane with the skin, including animated cheek edges.
    inner=bands([(.10,.34,.26,.06),(.22,.40,.30,.08),(.50,.38,.30,.08),
                 (.56,.34,.26,.08),(.62,.28,.22,.06),(.68,.28,.22,.06)])
    hair=outer-inner
    # Face window: broad, clear eyes; back and temple locks stay volumetric.
    hair-=cells_box((-.32,.10,.02),(.32,.48,.40))
    for i,(x,low) in enumerate([(-.28,.44),(-.14,.48),(0,.52),(.14,.48),(.26,.46)]):
        if style=='wave':low=[.34,.40,.46,.50,.52][i]
        if style=='bob':low=.46 if i in (0,4) else .48
        hair |= cells_box((x-.06,low,.26),(x+.06,.60,.32))
    if style=='bob':
        hair |= cells_box((-.32,.10,-.30),(.32,.26,-.24))
        for side in (-1,1):
            hair |= cells_box((side*.36-.04,.14,-.24),(side*.36+.04,.34,.16))
    if style=='wave':
        for side in (-1,1):
            hair |= cells_box((side*.34-.06,.12,-.22),(side*.34+.06,.30,.08))
            hair |= cells_box((side*.34-.04,.08,-.18),(side*.34+.04,.16,.04))
    export('hair_'+style,[mesh('Hair','HairSocket',hair,'Hair',(0,-.67,0))])

shirt=bands([(.00,.18,.16,.04),(.06,.20,.14,.04),(.28,.20,.14,.04),
              (.34,.16,.12,.04),(.38,.16,.12,.04)])
# Small raised collar and two stepped tips, part of the torso union.
shirt |= cells_box((-.12,.30,.12),(.12,.34,.16))
shirt |= cells_box((-.10,.28,.14),(-.04,.30,.16))|cells_box((.04,.28,.14),(.10,.30,.16))
objects=[mesh('TopTorso','TorsoJoint',shirt,'Shirt')]
for side in ('Left','Right'):
    sleeve=bands([(-.20,.10,.10,.04),(-.16,.10,.12,.04),(-.04,.10,.10,.04),(.02,.06,.08,.02),(.04,.06,.08,.02)])
    objects.append(mesh('Top'+side+'Sleeve',side+'ArmJoint',sleeve,'Shirt'))
export('top',objects)
objects=[]
for side in ('Left','Right'):
    pants=bands([(-.26,.10,.12,.04),(-.22,.10,.10,.02),(-.04,.10,.10,.02),(.02,.08,.10,.02),(.04,.08,.10,.02)],(0,0,.02))
    objects.append(mesh('Bottom'+side,side+'LegJoint',pants,'Pants'))
export('bottom',objects)
for style in ('shoes','boots'):
    objects=[]
    for side in ('Left','Right'):
        foot=bands([(0,.10,.16,.04),(.04,.10,.16,.04),(.08,.12,.14,.04),
                    (.12,.12,.14,.04),(.20 if style=='boots' else .12,.12,.14,.04)],(0,0,.02))
        # Closed sole and broad small toe are merged, anchored at the unchanged foot socket.
        objects.append(mesh(style+side,side+'FootSocket',foot,'Shoe',(0,0,-.025)))
    export(style,objects)

# Face atlases reuse the base Head UV, without overlay meshes or extra polygons.
base=bpy.data.images.load(str(ROOT/'assets/models/characters/player_base/player_base_albedo.png'),check_existing=False)
for style in ('clear','gentle'):
    pix=list(base.pixels[:])
    def rect(x0,y0,x1,y1,color):
        for y in range(y0,y1):
            for x in range(x0,x1):
                j=((255-y)*256+x)*4;pix[j:j+4]=[c/255 for c in color]+[1]
    ink=(57,39,38);brown=(114,72,48)
    for x in (32,78):
        # 18x25 pixel eyes correspond to .122 x .143 world units on the head.
        if style=='clear':
            rect(x+3,54,x+15,56,ink);rect(x,56,x+18,75,ink);rect(x+3,75,x+15,79,ink)
            rect(x+4,61,x+15,75,brown);rect(x+7,61,x+13,70,(61,39,35))
            rect(x+3,57,x+9,64,(255,252,238));rect(x+12,71,x+15,74,(255,222,153))
        else:
            rect(x,59,x+18,76,ink);rect(x+3,76,x+15,79,ink)
            rect(x+4,64,x+15,76,(136,91,64));rect(x+6,62,x+12,70,ink)
            rect(x+3,60,x+9,65,(255,252,238));rect(x+12,72,x+15,75,(255,224,172))
        rect(x+2,48,x+15,50,brown)
    rect(60,87,68,89,ink);rect(62,89,66,91,(160,83,73))
    for x in (27,93):rect(x,80,x+9,83,(244,165,146))
    face=bpy.data.images.new('Face_'+style,width=256,height=256,alpha=False);face.pixels[:]=pix
    face.filepath_raw=str(OUT/('face_'+style+'.png'));face.file_format='PNG';face.save()

manifest=dict(rig_standard='player_base_v1',directory='assets/models/character_items/starter',
    models=['hair_short','hair_bob','hair_wave','top','bottom','shoes','boots'],
    hair=dict(brown=dict(model='hair_short',color='#68422f',light='#9a6846'),silver=dict(model='hair_bob',color='#9eafc2',light='#d8e1ed'),wave=dict(model='hair_wave',color='#795034',light='#ac774e')),
    top=dict(forest='#9bcbb6',sky='#82c7ec',rose='#df95ac'),bottom=dict(navy='#485870',sand='#b99f75'),
    shoes=dict(brown=dict(model='shoes',color='#62432c'),blue=dict(model='shoes',color='#405e88'),boots=dict(model='boots',color='#64816b')),
    faces=dict(clear='face_clear.png',gentle='face_gentle.png'))
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('STARTER_APPEARANCE_COMPLETE')
