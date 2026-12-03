"""Export contract, shared GPU model, landing and non-solid decoration checks."""
from pathlib import Path
import unittest
from unittest.mock import Mock

import numpy as np

import gltf
from scene import ROOT
from .controller import PlatformerController
from .platform_asset import load_platform, placement, course_colliders
from .resources import Resources
from .stages import STAGES
from .level import BOXES


class PlatformAssetTests(unittest.TestCase):
    def test_exports_and_materials(self):
        root = Path(ROOT)
        data = load_platform()
        model = gltf.Model(str(root / data['model_path']))
        obj = (root / data['obj_path']).read_text().splitlines()
        vertices = np.array([[float(v) for v in line.split()[1:]] for line in obj if line.startswith('v ')])
        faces = [line.split()[1:] for line in obj if line.startswith('f ')]
        self.assertTrue(all(len(face) == 3 for face in faces))
        self.assertEqual(len(vertices), data['vertex_count'])
        self.assertEqual(len(faces), data['triangle_count'])
        self.assertLessEqual(len(faces), 300)
        self.assertEqual(len(set(map(tuple, vertices))), len(vertices))
        np.testing.assert_allclose(model.bounds, [vertices.min(0), vertices.max(0)], atol=1e-6)
        self.assertEqual(sum(len(p.indices)//3 for mesh in model.meshes for p in mesh), len(faces))
        self.assertEqual(len(model.materials), len(data['materials']))
        self.assertTrue(all(m['image'] is None for m in model.materials))
        mtl = next(line.split(maxsplit=1)[1] for line in obj if line.startswith('mtllib '))
        self.assertFalse(Path(mtl).is_absolute())
        self.assertTrue((root / data['obj_path']).with_name(mtl).exists())

    def test_shared_model_and_landing_origin(self):
        renderer = Mock()
        resources = Resources(renderer)
        # Test the original numeric platform API, independent of live route names.
        boxes = course_colliders(BOXES)[1:3]
        a, b = [resources.platform(box) for box in boxes]
        self.assertIs(a.model, b.model)
        renderer.upload.assert_called_once()
        data = load_platform()
        for box, instance in zip(boxes, (a,b)):
            scale, origin = placement(box, data)
            expected = np.eye(4); expected[:3,:3] = np.diag(scale); expected[:3,3] = origin
            np.testing.assert_allclose(instance.matrix(), expected)
            self.assertAlmostEqual(origin[1], box.hi[1])

    def test_landing_jump_and_decoration_exclusion(self):
        # Original authored asset contract uses a broad fixture; live precision
        # platforms have an explicit matching landing cap and their own tests.
        box = course_colliders(BOXES)[1]
        x,z = (np.array(box.lo) + box.hi)[[0,2]] / 2
        p = PlatformerController((box,), (x,box.hi[1]+2,z))
        for _ in range(240): p.advance(1/120, (0,0))
        self.assertTrue(p.grounded)
        self.assertAlmostEqual(p.pos[1], box.hi[1])
        p.set_jump_held(True)
        for _ in range(20): p.advance(1/120, (0,0))
        self.assertGreater(p.pos[1], box.hi[1]+.5)
        p.set_jump_held(False)
        for _ in range(240): p.advance(1/120, (0,0))
        self.assertTrue(p.grounded)
        # The visible branch extends beyond the collider; it cannot support feet.
        scale, origin = placement(box, load_platform())
        p = PlatformerController((box,), (origin[0] + .78*scale[0], box.hi[1]+1,z))
        for _ in range(100): p.advance(1/120, (0,0))
        self.assertFalse(p.grounded)
        self.assertLess(p.pos[1], box.lo[1])
