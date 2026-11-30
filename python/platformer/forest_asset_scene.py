"""Standalone forest asset gallery and timed animation/projectile/trap test.

From python/: .venv/Scripts/python -m platformer.forest_asset_scene --hidden
No main game stages, player controls, save files or damage rules are changed.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pygame
from OpenGL.GL import GL_RGB, GL_UNSIGNED_BYTE, glReadPixels

from camera import look_at, perspective
from renderer import Renderer
from scene import Instance, ROOT
from .forest_assets import ForestAssets, PATHS, SpearTrap
from .geometry import BoxModel
from .world import sweep_fraction


def run(args):
    output=Path(ROOT)/'docs/forest-assets-validation';output.mkdir(parents=True,exist_ok=True)
    settings=json.loads((Path(ROOT)/'assets/platformer/forest_assets_test.json').read_text())
    pygame.display.init()
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_CORE)
    flags=pygame.OPENGL|pygame.DOUBLEBUF|(pygame.HIDDEN if args.hidden else 0)
    pygame.display.set_mode((1440,900),flags)
    pygame.display.set_caption('Forest Assets - isolated validation scene')
    renderer=Renderer(1440,900);renderer.materials_enabled=True
    renderer.fog=np.array((.18,.26,.23));kit=ForestAssets(renderer)
    ground=BoxModel((16,.15,10),'#45644d');renderer.upload(ground)
    floor=Instance(ground,(0,-.1,0))
    def capture(name,drawn,eye,target):
        eye=np.asarray(eye,dtype=float);target=np.asarray(target,dtype=float)
        renderer.render(drawn,look_at(eye,target),perspective(42,1440/900,.01,100),eye,target)
        pixels=glReadPixels(0,0,1440,900,GL_RGB,GL_UNSIGNED_BYTE)
        pygame.image.save(pygame.image.frombytes(pixels,(1440,900),'RGB',True),str(output/(name+'.png')))
        pygame.display.flip()

    # Static gallery: back row and front row. No existing platform model is edited.
    positions={'Lupin':(-3,0,0),'Player':(-1,0,0),'Portal':(1,0,0),'Goal_Flowers':(3,0,0),
               'Rope_Segment':(-3,0,2),'Banana':(-1,.35,2),'Spear':(1,0,2),'Fixed_Spike':(3,0,2)}
    gallery=[kit.instance(name,pos) for name,pos in positions.items()]
    capture('gallery',[floor]+gallery,(6,5.5,10),(0,.8,1))
    capture('characters',[kit.instance('Lupin',(-.7,0,0)),kit.instance('Player',(.7,0,0))],(2,1.8,4),(0,.7,0))
    player_states=list(kit.instance('Player').metadata['animation_states'])
    players=[]
    for i,state in enumerate(player_states):
        instance=kit.instance('Player',((i-3)*1.4,0,0))
        instance.play(state);instance.update(instance.metadata['animation_states'][state]['duration']*.5)
        players.append(instance)
    capture('player_states',players,(1.5,3,12),(0,.8,0))
    lupin_states=list(kit.instance('Lupin').metadata['animation_states'])
    monkeys=[]
    for i,state in enumerate(lupin_states):
        instance=kit.instance('Lupin',((i-1.5)*1.7,0,0))
        instance.play(state);instance.update(instance.metadata['animation_states'][state]['duration']*.65)
        monkeys.append(instance)
    capture('lupin_states',monkeys,(2,2.6,8),(0,.6,0))

    # Four host blocks occlude the retracted portions; these are test primitives.
    host=BoxModel((2,2,.7),'#3e5b46');renderer.upload(host)
    traps=[];hosts=[]
    for i,direction in enumerate(SpearTrap.DIRECTIONS):
        x=(i-1.5)*3
        pos=np.array((x,1.8,0))
        cfg=dict(settings);cfg['phase_offset']=i*.2
        trap=SpearTrap(kit,pos,direction,cfg);traps.append(trap)
        hosts.append(Instance(host,pos-trap.direction))
    for label,time in [('extending',.175),('extended',.5),('retracting',1.05),('retracted',1.5)]:
        for trap in traps:trap.time=time
        capture('spears_'+label,hosts+[instance for trap in traps for instance in trap.drawn()],
                (6,6.5,14),(0,1.6,0))

    rope=kit.rope((-3.2,0,0),4)
    climber=kit.instance('Player',(-3.2,.4,.35),180);climber.play('Climb')
    lupin=kit.instance('Lupin',(-.8,0,0))
    target=kit.instance('Player',(1.5,0,2));target.play('Idle')
    portal=kit.instance('Portal',(3.4,0,-.5))
    flowers=kit.instance('Goal_Flowers',(2.1,0,-1))
    projectiles=[];spawns=[];hits=0;trap_states=set();clock=pygame.time.Clock()
    duration={name:clip['duration'] for name,clip in lupin.metadata['animation_states'].items()}
    idle=settings['attack_interval']-sum(duration[s] for s in ('Attack_Prepare','Attack_Throw','Attack_Recover'))
    running=True;frames=0;dt=1/60
    for frame in range(args.frames):
        for event in pygame.event.get():
            if event.type==pygame.QUIT or (event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE):running=False
        if not running:break
        t=frame*dt;cycle=(t+settings['phase_offset'])%settings['attack_interval']
        if cycle<idle:state='Idle'
        elif cycle<idle+duration['Attack_Prepare']:state='Attack_Prepare'
        elif cycle<idle+duration['Attack_Prepare']+duration['Attack_Throw']:state='Attack_Throw'
        else:state='Attack_Recover'
        lupin.play(state,restart=False)
        for event in lupin.update(dt):
            position=lupin.attachment(event['attachment'])
            delta=target.pos+(0,.7,0)-position
            flight=max(.2,np.linalg.norm(delta[[0,2]])/settings['projectile_speed'])
            velocity=delta/flight
            velocity[1]+=.5*settings['projectile_gravity']*flight
            projectile=kit.instance('Banana',position)
            projectiles.append([projectile,velocity,0])
            spawns.append({'frame':frame,'position':position.tolist(),'state':state})
        alive=[]
        for projectile,velocity,age in projectiles:
            previous=projectile.pos.copy()
            projectile.pos+=velocity*dt+np.array((0,-.5*settings['projectile_gravity']*dt**2,0))
            velocity[1]-=settings['projectile_gravity']*dt
            projectile.heading+=projectile.metadata['rotation_speed']*dt
            lo,hi=target.collider();radius=projectile.metadata['collider_radius']
            if sweep_fraction(previous,projectile.pos,lo-radius,hi+radius) is not None:
                hits+=1;target.play('Hit');continue
            if age<2:alive.append([projectile,velocity,age+dt])
        projectiles=alive
        target.update(dt);climber.update(dt);climber.pos[1]=.4+(t*.4)%2.4
        portal.scale=1+.025*np.sin(t*3)
        drawn=[floor]+rope+[climber,lupin,target,portal,flowers]+[p[0] for p in projectiles]
        if frame%60==0:
            capture('runtime_'+str(frame//60),drawn,(6,4.5,10),(0,1.1,.7))
        else:
            eye=np.array((6,4.5,10));target_at=np.array((0,1.1,.7))
            renderer.render(drawn,look_at(eye,target_at),perspective(42,1440/900,.01,100),eye,target_at)
            pygame.display.flip()
        for trap in traps:
            trap.update(dt);trap_states.add(trap.phase[0])
        frames+=1
        if not args.hidden:clock.tick(60)
    report={'frames':frames,'models_uploaded':len(kit.models),'projectile_spawns':spawns,
        'projectile_hits':hits,'spear_states_exercised':sorted(trap_states),
        'player_states_rendered':player_states,'lupin_states_rendered':lupin_states,
        'runtime_settings':settings,'main_game_logic_changed':False,
        'limitations':['No integrated gameplay damage, stage transition or flower quest was added.',
                       'Spears require opaque host geometry during retraction; no separate housing was visible in the reference.',
                       'GLB contains rigid node hierarchy; JSON animations are evaluated by ForestInstance, not embedded glTF clips.']}
    (output/'runtime.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'frames':frames,'models_uploaded':len(kit.models),'projectiles_spawned':len(spawns),
                      'projectile_hits':hits,'spear_states_exercised':sorted(trap_states)}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hidden',action='store_true')
    parser.add_argument('--frames',type=int,default=420)
    try:run(parser.parse_args())
    finally:pygame.quit()


if __name__=='__main__':main()
