import unittest
from unittest.mock import Mock
import numpy as np
from .player_base import PlayerBaseAssets

class StarterTests(unittest.TestCase):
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
