"""Build the permanent, branching root hazard with Blender in background mode."""
import json
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/models/obstacles'
PREVIEW = ROOT / 'docs/root-thorn'
PREVIEW.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

colors = [('Root_Bark', '#70462c'), ('Root_Shadow', '#422c20'),
          ('Root_Ridge', '#98643c'), ('Root_Wood', '#bd8b53'),
          ('Root_Moss', '#52633b')]
materials = []
for name, color in colors:
    rgb = [int(color[i:i+2], 16)/255 for i in (1, 3, 5)]
    linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*linear, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*linear, 1)
    shader.inputs['Roughness'].default_value = .94
    materials.append(mat)

GRID = .075
cells = {}

def branch(rings, seed):
    """Rasterize a bending, tapering root onto one shared cubic lattice."""
    for low, high in zip(rings,rings[1:]):
        for y in range(round(low[1]/GRID),round(high[1]/GRID)):
            t=max(0,min(1,((y+.5)*GRID-low[1])/(high[1]-low[1])))
            x,_,z,rx,rz=[a+(b-a)*t for a,b in zip(low,high)]
            rx=max(GRID*.6,rx);rz=max(GRID*.6,rz)
            for vx in range(round((x-rx)/GRID)-1,round((x+rx)/GRID)+1):
                for vz in range(round((z-rz)/GRID)-1,round((z+rz)/GRID)+1):
                    if (((vx+.5)*GRID-x)/rx)**2+(((vz+.5)*GRID-z)/rz)**2>1.3:continue
                    # Long bark ridges and sparse square moss patches, with no
                    # textures, smoothing, bevels or diagonal exterior faces.
                    slot=1 if (vx*3+vz*5)%9==0 else 2 if (vx-vz)%5==0 else 0
                    if y<2 and (vx+2*vz)%7==0:slot=4
                    if y==round(rings[-1][1]/GRID)-1:slot=3
                    cells.setdefault((vx,y,vz),slot)

# A thick central root bends twice and hooks forward; smaller woody roots fork
# outward instead of forming a straight metal point or a uniform cone.
branch([(0,0,0,.30,.24), (-.07,.20,.02,.24,.19), (-.11,.43,.03,.19,.15),
        (-.03,.66,.03,.14,.12), (.12,.84,.01,.10,.08),
        (.21,1.02,-.04,.055,.045), (.17,1.15,-.10,.008,.009)], 0)
branch([(-.06,.16,.02,.20,.16), (-.27,.36,.01,.14,.12),
        (-.39,.60,-.04,.09,.075), (-.38,.79,-.08,.045,.035),
        (-.28,.88,-.12,.006,.007)], 2)
branch([(.04,.05,.03,.21,.18), (.29,.19,.06,.15,.12),
        (.43,.36,.12,.10,.075), (.43,.53,.19,.047,.04),
        (.35,.65,.24,.007,.008)], 4)
branch([(-.08,0,-.01,.22,.18), (-.16,.10,-.24,.15,.12),
        (-.16,.25,-.36,.085,.07), (-.06,.40,-.39,.035,.035),
        (.02,.44,-.34,.006,.007)], 1)
branch([(.05,0,.03,.20,.18), (.06,.12,.26,.13,.11),
        (-.01,.28,.37,.07,.06), (-.10,.43,.35,.008,.008)], 3)

# Merge the union's exposed faces by material; intersecting branches contribute
# no buried faces. Shared grid corners are welded before triangulation.
vertices, faces, slots, lookup = [], [], [], {}
def vertex(point):
    point=tuple(point)
    if point not in lookup:
        lookup[point]=len(vertices)
        vertices.append((point[0]*GRID,-point[2]*GRID,point[1]*GRID))
    return lookup[point]

for axis in range(3):
    u,v=(axis+1)%3,(axis+2)%3
    for sign in (-1,1):
        planes={}
        for cell,slot in cells.items():
            neighbor=list(cell);neighbor[axis]+=sign
            if tuple(neighbor) in cells:continue
            planes.setdefault(cell[axis]+(sign==1),{})[cell[u],cell[v]]=slot
        for level,mask in sorted(planes.items()):
            while mask:
                a,b=min(mask);slot=mask[a,b];width=height=1
                while mask.get((a+width,b))==slot:width+=1
                while all(mask.get((a+i,b+height))==slot for i in range(width)):height+=1
                for i in range(width):
                    for j in range(height):del mask[a+i,b+j]
                corners=[]
                for du,dv in ((0,0),(width,0),(width,height),(0,height)):
                    point=[0,0,0];point[axis]=level;point[u]=a+du;point[v]=b+dv
                    corners.append(vertex(point))
                faces.append(corners if sign>0 else corners[::-1]);slots.append(slot)

