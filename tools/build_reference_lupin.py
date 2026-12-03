"""Rebuild only Lupin from the supplied monkey reference; preserve the live rig."""
import ast
import json
import math
from pathlib import Path
import bpy
import bmesh

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/models/characters'
old=json.loads((OUT/'lupin.json').read_text(encoding='utf8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
collection=bpy.context.scene.collection
palette={'fur':'#8b7549','fur_light':'#ae9560','fur_dark':'#594c32',
         'cream':'#f2dfb5','cream_light':'#fff0cf','ear':'#d8bd87',
         'ink':'#20231d','shine':'#fffdf0','nose':'#3c3926'}
materials={}
for label,color in palette.items():
    m=bpy.data.materials.new('Lupin_'+label);m.use_nodes=True
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    rgb=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    m.diffuse_color=(*rgb,1);shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*rgb,1);shader.inputs['Roughness'].default_value=.95
    materials[label]=m

# Reuse the established closed, welded, material-aware voxel exporter.
source=ast.parse((ROOT/'scripts/model_generators/forest_assets.py').read_text(encoding='utf8'))
names={'coord','mesh','root','part','select'}
exec(compile(ast.Module(body=[n for n in source.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),'<forest mesh helpers>','exec'))
STEP=.025
def fill(c,lo,hi,material,round_shape=False):
    center=[(a+b)/2 for a,b in zip(lo,hi)];radius=[(b-a)/2 for a,b in zip(lo,hi)]
    for x in range(round(lo[0]/STEP),round(hi[0]/STEP)):
        for y in range(round(lo[1]/STEP),round(hi[1]/STEP)):
            for z in range(round(lo[2]/STEP),round(hi[2]/STEP)):
                if not round_shape or sum((((v+.5)*STEP-center[i])/radius[i])**2 for i,v in enumerate((x,y,z)))<=1:
                    c[x,y,z]=material

r=root('Lupin');objects=[r]
def add(name,cells):
    objects.append(part(name,cells,old['joint_positions'][name],r,STEP))

c={};fill(c,(-.20,.15,-.16),(.20,.59,.16),'fur',True)
fill(c,(-.13,.20,.08),(.13,.51,.20),'cream',True);add('Lupin_Body',c)
c={}
# Broad rounded cranium, two large ears, cream mask and protruding cheek muzzle.
fill(c,(-.34,.48,-.22),(.34,1.075,.20),'fur_light',True)
for side in (-1,1):
    fill(c,(side*.34-.085,.66,-.10),(side*.34+.085,.91,.12),'fur',True)
    fill(c,(side*.34-.05,.70,.045),(side*.34+.05,.87,.145),'ear',True)
fill(c,(-.26,.57,.11),(.26,1.015,.265),'cream',True)
fill(c,(-.32,.46,.13),(.32,.82,.35),'cream_light',True)
# White-rimmed oval eyes above the oversized muzzle.
for x in (-.145,.145):
    fill(c,(x-.065,.835,.18),(x+.065,.985,.275),'shine',True)
    fill(c,(x-.035,.85,.245),(x+.035,.97,.30),'ink',True)
    fill(c,(x-.01,.925,.285),(x+.015,.955,.31),'shine')
fill(c,(-.065,.77,.29),(.065,.84,.385),'nose',True)
fill(c,(-.0125,.57,.332),(.0125,.78,.36),'ink')
# Small swept crown tuft and a dark lower lip outline.
fill(c,(-.075,1.025,-.07),(.025,1.10,.05),'fur_dark')
fill(c,(-.025,1.075,-.05),(.075,1.125,.025),'fur')
fill(c,(-.20,.47,.235),(.20,.495,.31),'fur_dark')
add('Lupin_Head',c)
for side,label in ((-1,'L'),(1,'R')):
    c={};x=side*.285
    fill(c,(x-.075,.205,-.08),(x+.075,.57,.075),'fur',True)
    fill(c,(x-.10,.15,.015),(x+.10,.325,.19),'cream',True)
    add('Lupin_Arm_'+label,c)
    c={};x=side*.13
    fill(c,(x-.085,0,-.105),(x+.085,.235,.155),'fur_dark',True)
    fill(c,(x-.095,0,-.025),(x+.095,.085,.20),'fur',True)
    add('Lupin_Leg_'+label,c)
c={}
for lo,hi in [((.025,.19,-.34),(.10,.27,-.12)),((.05,.22,-.47),(.125,.30,-.29)),
              ((.075,.28,-.53),(.15,.47,-.425)),((.10,.44,-.48),(.175,.57,-.38)),
              ((.125,.53,-.40),(.20,.61,-.30))]:fill(c,lo,hi,'fur_light',True)
add('Lupin_Tail',c)
bpy.context.view_layer.update()
select(objects)
bpy.ops.export_scene.gltf(filepath=str(OUT/'lupin.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False)
bpy.ops.wm.obj_export(filepath=str(OUT/'lupin.obj'),export_selected_objects=True,forward_axis='NEGATIVE_Z',up_axis='Y',export_materials=True,export_triangulated_mesh=True,path_mode='RELATIVE')
mesh_objects=objects[1:]
points=[o.matrix_world@v.co for o in mesh_objects for v in o.data.vertices]
points=[(p.x,p.z,-p.y) for p in points]
lo=[round(min(p[i] for p in points),6) for i in range(3)]
hi=[round(max(p[i] for p in points),6) for i in range(3)]
old.update(dimensions=[b-a for a,b in zip(lo,hi)],render_bounds=dict(min=lo,max=hi),collider_min=lo,collider_max=hi,
           vertex_count=sum(len(o.data.vertices) for o in mesh_objects),triangle_count=sum(len(o.data.polygons) for o in mesh_objects),
           triangle_budget=8000,voxel_size=STEP,source_blend='assets/blender/lupin_reference.blend',
           reference_style='supplied image 1: broad cream muzzle, round ears, short limbs and curled tail')
old['budget_met']=old['triangle_count']<=old['triangle_budget'];assert old['budget_met']
old['parts']={}
parts=OUT/'lupin_parts';parts.mkdir(exist_ok=True)
for ob in mesh_objects:
    select([ob]);position=ob.location.copy();ob.location=(0,0,0);bpy.context.view_layer.update()
    path=parts/(ob.name.lower()+'.obj')
    bpy.ops.wm.obj_export(filepath=str(path),export_selected_objects=True,forward_axis='NEGATIVE_Z',up_axis='Y',export_materials=True,export_triangulated_mesh=True,path_mode='RELATIVE')
    ob.location=position
    old['parts'][ob.name]=dict(obj_path=str(path.relative_to(ROOT)).replace('\\','/'),pivot=old['joint_positions'][ob.name],parent='Lupin')
(OUT/'lupin.json').write_text(json.dumps(old,indent=2),encoding='utf8')
select(objects);bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/blender/lupin_reference.blend'))
print('REFERENCE_LUPIN_COMPLETE',old['triangle_count'],lo,hi)
