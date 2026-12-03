"""Render all starter choices through the real game renderer."""
import json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pygame
import renderer as renderer_module
from OpenGL.GL import glReadPixels,GL_RGB,GL_UNSIGNED_BYTE
from camera import look_at,perspective
from renderer import Renderer
from scene import ROOT
from .player_base import PlayerBaseAssets
from .controller import PlatformerController,StaticBox
from .visuals import PlayerVisual
from .stages import Rope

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
        draw_calls=[]
        original_draw=renderer_module.glDrawElements
        def counted_draw(*args):
            draw_calls.append(args[1]//3)
            return original_draw(*args)
        renderer_module.glDrawElements=counted_draw
        for i,look in enumerate(choices):
            kit.appearance(body,dict(character=dict(appearance=look)))
            draw_calls.clear()
            eye=np.array((.8,.95,3.5));target=np.array((0,.75,0))
            r.render([body]+body.clothing,look_at(eye,target),perspective(34,640/720,.01,100),eye,target)
            pixels=glReadPixels(0,0,640,720,GL_RGB,GL_UNSIGNED_BYTE)
            image=pygame.image.frombytes(pixels,(640,720),'RGB',True)
            image.blit(font.render(' / '.join(look.values()),True,(240,235,220)),(16,20))
            pygame.image.save(image,str(out/f'python-{i}.png'));sheet.blit(image,(i*640,0));pygame.display.flip()
            report.append(dict(appearance=look,drawables=5,
                actual_gl_calls=len(draw_calls),actual_submitted_triangles=sum(draw_calls),
                triangles_per_pass=sum(draw_calls)//2,draw_calls_per_pass=len(draw_calls)//2,
                passes=['shadow','color'],collider=[v.tolist() for v in body.collider()]))
            views=pygame.Surface((640*4,720))
            for j,(name,eye) in enumerate([('front',(0,.95,3.5)),('side',(3.5,.95,0)),
                                          ('back',(0,.95,-3.5)),('game',(2,2.3,3.5))]):
                eye=np.array(eye);body.state=None
                r.render([body]+body.clothing,look_at(eye,target),perspective(34,640/720,.01,100),eye,target)
                data=glReadPixels(0,0,640,720,GL_RGB,GL_UNSIGNED_BYTE)
                tile=pygame.image.frombytes(data,(640,720),'RGB',True)
                tile.blit(font.render(name,True,(240,235,220)),(16,20));views.blit(tile,(j*640,0))
            pygame.image.save(views,str(out/f'turnaround-{i}.png'))
            poses=pygame.Surface((640*5,720))
            for j,(state,t) in enumerate([('Idle',1),('Walk',.1),('Jump',.18),('Fall',.3),('Land',.08)]):
                body.play(state);body.update(t);eye=np.array((1.5,1,3.1))
                r.render([body]+body.clothing,look_at(eye,target),perspective(34,640/720,.01,100),eye,target)
                data=glReadPixels(0,0,640,720,GL_RGB,GL_UNSIGNED_BYTE)
                tile=pygame.image.frombytes(data,(640,720),'RGB',True)
                tile.blit(font.render(state,True,(240,235,220)),(16,20));poses.blit(tile,(j*640,0))
            pygame.image.save(poses,str(out/f'animations-{i}.png'));body.state=None
        pygame.image.save(sheet,str(out/'python-options.png'))
        # Exercise the actual visual adapter, not only the clip evaluator.
        player=PlatformerController((StaticBox('floor',(-4,-1,-4),(4,0,4)),),(0,0,0))
        visual=PlayerVisual(SimpleNamespace(root=kit.root,base_player=lambda settings:body),player.settings)
        profile=dict(character=dict(appearance=choices[0]))
        for name in ('crouch','rope'):
            if name=='crouch':
                player.set_crouch_held(True);player.advance(.3)
            else:
                player.set_crouch_held(False);player.advance(.3)
                player.rope=Rope(0,0,0,3);player.climb_input=1
            drawn=visual.sync(player,.1,profile);eye=np.array((1.5,1,3.1))
            r.render(drawn,look_at(eye,target),perspective(34,640/720,.01,100),eye,target)
            data=glReadPixels(0,0,640,720,GL_RGB,GL_UNSIGNED_BYTE)
            pygame.image.save(pygame.image.frombytes(data,(640,720),'RGB',True),str(out/f'python-{name}.png'))
            assert body.state==('Idle' if name=='crouch' else 'Walk')
            np.testing.assert_allclose(body.collider(),player.bounds())
        for folder,before,after in [(out,'before-options.png','python-options.png'),
                (out.parent/'player-base-validation','before-turnaround.png','turnaround.png')]:
            old=pygame.image.load(str(folder/before));new=pygame.image.load(str(folder/after))
            compare=pygame.Surface((old.get_width(),old.get_height()+new.get_height()))
            compare.blit(old,(0,0));compare.blit(new,(0,old.get_height()))
            pygame.image.save(compare,str(folder/'comparison.png'))
        (out/'python-report.json').write_text(json.dumps(report,indent=2))
    finally:
        if 'original_draw' in locals():renderer_module.glDrawElements=original_draw
        pygame.quit()

if __name__=='__main__':main()
