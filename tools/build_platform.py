"""Run through Blender MCP. Coordinates authored Y-up; Blender stores Z-up.

Exposed voxel faces are greedily merged by material before triangulation.
No overlapping component meshes or buried voxel faces are exported.
"""
import json
from pathlib import Path

import bpy
import bmesh

ROOT = Path('C:/Users/jisoo/project/3DGraphics')
OUT = ROOT / 'assets/models/platforms'
BLEND = ROOT / 'assets/blender/platforms.blend'
targets = [OUT / ('platform_single' + ext) for ext in ('.obj', '.mtl', '.glb', '.json')] + [BLEND]
assert not any(p.exists() for p in targets), 'Output conflict: preserve existing assets'
assert bpy.data.objects.get('Platform_Single') is None, 'Object name conflict'
OUT.mkdir(parents=True, exist_ok=True)
BLEND.parent.mkdir(parents=True, exist_ok=True)

palette = [('Bark', '#795034'), ('Bark_Shadow', '#513522'),
           ('Bark_Light', '#9b6940'), ('Wood', '#bd9256'),
           ('Growth_Ring', '#8e623c'), ('Moss', '#518238'),
           ('Moss_Light', '#79a648'), ('Vine', '#365c32')]
cells = {}
# Elliptical, stair-stepped log. Top is exactly y=0.
for x in range(-7, 7):
    for z in range(-4, 4):
        for y in range(-5, 0):
            radius = 1 if y >= -3 else .86
            if ((x+.5)/7)**2 + ((z+.5)/4)**2 <= radius:
                mat = 0
                if x in (-5, 1, 5): mat = 1
                if x in (-3, 3): mat = 2
                if y == -1:
                    ring = max(abs(x+.5)/7, abs(z+.5)/4)
                    mat = 4 if .34 < ring < .57 else 3
                    if abs(x+.5) > 4.5 or abs(z+.5) > 2.5:
                        mat = 5
                cells[x,y,z] = mat
# Short branches (flush voxel union), roots and hanging angular vines.
for x in (-8, 7):
    for z in (-1, 0): cells[x,-3,z] = 2
for x,z in ((-4,0),(3,1)):
    for y in (-6,-7): cells[x,y,z] = 0
cells[-4,-8,0] = 7
for y in (-5,-6,-7): cells[5,y,-2] = 7
cells[4,-8,-2] = 7
cells[5,-8,-2] = 7
# Small leaves remain flush to landing plane to keep the entire top walkable.
for x,z in ((-5,-2),(4,2),(-4,-3),(5,1)):
    cells[x,-1,z] = 6

verts, faces, material_ids = [], [], []
lookup = {}
def vertex(p):
    # Game (x,y,z) -> Blender (x,-z,y).
    p = (round(p[0]*.1,6), round(-p[2]*.1,6), round(p[1]*.1,6))
    if p not in lookup:
        lookup[p] = len(verts)
        verts.append(p)
    return lookup[p]

for axis in range(3):
    u,v = (axis+1)%3, (axis+2)%3
    for sign in (-1,1):
        planes = {}
        for p, mat in cells.items():
            neighbor = list(p); neighbor[axis] += sign
            if tuple(neighbor) in cells: continue
            layer = p[axis] + (sign == 1)
            planes.setdefault(layer,{})[p[u],p[v]] = mat
        for layer, mask in planes.items():
            while mask:
                a,b = min(mask)
                mat = mask[a,b]
                w=1
                while mask.get((a+w,b)) == mat: w+=1
                h=1
                while all(mask.get((a+i,b+h)) == mat for i in range(w)): h+=1
                for i in range(w):
                    for j in range(h): del mask[a+i,b+j]
                corners=[]
                for du,dv in ((0,0),(w,0),(w,h),(0,h)):
                    p=[0,0,0]; p[axis]=layer; p[u]=a+du; p[v]=b+dv
                    corners.append(vertex(p))
                if sign < 0: corners.reverse()
                faces.append(corners); material_ids.append(mat)

mesh=bpy.data.meshes.new('Platform_Single_Mesh')
mesh.from_pydata(verts, [], faces); mesh.update()
obj=bpy.data.objects.new('Platform_Single',mesh)
bpy.context.collection.objects.link(obj)
for name,hexcolor in palette:
    srgb=[int(hexcolor[i:i+2],16)/255 for i in (1,3,5)]
    linear=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in srgb]
    mat=bpy.data.materials.new('Platform_'+name); mat.diffuse_color=(*linear,1)
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(*linear,1)
    bsdf.inputs['Roughness'].default_value=.95
    mesh.materials.append(mat)
for p,mat in zip(mesh.polygons,material_ids): p.material_index=mat; p.use_smooth=False
bm=bmesh.new(); bm.from_mesh(mesh)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bmesh.ops.triangulate(bm,faces=list(bm.faces))
bm.to_mesh(mesh); bm.free(); mesh.update()
assert len(mesh.polygons) <= 300, f'Triangle budget: {len(mesh.polygons)}'
for other in bpy.context.selected_objects: other.select_set(False)
obj.select_set(True); bpy.context.view_layer.objects.active=obj
bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
# Export only this mesh. Both formats use the game's Y-up coordinates.
bpy.ops.wm.obj_export(filepath=str(OUT/'platform_single.obj'), export_selected_objects=True,
                      forward_axis='NEGATIVE_Z', up_axis='Y', export_materials=True,
                      export_triangulated_mesh=True, path_mode='RELATIVE')
bpy.ops.export_scene.gltf(filepath=str(OUT/'platform_single.glb'),export_format='GLB',
                         use_selection=True,export_yup=True,export_animations=False)
points=[(v.co.x,v.co.z,-v.co.y) for v in mesh.vertices]
lo=[min(p[i] for p in points) for i in range(3)]
hi=[max(p[i] for p in points) for i in range(3)]
data={'name':obj.name,'model_path':'assets/models/platforms/platform_single.glb',
      'obj_path':'assets/models/platforms/platform_single.obj','coordinate_system':'Y-up, right-handed',
      'width':hi[0]-lo[0],'height':hi[1]-lo[1],'depth':hi[2]-lo[2],
      'render_bounds':{'min':lo,'max':hi},
      'collision':{'min':[-.5,-.3,-.2],'max':[.5,0,.2]},
      'landing_surface_height':0.0,'vertex_count':len(mesh.vertices),
      'triangle_count':len(mesh.polygons),
      'materials':[{'name':m.name,'base_color_linear':list(m.diffuse_color),'texture':None} for m in mesh.materials],
      'optimization':'Exposed voxel surfaces only; greedy coplanar material merging; welded vertices; flat triangulation',
      'reference':'User text description; reference image was not attached'}
(OUT/'platform_single.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
obj['collision_min_y_up'] = [-.5,-.3,-.2]
obj['collision_max_y_up'] = [.5,0,.2]
obj['landing_surface_height']=0.0
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
print(json.dumps(data))
