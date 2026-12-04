"""Slot popups, hover details and equipment transfer gestures."""
import pygame
from .inventory import CATALOG, SLOT_NAMES, inventory_items, equipment_items
from .progress import Screen


class EquipmentPopups:
    def equipment_pointer(self, event):
        if not getattr(self, 'equipment_visible', False):return None
        if event.type not in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):return None
        pos=getattr(event,'pos',pygame.mouse.get_pos())
        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            cell=next((c for c in self.equipment_cells if c[0].collidepoint(pos) and c[1]),None)
            self.item_drag=(cell,pos) if cell else None
            self.popup_drag=None
            if not cell:
                for view,rect in self.equipment_rects.items():
                    if pygame.Rect(rect.x,rect.y,rect.width-32,35).collidepoint(pos):
                        self.popup_drag=(view,(pos[0]-rect.x,pos[1]-rect.y));return True,None
            if cell:return True,None
        elif event.type==pygame.MOUSEMOTION and getattr(self,'popup_drag',None):
            view,offset=self.popup_drag;rect=self.equipment_rects[view]
            rect.x=max(0,min(self.width-rect.width,pos[0]-offset[0]))
            rect.y=max(0,min(self.height-35,pos[1]-offset[1]))
            return True,None
        elif event.type==pygame.MOUSEBUTTONUP and event.button==1:
            self.popup_drag=None
            drag=getattr(self,'item_drag',None);self.item_drag=None
            if drag:
                (rect,item,source,slot),start=drag
                moved=(pos[0]-start[0])**2+(pos[1]-start[1])**2>25
                if moved:
                    target=next((v for v,r in self.equipment_rects.items() if r.collidepoint(pos)),None)
                    target_cell=next((c for c in self.equipment_cells if c[0].collidepoint(pos)),None)
                    if target and target!=source and (target=='inventory' or not target_cell or target_cell[3]==item.slot):
                        self.item_last_click=None
                        return True,('equip:' if target=='equipment' else 'unequip:')+item.id
                elif rect.collidepoint(pos):
                    now=pygame.time.get_ticks();last=getattr(self,'item_last_click',None)
                    self.item_last_click=(item.id,source,now)
                    if last and last[:2]==(item.id,source) and now-last[2]<=400:
                        self.item_last_click=None
                        return True,('equip:' if source=='inventory' else 'unequip:')+item.id
                return True,None
        return None

    def draw_equipment_popups(self, session):
        self.equipment_visible=True;self.equipment_cells=[]
        size=(self.width,self.height)
        if getattr(self,'popup_size',None)!=size:
            self.popup_size=size
            width=min(292,(self.width-36)//2);height=min(500,self.height-48)
            self.equipment_rects={v:pygame.Rect(self.width-18-(2-i)*(width+8),max(18,(self.height-height)//2),width,height)
                                  for i,v in enumerate(('equipment','inventory'))}
        self.regions[:]=list(self.equipment_rects.values())
        bag=inventory_items(session.profile);gear={i.slot:i for i in equipment_items(session.profile)}
        def cell(rect,item,view,slot=None):
            self.panel(rect,top=(229,226,246,255) if item else (224,232,236,255),bottom=(185,199,210,255),radius=2)
            if item:self.draw_item_icon(item,rect.inflate(-4,-4))
            elif slot:self.text(SLOT_NAMES[slot],rect.center,10,(112,128,139),center=True,width=rect.width-2)
            if rect.collidepoint(self.hover):pygame.draw.rect(self.surface,(92,214,235),rect,2,border_radius=2)
            self.equipment_cells.append((rect,item,view,slot))
        for view,r in self.equipment_rects.items():
            self.panel(r,top=(65,82,91,249),bottom=(34,49,60,249),radius=7)
            self.text('EQUIPMENT' if view=='equipment' else 'INVENTORY',(r.x+10,r.y+10),13,(231,255,113),bold=True,width=r.width-45)
            self.button((r.right-28,r.y+7,21,22),'×','back',small=True)
            inner=pygame.Rect(r.x+9,r.y+40,r.width-18,r.height-109)
            self.panel(inner,top=(201,212,220,255),bottom=(173,190,201,255),radius=3)
            if view=='equipment':
                side=min(56,(inner.width-20)//3)
                for i,slot in enumerate(('hat','outfit','back','color')):
                    x=inner.x+7 if i%2==0 else inner.right-side-7;y=inner.y+31+(i//2)*(side+38)
                    self.text(SLOT_NAMES[slot],(x+side//2,y-15),11,(61,79,88),center=True)
                    cell(pygame.Rect(x,y,side,side),gear.get(slot),view,slot)
                center=pygame.Rect(inner.x+side+16,inner.y+28,max(15,inner.width-2*side-32),min(185,inner.height-40))
                self.panel(center,top=(62,113,130,255),bottom=(31,53,76,255),radius=3)
                self.text('장비',(center.centerx,center.centery-16),12,(191,237,247),center=True,width=center.width-3)
                self.text(session.profile['character']['nickname'],(center.centerx,center.centery+10),11,(240,244,222),center=True,width=center.width-3)
                self.text('더블클릭 / 인벤토리로 드래그하여 해제',(r.x+10,r.bottom-50),11,(204,219,226),width=r.width-20)
            else:
                cols=4;side=min(55,(inner.width-22)//cols);gap=4
                rows=max(1,(inner.height-14)//(side+gap));count=rows*cols
                pages=max(1,(len(bag)+count-1)//count);self.shop_page=max(0,min(self.shop_page,pages-1))
                for i in range(count):
                    index=self.shop_page*count+i
                    cell(pygame.Rect(inner.x+7+(i%cols)*(side+gap),inner.y+7+(i//cols)*(side+gap),side,side),bag[index] if index<len(bag) else None,view)
                self.text(f'{session.profile["meso"]:,} 메소',(r.x+10,r.bottom-60),12,(241,230,165),width=r.width-20)
                self.text('더블클릭 / 장비창으로 드래그하여 장착',(r.x+10,r.bottom-40),11,(204,219,226),width=r.width-20)
                if pages>1:
                    self.button((r.right-83,r.bottom-28,26,21),'<','shop:page:-1',small=True)
                    self.button((r.right-49,r.bottom-28,26,21),'>','shop:page:1',small=True)
        hovered=next((c for c in self.equipment_cells if c[1] and c[0].collidepoint(self.hover)),None)
        if hovered and not getattr(self,'item_drag',None):
            item=hovered[1];tip=pygame.Rect(self.hover[0]+14,self.hover[1]+16,220,52);tip.clamp_ip(self.surface.get_rect())
            self.panel(tip,top=(27,39,51,252),bottom=(19,29,40,252),radius=3)
            self.text(item.name,(tip.x+9,tip.y+8),12,(247,232,175),width=202)
            self.text('부위: '+SLOT_NAMES[item.slot],(tip.x+9,tip.y+30),11,(190,218,229),width=202)
        if getattr(self,'item_drag',None):
            (_,item,_,_),start=self.item_drag
            if sum((a-b)**2 for a,b in zip(self.hover,start))>25:self.draw_item_icon(item,pygame.Rect(self.hover[0]-22,self.hover[1]-22,44,44))
