"""Verify exported asset geometry and runtime behaviour without changing stages."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import Mock

import numpy as np

import gltf
from scene import ROOT
from .forest_assets import ForestAssets, PATHS, SpearTrap
from .world import sweep_fraction, overlap

ROOT=Path(ROOT)
SETTINGS=json.loads((ROOT/'assets/platformer/forest_assets_test.json').read_text())


def obj(path):
    positions=[];faces=[]
    for line in path.read_text().splitlines():
        row=line.split()
        if not row:continue
        if row[0]=='v':positions.append(list(map(float,row[1:])))
        elif row[0]=='f':faces.append([int(s.split('/')[0])-1 for s in row[1:]])
    return np.asarray(positions),faces


def rope_boundary(height):
    vertices,faces=obj(ROOT/'assets/models/interactables/rope_segment.obj')
    edges=set()
    for face in faces:
        p=vertices[face]
        if np.allclose(p[:,1],height):raise AssertionError('Unexpected connector cap')
        on=p[np.isclose(p[:,1],height)]
        if len(on)==2:
            a,b=np.rint(on[:,[0,2]]*20).astype(int)
            n=int(np.max(np.abs(b-a)))
            for i in range(n):
                x=tuple(np.rint(a+(b-a)*i/n).astype(int));y=tuple(np.rint(a+(b-a)*(i+1)/n).astype(int))
                edges.add(tuple(sorted((x,y))))
    return edges


class ForestAssetTests(unittest.TestCase):
    def setUp(self):
        self.renderer=Mock();self.kit=ForestAssets(self.renderer)

    def test_all_export_geometry_bounds_budgets_and_materials(self):
        required={'name','model_path','dimensions','origin','vertex_count','triangle_count','collider_min',
                  'collider_max','collider_type','forward_axis','up_axis','attachment_points'}
        for name,stem in PATHS.items():
            with self.subTest(name=name):
                base=ROOT/'assets/models'/stem
                data=json.loads(base.with_suffix('.json').read_text())
                self.assertTrue(required<=data.keys())
                model=gltf.Model(str(base.with_suffix('.glb')))
                verts,faces=obj(base.with_suffix('.obj'))
                self.assertEqual(len(verts),data['vertex_count'])
                self.assertEqual(len(faces),data['triangle_count'])
                self.assertTrue(all(len(f)==3 for f in faces))
                self.assertLessEqual(len(faces),data['triangle_budget'])
                self.assertTrue(data['budget_met'])
                np.testing.assert_allclose(model.bounds,[verts.min(0),verts.max(0)],atol=1e-6)
                np.testing.assert_allclose(np.ptp(verts,axis=0),data['dimensions'],atol=1e-6)
                self.assertEqual(sum(len(p.indices)//3 for mesh in model.meshes for p in mesh),len(faces))
                for face in faces:
                    a,b,c=verts[face];self.assertGreater(np.linalg.norm(np.cross(b-a,c-a)),1e-8)
                lines=base.with_suffix('.obj').read_text().splitlines()
                mtls=[l.split(maxsplit=1)[1] for l in lines if l.startswith('mtllib ')]
                self.assertTrue(mtls)
                for mtl in mtls:
                    self.assertFalse(Path(mtl).is_absolute());self.assertTrue((base.parent/mtl).exists())
                for material in model.materials:
                    self.assertIsNone(material['image']);self.assertGreaterEqual(material['roughness'],.9)
                expected_alpha='BLEND' if name=='Portal' else 'OPAQUE'
                self.assertTrue(all(m.get('alphaMode','OPAQUE')==expected_alpha for m in model.json['materials']))
                if name not in ('Lupin','Player'):self.assertEqual(len(model.meshes),1)

    def test_old_assets_unchanged_and_source_qa(self):
        data=json.loads((ROOT/'docs/forest-assets-validation/generation.json').read_text())
        self.assertFalse(data['failures'])
        for path,digest in data['protected_asset_sha256_before'].items():
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),digest)
        for record in data['blender_mesh_qa'].values():
            self.assertTrue(record['flat_shaded'] and record['all_triangles'])
            self.assertEqual(record['duplicate_faces'],0);self.assertEqual(record['duplicate_vertices'],0)
            self.assertEqual(record['subdivision_modifiers'],0)

    def test_rope_connectors_and_cached_repetition(self):
        self.assertEqual(rope_boundary(0),rope_boundary(1))
        self.assertTrue(rope_boundary(0))
        rope=self.kit.rope((1,2,3),5)
        self.renderer.upload.assert_called_once()
        for i in range(4):
            self.assertIs(rope[i].model,rope[i+1].model)
            self.assertAlmostEqual(rope[i].aabb()[1][1],rope[i+1].aabb()[0][1])
        self.assertTrue(overlap(rope[0].collider(),(np.array((.9,2.2,2.9)),np.array((1.1,2.8,3.1)))))

    def test_joints_part_objs_and_all_animation_states(self):
        for name,count in (('Lupin',7),('Player',6)):
            instance=self.kit.instance(name)
            data=instance.metadata
            self.assertEqual(len(data['parts']),count)
            for part,position in data['joint_positions'].items():
                node=next(n for n in instance.model.nodes if n['name']==part)
                np.testing.assert_allclose(node['t'],position,atol=1e-6)
                path=ROOT/data['parts'][part]['obj_path'];self.assertTrue(path.exists())
                self.assertTrue(path.with_suffix('.mtl').exists())
            for state,clip in data['animation_states'].items():
                instance.play(state)
                initial=np.array(instance.node_world())
                instance.update(clip['duration']*.5)
                mid=np.array(instance.node_world());self.assertTrue(np.isfinite(mid).all())
                self.assertGreater(np.max(np.abs(mid-initial)),1e-5)
                instance.update(clip['duration'])
                if not clip['loop']:self.assertTrue(instance.finished)
            self.assertFalse(any('Banana' in n['name'] for n in instance.model.nodes))

    def test_hand_spawn_follows_attack_and_facing(self):
        lupin=self.kit.instance('Lupin')
        np.testing.assert_allclose(lupin.attachment('banana_hand'),lupin.metadata['banana_spawn_point'])
        old=lupin.attachment('banana_hand').copy()
        lupin.play('Attack_Throw');events=lupin.update(.15)
        self.assertEqual([e['name'] for e in events],['spawn_banana'])
        self.assertFalse(lupin.update(.05))
        self.assertGreater(np.linalg.norm(lupin.attachment('banana_hand')-old),.05)
        a=lupin.attachment('banana_hand').copy();lupin.heading=np.pi
        np.testing.assert_allclose(lupin.attachment('banana_hand'),a*np.array((-1,1,-1)),atol=1e-6)
        banana=self.kit.instance('Banana',lupin.attachment('banana_hand'))
        np.testing.assert_allclose(sum(banana.model.bounds),[0,0,0],atol=1e-6)
        # Existing swept collision routine detects a fast projectile crossing a player AABB.
        lo,hi=self.kit.instance('Player',(0,0,2)).collider()
        self.assertIsNotNone(sweep_fraction(np.array((0,.7,0)),np.array((0,.7,4)),
            lo-banana.metadata['collider_radius'],hi+banana.metadata['collider_radius']))

    def test_spear_four_rotations_states_and_exposed_hitbox(self):
        for direction,vector in SpearTrap.DIRECTIONS.items():
            trap=SpearTrap(self.kit,(2,3,4),direction,SETTINGS)
            trap.time=0;self.assertFalse(trap.drawn());self.assertIsNone(trap.hitbox())
            trap.time=.175;self.assertEqual(trap.phase[0],'Extending')
            self.assertAlmostEqual(trap.phase[1],.5)
            lo,hi=trap.hitbox();axis=int(np.argmax(np.abs(vector)))
            self.assertAlmostEqual((hi-lo)[axis],trap.extension*.5)
            trap.time=.4;self.assertEqual(trap.phase[0],'Extended')
            matrix=trap.matrix()
            tip=(matrix@np.array((0,trap.length,0,1)))[:3]
            np.testing.assert_allclose(tip,np.array((2,3,4))+np.asarray(vector)*trap.length,atol=1e-6)
            trap.time=.9;self.assertEqual(trap.phase[0],'Retracting')
            trap.time=1.5;self.assertEqual(trap.phase[0],'Retracted')
            self.assertFalse(trap.drawn());self.assertIsNone(trap.hitbox())
        self.renderer.upload.assert_called_once()

    def test_triggers_spike_and_player_collision_contract(self):
        player=self.kit.instance('Player')
        lo,hi=player.collider();np.testing.assert_allclose(hi-lo,[.64,1.4,.64])
        for name in ('Portal','Goal_Flowers'):
            trigger=self.kit.instance(name)
            self.assertTrue(overlap(player.collider(),trigger.collider()))
            player.pos[0]=10;self.assertFalse(overlap(player.collider(),trigger.collider()));player.pos[0]=0
        spike=self.kit.instance('Fixed_Spike')
        self.assertAlmostEqual(spike.metadata['render_bounds']['min'][1],0)
        self.assertLess(spike.metadata['dimensions'][1],self.kit.instance('Spear').metadata['length'])
