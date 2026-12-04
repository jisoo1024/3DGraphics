"""Export a shared voxel smile for eye-only styles, bound to FaceSocket."""
from pathlib import Path
import json
import sys
import bpy

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/models/character_items/starter'
sys.path.insert(0,str(Path(__file__).resolve().parent))
from voxel_surface import surface

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
# A small U-shaped pixel smile below the eyes, in joint-local Y-up coordinates.
cells={(x,-6,0) for x in range(-2,2)}|{(-2,-5,0),(1,-5,0)}
vertices,faces=surface(cells)
mesh=bpy.data.meshes.new('MouthMesh')
mesh.from_pydata([(x,-z,y) for x,y,z in vertices],[],faces)
mesh.update()
obj=bpy.data.objects.new('Mouth',mesh)
bpy.context.collection.objects.link(obj)
obj['bind_joint']='FaceSocket'
mat=bpy.data.materials.new('MouthInk');mat.use_nodes=True
rgb=[int('694138'[i:i+2],16)/255 for i in (0,2,4)]
linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
shader=mat.node_tree.nodes.get('Principled BSDF')
shader.inputs['Base Color'].default_value=(*linear,1)
shader.inputs['Roughness'].default_value=1
mat.diffuse_color=(*linear,1)
mesh.materials.append(mat)
obj.select_set(True);bpy.context.view_layer.objects.active=obj
tri=obj.modifiers.new('Triangles','TRIANGULATE');bpy.ops.object.modifier_apply(modifier=tri.name)
bpy.ops.export_scene.gltf(filepath=str(OUT/'mouth.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False)
metadata=dict(rig_standard='player_base_v1',bindings={'Mouth':'FaceSocket'},triangles=len(mesh.polygons),voxel_grid=.02,draw_calls=1)
(OUT/'mouth.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
manifest_path=OUT/'manifest.json'
manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
if 'mouth' not in manifest['models']:manifest['models'].append('mouth')
manifest['mouth_model']='mouth'
manifest_path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
source=ROOT/'assets/blender/character_items';source.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(source/'mouth.blend'))
print('Shared voxel mouth exported:',metadata)
