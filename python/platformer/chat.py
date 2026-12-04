"""Local chat input for the desktop runtime, including Hangul composition."""
from collections import deque
from time import monotonic
import pygame
import numpy as np

class Chat:
    def __init__(self):
        self.opened=False
        self.text=self.composition=''
        self.messages=deque(maxlen=50)
        self.last_system=None
        self.bubble_text=''
        self.bubble_until=0

    def system(self,text):self.messages.append(('[시스템]',text))

    def sync_system(self,messages):
        messages=list(messages)
        start=next((i+1 for i,message in enumerate(messages) if message is self.last_system),0)
        for _,_,text in messages[start:]:self.system(text)
        if messages:self.last_system=messages[-1]

    def close(self):
        self.opened=False
        self.text=self.composition=''

    def handle(self,event,name):
        if not self.opened:
            if event.type==pygame.KEYDOWN and event.key in (pygame.K_RETURN,pygame.K_KP_ENTER) and not getattr(event,'repeat',False):
                self.opened=True
                return True
            return False
        if event.type==pygame.TEXTEDITING:self.composition=event.text
        elif event.type==pygame.TEXTINPUT:
            self.text=(self.text+event.text)[:200]
            self.composition=''
        elif event.type==pygame.KEYDOWN:
            if event.key==pygame.K_ESCAPE:self.close()
            elif event.key in (pygame.K_RETURN,pygame.K_KP_ENTER):
                if self.composition or getattr(event,'repeat',False):return True
                text=self.text.strip()
                if text:
                    self.messages.append((name,text))
                    self.bubble_text=text
                    self.bubble_until=monotonic()+max(5,min(12,3+len(text)*.05))
                self.close()
            elif event.key==pygame.K_BACKSPACE and not self.composition:self.text=self.text[:-1]
        return event.type in (pygame.KEYDOWN,pygame.KEYUP,pygame.TEXTINPUT,pygame.TEXTEDITING)

    def draw(self,ui):
        width=min(380,ui.width//2-24);bottom=ui.layout['bar'].y-28
        lines=[];font=ui.font(14)
        for name,text in list(self.messages)[-6:]:
            current=''
            color=(255,243,106) if name=='[시스템]' else (255,245,215)
            for character in name+(' ' if name=='[시스템]' else ': ')+text:
                if font.size(current+character)[0]>width-20:
                    lines.append((current,color));current=''
                current+=character
            if current:lines.append((current,color))
        lines=lines[-7:]
        height=max(30,len(lines)*20+12)+(36 if self.opened else 0)
        rect=pygame.Rect(12,bottom-height,width,height)
        if lines or self.opened:
            ui.panel(rect,top=(48,57,50,220),bottom=(48,57,50,220),radius=4)
            for i,(line,color) in enumerate(lines):ui.text(line,(rect.x+8,rect.y+7+i*20),14,color,width=width-16)
        if self.opened:
            entry=pygame.Rect(rect.x+5,rect.bottom-33,width-10,28)
            ui.panel(entry,top=(238,245,227,255),bottom=(238,245,227,255),radius=3)
            visible=self.text+self.composition
            while visible and font.size(visible+'|')[0]>entry.width-15:visible=visible[1:]
            ui.text(visible+'|',(entry.x+6,entry.y+5),14,(35,67,47),width=entry.width-12)
        else:
            ui.text('Enter · 채팅',(14,bottom+2),12,(238,245,220))

    def draw_bubble(self,ui,player,view,proj):
        if not self.bubble_text or monotonic()>=self.bubble_until:return
        clip=proj @ view @ np.r_[player.pos+(0,player.body_height+.8,0),1.]
        if clip[3]<=0:return
        ndc=clip[:3]/clip[3]
        if np.any(abs(ndc)>1):return
        font=ui.font(14);lines=[];current=''
        for character in self.bubble_text:
            if font.size(current+character)[0]>240:
                lines.append(current);current=''
            current+=character
        if current:lines.append(current)
        width=max(font.size(line)[0] for line in lines)+24
        rect=pygame.Rect(0,0,width,len(lines)*20+16)
        rect.midbottom=(int((ndc[0]+1)*ui.width/2),int((1-ndc[1])*ui.height/2)-10)
        ui.panel(rect,top=(255,255,255,255),bottom=(255,255,255,255),radius=6)
        pygame.draw.polygon(ui.surface,(104,118,107),[(rect.centerx-7,rect.bottom-1),(rect.centerx+7,rect.bottom-1),(rect.centerx,rect.bottom+10)])
        pygame.draw.polygon(ui.surface,(255,255,255),[(rect.centerx-5,rect.bottom-2),(rect.centerx+5,rect.bottom-2),(rect.centerx,rect.bottom+8)])
        for i,line in enumerate(lines):ui.text(line,(rect.centerx,rect.y+8+i*20+8),14,(37,42,39),center=True,width=width-16)
