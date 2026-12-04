"""Input-only stage-two demo controller; all moves use the live physics planner."""
import numpy as np

def controls(pilot,world):
    p=world.player;s=p.settings;stage=world.stage
    if not hasattr(pilot,'patience_index') or pilot.patience_world is not world:
        pilot.patience_world=world;pilot.patience_index=1;pilot.patience_plan=[]
        pilot.patience_air=False;pilot.patience_boost=-1;pilot.patience_grab=False
    out=dict(move=np.zeros(2),jump=False,climb=0,grab=False)
    if world.time==0:return out
    if p.grounded and abs(p.pos[1])<.01:
        pilot.patience_index=1
        if np.linalg.norm((p.pos-np.array(stage.spawn))[[0,2]])>(.45 if type(pilot).__name__=='KeyboardPilot' and pilot.step_ticks<4 else .1):
            return dict(out,move=(np.array(stage.spawn)-p.pos)[[0,2]]*3/s.move_speed)
    if world.at_goal():world.activate_goal('E');return out
    if pilot.patience_plan:
        move,jump=pilot.patience_plan.pop(0);return dict(out,move=move,jump=jump)
    if pilot.patience_air:
        if not p.grounded:return out
        pilot.patience_air=False
    i=pilot.patience_index
    if i>=len(stage.route):return out
    target=np.array(stage.route[i])
    if (p.grounded and abs(p.pos[1]-target[1])<.01 and any(
        all(b.lo[a]-1e-6<=target[a]<=b.hi[a]+1e-6 for a in (0,2)) for b in p.supports())):
        pilot.visited.append(i);pilot.patience_index+=1;return out
    ri=dict(stage.rope_landings).get(i)
    if ri is not None:
        r=stage.ropes[ri]
        if p.rope:
            if p.pos[1]<r.top-.01:return dict(out,climb=1)
            pilot.patience_air=True
            return dict(out,jump=True,move=np.array((np.sign(target[0]-p.pos[0]),0)))
        delta=np.array((r.x-p.pos[0],r.z-p.pos[2]))
        if np.linalg.norm(delta)<=world.settings.rope_reach and r.bottom-.2<=p.pos[1]<=r.top+.2:
            pilot.patience_grab=not pilot.patience_grab
            return dict(out,grab=pilot.patience_grab)
        return dict(out,move=np.sign(delta),jump=p.grounded)
    gate=next((g for g in stage.boosts if g.landing_index==i),None)
    if gate:
        h=stage.hazards[gate.spike_index];delta=(target-np.array(h.base))[[0,2]];unit=delta/np.linalg.norm(delta)
        if p.grounded:
            start=np.array(h.base)[[0,2]]-unit*.72;delta=start-p.pos[[0,2]]
            if pilot.patience_boost!=i:
                tolerance=.16 if type(pilot).__name__=='KeyboardPilot' else .06
                if np.linalg.norm(delta)>tolerance:return dict(out,move=delta*4/s.move_speed)
                if p.invulnerability_left>0:return out
                pilot.patience_boost=i
            approach=max(0,np.dot(p.velocity[[0,2]],unit));dt=s.fixed_dt*pilot.step_ticks
            threshold=max(h.size[0],h.size[2])/2+s.half_width+approach*dt+.5*s.ground_acceleration*dt**2+.015
            return dict(out,move=unit,jump=np.linalg.norm((p.pos-np.array(h.base))[[0,2]])<threshold)
        return dict(out,move=(target-p.pos)[[0,2]]*2/s.move_speed)
    if not p.grounded:
        if p.pos[1]<.01:pilot.patience_index=1
        return out
    danger=next((h for h in stage.hazards if not h.permanent and np.linalg.norm((target-np.array(h.base))[[0,2]])<.8),None)
    if danger and (world.time+danger.phase)%danger.period<danger.warning+danger.extending+danger.holding+danger.retracting+.1:return out
    next_gate=next((g for g in stage.boosts if g.takeoff_index==i),None)
    if next_gate:
        h=stage.hazards[next_gate.spike_index];direction=np.array(h.launch_direction)[[0,2]]
        target[[0,2]]=np.array(h.base)[[0,2]]-direction/np.linalg.norm(direction)*.72
    pilot.patience_plan=pilot.plan_jump(world,target)
    if not pilot.patience_plan:return out
    pilot.patience_air=True
    move,jump=pilot.patience_plan.pop(0)
    return dict(out,move=move,jump=jump)
