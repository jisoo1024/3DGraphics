"""Input-only traversal controls shared by course verification and the demo pilot."""
import numpy as np
from .config import DEFAULTS
from .controller import vertical_step


def special_controls(pilot,world):
    p=world.player;stage=world.stage;s=p.settings
    out=dict(move=np.zeros(2),jump=False,climb=0,grab=False)
    def distance(target):return np.linalg.norm((p.pos-np.asarray(target))[[0,2]])
    def move_to(target):return (np.asarray(target)-p.pos)[[0,2]]*5/s.move_speed
    def air(target):
        y=p.pos[1];v=p.velocity[1];time=0
        while True:
            dy,v=vertical_step(v,s.fixed_dt,s);y+=dy;time+=s.fixed_dt
            if (v<=0 and y<=target[1]) or time>=2:break
        return (np.asarray(target)-p.pos)[[0,2]]/max(.05,time)/s.move_speed
    if getattr(pilot,'respawns',None)!=p.respawn_count:
        if getattr(pilot,'respawns',None) is not None:
            pilot.plan=[];pilot.jumping=False
            pilot.index=0
        pilot.respawns=p.respawn_count
    for gate in stage.boosts:
        if gate.landing_index>=len(stage.route) or gate.spike_index>=len(stage.hazards):continue
        hazard=stage.hazards[gate.spike_index]
        if abs(p.velocity[1]-s.spike_vertical_speed)<1e-6 and distance(hazard.base)<1.1:
            pilot.index=gate.landing_index;pilot.plan=[];pilot.jumping=False
        if pilot.index!=gate.landing_index:continue
        target=stage.route[gate.landing_index]
        if p.grounded and abs(p.pos[1]-target[1])<.01:
            pilot.visited.append(pilot.index);pilot.index+=1;pilot.jumping=False
            return None
        return dict(out,move=move_to(hazard.base) if p.grounded else air(target))
    if stage.rope_route_start<0 or pilot.index<stage.rope_route_start:return None
    pilot.plan=[];pilot.jumping=False;index=pilot.index-stage.rope_route_start;ropes=stage.ropes
    if index<len(ropes) and p.rope is ropes[index] and p.pos[1]>=p.rope.top-.015:
        pilot.visited.append(pilot.index);pilot.index+=1;index+=1
    if p.rope is not None:
        current=ropes.index(p.rope)
        safe=all(i>=len(stage.monkeys) or 1.25<=world.monkey_clocks[i]<stage.monkeys[i].interval-1
                 for i in (current,min(current+1,len(ropes)-1)))
        if not safe:
            y=p.rope.top-1.1
            return dict(out,climb=-1 if p.pos[1]>y+.025 else 1 if p.pos[1]<y-.025 else 0)
        if p.pos[1]<p.rope.top-.015:return dict(out,climb=1)
        return dict(out,move=np.array((1.,0.)),jump=True)
    if p.grounded and index>0 and p.pos[1]<ropes[index-1].top-.1:
        pilot.index=stage.rope_route_start;index=0
    if index>=len(ropes):return dict(out,move=np.array((1.,0.)))
    r=ropes[index];target=(r.x,0,r.z)
    grab=distance(target)<=DEFAULTS.rope_reach and r.bottom-.2<=p.pos[1]<=r.top+.2
    return dict(out,move=np.zeros(2) if grab else move_to(target),grab=grab)
