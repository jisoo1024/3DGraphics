"""Exercise native UI buttons without opening a window; save desktop/compact views."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
from pathlib import Path
import tempfile
import pygame
from scene import ROOT
from .session import Session
from .save import SaveStore
from .inventory import purchase,equip_item,inventory_items
from .ui import UI


def main():
    pygame.display.init();pygame.font.init();pygame.display.set_mode((1,1),pygame.HIDDEN)
    out=Path(ROOT)/'docs/wardrobe-check';out.mkdir(parents=True,exist_ok=True)
    try:
        with tempfile.TemporaryDirectory() as directory:
            session=Session(SaveStore(Path(directory)/'save.json'));session.create_character('옷장검증');session.enter_town()
            session.profile['meso']=10000
            for id in ('style_golden_spikes','style_violet_soft','style_rabbit_hood','style_mint_beanie','style_sailor_mint'):
                assert purchase(session.profile,id)[0]
            for id in ('style_golden_spikes','style_violet_soft','style_sailor_mint'):equip_item(session.profile,id)
            ui=UI(None,1024,720)
            for screen in ('salon','clinic','shop','inventory'):
                session.action(screen);ui.draw(session,session.world)
                pygame.image.save(ui.surface,str(out/('python-'+screen+'.png')));session.action('back')
            session.action('inventory');ui.draw(session,session.world)
            rect=next(r for r,item,view,slot in ui.equipment_cells if item and item.id=='style_rabbit_hood')
            for _ in range(2):
                for event_type in (pygame.MOUSEBUTTONDOWN,pygame.MOUSEBUTTONUP):
                    consumed,action=ui.handle_pointer(pygame.event.Event(event_type,pos=rect.center,button=1));assert consumed
                    if action:ui.activate(session,action)
            assert session.profile['equipped']['hat']=='style_rabbit_hood'
            assert 'style_rabbit_hood' not in [i.id for i in inventory_items(session.profile)]
            session.action('equipment');ui.draw(session,session.world)
            pygame.image.save(ui.surface,str(out/'python-equipment.png'))
            ui.activate(session,'unequip:style_rabbit_hood')
            assert 'style_rabbit_hood' in [i.id for i in inventory_items(session.profile)]
            ui.resize(640,480);session.action('inventory');ui.draw(session,session.world)
            assert all(ui.surface.get_rect().contains(rect) for rect,action in ui.buttons)
            pygame.image.save(ui.surface,str(out/'python-inventory-compact.png'))
        print('Native service, inventory and equipment windows render; double-click equip and unequip and compact bounds pass.')
    finally:pygame.quit()


if __name__=='__main__':main()
