"""Reopen all generated Blender sources and verify the saved assets, not live data."""
import json
from pathlib import Path
import bpy

root=Path(__file__).resolve().parents[1]
paths=[root/'assets/blender/player_base.blend']+[root/'assets/blender/character_items'/f'{n}.blend'
    for n in ('hair_short','hair_bob','hair_wave','top','bottom','shoes','boots')]
report={}
for path in paths:
    bpy.ops.wm.open_mainfile(filepath=str(path))
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert all(not p.use_smooth for o in objects for p in o.data.polygons)
    assert all(not o.modifiers for o in objects)
    textures=[n for o in objects for m in o.data.materials if m and m.use_nodes
              for n in m.node_tree.nodes if n.type=='TEX_IMAGE']
    assert textures and all(n.interpolation=='Closest' and n.image.packed_file for n in textures)
    report[path.stem]=dict(meshes=len(objects),triangles=sum(len(p.vertices)-2 for o in objects for p in o.data.polygons),
                           flat=True,modifiers=0,nearest_and_packed=True)
(root/'docs/starter-appearance-validation/blender-source-report.json').write_text(json.dumps(report,indent=2))
print('SAVED_SOURCE_AUDIT_OK',json.dumps(report))
