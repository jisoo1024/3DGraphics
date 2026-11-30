"""Read-only Blender MCP inspection of tree source meshes and preview links."""
import json
from pathlib import Path

import bpy

root=Path('C:/Users/jisoo/project/3DGraphics')
kit=json.loads((root/'assets/models/background/tree_kit.json').read_text())
report={'blender_file':bpy.data.filepath,'modules':{},
        'preexisting_objects_preserved':all(bpy.data.objects.get(n) for n in kit['preexisting_objects_preserved'])}
for name in kit['modules']:
    obj=bpy.data.objects[name]; mesh=obj.data
    points=[tuple(v.co) for v in mesh.vertices]
    triangles=[tuple(sorted(p.vertices)) for p in mesh.polygons]
    report['modules'][name]={
        'object_type':obj.type,'vertices':len(points),'triangles':len(triangles),
        'duplicate_vertices':len(points)-len(set(points)),
        'duplicate_faces':len(triangles)-len(set(triangles)),
        'flat_shaded':all(not p.use_smooth for p in mesh.polygons),
        'all_triangles':all(len(p.vertices)==3 for p in mesh.polygons),
        'rotation':list(obj.rotation_euler),'scale':list(obj.scale)}
report['preview_mid_mesh_shared']=all(
    bpy.data.objects[f'Tree_Preview_Mid_{i}'].data is bpy.data.objects['Tree_Trunk_Mid'].data
    for i in range(1,6))
directory=root/'docs/background-trees-validation'; directory.mkdir(parents=True,exist_ok=True)
(directory/'blender-inspection.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
