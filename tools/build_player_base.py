"""Deterministic base mannequin. Run with Blender --background --python this_file."""
import json
import math
import struct
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/models/characters/player_base'
QA = ROOT / 'docs/player-base-validation'
OUT.mkdir(parents=True, exist_ok=True)
QA.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 100
bpy.context.preferences.filepaths.save_version = 0

def xyz(p):
    return (p[0], -p[2], p[1])

def empty(name, parent=None, position=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    scene.collection.objects.link(ob)
    ob.parent = parent
    ob.location = xyz(position)
    ob.empty_display_size = .06
    return ob

root = empty('PlayerRoot')
root['rig_standard'] = 'player_base_v1'
root['pivot'] = 'sole centre; Y-up game origin (0,0,0)'
motion = empty('MotionRoot', root)
joints = {}
joint_positions = {
    'TorsoJoint': (0, .35, 0), 'HeadJoint': (0, .73, 0),
    'LeftArmJoint': (.245, .66, 0), 'RightArmJoint': (-.245, .66, 0),
    'LeftLegJoint': (.115, .35, 0), 'RightLegJoint': (-.115, .35, 0),
}
for name, p in joint_positions.items():
    joints[name] = empty(name, motion, p)
    joints[name]['joint_standard'] = 'player_base_v1'
# Head and arms inherit torso movement; keep the same rest world positions.
for name in ('HeadJoint', 'LeftArmJoint', 'RightArmJoint'):
    joints[name].parent = joints['TorsoJoint']
    p = Vector(joint_positions[name]) - Vector(joint_positions['TorsoJoint'])
    joints[name].location = xyz(p)

# A single 256px atlas. Face is deliberately blank and has a reserved UV panel.
image = bpy.data.images.new('PlayerBase_Albedo', width=256, height=256, alpha=False)
pixels = []
for y in range(256):
    for x in range(256):
        # Small, deliberate 2px blocks in skin colours, no facial features.
        shade = ((x // 8 + y // 8) % 3) - 1
        if x % 8 in (2,3) and y % 8 in (4,5):
            shade += 2
        rgb = (235 + shade * 2, 188 + shade * 2, 157 + shade * 2)
        if 8 <= x <= 120 and 136 <= y <= 248:
            # Symmetric clean face panel; 4px edge shading only.
            edge = min(x - 8, 120 - x, y - 136, 248 - y)
            rgb = (240, 196, 166) if edge >= 4 else (237, 191, 161)
        pixels.extend((*[c / 255 for c in rgb], 1))
image.pixels[:] = pixels
image.filepath_raw = str(OUT / 'player_base_albedo.png')
image.file_format = 'PNG'
image.save()
image.pack()
mat = bpy.data.materials.new('PlayerBase_SkinAtlas')
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Roughness'].default_value = 1
bsdf.inputs['Metallic'].default_value = 0
tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
tex.image = image
tex.interpolation = 'Closest'
mat.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])

parts = []
island_counter = 0

def part(name, joint, rings, centre=(0, 0, 0)):
    """Welded octagonal square rings: quads, no buried component geometry."""
    global island_counter
    vertices, faces = [], []
    for y, w, d, bevel in rings:
        for x, z in ((-w+bevel,-d),(w-bevel,-d),(w,-d+bevel),(w,d-bevel),
                     (w-bevel,d),(-w+bevel,d),(-w,d-bevel),(-w,-d+bevel)):
            vertices.append(xyz((x+centre[0], y+centre[1], z+centre[2])))
    for band in range(len(rings)-1):
        for side in range(8):
            a = band*8+side
            b = band*8+(side+1)%8
            faces.append((a,b,b+8,a+8))
    # Quad-only caps (3 quads partition each octagon; no centre duplicates).
    for offset in (0, (len(rings)-1)*8):
        faces.extend(tuple(offset+i for i in f) for f in
                     ((0,1,2,3),(0,3,4,7),(7,4,5,6)))
    mesh = bpy.data.meshes.new(name + 'Mesh')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    ob.parent = joints[joint]
    mesh.materials.append(mat)
    uv = mesh.uv_layers.new(name='UVMap')
    # Symmetric limbs reuse identical UV islands (one shared atlas).
    start = island_counter
    if name.startswith('Right'):
        start -= len(mesh.polygons)
    for index, poly in enumerate(mesh.polygons):
        poly.use_smooth = False
        tile = start + index
        tx, ty = (tile % 16)*8, (tile//16)*8
        for k, li in enumerate(poly.loop_indices):
            vertex = mesh.vertices[mesh.loops[li].vertex_index].co
            if name == 'Head' and poly.normal.y < -.99:
                # Front panel: contiguous planar face UV; Blender v is bottom-up.
                u = (64 + vertex.x/.32*54)/256
                v = (136 + (vertex.z-.03)/.64*112)/256
                uv.data[li].uv = (u,v)
            else:
                uv.data[li].uv = ((tx+1+(k in (1,2))*6)/256,
                                  (ty+1+(k in (2,3))*6)/256)
    if not name.startswith('Right'):
        island_counter += len(mesh.polygons)
    parts.append(ob)
    return ob

# Height 1.40, head 0.64 => 2.1875 heads tall. Front is game +Z.
part('Head','HeadJoint',[(.03,.28,.22,.07),(.09,.36,.27,.08),
                       (.49,.38,.28,.08),(.61,.32,.24,.07),(.67,.24,.18,.06)])
part('Torso','TorsoJoint',[(0,.17,.115,.035),(.06,.20,.13,.04),
                         (.27,.21,.135,.04),(.415,.16,.11,.035)])
for side in ('Left','Right'):
    part(side+'Arm',side+'ArmJoint', [(-.34,.073,.09,.025),(-.28,.085,.10,.025),
                                    (-.04,.085,.095,.025),(0,.06,.075,.02)])
for side in ('Left','Right'):
    part(side+'Leg',side+'LegJoint', [(-.35,.09,.13,.025),(-.28,.09,.13,.025),
                                    (-.05,.085,.10,.025),(0,.075,.09,.02)],
         centre=(0,0,.025))

sockets = {
    'HairSocket': ('HeadJoint',(0,.67,0)),
    'FaceSocket': ('HeadJoint',(0,.32,.281)),
    'HatSocket': ('HeadJoint',(0,.67,0)),
    'BodySocket': ('TorsoJoint',(0,.20,0)),
    'BackSocket': ('TorsoJoint',(0,.24,-.14)),
    'LeftHandSocket': ('LeftArmJoint',(0,-.30,.015)),
    'RightHandSocket': ('RightArmJoint',(0,-.30,.015)),
    'LeftFootSocket': ('LeftLegJoint',(0,-.35,.025)),
    'RightFootSocket': ('RightLegJoint',(0,-.35,.025)),
}
for name, (parent, position) in sockets.items():
    ob = empty(name, joints[parent], position)
    ob['socket_standard'] = 'player_base_v1'

# A true non-mesh debug AABB, kept outside MotionRoot and all render bounds.
collider = empty('AABB_Collider', root, (0,.7,0))
collider.empty_display_type = 'CUBE'
collider.empty_display_size = 1
collider.scale = (.32,.32,.7)
collider.hide_render = True
collider['min_y_up'] = [-.32,0,-.32]
collider['max_y_up'] = [.32,1.4,.32]
collider['collision_only'] = True
collider['source'] = 'platformer.controller.MovementSettings; crouch height remains controller-owned'

def key(time, rotation=None, translation=None):
    return dict(time=time, rotation=rotation or {}, translation=translation or {})

states = {
    'Idle': dict(duration=2.0,loop=True,keys=[key(0),key(1,{'HeadJoint':(0,.025,0)},
                         {'TorsoJoint':(0,.008,0)}),key(2)]),
    'Walk': dict(duration=.8,loop=True,keys=[
        key(0,{'LeftArmJoint':(.35,0,0),'RightArmJoint':(-.35,0,0),
               'LeftLegJoint':(-.32,0,0),'RightLegJoint':(.32,0,0)}),
        key(.2,translation={'MotionRoot':(0,.025,0)}),
        key(.4,{'LeftArmJoint':(-.35,0,0),'RightArmJoint':(.35,0,0),
                 'LeftLegJoint':(.32,0,0),'RightLegJoint':(-.32,0,0)}),
        key(.6,translation={'MotionRoot':(0,.025,0)}),
        key(.8,{'LeftArmJoint':(.35,0,0),'RightArmJoint':(-.35,0,0),
                 'LeftLegJoint':(-.32,0,0),'RightLegJoint':(.32,0,0)})]),
    'Jump': dict(duration=.35,loop=False,keys=[key(0),key(.18,
                {'LeftArmJoint':(-.65,0,-.15),'RightArmJoint':(-.65,0,.15),
                 'LeftLegJoint':(-.4,0,0),'RightLegJoint':(.2,0,0)}),key(.35,
                {'LeftArmJoint':(-.4,0,-.1),'RightArmJoint':(-.4,0,.1),
                 'LeftLegJoint':(-.2,0,0),'RightLegJoint':(.1,0,0)})]),
    'Fall': dict(duration=.6,loop=True,keys=[key(t,
                 {'LeftArmJoint':(.1,0,-.3-a),'RightArmJoint':(.1,0,.3+a),
                  'LeftLegJoint':(.1,0,0),'RightLegJoint':(-.1,0,0)})
                  for t,a in ((0,0),(.3,.04),(.6,0))]),
    'Land': dict(duration=.24,loop=False,keys=[key(0),key(.08,
                 {'TorsoJoint':(.08,0,0),'LeftLegJoint':(-.12,0,0),
                  'RightLegJoint':(-.12,0,0)}, {'TorsoJoint':(0,-.04,0)}),key(.24)]),
}
for name in ('Idle','Walk','Land'):
    states[name]['grounded'] = True

# Shared NLA track names produce one combined clip per state across rigid joints.
animated = {'MotionRoot':motion, **joints}
for state, data in states.items():
    for name, ob in animated.items():
        rest = ob.location.copy()
        ob.animation_data_create()
        action = bpy.data.actions.new(state+'_'+name)
        ob.animation_data.action = action
        ob.rotation_mode = 'XYZ'
        for k in data['keys']:
            ob.location = rest + Vector(xyz(k['translation'].get(name,(0,0,0))))
            # Conjugate Y-up rotation into Blender's Z-up basis.
            from mathutils import Euler, Matrix
            basis = Matrix(((1,0,0),(0,0,-1),(0,1,0)))
            ob.rotation_euler = (basis @ Euler(k['rotation'].get(name,(0,0,0))).to_matrix()
                                 @ basis.transposed()).to_euler()
            frame = 1 + k['time']*scene.render.fps
            ob.keyframe_insert('location',frame=frame)
            ob.keyframe_insert('rotation_euler',frame=frame)
        # Linear interpolation, matching the game's metadata animation evaluator.
        for slot in action.slots:
            for layer in action.layers:
                for strip in layer.strips:
                    for curve in strip.channelbag(slot).fcurves:
                        for point in curve.keyframe_points:
                            point.interpolation = 'LINEAR'
        track = ob.animation_data.nla_tracks.new()
        track.name = state
        strip = track.strips.new(state,1,action)
        strip.action_frame_start = 1
        strip.action_frame_end = 1+data['duration']*scene.render.fps
        ob.animation_data.action = None
        ob.location = rest
        ob.rotation_euler = (0,0,0)

scene.frame_set(1)
# Mute in source for a clean rest-pose opening; exporter reads muted tracks too.
for ob in animated.values():
    for track in ob.animation_data.nla_tracks:
        track.mute = True
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.export_scene.gltf(filepath=str(OUT/'player_base.glb'),export_format='GLB',
    use_selection=True,export_yup=True,export_animations=True,
    export_animation_mode='NLA_TRACKS',export_force_sampling=False,
    export_frame_range=False,export_extras=True)

# Explicit nearest in both directions, including tools which ignore Blender's
# Closest minification choice. Normalize Blender's frame-1 clip start to t=0.
path = OUT/'player_base.glb'
raw = path.read_bytes()
json_size = struct.unpack_from('<I',raw,12)[0]
document = json.loads(raw[20:20+json_size])
binary = bytearray(raw[28+json_size:])
for sampler in document.get('samplers',[]):
    sampler.update(magFilter=9728,minFilter=9728,wrapS=33071,wrapT=33071)
time_accessors = {s['input'] for a in document.get('animations',[]) for s in a['samplers']}
for index in time_accessors:
    acc = document['accessors'][index]
    view = document['bufferViews'][acc['bufferView']]
    offset = view.get('byteOffset',0)+acc.get('byteOffset',0)
    values = list(struct.unpack_from('<'+'f'*acc['count'],binary,offset))
    start = values[0]
    values = [max(0,v-start) for v in values]
    struct.pack_into('<'+'f'*len(values),binary,offset,*values)
    acc['min'], acc['max'] = [min(values)], [max(values)]
encoded = json.dumps(document,separators=(',',':')).encode()
encoded += b' '*(-len(encoded)%4)
binary += b'\0'*(-len(binary)%4)
path.write_bytes(struct.pack('<III',0x46546c67,2,28+len(encoded)+len(binary))+
                 struct.pack('<II',len(encoded),0x4e4f534a)+encoded+
                 struct.pack('<II',len(binary),0x004e4942)+binary)

qa = {}
for ob in parts:
    mesh = ob.data
    coords = [tuple(round(v,7) for v in p.co) for p in mesh.vertices]
    qa[ob.name] = dict(vertices=len(mesh.vertices),quads=len(mesh.polygons),
        triangles=sum(len(p.vertices)-2 for p in mesh.polygons),
        duplicate_vertices=len(coords)-len(set(coords)),
        flat=all(not p.use_smooth for p in mesh.polygons),
        all_quads=all(len(p.vertices)==4 for p in mesh.polygons))
triangles = sum(p['triangles'] for p in qa.values())
assert triangles <= 1000
assert all(p['duplicate_vertices']==0 and p['all_quads'] for p in qa.values())
metadata = dict(name='PlayerBase',rig_standard='player_base_v1',
    model_path='assets/models/characters/player_base/player_base.glb',
    coordinate_system='right-handed Y-up; +Z front; +X character left',
    origin=[0,0,0],height=1.4,head_height=.64,head_ratio=1.4/.64,
    collider_type='AABB',collider_min=[-.32,0,-.32],collider_max=[.32,1.4,.32],
    collider_rotation='world-aligned; never rotate or fit to visual bounds',
    crouch_height=.4,triangle_count=triangles,triangle_budget=1000,
    parts=list(qa),joint_positions=joint_positions,
    attachment_points={n:dict(node=n,parent=p,local_position=[0,0,0],
                           parent_local_position=v) for n,(p,v) in sockets.items()},
    slots=dict(Hair='HairSocket',Face='Head UV panel',Hat='HatSocket',Top='TorsoJoint',
               Bottom=['LeftLegJoint','RightLegJoint'],Shoes=['LeftFootSocket','RightFootSocket'],
               Cape='BackSocket',Accessory='BodySocket',Weapon=['LeftHandSocket','RightHandSocket']),
    face_uv_blender=dict(min=[8/256,136/256],max=[120/256,248/256]),
    face_rect_png=dict(left=8,top=8,right=120,bottom=120),
    texture_size=[256,256],texture_filter='NEAREST',animation_states=states)
(OUT/'player_base.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
(QA/'source-mesh-qa.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
scene.frame_end = 201
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_distance = 2.7
        area.spaces.active.region_3d.view_location = (0,0,.7)
        area.spaces.active.shading.type = 'MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/blender/player_base.blend'))
print('PLAYER_BASE_COMPLETE', triangles, 'triangles')
