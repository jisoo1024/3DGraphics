"""Forest asset kit on the existing glTF loader, renderer and instance API.

Rigid-part animation is evaluated from JSON in game Y-up coordinates.
Attack timing and trap timings belong to callers; metadata never fires attacks.
"""
import json
import math
from pathlib import Path

import numpy as np

import gltf
from camera import translate
from scene import Instance, ROOT


PATHS={'Fallen_Log':'background/fallen_log','Rope_Segment':'interactables/rope_segment','Banana':'obstacles/banana',
       'Spear':'obstacles/spear','Fixed_Spike':'obstacles/fixed_spike','Root_Thorn':'obstacles/root_thorn',
       'Lupin':'characters/lupin','Player':'characters/player',
       'Portal':'interactables/portal','Goal_Flowers':'interactables/goal_flowers'}


def quat_xyz(angles):
    x,y,z=np.asarray(angles)/2
    cx,cy,cz=math.cos(x),math.cos(y),math.cos(z)
    sx,sy,sz=math.sin(x),math.sin(y),math.sin(z)
    return np.array([sx*cy*cz-cx*sy*sz,cx*sy*cz+sx*cy*sz,
                     cx*cy*sz-sx*sy*cz,cx*cy*cz+sx*sy*sz])


class ForestInstance(Instance):
    def __init__(self,model,metadata,pos=(0,0,0),heading=0):
        super().__init__(model,pos,rot_y_deg=heading)
        self.metadata=metadata
        self.state=None
        self.state_time=0.0
        self.fit=np.ones(3)
        self._animated_bounds=None
        if metadata.get('animation_states'):self.play('Idle')

    def matrix(self):
        return super().matrix() @ np.diag([*self.fit,1])

    def play(self,state,restart=True):
        if state not in self.metadata.get('animation_states',{}):raise ValueError(state)
        if restart or state!=self.state:self.state_time=0.0
        self.state=state

    def update(self,dt):
        if not np.isfinite(dt) or dt<0:raise ValueError('dt must be finite and nonnegative')
        if self.state is None:return []
        clip=self.metadata['animation_states'][self.state]
        old=self.state_time;self.state_time+=dt
        # Events fire once per crossing, including when a frame spans an event.
        events=[dict(event) for event in clip.get('events',[]) if old<event['time']<=self.state_time]
        if not clip['loop']:self.state_time=min(self.state_time,clip['duration'])
        return events

    @property
    def finished(self):
        if self.state is None:return True
        clip=self.metadata['animation_states'][self.state]
        return not clip['loop'] and self.state_time>=clip['duration']

    def node_world(self):
        if self.state is None:return self._static_world
        cache_key=(self.state,self.state_time)
        if cache_key==getattr(self,'_pose_cache_key',None):return self._pose_cache
        clip=self.metadata['animation_states'][self.state]
        t=self.state_time%clip['duration'] if clip['loop'] else min(self.state_time,clip['duration'])
        keys=clip['keys'];a,b=keys[0],keys[-1]
        for k in range(len(keys)-1):
            if keys[k]['time']<=t<=keys[k+1]['time']:
                a,b=keys[k],keys[k+1];break
        f=np.clip((t-a['time'])/max(b['time']-a['time'],1e-9),0,1)
        pose=self.model.rest_pose()
        for i,node in enumerate(self.model.nodes):
            name=node['name']
            ra=np.asarray(a['rotation'].get(name,[0,0,0]))
            rb=np.asarray(b['rotation'].get(name,[0,0,0]))
            if name in self.metadata.get('joint_positions',{}):pose[i][1]=quat_xyz(ra+(rb-ra)*f)
            ta=np.asarray(a.get('translation',{}).get(name,[0,0,0]))
            tb=np.asarray(b.get('translation',{}).get(name,[0,0,0]))
            pose[i][0]+=ta+(tb-ta)*f
        world=self.model.world_matrices(pose)
        self._animated_bounds=None
        if clip.get('grounded'):
            low,high=self._bounds_for_pose(world)
            # Rotating the rigid feet can dip their soles below the origin.
            # Anchor the actual mesh to Y=0 without moving the controller feet.
            for matrix in world:matrix[1,3]-=low[1]
            high[1]-=low[1];low[1]=0
            self._animated_bounds=(low,high)
        self._pose_cache_key=cache_key;self._pose_cache=world
        return world

    def _bounds_for_pose(self,world):
        points=[]
        for i,node in enumerate(self.model.nodes):
            if node.get('mesh') is None:continue
            for primitive in self.model.meshes[node['mesh']]:
                vertices=primitive.position
                points.append(vertices@world[i][:3,:3].T+world[i][:3,3])
        points=np.concatenate(points)
        return points.min(0),points.max(0)

    def animated_bounds(self):
        world=self.node_world()
        if self._animated_bounds is None:self._animated_bounds=self._bounds_for_pose(world)
        return self._animated_bounds

    def attachment(self,name):
        attachment=self.metadata['attachment_points'][name]
        index=next(i for i,n in enumerate(self.model.nodes) if n['name']==attachment['node'])
        p=np.r_[attachment['local_position'],1.0]
        return (self.matrix()@self.node_world()[index]@p)[:3]

    def collider(self):
        lo,hi=self.metadata['collider_min'],self.metadata['collider_max']
        corners=np.array([[x,y,z,1] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])
        points=(corners@self.matrix().T)[:,:3]
        return points.min(0),points.max(0)


