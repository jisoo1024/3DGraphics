import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pygame
from .ui import UI
from .save import SaveStore
from .session import Session
from .inventory import purchase
from .input import MovementInput


class EquipmentPopupTests(unittest.TestCase):
    def setUp(self):
        pygame.font.init()
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.session=Session(SaveStore(Path(self.directory.name)/'save.json'))
        self.session.create_character('PopupHero');self.session.enter_town();self.session.profile['meso']=10000
        for id in ('style_rabbit_hood','style_mint_beanie','style_sailor_mint'):purchase(self.session.profile,id)
        self.ui=UI(None,1280,720)
        self.mouse=patch('pygame.mouse.get_pos',return_value=(-1,-1));self.mouse.start();self.addCleanup(self.mouse.stop)
        self.session.action('inventory');self.draw()

    def draw(self):self.ui.draw(self.session,self.session.world)

    def cell(self,id):return next(c[0] for c in self.ui.equipment_cells if c[1] and c[1].id==id)

    def click(self,start,end=None):
        for kind,pos in ((pygame.MOUSEBUTTONDOWN,start),(pygame.MOUSEBUTTONUP,end or start)):
            _,action=self.ui.handle_pointer(pygame.event.Event(kind,pos=pos,button=1))
            if action:self.ui.activate(self.session,action)
        self.draw()

    def test_double_click_and_drag_swap_in_both_directions(self):
        a='style_rabbit_hood';b='style_mint_beanie'
        self.click(self.cell(a).center);self.assertNotIn('hat',self.session.profile['equipped'])
        self.click(self.cell(a).center);self.assertEqual(self.session.profile['equipped']['hat'],a)
        gear=self.ui.equipment_rects['equipment'];bag=self.ui.equipment_rects['inventory']
        self.click(self.cell(b).center,gear.center)
        self.assertEqual(self.session.profile['equipped']['hat'],b)
        self.assertEqual(next(c[2] for c in self.ui.equipment_cells if c[1] and c[1].id==a),'inventory')
        self.click(self.cell(b).center,bag.center);self.assertNotIn('hat',self.session.profile['equipped'])
        wrong=next(c[0] for c in self.ui.equipment_cells if c[3]=='outfit')
        self.click(self.cell(a).center,wrong.center);self.assertNotIn('hat',self.session.profile['equipped'])
        self.click(self.cell(a).center,gear.center)
        self.click(self.cell(a).center);self.click(self.cell(a).center)
        self.assertNotIn('hat',self.session.profile['equipped'])
        for size in ((640,480),(390,640)):
            self.ui.resize(*size);self.draw()
            self.assertTrue(all(self.ui.surface.get_rect().contains(r) for r in self.ui.equipment_rects.values()))

    def test_shift_grabs_rope_while_e_remains_interaction(self):
        self.session.action('back');w=self.session.world;r=w.stage.ropes[0]
        w.player.pos[:]=(r.x,r.bottom,r.z);w.player.velocity[:]=0
        controls=MovementInput()
        def press(key):controls.handle(pygame.event.Event(pygame.KEYDOWN,key=key),w,self.session.interact,self.session.portal)
        press(pygame.K_e);self.assertIsNone(w.player.rope)
        press(pygame.K_LSHIFT);self.assertIs(w.player.rope,r)
        self.assertEqual(controls.climb,1)
