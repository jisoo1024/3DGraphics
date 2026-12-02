"""Render all starter choices through the real game renderer."""
import json
from pathlib import Path
import numpy as np
import pygame
from OpenGL.GL import glReadPixels,GL_RGB,GL_UNSIGNED_BYTE
from camera import look_at,perspective
from renderer import Renderer
from scene import ROOT
from .player_base import PlayerBaseAssets

def main():
    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.set_mode((640,720),pygame.OPENGL|pygame.DOUBLEBUF|pygame.HIDDEN)
    out=Path(ROOT)/'docs/starter-appearance-validation';out.mkdir(parents=True,exist_ok=True)
    try:
        r=Renderer(640,720);r.materials_enabled=True;r.fog=np.array((.17,.22,.25))
        kit=PlayerBaseAssets(r);body=kit.instance();body.state=None
        sheet=pygame.Surface((1920,720));font=pygame.font.Font(None,28)
        choices=[dict(face='clear',hair='brown',top='forest',bottom='navy',shoes='brown'),
                 dict(face='gentle',hair='silver',top='sky',bottom='sand',shoes='blue'),
                 dict(face='clear',hair='wave',top='rose',bottom='navy',shoes='boots')]
        report=[]
        for i,look in enumerate(choices):
            kit.appearance(body,dict(character=dict(appearance=look)))
            eye=np.array((.8,.95,3.5));target=np.array((0,.75,0))
            r.render([body]+body.clothing,look_at(eye,target),perspective(34,640/720,.01,100),eye,target)
            pixels=glReadPixels(0,0,640,720,GL_RGB,GL_UNSIGNED_BYTE)
            image=pygame.image.frombytes(pixels,(640,720),'RGB',True)
            image.blit(font.render(' / '.join(look.values()),True,(240,235,220)),(16,20))
            pygame.image.save(image,str(out/f'python-{i}.png'));sheet.blit(image,(i*640,0));pygame.display.flip()
            report.append(dict(appearance=look,drawables=5,collider=[v.tolist() for v in body.collider()]))
        pygame.image.save(sheet,str(out/'python-options.png'))
        (out/'python-report.json').write_text(json.dumps(report,indent=2))
    finally:pygame.quit()

if __name__=='__main__':main()
