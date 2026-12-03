"""Save a route plan and actual GL previews reached exclusively by player inputs."""
import json
import sys
from dataclasses import replace
from pathlib import Path
import numpy as np
import pygame
from OpenGL.GL import glReadPixels,GL_RGB,GL_UNSIGNED_BYTE
from camera import look_at,perspective,ortho
from renderer import Renderer
from scene import ROOT
from .autoplay import KeyboardPilot
from .resources import Resources
from .save import defaults
from .stages import STAGES
from .visuals import StageVisual
from .world import StageWorld


def main():
    pygame.init();out=Path(ROOT)/'docs/course-routes-validation';out.mkdir(parents=True,exist_ok=True)
    font=pygame.font.Font(None,28);small=pygame.font.Font(None,22)
    sheet=pygame.Surface((1400,1500));sheet.fill('#182e2a')
    def xy(p):return (round(700+p[0]*22),round(760+(p[2]+3.4)*22))
    def label(text,pos,color='#e8eddb',f=font):sheet.blit(f.render(text,True,color),pos)
    label('WIDE FOREST / FOUR COMPASS ROUTES',(36,25));label('52 x 52 m  |  original move speed and jump',(36,59),f=small)
    stage=STAGES[0]
    for path,color in zip(stage.routes,('#b6cd8d','#8ecfcd','#9abfe0','#dfbd82')):
        for i,(a,b) in enumerate(zip(path,path[1:])):
            if i==6:
                for t in np.arange(0,1,.16):
                    p=np.array(a)*(1-t)+np.array(b)*t;q=np.array(a)*(1-t-.08)+np.array(b)*(t+.08)
                    pygame.draw.line(sheet,'#f0ba64',xy(p),xy(q),3)
            else:pygame.draw.line(sheet,color,xy(a),xy(b),3)
    for box in stage.boxes[1:]:
        p=xy(box.lo);q=xy(box.hi)
        rect=pygame.Rect(min(p[0],q[0]),min(p[1],q[1]),max(4,abs(p[0]-q[0])),max(4,abs(p[1]-q[1])))
        pygame.draw.rect(sheet,box.color,rect);pygame.draw.rect(sheet,'#e0dcc0',rect,1)
    for gap in stage.gaps:
        p=xy((np.array(gap.start)+gap.end)/2)
        horizontal=abs(gap.end[0]-gap.start[0])>abs(gap.end[2]-gap.start[2])
        label('2.4 m GAP',(p[0]-45,p[1]-36) if horizontal else (p[0]-55,p[1]-8),'#f0ba64',small)
    label('WEST',(290,810),'#b6cd8d');label('EAST',(1000,810),'#8ecfcd')
    label('NORTH',(745,480),'#9abfe0');label('SOUTH',(745,1060),'#dfbd82')
    label('HUB 2.55m',(750,700));label('UPPER MERGE 14.95m',(750,728),f=small)
    label('GOAL',(750,xy(stage.route[-1])[1]-10))
    label('START',(750,880));label('Solid lines: route  /  amber dashes: missing bridge',(36,1450),f=small)
    pygame.image.save(sheet,str(out/'route-plan.png'))
    if '--plan-only' in sys.argv:
        pygame.quit();return

    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.set_mode((1280,800),pygame.OPENGL|pygame.DOUBLEBUF|pygame.HIDDEN)
    try:
        renderer=Renderer(1280,800);renderer.materials_enabled=True;renderer.fog=np.array((.23,.34,.29))
        resources=Resources(renderer);report=[]
        def capture(name,drawn,eye,target,projection=None):
            eye=np.array(eye);target=np.array(target)
            renderer.render(drawn,look_at(eye,target),projection if projection is not None else perspective(55,1.6,.1,200),eye,target)
            pixels=glReadPixels(0,0,1280,800,GL_RGB,GL_UNSIGNED_BYTE)
            pygame.image.save(pygame.image.frombytes(pixels,(1280,800),'RGB',True),str(out/name));pygame.display.flip()
        for i,stage in enumerate(STAGES):
            for lane,path in enumerate(stage.routes):
                world=StageWorld(replace(stage,route=path,recoveries=(),rejoin_indices=()))
                visual=StageVisual(resources,world);pilot=KeyboardPilot()
                for _ in range(120*60):
                    world.update(1/120,pilot.controls(world),climb=pilot.climb);p=world.player
                    if p.grounded and abs(p.pos[1]-path[6][1])<1e-5 and np.linalg.norm((p.pos-path[6])[[0,2]])<1.3:break
                else:raise AssertionError('Could not reach bridge through inputs')
                drawn=visual.sync(0,defaults());gap=stage.gaps[lane]
                target=(np.array(gap.start)+gap.end)/2+(0,.2,0)
                direction=np.array(gap.end)-gap.start;direction/=np.linalg.norm(direction)
                eye=target-direction*7+np.array((-direction[2]*5,4,direction[0]*5))
                capture(f'python-stage{i+1}-{stage.route_names[lane]}-gap.png',drawn,eye,target)
                if lane==0:capture(f'python-stage{i+1}-gap.png',drawn,eye,target)
                report.append(dict(stage=stage.name,direction=stage.route_names[lane],reached_by_keyboard_inputs=True,
                                   time=world.time,position=p.pos.tolist(),respawns=p.respawn_count))
                if i==0 and lane==0:
                    capture('python-overview.png',drawn,(40,64,40),(0,6,-3.4),ortho(-44,44,-27.5,27.5,.1,200))
        (out/'python-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    finally:pygame.quit()


if __name__=='__main__':main()
