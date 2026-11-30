"""Export centred Banana only, clearing selections across all scene view layers."""
from pathlib import Path
import bpy

root=Path('C:/Users/jisoo/project/3DGraphics')
gallery=bpy.data.scenes['Forest_Gameplay_Asset_Gallery']
scene=bpy.data.scenes.new('Banana_Export_Isolation')
bpy.context.window.scene=scene
obj=bpy.data.objects['Banana'];saved=obj.location.copy();obj.location=(0,0,0)
scene.collection.objects.link(obj)
obj.select_set(True,view_layer=scene.view_layers[0]);scene.view_layers[0].objects.active=obj
scene.view_layers[0].update()
with bpy.context.temp_override(scene=scene,view_layer=scene.view_layers[0]):
    bpy.ops.wm.obj_export(filepath=str(root/'assets/models/obstacles/banana.obj'),export_selected_objects=True,
        forward_axis='NEGATIVE_Z',up_axis='Y',export_materials=True,export_triangulated_mesh=True,path_mode='RELATIVE')
    bpy.ops.export_scene.gltf(filepath=str(root/'assets/models/obstacles/banana.glb'),export_format='GLB',
        use_selection=True,use_active_scene=True,export_yup=True,export_animations=False)
obj.location=saved
bpy.context.window.scene=gallery
bpy.ops.wm.save_as_mainfile(filepath=str(root/'assets/blender/forest_gameplay_assets.blend'))
print('Banana-only export completed with an isolated active export scene.')