mesh = bpy.data.meshes.new('Root_Thorn_Mesh')
mesh.from_pydata(vertices, [], faces)
mesh.update()
obj = bpy.data.objects.new('Root_Thorn', mesh)
bpy.context.collection.objects.link(obj)
for mat in materials:
    mesh.materials.append(mat)
for face, slot in zip(mesh.polygons, slots):
    face.material_index = slot
    face.use_smooth = False
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
tri = obj.modifiers.new('Game_Triangles', 'TRIANGULATE')
bpy.ops.object.modifier_apply(modifier=tri.name)
assert len(mesh.polygons)<=2000
assert all(sum(abs(component)>1e-6 for component in p.normal)==1 for p in mesh.polygons)
# Align the render footprint with the centred game collider before export.
for axis in (0, 1):
    middle = (min(v.co[axis] for v in mesh.vertices)+max(v.co[axis] for v in mesh.vertices))/2
    for vertex in mesh.vertices:
        vertex.co[axis] -= middle
bpy.ops.wm.obj_export(filepath=str(OUT/'root_thorn.obj'), export_selected_objects=True,
                      forward_axis='NEGATIVE_Z', up_axis='Y', export_materials=True,
                      export_triangulated_mesh=True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'root_thorn.glb'), export_format='GLB',
                          use_selection=True, export_yup=True, export_animations=False)
points = [(v.co.x, v.co.z, -v.co.y) for v in mesh.vertices]
lo = [min(p[a] for p in points) for a in range(3)]
hi = [max(p[a] for p in points) for a in range(3)]
metadata = dict(name='Root_Thorn', model_path='assets/models/obstacles/root_thorn.glb',
                obj_path='assets/models/obstacles/root_thorn.obj',
                dimensions=[hi[a]-lo[a] for a in range(3)], render_bounds=dict(min=lo,max=hi),
                origin=[0,0,0], origin_description='ground-level root base',
                vertex_count=len(mesh.vertices), triangle_count=len(mesh.polygons),
                triangle_budget=2000, budget_met=len(mesh.polygons)<=2000,
                style='voxel', voxel_size=GRID, voxel_count=len(cells),
                optimization='Exposed voxel union; welded vertices; coplanar material merging',
                collider_type='AABB', collider_min=lo, collider_max=hi,
                collision_is_separate_from_render_geometry=True,
                forward_axis='+Z', up_axis='+Y', attachment_points={},
                movement_states=['Extended'], permanent=True,
                materials=[dict(name=n, color=c) for n,c in colors])
(OUT/'root_thorn.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')

# Neutral studio preview, saved independently of the exported mesh.
bpy.ops.mesh.primitive_plane_add(size=200)
floor = bpy.context.object
floor.name = 'Preview_Floor'
mat = bpy.data.materials.new('Preview_Ground')
mat.diffuse_color = (.08,.105,.075,1)
floor.data.materials.append(mat)
floor.location.z = -.005
bpy.ops.object.camera_add(location=(2.4,-3.7,2.0))
camera = bpy.context.object
camera.rotation_euler = (Vector((0,0,.55))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 1.8
bpy.context.scene.camera = camera
for name, pos, energy, size in [('Key', (2,-3,4),500,3),('Fill',(-3,-1,2),300,3),('Rim',(1,2,3),650,2)]:
    bpy.ops.object.light_add(type='AREA', location=pos)
    light = bpy.context.object
    light.name=name
    light.data.energy=energy
    light.data.shape='DISK'
    light.data.size=size
    light.rotation_euler=(Vector((0,0,.5))-light.location).to_track_quat('-Z','Y').to_euler()
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=32
scene.render.resolution_x=900
scene.render.resolution_y=900
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Root_Preview_World')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.16,.12,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.4
scene.view_settings.view_transform='AgX'
scene.render.filepath=str(PREVIEW/'root-thorn.png')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/blender/root_thorn.blend'))
bpy.ops.render.render(write_still=True)
print(json.dumps(metadata))
