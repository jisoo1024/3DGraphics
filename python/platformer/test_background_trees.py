"""Check actual exported connectors, geometry, materials and model reuse."""
import json
from pathlib import Path
import unittest
from unittest.mock import Mock

import numpy as np

import gltf
from scene import ROOT
from .background_trees import BackgroundTrees


DIRECTORY = Path(ROOT) / 'assets/models/background'


def obj_data(stem):
    vertices=[]; faces=[]; materials=[]; material=None
    for line in (DIRECTORY/(stem+'.obj')).read_text().splitlines():
        parts=line.split()
        if not parts: continue
        if parts[0]=='v': vertices.append([float(v) for v in parts[1:]])
        elif parts[0]=='usemtl': material=parts[1]
        elif parts[0]=='f':
            faces.append([int(v.split('/')[0])-1 for v in parts[1:]])
            materials.append(material)
    return np.array(vertices),faces,materials


def connector(stem, height):
    """Compare geometric coverage and material of every 0.1m connector edge."""
    verts,faces,mats=obj_data(stem)
    segments={}
    for face,material in zip(faces,mats):
        points=verts[face]
        if np.allclose(points[:,1],height):
            raise AssertionError('Unexpected hidden horizontal connector cap')
        on=points[np.isclose(points[:,1],height)]
        if len(on)!=2: continue
        a,b=np.rint(on[:,[0,2]]*10).astype(int)
        count=int(np.max(np.abs(b-a)))
        for i in range(count):
            p=tuple(np.rint(a+(b-a)*i/count).astype(int))
            q=tuple(np.rint(a+(b-a)*(i+1)/count).astype(int))
            key=tuple(sorted((p,q)))
            if key in segments: raise AssertionError('Duplicate connector surface')
            segments[key]=material
    return segments


class BackgroundTreeTests(unittest.TestCase):
    def test_actual_connector_shape_and_material_match(self):
        bottom=connector('tree_trunk_mid',0)
        self.assertTrue(bottom)
        self.assertEqual(bottom,connector('tree_trunk_mid',1.5))
        self.assertEqual(bottom,connector('tree_base',.8))
        self.assertEqual(bottom,connector('tree_top',0))

    def test_export_geometry_and_relative_material_paths(self):
        kit=json.loads((DIRECTORY/'tree_kit.json').read_text())
        for name,data in kit['modules'].items():
            with self.subTest(name=name):
                stem=Path(data['obj']).stem
                vertices,faces,_=obj_data(stem)
                self.assertEqual(len(vertices),data['vertex_count'])
                self.assertEqual(len(set(map(tuple,vertices))),len(vertices))
                self.assertEqual(len(faces),data['triangle_count'])
                self.assertTrue(all(len(f)==3 for f in faces))
                self.assertEqual(len(set(tuple(sorted(f)) for f in faces)),len(faces))
                for face in faces:
                    a,b,c=vertices[face]
                    self.assertGreater(np.linalg.norm(np.cross(b-a,c-a)),1e-8)
                model=gltf.Model(str(DIRECTORY/data['glb']))
                np.testing.assert_allclose(model.bounds,[vertices.min(0),vertices.max(0)],atol=1e-6)
                self.assertEqual(sum(len(p.indices)//3 for m in model.meshes for p in m),len(faces))
                for material in model.materials:
                    self.assertIsNone(material['image'])
                obj=(DIRECTORY/data['obj']).read_text().splitlines()
                mtl=next(line.split(maxsplit=1)[1] for line in obj if line.startswith('mtllib '))
                self.assertFalse(Path(mtl).is_absolute())
                self.assertTrue((DIRECTORY/mtl).is_file())
                self.assertIsNone(data['collision'])

    def test_stack_spacing_and_mesh_reuse(self):
        renderer=Mock(); kit=BackgroundTrees(renderer)
        first=kit.assemble((3,2,-5),mid_count=8,scale=2,decorations=False)
        second=kit.assemble((-3,0,0),mid_count=4,decorations=False)
        self.assertEqual(renderer.upload.call_count,3)
        self.assertIs(first[1].model,first[8].model)
        self.assertIs(first[1].model,second[1].model)
        for i in range(1,8):
            self.assertAlmostEqual(first[i].aabb()[1][1],first[i+1].aabb()[0][1])
        self.assertAlmostEqual(first[0].aabb()[1][1],first[1].aabb()[0][1])
        self.assertAlmostEqual(first[8].aabb()[1][1],first[9].aabb()[0][1])
        self.assertEqual(len(kit.assemble(mid_count=3)),10)
        self.assertEqual(renderer.upload.call_count,5)
