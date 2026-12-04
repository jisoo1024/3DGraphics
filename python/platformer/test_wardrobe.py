"""Ownership, service selection, equipment transfers, persistence and rigid bindings."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
import numpy as np
from .inventory import purchase,equip_item,unequip_item,inventory_items,equipment_items,CATALOG
from .save import defaults,SaveStore,validate
from .session import Session
from .progress import Screen
from .player_base import PlayerBaseAssets
from .town_ui import TownScreens

HAIR='style_golden_spikes';EYES='style_violet_soft';HAT_A='style_rabbit_hood';HAT_B='style_mint_beanie';OUTFIT='style_sailor_mint'

class WardrobeTests(unittest.TestCase):
    def test_creation_preview_ignores_existing_equipment_without_changing_saved_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            session=Session(SaveStore(Path(directory)/'save.json'))
            session.create_character('Existing01')
            session.profile.update(self.profile())
            for id in (HAIR,EYES,HAT_A,OUTFIT):equip_item(session.profile,id)
            before=deepcopy(session.profile)
            ui=TownScreens();ui.init_town_ui()
            ui.editor.text='NewHero01'
            ui.creation_appearance.update(hair='silver',face='gentle',top='sky')
            session.action('create')
            preview=ui.preview_profile(session)
            self.assertEqual(preview['equipped'],{})
            self.assertEqual(preview['character']['nickname'],'NewHero01')
            kit=PlayerBaseAssets(Mock());body=kit.instance()
            kit.appearance(body,session.profile)
            self.assertTrue(any('reference_voxel_01' in p.model.path for p in body.clothing))
            kit.appearance(body,preview)
            self.assertEqual(len(body.clothing),4)
            self.assertFalse(any('reference_voxel_01' in p.model.path for p in body.clothing))
            self.assertEqual(body.clothing[0].model,kit.starter.model('hair_bob')[0])
            self.assertEqual(session.profile,before)
            session.action('back')
            self.assertIs(ui.preview_profile(session),session.profile)

    def test_all_thirty_reference_items_load_and_preserve_player_bounds(self):
        kit=PlayerBaseAssets(Mock());body=kit.instance()
        reference=[i for i in CATALOG.values() if i.model]
        self.assertEqual(len(reference),30)
        for item in reference:
            p=defaults();p['character']={'nickname':'모델검증','appearance':{}};p['owned']=[item.id];p['equipped']={item.slot:item.id}
            kit.appearance(body,p);body.play('Walk');body.update(.1)
            self.assertTrue(any('reference_voxel_01' in part.model.path for part in body.clothing))
            for part in body.clothing:self.assertTrue(all(np.isfinite(m).all() for m in part.node_world()))
            np.testing.assert_allclose(body.collider(),[[-.32,0,-.32],[.32,1.4,.32]])

    def profile(self):
        p=defaults();p['meso']=10000;p['character']={'nickname':'꾸미기검증','appearance':{}}
        for id in (HAIR,EYES,HAT_A,HAT_B,OUTFIT):self.assertTrue(purchase(p,id)[0])
        return p

    def test_service_styles_never_enter_inventory_or_equipment_window(self):
        p=self.profile();balance=p['meso']
        for id in (HAIR,EYES):self.assertTrue(equip_item(p,id)[0])
        self.assertEqual(p['meso'],balance)
        self.assertEqual({i.id for i in inventory_items(p)},{HAT_A,HAT_B,OUTFIT})
        self.assertEqual(equipment_items(p),[])
        self.assertFalse(unequip_item(p,HAIR)[0])

    def test_equipping_swaps_and_unequipping_returns_exactly_one_item(self):
        p=self.profile();equip_item(p,HAT_A);equip_item(p,OUTFIT)
        self.assertEqual({i.id for i in equipment_items(p)},{HAT_A,OUTFIT})
        self.assertNotIn(HAT_A,[i.id for i in inventory_items(p)])
        equip_item(p,HAT_B);equip_item(p,HAT_B)
        self.assertEqual(p['equipped']['hat'],HAT_B)
        self.assertIn(HAT_A,[i.id for i in inventory_items(p)])
        self.assertNotIn(HAT_B,[i.id for i in inventory_items(p)])
        self.assertTrue(unequip_item(p,HAT_B)[0])
        self.assertEqual([i.id for i in inventory_items(p)].count(HAT_B),1)
        restored=validate(p)
        self.assertEqual(restored['equipped'],p['equipped']);self.assertEqual(restored['owned'],p['owned'])

    def test_service_routes_and_save_failure_do_not_lose_equipment(self):
        with tempfile.TemporaryDirectory() as directory:
            session=Session(SaveStore(Path(directory)/'save.json'));session.create_character('꾸미기검증');session.enter_town()
            session.profile['meso']=10000;session.action('salon')
            self.assertFalse(session.action('buy:'+EYES));self.assertTrue(session.action('buy:'+HAIR))
            balance=session.profile['meso'];self.assertTrue(session.action('equip:'+HAIR));self.assertEqual(session.profile['meso'],balance)
            session.action('back');session.action('shop');self.assertTrue(session.action('buy:'+HAT_A));session.action('back')
            session.action('inventory');self.assertFalse(session.action('equip:'+HAIR));self.assertTrue(session.action('equip:'+HAT_A))
            session.action('equipment');before=deepcopy(session.profile)
            session.store.write_roster=Mock(return_value=False)
            self.assertFalse(session.action('unequip:'+HAT_A));self.assertEqual(session.profile,before)
            session.action('equipment');self.assertEqual(session.progress.screen,Screen.TOWN)

    def test_reference_models_bind_to_joints_without_double_rest_translation(self):
        kit=PlayerBaseAssets(Mock());body=kit.instance();p=self.profile()
        for id in (HAIR,EYES,HAT_A,OUTFIT):equip_item(p,id)
        kit.appearance(body,p)
        reference=[item for item in body.clothing if 'reference_voxel_01' in item.model.path]
        self.assertEqual(len(reference),4)
        for item in reference:
            for i,node in enumerate(item.model.nodes):
                if node['name'] in item.bindings:
                    np.testing.assert_array_equal(node['t'],[0,0,0])
                    expected=body.node_world()[body._socket_indices[item.bindings[node['name']]]]
                    np.testing.assert_allclose(item.node_world()[i],expected)
        np.testing.assert_allclose(body.collider(),[[-.32,0,-.32],[.32,1.4,.32]])
        remote=kit.instance();kit.appearance(remote,{'character':p['character'],'equipped':p['equipped']})
        self.assertEqual(sum('reference_voxel_01' in item.model.path for item in remote.clothing),4)
