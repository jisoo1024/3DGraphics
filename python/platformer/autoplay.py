"""Input-only pilot: edge takeoffs, air braking and obstacle timing waits.

Never changes player position, velocity, support, immunity or obstacle state.
"""
import math
import numpy as np
from .traversal import special_controls


class CoursePilot:
    ground_tolerance=.035
    def __init__(self):
        self.world=None;self.index=0;self.jumping=False;self.visited=[];self.plan=[];self.climb=0

    def support(self,world):
        p=world.player
        boxes=[b for b in world.stage.boxes if abs(b.hi[1]-p.pos[1])<1e-5
               and all(p.pos[a]+p.settings.half_width>b.lo[a] and p.pos[a]-p.settings.half_width<b.hi[a] for a in (0,2))]
        return min(boxes,key=lambda b:np.linalg.norm(((np.array(b.lo)+b.hi)/2-p.pos)[[0,2]])) if boxes else None

    def air_controls(self,p,target):
        s=p.settings
        disc=max(0,p.velocity[1]**2+2*s.gravity*(p.pos[1]-target[1]))
        remaining=max(.04,(p.velocity[1]+math.sqrt(disc))/s.gravity)
        delta=target[[0,2]]-p.pos[[0,2]]
        desired=delta/max(.07,remaining-.035)
        if np.linalg.norm(delta)<.07:desired=delta*6
        return desired/s.move_speed

    def controls(self,world):
        if world is not self.world:
            self.world=world;self.index=0;self.jumping=False;self.visited=[];self.plan=[]
            self.last_control_time=world.time-world.player.settings.fixed_dt
            self.respawns=None
        p=world.player;route=world.stage.route
        if world.at_goal():
            world.activate_goal('SHIFT' if world.stage.goal.name == 'Portal' else 'E')
            return np.zeros(2)
        previous=getattr(self,'last_control_time',world.time-p.settings.fixed_dt)
        self.step_ticks=max(1,round((world.time-previous)/p.settings.fixed_dt))
        self.last_control_time=world.time
        self.climb=0
        if world.stage.sections:
            from .patience_pilot import controls
            command=controls(self,world)
            self.climb=command['climb']
            if command['grab']:world.grab_rope()
            p.set_jump_held(command['jump'])
            return command['move']
        special=special_controls(self,world)
        if special is not None:
            self.climb=special['climb']
            if special['grab']:world.grab_rope()
            p.set_jump_held(special['jump'])
            return special['move']
        if self.plan:
            move,jump=self.plan.pop(0)
            p.set_jump_held(jump)
            if jump:self.jumping=True
            return move
        if self.jumping:
            if p.grounded:
                p.set_jump_held(False);self.jumping=False
                support=self.support(world)
                target=np.array(route[self.index])
                on_target=(support is not None and abs(support.hi[1]-target[1])<.05
                           and all(support.lo[a]-.01<=target[a]<=support.hi[a]+.01 for a in (0,2)))
                if on_target:
                    self.visited.append(self.index);self.index+=1
                else:self.index=next((i for i,t in enumerate(route) if t[1]>p.pos[1]+.15),1)
            else:return self.air_controls(p,np.array(route[self.index]))
        if p.grounded and world.stage.rejoin_indices and len(route)>max(world.stage.rejoin_indices):
            support=self.support(world)
            for ledge,index in zip(world.stage.recoveries,world.stage.rejoin_indices):
                if support is not None and support.name==ledge.name:self.index=index
        if self.index>=len(route):
            target=(np.array(world.stage.goal.lo)+world.stage.goal.hi)/2
            return (target[[0,2]]-p.pos[[0,2]])*5/p.settings.move_speed
        if self.index==0:
            approach=np.array(route[0])[[0,2]]
            if p.grounded and route[0][1]==0 and p.pos[2]<.8:
                approach=np.array((1.1,1.2)) if p.pos[0]>.85 else np.array((1.1,p.pos[2]))
            delta=approach-p.pos[[0,2]]
            if np.linalg.norm(delta)<max(.04,self.ground_tolerance) and p.grounded:
                self.index=1
                return np.zeros(2)
            else:return delta*5/p.settings.move_speed
        target=np.array(route[self.index])
        gate=next((g for g in world.stage.boosts if g.takeoff_index==self.index
                   and world.stage.hazards[g.spike_index].permanent),None)
        if gate is not None:
            hazard=world.stage.hazards[gate.spike_index]
            direction=np.asarray(hazard.launch_direction)[[0,2]]
            target[[0,2]]=np.asarray(hazard.base)[[0,2]]-direction/np.linalg.norm(direction)*.72
        if not p.grounded:
            self.jumping=True
            return self.air_controls(p,target)
        if p.knockback_left>p.EPS:return np.zeros(2)
        box=self.support(world)
        if box is None:return np.zeros(2)
        if box.name=='Forest floor' and route[0][1]==0 and self.index>1:
            self.index=0
            return np.zeros(2)
        self.plan=self.plan_jump(world,target)
        if not self.plan:return np.zeros(2)
        move,jump=self.plan.pop(0);p.set_jump_held(jump)
        if jump:self.jumping=True
        return move

    def plan_jump(self,world,target):
        from .controller import PlatformerController
        p=world.player;s=p.settings
        direction=target[[0,2]]-p.pos[[0,2]]
        direction/=max(.001,np.linalg.norm(direction))
        nearby=tuple(b for b in p.boxes if all(b.hi[a]>=min(p.pos[a],target[a])-2
                     and b.lo[a]<=max(p.pos[a],target[a])+2 for a in (0,2)))
        q=PlatformerController(nearby,p.spawn,s)
        best=[];score=float('inf')
        root_landing=any(h.permanent and not getattr(h,'contact_boost',False) and np.linalg.norm((np.asarray(h.base)-target)[[0,2]])<.8
                         for h in world.stage.hazards)
        for speed in (.25,.4,.55,.7,.85,1):
            move=direction*speed
            for run in range(0,max(2,45//self.step_ticks),max(1,2//self.step_ticks)):
                # Isolated prediction only. The live player receives inputs.
                q.pos[:]=p.pos;q.velocity[:]=p.velocity;q.grounded=p.grounded
                q._jump_down=False;q._jump_pending=False;q.body_height=p.body_height
                q.drop_platform=None;q.knockback_left=0;q.events=[]
                commands=[];error=np.zeros(2)
                def advance(jump=False):
                    nonlocal error
                    command=move
                    if isinstance(self,KeyboardPilot):
                        error+=move
                        index=min(range(9),key=lambda i:np.linalg.norm(error-self.normalized[i]))
                        command=self.commands[index];error-=self.normalized[index]
                    commands.append((command.copy(),jump))
                    q.set_jump_held(jump)
                    normalized=command/max(1,np.linalg.norm(command))
                    for _ in range(self.step_ticks):q._step(s.fixed_dt,normalized)
                valid=True
                for _ in range(run):
                    advance()
                    if not q.grounded:valid=False;break
                if not valid:continue
                advance(True);ticks=1
                while not q.grounded and ticks<150 and q.pos[1]>target[1]-1.5:
                    advance();ticks+=1
                if not q.grounded or abs(q.pos[1]-target[1])>.01:continue
                margin=s.half_width if root_landing else 0
                if not any(all(b.lo[a]-margin<=target[a]<=b.hi[a]+margin for a in (0,2)) for b in q.supports()):continue
                error=np.linalg.norm(q.pos[[0,2]]-target[[0,2]])
                if error>.48:continue
                if root_landing and any(h.permanent and h.hits(q.pos,q.pos,
                        (2*s.half_width+.14,q.body_height,2*s.half_width+.14),0,s.fixed_dt)
                        for h in world.stage.hazards):continue
                flight=(run+ticks)*s.fixed_dt*self.step_ticks
                if any(not h.permanent and np.linalg.norm((np.array(h.base)-target)[[0,2]])<.8
                       and any(h.state(world.time+flight+dt)[0]!='safe' for dt in (-.08,0,.25))
                       for h in world.stage.hazards):continue
                value=error+run*.001
                if value<score:
                    score=value;best=commands
        return best



class KeyboardPilot(CoursePilot):
    """WASD press/release verification: every returned component is -1, 0 or 1.

    Pulse-density tapping approximates slower movement. The controller still
    performs all acceleration, momentum retention and diagonal normalization.
    """
    ground_tolerance=.08

    def __init__(self):
        super().__init__();self.error=np.zeros(2)
        self.commands=[np.array((x,z),float) for x in (-1,0,1) for z in (-1,0,1)]
        self.normalized=[c/max(1,np.linalg.norm(c)) for c in self.commands]

    def controls(self,world):
        if world is not self.world:self.error[:]=0
        raw=super().controls(world)
        if all(v in (-1,0,1) for v in raw):return raw
        raw=raw/max(1,np.linalg.norm(raw))
        self.error+=raw
        index=min(range(9),key=lambda i:np.linalg.norm(self.error-self.normalized[i]))
        self.error-=self.normalized[index]
        return self.commands[index].copy()
