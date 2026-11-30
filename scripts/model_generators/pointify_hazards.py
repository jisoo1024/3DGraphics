"""Add clear pointed tips to the voxel spear and spike, preserving all old assets."""
import json
import math
from pathlib import Path
import bpy
import bmesh

root=Path('C:/Users/jisoo/project/3DGraphics')
summary_path=root/'docs/forest-assets-validation/generation.json'
summary=json.loads(summary_path.read_text(encoding='utf-8'))
gallery=bpy.data.scenes['Forest_Gameplay_Asset_Gallery']
for name,base_y,tip_y in [('Spear',1.8,2.0),('Fixed_Spike',.4,.5)]:
    obj=bpy.data.objects[name];assert not obj.get('pointed_tip_v2'),'Already corrected'
    bm=bmesh.new();bm.from_mesh(obj.data)
    cap=[f for f in bm.faces if all(abs(v.co.z-base_y)<1e-5 for v in f.verts)]
    corners=list({v for f in cap for v in f.verts});assert len(corners)==4
    cx=sum(v.co.x for v in corners)/4;cy=sum(v.co.y for v in corners)/4
    corners.sort(key=lambda v:math.atan2(v.co.y-cy,v.co.x-cx))
    material=cap[0].material_index
    bmesh.ops.delete(bm,geom=cap,context='FACES_ONLY')
    apex=bm.verts.new((cx,cy,tip_y))
    for i in range(4):
        face=bm.faces.new((corners[i],corners[(i+1)%4],apex));face.material_index=material
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(obj.data);bm.free();obj.data.update()
    obj['pointed_tip_v2']=True
    scene=bpy.data.scenes.new(name+'_Export_Isolation');scene.collection.objects.link(obj)
    bpy.context.window.scene=scene
    obj.select_set(True);scene.view_layers[0].objects.active=obj
    saved=obj.location.copy();obj.location=(0,0,0);scene.view_layers[0].update()
    directory=root/'assets/models/obstacles';stem=name.lower()
    bpy.ops.wm.obj_export(filepath=str(directory/(stem+'.obj')),export_selected_objects=True,
        forward_axis='NEGATIVE_Z',up_axis='Y',export_materials=True,export_triangulated_mesh=True,path_mode='RELATIVE')
    bpy.ops.export_scene.gltf(filepath=str(directory/(stem+'.glb')),export_format='GLB',use_selection=True,
        use_active_scene=True,export_yup=True,export_animations=False)
    obj.location=saved
    data=summary['models'][name]
    data['dimensions'][1]=tip_y;data['render_bounds']['max'][1]=tip_y;data['collider_max'][1]=tip_y
    data['vertex_count']=len(obj.data.vertices);data['triangle_count']=len(obj.data.polygons)
    if name=='Spear':
        data['length']=tip_y;data['max_extension']=tip_y;data['hitbox']['max'][1]=tip_y
    (directory/(stem+'.json')).write_text(json.dumps(data,indent=2),encoding='utf-8')
    print(name,data['vertex_count'],data['triangle_count'])
bpy.context.window.scene=gallery
summary_path.write_text(json.dumps(summary,indent=2),encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'assets/blender/forest_gameplay_assets.blend'))
