"""Render actual OpenGL stage-two gameplay from the cross-runtime input trace."""
import json,tempfile
from pathlib import Path
import numpy as np
import pygame
from OpenGL.GL import GL_RGB,GL_UNSIGNED_BYTE,glReadPixels
from renderer import Renderer
from .resources import Resources
from .visuals import StageVisual
from .camera import GameCamera
from .session import Session
from .save import SaveStore
from .ui import UI

ROOT=Path(__file__).resolve().parents[2]
def main():
    out=ROOT/'docs/patience-stage2';trace=json.loads((out/'trace.json').read_text())
    pygame.display.init();pygame.font.init()
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.set_mode((1440,900),pygame.OPENGL|pygame.DOUBLEBUF|pygame.HIDDEN)
    renderer=Renderer(1440,900);renderer.materials_enabled=True
    resources=Resources(renderer);camera=GameCamera();ui=UI(renderer,1440,900)
    with tempfile.TemporaryDirectory() as tmp:
        session=Session(SaveStore(Path(tmp)/'save.json'));session.create_character('ForestQA');session.start()
        session.progress.stage_index=1;session.load_stage();w=session.world;p=w.player
        visual=StageVisual(resources,w);cursor=0;checks=[]
        for name,tick in trace['captures']:
            for command in trace['inputs'][cursor:tick]:
                p.set_crouch_held(command.get('crouch',False))
                if command.get('grab'):w.grab_rope()
                p.set_jump_held(command.get('jump',False));w.update(1/120,command.get('move',(0,0)),command.get('climb',0))
                if command.get('interact'):w.activate_goal('E')
            cursor=tick;session.progress.elapsed=w.time
            camera.target[:]=p.pos+(0,.9,0);camera.yaw=.2 if name=='three-ropes' else .45;camera.pitch=.35;camera.dist=8.5 if name=='three-ropes' else 6.8
            drawn=visual.sync(1/60,session.profile)
            from .tree_visibility import update_tree_visibility
            update_tree_visibility(visual.view_trees,camera.eye,p.pos+(0,.9,0))
            renderer.render(drawn,camera.view(),camera.proj(1440/900),camera.eye,p.pos)
            ui.projection=(camera.view(),camera.proj(1440/900));ui.draw(session,w,60,False)
            pixels=glReadPixels(0,0,1440,900,GL_RGB,GL_UNSIGNED_BYTE)
            pygame.image.save(pygame.image.frombytes(pixels,(1440,900),'RGB',True),str(out/f'python-{name}.png'))
            pygame.display.flip();checks.append(dict(name=name,tick=tick,pos=p.pos.tolist(),hits=p.hit_count,completed=w.completed))
        assert session.interact()
        session.update(1/120)
        balance=session.profile['meso']
        session.interact();session.update(1/120)
        assert session.profile['meso']==balance
        assert session.progress.screen.value=='results'
        ui.draw(session,w,60,False)
        pixels=glReadPixels(0,0,1440,900,GL_RGB,GL_UNSIGNED_BYTE)
        pygame.image.save(pygame.image.frombytes(pixels,(1440,900),'RGB',True),str(out/'python-results.png'))
        checks.append(dict(screen='results',reward=session.progress.reward,balance=balance))
        from .world import StageWorld
        from .stages import STAGES
        w=StageWorld(STAGES[1]);p=w.player;session.world=w
        from .progress import Screen
        session.progress.screen=Screen.PLAYING
        h=w.stage.hazards[1]
        p.pos[:]=(h.base[0]+h.size[0]/2,next(b for b in w.stage.boxes if b.name=='Crouch corridor').hi[1],h.base[2]);p.body_height=.7;p.grounded=True;w.time=h.warning+h.extending-h.phase+.01+h.period
        visual=StageVisual(resources,w);camera.target[:]=p.pos+(0,.9,0);camera.yaw=.45;camera.pitch=.35;camera.dist=6.8
        drawn=visual.sync(0,session.profile)
        renderer.render(drawn,camera.view(),camera.proj(1440/900),camera.eye,p.pos)
        ui.projection=(camera.view(),camera.proj(1440/900));ui.draw(session,w,60,False)
        pixels=glReadPixels(0,0,1440,900,GL_RGB,GL_UNSIGNED_BYTE)
        pygame.image.save(pygame.image.frombytes(pixels,(1440,900),'RGB',True),str(out/'python-crouch-spear.png'))
        p.damage((2,5.3,-1.8));p.invulnerability_left=1.45
        assert not visual.player.sync(p,0,session.profile)
        p.invulnerability_left=1.35
        assert visual.player.sync(p,0,session.profile)
        checks.append(dict(crouch_spear_rendered=True,blink=True))
        (out/'opengl-report.json').write_text(json.dumps(checks,indent=2),encoding='utf8');print(checks)
    pygame.quit()
if __name__=='__main__':main()
