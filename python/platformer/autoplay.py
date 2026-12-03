"""Input-only pilot: edge takeoffs, air braking and obstacle timing waits.

Never changes player position, velocity, support, immunity or obstacle state.
"""
import math
import numpy as np


class CoursePilot:
    ground_tolerance=.035
    def __init__(self):
        self.world=None;self.index=0;self.jumping=False;self.visited=[]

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
            self.world=world;self.index=0;self.jumping=False;self.visited=[]
        p=world.player;route=world.stage.route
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
            if np.linalg.norm(delta)<max(.04,self.ground_tolerance) and p.grounded:self.index=1
            else:return delta*5/p.settings.move_speed
        target=np.array(route[self.index])
        if not p.grounded:
            # A spike can launch us while waiting, without a jump button press.
            self.jumping=True
            return self.air_controls(p,target)
        if p.knockback_left>p.EPS:return np.zeros(2)
        box=self.support(world)
        if box is None:return np.zeros(2)
        if box.name=='Forest floor' and route[0][1]==0 and self.index>1:
            self.index=0
            return np.zeros(2)
        center=(np.array(box.lo)+box.hi)/2
        direction=target[[0,2]]-center[[0,2]];length=np.linalg.norm(direction)
        takeoff=center[[0,2]].copy()
        if (length>2.7 or box.name.startswith('Recovery')) and box.name!='Forest floor':
            direction/=length;half=(np.array(box.hi)-box.lo)[[0,2]]/2
            takeoff+=direction*min((half+p.settings.half_width-.10)/np.maximum(abs(direction),1e-6))
        elif box.name=='Forest floor':
            takeoff=np.array(route[0])[[0,2]]
            # Return around the first solid step after a floor landing.
            if p.pos[2]<.8:
                takeoff=np.array((1.1,1.2)) if p.pos[0]>.85 else np.array((1.1,p.pos[2]))
        delta=takeoff-p.pos[[0,2]]
        if np.linalg.norm(delta)>self.ground_tolerance:return delta*7/p.settings.move_speed
        s=p.settings;disc=s.jump_speed*s.jump_speed-2*s.gravity*(target[1]-p.pos[1])
        if disc<0:return np.zeros(2)
        flight=(s.jump_speed+math.sqrt(disc))/s.gravity
        for hazard in world.stage.hazards:
            if hasattr(hazard,'state') and np.linalg.norm((np.array(hazard.base)-target)[[0,2]])<.8:
                if any(hazard.state(world.time+flight+dt)[0]!='safe' for dt in (-.1,0,.25)):return np.zeros(2)
        p.set_jump_held(False);p.set_jump_held(True);self.jumping=True
        return self.air_controls(p,target)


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
        raw=super().controls(world);raw=raw/max(1,np.linalg.norm(raw))
        self.error+=raw
        index=min(range(9),key=lambda i:np.linalg.norm(self.error-self.normalized[i]))
        self.error-=self.normalized[index]
        return self.commands[index].copy()
