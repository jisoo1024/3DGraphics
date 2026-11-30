"""Centre the first Banana export and record final source QA, via Blender MCP."""
import hashlib
import json
import math
from pathlib import Path
import bpy

root=Path('C:/Users/jisoo/project/3DGraphics')
report=root/'docs/forest-assets-validation/generation.json'
summary=json.loads(report.read_text(encoding='utf-8'))
obj=bpy.data.objects['Banana']
data=summary['models']['Banana']
assert not obj.get('origin_centred_v2'), 'Already finalized'
shift=(data['render_bounds']['min'][1]+data['render_bounds']['max'][1])/2
for vertex in obj.data.vertices:vertex.co.z-=shift
saved=obj.location.copy();obj.location=(0,0,0)
for other in bpy.context.selected_objects:other.select_set(False)
obj.select_set(True);bpy.context.view_layer.objects.active=obj
directory=root/'assets/models/obstacles'
bpy.ops.wm.obj_export(filepath=str(directory/'banana.obj'),export_selected_objects=True,
    forward_axis='NEGATIVE_Z',up_axis='Y',export_materials=True,export_triangulated_mesh=True,path_mode='RELATIVE')
bpy.ops.export_scene.gltf(filepath=str(directory/'banana.glb'),export_format='GLB',use_selection=True,
    export_yup=True,export_animations=False)
points=[(v.co.x,v.co.z,-v.co.y) for v in obj.data.vertices]
lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
data.update({'render_bounds':{'min':lo,'max':hi},'collider_min':lo,'collider_max':hi,
             'collider_radius':max(math.sqrt(sum(v*v for v in p)) for p in points)})
(directory/'banana.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
obj.location=saved;obj['origin_centred_v2']=True
qa={}
for name,record in summary['models'].items():
    objects=[bpy.data.objects[n] for n in record.get('parts',{})] or [bpy.data.objects[name]]
    meshes=[o.data for o in objects]
    qa[name]={'flat_shaded':all(not p.use_smooth for m in meshes for p in m.polygons),
       'all_triangles':all(len(p.vertices)==3 for m in meshes for p in m.polygons),
       'duplicate_vertices':sum(len(m.vertices)-len(set(tuple(v.co) for v in m.vertices)) for m in meshes),
       'duplicate_faces':sum(len(m.polygons)-len(set(tuple(sorted(p.vertices)) for p in m.polygons)) for m in meshes),
       'subdivision_modifiers':sum(mod.type=='SUBSURF' for o in objects for mod in o.modifiers)}
summary['blender_mesh_qa']=qa
summary['protected_assets_still_unchanged']=all(hashlib.sha256((root/path).read_bytes()).hexdigest()==value
    for path,value in summary['protected_asset_sha256_before'].items())
report.write_text(json.dumps(summary,indent=2),encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'assets/blender/forest_gameplay_assets.blend'))
print(json.dumps({'qa':qa,'protected_assets_unchanged':summary['protected_assets_still_unchanged']}))
