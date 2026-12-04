"""Run in Blender background mode to build editable category asset libraries."""
import json
import math
from pathlib import Path
import bpy
from mathutils import Quaternion, Vector

ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))

def build(category):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    items=[i for i in manifest['items'] if category=='all' or i['category']==category]
    for i,item in enumerate(items):
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(ROOT/item['model']))
        imported=set(bpy.data.objects)-before
        collection=bpy.data.collections.new(item['id'])
        bpy.context.scene.collection.children.link(collection)
        collection['label']=item['label'];collection['rig_standard']='player_base_v1'
        collection['source_glb']=item['model'];collection['game_connected']=False
        collection.asset_mark();collection.asset_data.description=item['label']+' / joint-local voxel accessory'
        for tag in ('voxel','player_base_v1',item['category']):collection.asset_data.tags.new(tag)
        asset_root=bpy.data.objects.new(item['id']+'_AssetRoot',None)
        collection.objects.link(asset_root)
        asset_root.location=((i%4)*1.65,-(i//4)*2,0)
        asset_root['display_offset_only']=True;asset_root['item_id']=item['id']
        collection.instance_offset=asset_root.location
        for ob in imported:
            for old in list(ob.users_collection):old.objects.unlink(ob)
            collection.objects.link(ob)
            if ob.parent is None:
                ob.parent=asset_root
            if ob.type=='MESH':
                for p in ob.data.polygons:p.use_smooth=False
        # Store a neutral rest layout, rather than joining parts with different bindings.
    scene=bpy.context.scene
    scene['pack']='Reference Voxel Wardrobe 01';scene['game_connected']=False
    scene['binding_note']='Reset each item node rest translation when parenting to its named rig joint/socket.'
    scene.unit_settings.system='METRIC'
    for material in bpy.data.materials:
        if material.use_nodes:
            bsdf=next((n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if bsdf:material.diffuse_color=bsdf.inputs['Base Color'].default_value
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active;space.shading.color_type='MATERIAL'
                space.region_3d.view_distance=10 if category=='all' else 6
                space.region_3d.view_location=Vector((2.4,-max(0,len(items)//4-1),.9))
                space.region_3d.view_rotation=Quaternion((.90,.29,.10,.30)).normalized()
    path=ROOT/'source'/('wardrobe_library.blend' if category=='all' else category+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    print('Saved',path,len(items),'item collections')

for category in ('hats','hair','outfits','eyes','all'):build(category)
