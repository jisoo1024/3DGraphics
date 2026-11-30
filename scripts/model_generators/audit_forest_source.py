"""Read-only audit of the final saved Blender source; writes a JSON QA report."""
import hashlib
import json
from pathlib import Path
import bpy

root=Path('C:/Users/jisoo/project/3DGraphics')
path=root/'docs/forest-assets-validation/generation.json'
summary=json.loads(path.read_text(encoding='utf-8'))
qa={}
for name,data in summary['models'].items():
    objects=[bpy.data.objects[n] for n in data.get('parts',{})] or [bpy.data.objects[name]]
    meshes=[o.data for o in objects]
    qa[name]={
        'flat_shaded':all(not p.use_smooth for mesh in meshes for p in mesh.polygons),
        'all_triangles':all(len(p.vertices)==3 for mesh in meshes for p in mesh.polygons),
        'duplicate_vertices':sum(len(m.vertices)-len(set(tuple(v.co) for v in m.vertices)) for m in meshes),
        'duplicate_faces':sum(len(m.polygons)-len(set(tuple(sorted(p.vertices)) for p in m.polygons)) for m in meshes),
        'subdivision_modifiers':sum(mod.type=='SUBSURF' for o in objects for mod in o.modifiers),
        'source_vertex_count':sum(len(m.vertices) for m in meshes),
        'source_triangle_count':sum(len(m.polygons) for m in meshes),
        'joint_pivots_y_up':{o.name:[round(o.location.x,6),round(o.location.z,6),round(-o.location.y,6)] for o in objects if o.parent}}
    assert qa[name]['source_vertex_count']==data['vertex_count']
    assert qa[name]['source_triangle_count']==data['triangle_count']
summary['blender_mesh_qa']=qa
summary['protected_assets_still_unchanged']=all(hashlib.sha256((root/p).read_bytes()).hexdigest()==h
    for p,h in summary['protected_asset_sha256_before'].items())
summary['export_notes']=['Initial creation ran through live Blender MCP.',
  'After switching to the gallery scene the MCP connection became unavailable. Centring/pointed-tip export fixes ran via Blender background CLI on the saved source.',
  'Final files contain one model each; verified by the existing glTF loader.']
path.write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps({'source_models_audited':len(qa),'protected_assets_unchanged':summary['protected_assets_still_unchanged']}))