class ForestAssets:
    def __init__(self,renderer,assets_root=None):
        self.renderer=renderer
        self.root=Path(assets_root) if assets_root else Path(ROOT)/'assets'
        self.models={};self.metadata={}

    def instance(self,name,pos=(0,0,0),heading=0):
        if name not in PATHS:raise ValueError(name)
        if name not in self.models:
            stem=self.root/'models'/PATHS[name]
            data=json.loads(stem.with_suffix('.json').read_text(encoding='utf-8'))
            model=gltf.Model(str(stem.with_suffix('.glb')))
            self.renderer.upload(model)
            self.models[name]=model;self.metadata[name]=data
        return ForestInstance(self.models[name],self.metadata[name],pos,heading)

    def rope(self,bottom,segments):
        if not isinstance(segments,int) or segments<1:raise ValueError('segments must be a positive integer')
        first=self.instance('Rope_Segment',bottom)
        step=np.asarray(first.metadata['repeat_offset'])
        return [first]+[self.instance('Rope_Segment',np.asarray(bottom)+step*i) for i in range(1,segments)]


class SpearTrap:
    """One shared Spear mesh aligned in four directions, with exposed-only hitbox.

    Fully retracted spear is omitted from drawing. During travel place its base
    inside an opaque platform/host: no imaginary housing is generated.
    """
    DIRECTIONS={'Up':(0,1,0),'Down':(0,-1,0),'Left':(-1,0,0),'Right':(1,0,0)}

    def __init__(self,kit,pos,direction,settings):
        self.instance=kit.instance('Spear',pos)
        self.pos=np.asarray(pos,dtype=float);self.direction=np.asarray(self.DIRECTIONS[direction],dtype=float)
        self.settings=dict(settings);self.time=float(settings.get('phase_offset',0))
        self.length=self.instance.metadata['length']
        self.extension=self.instance.metadata['max_extension']
        self.rotation=np.eye(4)
        if direction=='Down':self.rotation[:3,:3]=np.diag([-1,-1,1])
        elif direction in ('Left','Right'):
            sign=1 if direction=='Left' else -1
            self.rotation[:3,:3]=[[0,-sign,0],[sign,0,0],[0,0,1]]
        cycle=sum(self.settings[k] for k in ('extend_duration','hold_duration','retract_duration'))
        if min(self.settings[k] for k in ('extend_duration','hold_duration','retract_duration'))<=0 or settings['attack_interval']<cycle:
            raise ValueError('Invalid trap timing')
        self.instance.matrix=self.matrix

    @property
    def phase(self):
        t=self.time%self.settings['attack_interval']
        e,h,r=(self.settings[k] for k in ('extend_duration','hold_duration','retract_duration'))
        if t<e:return 'Extending',t/e
        if t<e+h:return 'Extended',1.0
        if t<e+h+r:return 'Retracting',1-(t-e-h)/r
        return 'Retracted',0.0

    def matrix(self):
        return translate(*(self.pos+self.direction*(self.phase[1]*self.extension-self.length)))@self.rotation

    def update(self,dt):
        if not np.isfinite(dt) or dt<0:raise ValueError('dt must be finite and nonnegative')
        self.time+=dt

    def hitbox(self):
        if self.phase[1]<=1e-8:return None
        lo,hi=self.instance.collider()
        axis=int(np.argmax(np.abs(self.direction)))
        if self.direction[axis]>0:lo[axis]=max(lo[axis],self.pos[axis])
        else:hi[axis]=min(hi[axis],self.pos[axis])
        return lo,hi

    def drawn(self):
        return [self.instance] if self.phase[1]>1e-8 else []
