"""Asset budgets, exported animation, socket inheritance and physics isolation."""
import json
import struct
from pathlib import Path
import unittest
from unittest.mock import Mock

import numpy as np

import gltf
from scene import ROOT
from .controller import PlatformerController
from .player_base import PlayerBaseAssets


class PlayerBaseTests(unittest.TestCase):
    def setUp(self):
        self.renderer = Mock()
        self.kit = PlayerBaseAssets(self.renderer)

    def test_export_contract(self):
        m = self.kit.model
        self.assertEqual(len(m.meshes),6)
        self.assertEqual(len(m.materials),1)
        self.assertTrue(m.materials[0]['nearest'])
        triangles=sum(len(p.indices)//3 for mesh in m.meshes for p in mesh)
        self.assertEqual(triangles,self.kit.metadata['triangle_count'])
        self.assertLessEqual(triangles,4000)
        self.assertEqual(set(m.clips),{'Idle','Walk','Jump','Fall','Land'})
        png = (Path(ROOT)/'assets/models/characters/player_base/player_base_albedo.png').read_bytes()
        self.assertEqual(struct.unpack_from('>II',png,16),(256,256))
        np.testing.assert_allclose(m.bounds,[[-.38,0,-.28],[.38,1.4,.28]],atol=1e-6)
        self.assertLess(self.kit.metadata['head_ratio'],2.5)
        for mesh in m.meshes:
            for p in mesh:
                self.assertTrue(np.isfinite(p.uv).all())
                self.assertTrue(((p.uv>=0)&(p.uv<=1)).all())
                # Geometry, rather than just the texture, must follow voxel axes.
                np.testing.assert_allclose(np.abs(p.normal).sum(axis=1),1,atol=1e-6)
                for tri in p.indices.reshape(-1,3):
                    a,b,c = p.position[tri]
                    self.assertGreater(np.linalg.norm(np.cross(b-a,c-a)),1e-8)
        names = {n['name']:n for n in m.nodes}
        self.assertIsNone(names['AABB_Collider']['mesh'])
        self.assertEqual(len(self.kit.metadata['attachment_points']),9)
        qa = json.loads((Path(ROOT)/'docs/player-base-validation/source-mesh-qa.json').read_text())
        self.assertTrue(all(q['flat'] and q['all_quads'] and not q['duplicate_vertices'] for q in qa.values()))

    def test_symmetry_and_sole_pivot(self):
        m = self.kit.model
        world = m.world_matrices(m.rest_pose())
        points = np.concatenate([p.position@world[i][:3,:3].T+world[i][:3,3]
            for i,n in enumerate(m.nodes) if n['mesh'] is not None for p in m.meshes[n['mesh']]])
        coords = set(map(tuple,np.round(points,5)))
        mirror = points.copy(); mirror[:,0] *= -1
        self.assertEqual(coords,set(map(tuple,np.round(mirror,5))))
        self.assertAlmostEqual(points[:,1].min(),0)

    def test_shared_resources_and_fixed_physics(self):
        a,b = self.kit.instance(),self.kit.instance()
        self.assertIs(a.model,b.model)
        self.renderer.upload.assert_called_once()
        player = PlatformerController((),spawn=(0,0,0))
        for height in (1.4,.4,.93):
            a.body_height = player.body_height = height
            for state in self.kit.metadata['animation_states']:
                a.play(state); a.update(.13)
                for heading in (0,.7,1.57,3):
                    a.heading = heading
                    for lo,hi in zip(a.collider(),player.bounds()):
                        np.testing.assert_allclose(lo,hi)
                    a.fit[:] = (3,.5,2)
                    for lo,hi in zip(a.collider(),player.bounds()):
                        np.testing.assert_allclose(lo,hi)

    def test_socket_transform_follows_animated_joint(self):
        body = self.kit.instance((3,2,-1))
        body.heading = .7
        body.play('Walk'); body.update(.1)
        world = body.node_world()
        for name in self.kit.metadata['attachment_points']:
            i = next(i for i,n in enumerate(body.model.nodes) if n['name']==name)
            expected = body.matrix()@world[i]
            np.testing.assert_allclose(body.socket_matrix(name),expected)
        hand = body.attachment('LeftHandSocket')
        body.update(.3)
        self.assertGreater(np.linalg.norm(hand-body.attachment('LeftHandSocket')), .01)

    def test_glb_clips_are_animated(self):
        m = self.kit.model
        rest = m.world_matrices(m.rest_pose())
        for name,clip in m.clips.items():
            poses = []
            for t in (0,clip.duration*.4,clip.duration*.7,clip.duration):
                pose = m.rest_pose()
                gltf.sample_clip(clip,t,pose)
                poses.append(m.world_matrices(pose))
            self.assertTrue(any(not np.allclose(rest,w) for w in poses),name)


if __name__ == '__main__':unittest.main()
