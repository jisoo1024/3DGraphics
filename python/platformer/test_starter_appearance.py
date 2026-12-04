import unittest
from unittest.mock import Mock
import numpy as np
from .player_base import PlayerBaseAssets
from .forest_assets import ForestAssets
from .visuals import HeldBanana

class StarterTests(unittest.TestCase):
    def test_every_reference_eye_style_has_one_shared_mouth_bound_to_face(self):
        from .inventory import CATALOG
        kit=PlayerBaseAssets(Mock());body=kit.instance()
        eyes=[item for item in CATALOG.values() if item.slot=='eyes' and item.model]
        self.assertEqual(len(eyes),6)
        shared=None
        for item in eyes:
            kit.appearance(body,dict(character=dict(appearance={}),equipped={'eyes':item.id}))
            mouths=[part for part in body.clothing if 'Mouth' in part.bindings]
            self.assertEqual(len(mouths),1)
            self.assertEqual(mouths[0].bindings['Mouth'],'FaceSocket')
            if shared is None:shared=mouths[0].model
            self.assertIs(shared,mouths[0].model)
            for state in ('Idle','Walk','Jump','Fall','Land'):
                body.play(state);body.update(.13)
                index=next(i for i,node in enumerate(shared.nodes) if node['name']=='Mouth')
                joint=body._socket_indices['FaceSocket']
                np.testing.assert_allclose(mouths[0].node_world()[index],body.node_world()[joint]@mouths[0]._static_world[index])
            np.testing.assert_allclose(body.collider(),[[-.32,0,-.32],[.32,1.4,.32]])
        kit.appearance(body,dict(character=dict(appearance={})))
        self.assertFalse(any('Mouth' in part.bindings for part in body.clothing))

    def test_options_share_geometry_faces_and_preserve_collision(self):
        kit=PlayerBaseAssets(Mock());a,b=kit.instance(),kit.instance()
        for body,look in [(a,{}),(b,dict(hair='silver',face='gentle',top='sky'))]:
            kit.appearance(body,dict(character=dict(appearance=look)))
            self.assertEqual(len(body.clothing),4)
        self.assertIsNot(a.clothing[0].model,b.clothing[0].model)
        kit.appearance(b,dict(character=dict(appearance={})))
        self.assertIs(a.clothing[0].model,b.clothing[0].model)
        self.assertIsNot(a.material_textures,b.material_textures)
        for state in ('Idle','Walk','Jump','Fall','Land'):
            a.play(state);a.update(.13)
            for item in a.clothing:
                world=item.node_world()
                for i,n in enumerate(item.model.nodes):
                    if n['mesh'] is not None:
                        joint=a._socket_indices[item.bindings[n['name']]]
                        np.testing.assert_allclose(world[i],a.node_world()[joint]@item._static_world[i])
            np.testing.assert_allclose(a.collider(),[[-.32,0,-.32],[.32,1.4,.32]])
        for hair in ('brown','silver','wave'):
            for shoes in ('brown','blue','boots'):
                kit.appearance(a,dict(character=dict(appearance=dict(hair=hair,shoes=shoes))))
                self.assertEqual(len(a.clothing),4)
        self.assertEqual(len(kit.starter.models),7)
        for model,meta in kit.starter.models.values():
            self.assertLess(meta['triangles'],2000)
            self.assertTrue(all(m.get('nearest') for m in model.materials))
        for name in ('hair_short','hair_bob','hair_wave'):
            self.assertEqual(set(kit.starter.models[name][1]['bindings'].values()),{'HairSocket'})

    def test_reference_scarf_weapon_follows_hand_and_remains_visual(self):
        kit=PlayerBaseAssets(Mock());body=kit.instance()
        kit.appearance(body,dict(character=dict(appearance=dict(top='scarf',bottom='sand',shoes='boots'))))
        item=body.clothing[1]
        self.assertIn('RightHandSocket',item.bindings.values())
        self.assertTrue(any(n.startswith('SpearBlade') for n in item.bindings))
        for state in ('Idle','Walk','Jump','Fall','Land'):
            body.play(state);body.update(.13)
            for i,n in enumerate(item.model.nodes):
                if n['mesh'] is not None:
                    joint=body._socket_indices[item.bindings[n['name']]]
                    np.testing.assert_allclose(item.node_world()[i],body.node_world()[joint]@item._static_world[i])
            np.testing.assert_allclose(body.collider(),[[-.32,0,-.32],[.32,1.4,.32]])

    def test_monkey_held_prop_follows_animated_hand(self):
        kit=ForestAssets(Mock());owner=kit.instance('Lupin',(2,3,4))
        owner.scale=.98/1.1;owner.heading=.7
        prop=HeldBanana(owner,kit.instance('Banana').model,1.75*.75)
        for state in ('Idle','Attack_Prepare','Attack_Throw','Attack_Recover'):
            owner.play(state);owner.update(.1)
            hand=owner.node_world()[prop.joint]
            expected=owner.matrix()@hand@np.r_[prop.local,1]
            np.testing.assert_allclose(prop.matrix()[:,3],expected,atol=1e-7)
            self.assertTrue(np.isfinite(prop.matrix()).all())
