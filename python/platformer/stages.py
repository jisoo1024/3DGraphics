"""Live branching forest courses. Edit route coordinates and obstacle timings here.

Y is height. level.py remains the legacy controller regression fixture.
"""
from dataclasses import dataclass, replace
import math
from .controller import StaticBox, MovementSettings
from .hazards import PulseSpike
from .tuning import TUNING

PLATFORM_RATIO=2.2
PLATFORM_BASE_WIDTH=TUNING.metres(TUNING.platform_width_h)
PLATFORM_BASE_DEPTH=PLATFORM_BASE_WIDTH
PLATFORM_WIDTH=PLATFORM_BASE_WIDTH*TUNING.platform_plan_scale
PLATFORM_DEPTH=PLATFORM_WIDTH
PLATFORM_THICKNESS=TUNING.metres(TUNING.platform_thickness_h)


@dataclass(frozen=True)
class Monkey:
    pos: tuple
    interval: float = 4.8
    speed: float = 4.2
    range: float = 7.5
    direction: tuple = (0, 0, 1)
    phase: float = 0
    aimed: bool = False

    def __post_init__(self):
        if (not math.isfinite(self.interval) or self.interval<=0 or not math.isfinite(self.speed)
                or self.speed<=0 or len(self.direction)!=3
                or not all(math.isfinite(v) for v in self.direction)
                or sum(v*v for v in self.direction)<1e-12 or not 0<=self.phase<self.interval):
            raise ValueError('Monkey needs a positive cycle/speed, finite direction and phase within cycle')


@dataclass(frozen=True)
class Rope:
    x: float
    z: float
    bottom: float
    top: float
    anchor_height: float | None = None


@dataclass(frozen=True)
class CourseTree:
    pos: tuple
    mid_count: int
    scale: float = 1
    zone: str = 'grove'


@dataclass(frozen=True)
class FallenLog:
    pos: tuple
    heading: float = 0
    length_scale: float = 1


@dataclass(frozen=True)
class RouteGap:
    name: str
    start: tuple
    end: tuple
    clear_span: float


@dataclass(frozen=True)
class Checkpoint:
    support: str
    pos: tuple


@dataclass(frozen=True)
class BoostGate:
    takeoff_index: int
    landing_index: int
    spike_index: int


@dataclass(frozen=True)
class CourseTuning:
    forward_jump_spacing: float = 2.1
    rope_count: int = 6
    rope_spacing: float = TUNING.metres(TUNING.rope_spacing_h)
    first_rope_climb: float = TUNING.metres(TUNING.first_rope_climb_h)
    rope_rise: float = TUNING.metres(TUNING.rope_rise_h)
    rope_overlap: float = .25
    rope_retry_depth: float = 2.0
    retry_drop: float = 2.5
    boost_rise: float = TUNING.metres(TUNING.boost_rise_h)
    monkey_interval: float = TUNING.monkey_interval
    banana_speed: float = TUNING.banana_speed


COURSE_TUNING=CourseTuning()


@dataclass(frozen=True)
class Stage:
    name: str
    spawn: tuple
    boxes: tuple
    goal: StaticBox
    route: tuple
    hazards: tuple = ()
    monkeys: tuple = ()
    spikes: tuple = ()
    ropes: tuple = ()
    precision: bool = False
    recoveries: tuple = ()
    rejoin_indices: tuple = ()
    kind: str = 'challenge'
    routes: tuple = ()
    gaps: tuple = ()
    route_names: tuple = ()
    rope_route_start: int = -1
    boosts: tuple = ()
    checkpoints: tuple = ()
    retry_drop: float = 2.5
    hints: tuple = ()
    interior_trees: tuple = ()
    fallen_logs: tuple = ()
    scenery_colliders: tuple = ()
    sections: tuple = ()
    shortcut: tuple = ()
    rope_landings: tuple = ()


def platform(name,pos,width=PLATFORM_BASE_WIDTH,depth=PLATFORM_BASE_WIDTH,color='#638b42'):
    x,y,z=pos
    return StaticBox(name,(x-width/2,y-PLATFORM_THICKNESS,z-depth/2),
                     (x+width/2,y,z+depth/2),color,drop_through=True)


def jump_metrics(start,target,settings=None,*,initial_speed=0.0,takeoff_distance=.30):
    """Unobstructed normal jump, full input along the target direction.

    Speeds are m/s, takeoff_distance is metres walked toward the edge. Default
    reach starts at rest; pass move_speed for a running takeoff. This estimate
    excludes walls/ceilings and must be backed by controller route tests.
    """
    s=settings or MovementSettings();rise=target[1]-start[1]
    disc=s.jump_speed*s.jump_speed-2*s.gravity*rise
    distance=math.hypot(target[0]-start[0],target[2]-start[2])
    if disc<0:
        return {'rise':rise,'flight_time':0,'reach':0,'distance':distance,
                'edge_to_overlap_margin':-math.inf}
    drop=s.jump_height-rise;fall_gravity=s.gravity*s.fall_gravity_multiplier
    cap_distance=s.max_fall_speed**2/(2*fall_gravity)
    descent=(math.sqrt(2*drop/fall_gravity) if drop<=cap_distance else
             s.max_fall_speed/fall_gravity+(drop-cap_distance)/s.max_fall_speed)
    flight=s.time_to_apex+descent
    speed=initial_speed;elapsed=reach=0.0
    while elapsed<flight-1e-12:
        dt=min(s.fixed_dt,flight-elapsed)
        acceleration=s.ground_acceleration if elapsed==0 else s.air_acceleration
        delta=s.move_speed-speed
        speed+=max(-acceleration*s.fixed_dt,min(acceleration*s.fixed_dt,delta))
        reach+=speed*dt;elapsed+=dt
    return {'rise':rise,'flight_time':flight,'reach':reach,'distance':distance,
            'edge_to_overlap_margin':reach+takeoff_distance+PLATFORM_WIDTH/2+s.half_width-distance}


# Four radial corridors leave the crossroads in compass directions and return
# to the same XZ hub at a higher level. Only the final two steps are shared.
# Bridge ends stay at indices 6/7; rotate their long axis with the corridor.
LEGACY_WEST_ROUTE=((0,0,1.2),(0,.65,0),(0,2.55,-3.4))+tuple(
    (x,y,round(z-3.4,4)) for x,y,z in (
    (-5.4,3.4,0),(-9,4.25,0),(-12.6,5.1,0),(-16.2,5.95,0),(-20.4,5.95,0),
    (-20.4,7.35,-5.2),(-17,8.3,-7.2),(-13.6,9.25,-9.2),(-10.2,10.2,-11.2),
    (-6.8,11.15,-11.2),(-3.4,12.1,-9.2),(0,13.05,-7.2),(0,14,-3.8))
    )+((0,14.95,-3.4),(0,16.35,-7.4))


# Normal links shrink in XZ; heights retain the first step's crouch clearance.
# One source feeds collision, visuals, goals, ropes and the web export.
COURSE_HORIZONTAL_SCALE = TUNING.branch_horizontal_scale
COURSE_VERTICAL_SCALE = TUNING.branch_vertical_scale

def retune_point(p):
    x,y,z=p
    return (round(x*COURSE_HORIZONTAL_SCALE,4),
            round(y if y<=.65 else .65+(y-.65)*COURSE_VERTICAL_SCALE,4),
            round(z*COURSE_HORIZONTAL_SCALE,4))

WEST_ROUTE=(LEGACY_WEST_ROUTE[0],)+tuple(retune_point(p) for p in LEGACY_WEST_ROUTE[1:])


def rotate_route(route,turn):
    cx,_,cz=route[2]
    def rotated(p):
        x,y,z=p;x-=cx;z-=cz
        x,z=((x,z),(-z,x),(-x,-z),(z,-x))[turn]
        return (round(x+cx,4),y,round(z+cz,4))
    return route[:3]+tuple(rotated(p) for p in route[3:16])+route[16:]


def route_direction(path):
    dx=path[3][0]-path[2][0];dz=path[3][2]-path[2][2]
    return ('east' if dx>0 else 'west') if abs(dx)>abs(dz) else ('south' if dz>0 else 'north')


EAST_ROUTE=rotate_route(WEST_ROUTE,2)
ROUTE_1=WEST_ROUTE
ROUTE_2=tuple((x,round(y*1.05,4),z) for x,y,z in EAST_ROUTE)


def make_stage(name,route,second=False):
    floor=StaticBox('Forest floor',(-26,-1,-29.4),(26,0,22.6),'#3e684c')
    routes=tuple(rotate_route(route,turn) for turn in (0,2,1,3))
    route_names=tuple(route_direction(path) for path in routes)
    platforms=[];seen=set()
    for lane,path in enumerate(routes):
        for i,pos in enumerate(path[1:-1],1):
            if pos in seen:continue
            seen.add(pos)
            bridge=i in (6,7)
            label=('Broken bridge '+str(lane)+' '+str(i)) if bridge else (
                'Crossroads' if i==2 else 'Confluence' if i==16 else str(i) if lane==0 else route_names[lane]+' '+str(i))
            along_x=abs(path[7][0]-path[6][0])>abs(path[7][2]-path[6][2])
            bridge_length=TUNING.metres(TUNING.bridge_length_h);bridge_width=TUNING.metres(TUNING.bridge_width_h)
            width=(bridge_length if along_x else bridge_width) if bridge else 2.0 if i in (2,16) else PLATFORM_BASE_WIDTH
            depth=(bridge_width if along_x else bridge_length) if bridge else 2.0 if i in (2,16) else PLATFORM_BASE_DEPTH
            platforms.append(platform(label,pos,width,depth,
                                      '#a47e51' if bridge else ('#638b42','#719c68','#7199ac','#ad9465')[lane]))
    main=tuple(platforms)
    summit=platform('Summit',route[-1],2.2,2.0,'#8eae59')
    side=1 if second else -1
    recovery_positions=((route[5][0],route[5][1]-.65,route[5][2]+1.25),
                        (route[8][0]+side*1.25,route[8][1]-.75,route[8][2]),
                        (route[13][0]+side*1.25,route[13][1]-.8,route[13][2]))
    recovery=tuple(platform('Recovery '+str(i+1),pos,1.15,.95,'#82a65b') for i,pos in enumerate(recovery_positions))
    x,y,z=route[-1]
    goal=StaticBox('Portal' if not second else 'Flowers',(x-.55,y,z-.45),(x+.55,y+1.5,z+.45))
    hazards=tuple(PulseSpike('예고 가시 '+str(i),(route[i][0],route[i][1],route[i][2]),
                              period=4.8+offset,phase=phase,model_role='Root_Thorn',permanent=True)
                  for i,offset,phase in ((4,0,1.8),(7,.4,.7),(10,.2,2.9))) if second else ()
    monkeys=(Monkey(retune_point((-22.6,8,-8.6)),interval=5.2,speed=3.7,phase=1.1,range=5.8),
             Monkey(retune_point((22.6,8,-8.6)),interval=5.8,speed=4,phase=2.4,range=5.8)) if second else ()
    ropes=(Rope(recovery_positions[0][0],recovery_positions[0][2],0,recovery_positions[0][1]),) if second else ()
    compass=dict(west='서쪽',east='동쪽',north='북쪽',south='남쪽')
    gaps=tuple(RouteGap(compass[direction]+' 끊어진 다리',path[6],path[7],round(math.hypot(path[7][0]-path[6][0],path[7][2]-path[6][2])-TUNING.metres(TUNING.bridge_length_h),4)) for direction,path in zip(route_names,routes))
    return Stage(name,(0,0,2),(floor,)+main+(summit,)+recovery,goal,route,
                 hazards=hazards,monkeys=monkeys,ropes=ropes,precision=True,recoveries=recovery,
                 rejoin_indices=(5,8,13),routes=routes,gaps=gaps,route_names=route_names)


BRANCH_STAGES=(make_stage('1 · 이슬 발끝 숲',ROUTE_1),make_stage('2 · 가시 박자 숲',ROUTE_2,True))


def rope_stage():
    stage=BRANCH_STAGES[0];t=COURSE_TUNING
    # Walk out of the lower grove before the rope forest begins. Each new step
    # is a regular forward jump; all four branches share this open approach.
    x,y,z=stage.route[-1]
    forward_offsets=tuple((0,-t.forward_jump_spacing*i) for i in range(1,7))
    approach=tuple((x+dx,round(y+.18*i,4),round(z+dz,4)) for i,(dx,dz) in enumerate(forward_offsets,1))
    approach_boxes=tuple(platform('Rope entry' if i==len(approach)-1 else 'Forward jump '+str(i+1),p,1.6,1.6)
                         for i,p in enumerate(approach))
    stage=replace(stage,boxes=tuple(replace(b,name='Forward launch') if b.name=='Summit' else b for b in stage.boxes)+approach_boxes,
                  route=stage.route+approach,routes=tuple(path+approach for path in stage.routes))
    x,y,z=stage.route[-1]
    ropes=tuple(Rope(x+i*t.rope_spacing,z+(0 if i==0 else .22 if i%2 else -.22),
                    y-t.rope_retry_depth if i==0 else y+t.first_rope_climb+(i-1)*t.rope_rise-t.rope_overlap,
                    y+t.first_rope_climb+i*t.rope_rise,
                    y+t.first_rope_climb+i*t.rope_rise+2.9) for i in range(t.rope_count))
    last=ropes[-1];finish=(last.x+t.rope_spacing,last.top,last.z)
    tail=tuple((r.x,r.top,r.z) for r in ropes)+(finish,)
    goal=StaticBox('Portal',(finish[0]-.55,finish[1],finish[2]-.45),(finish[0]+.55,finish[1]+1.5,finish[2]+.45))
    retry=platform('Rope retry deck',((x+last.x)/2,y-t.rope_retry_depth,z),last.x-x+2.4,2.2,'#668c74')
    boxes=stage.boxes
    boxes+=(retry,platform('Summit',finish,2.2,2.2,'#91b870'))
    # Offset the hand's lateral attachment so each stream stays in its own rope lane.
    monkeys=tuple(Monkey((r.x+(.3 if i%2==0 else -.3),r.top+(1.25 if i==0 else .7),z+(-3.4 if i%2==0 else 3.4)),
                         interval=t.monkey_interval+i*.35,speed=t.banana_speed,
                         direction=(0,0,1 if i%2==0 else -1),phase=.4+i*.63)
                  for i,r in enumerate(ropes))
    # Keep the lower jumps open: just two small trees, below most sightlines.
    trees=[];solids=[];logs=[]
    for path in stage.routes[::2]:
        cx=sum(p[0] for p in path[4:15])/11;cz=sum(p[2] for p in path[4:15])/11
        trees.append(CourseTree((round(cx,4),0,round(cz,4)),4,.5))
    grove=tuple(trees)
    # Each transfer hangs from a fallen trunk resting across two live trees.
    # The fastening sits above the highest possible jumping head position.
    for rope_index,r in enumerate(ropes):
        def clearance(heading,length_scale):
            ends=[(r.x+side*2.1*length_scale*math.sin(heading),r.z+side*2.1*length_scale*math.cos(heading)) for side in (-1,1)]
            distances=[]
            for tx,tz in ends:
                for path in stage.routes:
                    for a,b in zip(path,path[1:]):
                        dx,dz=b[0]-a[0],b[2]-a[2];length=dx*dx+dz*dz
                        u=max(0,min(1,((tx-a[0])*dx+(tz-a[2])*dz)/length)) if length else 0
                        distances.append(math.hypot(tx-a[0]-u*dx,tz-a[2]-u*dz))
                distances.extend(math.hypot(tx-q.x,tz-q.z) for q in ropes)
                distances.extend(math.hypot(tx-q.pos[0],tz-q.pos[2])-.4 for q in grove)
            return min(distances)
        def beam_clear(heading,length_scale):
            dx,dz=math.sin(heading),math.cos(heading);half=2.2*length_scale
            for point in tail[rope_index+1:]:
                if point[1]>r.anchor_height+.8 or point[1]+2.5<r.anchor_height:continue
                steps=math.ceil(half*2/.9)
                for j in range(steps):
                    a=-half+j*half*2/steps;b=-half+(j+1)*half*2/steps
                    ax,bx=r.x+a*dx,r.x+b*dx;az,bz=r.z+a*dz,r.z+b*dz
                    if (min(ax,bx)-.74<point[0]<max(ax,bx)+.74
                            and min(az,bz)-.74<point[2]<max(az,bz)+.74):return False
            return True
        candidates=[(i*math.pi/36,scale) for scale in (1,1.25,1.5,1.75,2,2.5,3,3.5,4) for i in range(36)]
        safe=[q for q in candidates if clearance(*q)>=1.25 and beam_clear(*q)]
        heading,length_scale=min(safe,key=lambda q:q[1]-.01*clearance(*q)) if safe else max(candidates,key=lambda q:clearance(*q))
        logs.append(FallenLog((r.x,r.anchor_height+.4,r.z),heading,length_scale))
        # Segment the oriented log collider rather than filling its large AABB.
        half=2.2*length_scale;steps=math.ceil(half*2/.9)
        for j in range(steps):
            a=-half+j*half*2/steps;b=-half+(j+1)*half*2/steps
            ax=r.x+a*math.sin(heading);az=r.z+a*math.cos(heading)
            bx=r.x+b*math.sin(heading);bz=r.z+b*math.cos(heading)
            solids.append(StaticBox('collision:fallen_log:'+str(rope_index)+':'+str(j),
                          (min(ax,bx)-.3,r.anchor_height+.1,min(az,bz)-.3),
                          (max(ax,bx)+.3,r.anchor_height+.7,max(az,bz)+.3)))
        for side in (-1,1):
            count=math.ceil((r.anchor_height+.7-.8*.55)/(1.5*.55))
            trees.append(CourseTree((r.x+side*2.1*length_scale*math.sin(heading),0,r.z+side*2.1*length_scale*math.cos(heading)),count,.55,'rope_support'))
    # Fill unused parts of the map, leaving the approach and landing corridors open.
    for i,(tx,tz) in enumerate(((-17,-18),(-16,-7),(-17,8),(16,-18),(17,-7),(17,9),
                                (-9,14),(5,15),(14,16),(-18,17),(-12,-24),(12,-24))):
        trees.append(CourseTree((tx,0,tz),7+i%4,.65+(i%3)*.1,'infill'))
    for i,tree in enumerate(trees):
        tx,ty,tz=tree.pos;s=tree.scale
        solids.append(StaticBox('collision:course_tree:'+str(i),
                      (tx-.55*s,ty,tz-.35*s),(tx+.55*s,ty+(.8+1.5*tree.mid_count)*s,tz+.35*s)))
    # Fire through an open lane to each rope, rather than into a support trunk.
    # Retain fixed straight shots and the existing speed and attack cadence.
    import numpy as np
    from .world import monkey_hand, sweep_fraction
    from .config import DEFAULTS
    aimed=[]
    for i,(base,r) in enumerate(zip(monkeys,ropes)):
        preferred=0 if i%2==0 else math.pi
        offsets=(0,)+tuple(side*step*math.pi/12 for step in range(1,13) for side in (1,-1))
        candidates=[]
        for distance in (3.4,2.8,4.2,1.8,1.3):
            for offset in offsets:
                angle=preferred+offset;direction=(math.sin(angle),0,math.cos(angle))
                probe=replace(base,pos=(0,base.pos[1],0),direction=direction)
                hand=monkey_hand(probe,np.asarray(probe.pos)+direction)
                pos=(r.x-direction[0]*distance-hand[0],base.pos[1],r.z-direction[2]*distance-hand[2])
                candidate=replace(base,pos=pos,direction=direction)
                source=monkey_hand(candidate,np.asarray(pos)+direction)
                target=np.array((r.x,source[1],r.z))
                # A longer-lived stream must not sweep across neighbouring
                # ropes' waiting positions; keep each attack in its own lane.
                crosses_neighbour=False
                for other in ropes:
                    if other is r:continue
                    px,pz=other.x-source[0],other.z-source[2]
                    along=px*direction[0]+pz*direction[2]
                    if along>=0 and abs(px*direction[2]-pz*direction[0])<.9:
                        crosses_neighbour=True;break
                if crosses_neighbour:continue
                if not any(sweep_fraction(source,target,np.array(b.lo)-DEFAULTS.banana_radius,
                                          np.array(b.hi)+DEFAULTS.banana_radius) is not None for b in (*boxes,*solids)):
                    candidates.append(candidate);break
            if candidates:break
        assert candidates, 'No clear banana lane to rope '+str(i)
        aimed.append(candidates[0])
    monkeys=tuple(aimed)
    return replace(stage,boxes=boxes,goal=goal,route=stage.route+tail,
                   routes=tuple(path+tail for path in stage.routes),ropes=ropes,monkeys=monkeys,
                   interior_trees=tuple(trees),fallen_logs=tuple(logs),scenery_colliders=tuple(solids),
                   rope_route_start=len(stage.route),
                   hints=())


def boost_stage():
    # Each height barrier is higher than a normal jump from EVERY earlier surface.
    rise=COURSE_TUNING.boost_rise
    first=1.05+rise;second=first+.9+rise;third=second+.9+rise
    route=((0,0,1.2),(0,.65,0),(0,1.05,-2.1),(1.7,first,-2.1),
           (4,first+.45,-2.1),(4,first+.9,-4.3),(4,second,-6),(1.8,second+.45,-6),
           (1.8,second+.9,-8.2),(3.7,third,-8.2),(5.9,third+.45,-8.2))
    route=tuple((x*TUNING.second_stage_horizontal_scale,y,z*TUNING.second_stage_horizontal_scale) for x,y,z in route)
    gates=(BoostGate(2,3,0),BoostGate(5,6,1),BoostGate(8,9,2))
    directions=((1,0,0),(0,0,-1),(1,0,0))
    # Keep each root on the outgoing rim, leaving the landing side open. Move
    # the following section by the same amount to retain root-to-target reach.
    root_half=TUNING.metres(TUNING.spike_width_h)/2
    root_offset=1.1*TUNING.platform_plan_scale-root_half-.04
    route=list(route)
    root_positions=[]
    for gate,direction in zip(gates,directions):
        shift=tuple(v*root_offset for v in direction)
        root_positions.append(tuple(v+d for v,d in zip(route[gate.takeoff_index],shift)))
        for index in range(gate.landing_index,len(route)):
            route[index]=tuple(v+d for v,d in zip(route[index],shift))
    route=tuple(route)
    floor=BRANCH_STAGES[0].boxes[0];boxes=[floor]
    for i,pos in enumerate(route[1:],1):
        width,depth=(2.8,2.4) if i==3 else (2.2,2.2) if i in (2,5,8) else (2.4,2.4) if i==10 else (1.6,1.6) if i==9 else (1.8,1.8)
        boxes.append(platform('Summit' if i==10 else 'Boost pad '+str(i) if i in (2,5,8) else 'Step '+str(i),pos,width,depth,
                              '#e4b268' if i in (2,5,8) else '#8dbb86' if i==3 else '#7199ac'))
    hazards=tuple(PulseSpike('Boost '+str(i+1),root_positions[i],period=3.6+i*.4,
                             phase=.2+i*.5,warning=.8,extending=.15,holding=.45,retracting=.2,
                             size=(TUNING.metres(TUNING.spike_width_h),TUNING.metres(TUNING.spike_height_h),TUNING.metres(TUNING.spike_width_h)),launch_direction=directions[i],
                             model_role='Root_Thorn',permanent=True) for i,g in enumerate(gates))
    x,y,z=route[-1];goal=StaticBox('Flowers',(x-.55,y,z-.45),(x+.55,y+1.5,z+.45))
    return Stage('2 · 가시 도약 숲',(0,0,2),tuple(boxes),goal,route,hazards=hazards,
                 precision=True,routes=(route,),route_names=('zigzag',),boosts=gates,
                 hints=(('나무뿌리를 향해 이동하며 점프하면 추가 도약',tuple(v+(1.6 if i==1 else 0) for i,v in enumerate(route[2]))),
                        ('뿌리는 항상 노출 · 상승 중 접촉하면 진행 방향으로 반동',tuple(v+(1.6 if i==1 else 0) for i,v in enumerate(route[5])))))


def resize_challenge_platforms(stage):
    """Scale the shared render/collision footprint once, leaving centres/heights fixed."""
    scale=TUNING.platform_plan_scale
    def resized(box):
        if box.name=='Forest floor':return box
        center=tuple((a+b)/2 for a,b in zip(box.lo,box.hi))
        lo=tuple(v if i==1 else center[i]+(v-center[i])*scale for i,v in enumerate(box.lo))
        hi=tuple(v if i==1 else center[i]+(v-center[i])*scale for i,v in enumerate(box.hi))
        return replace(box,lo=lo,hi=hi)
    boxes=tuple(resized(b) for b in stage.boxes)
    # Recovery metadata must refer to the same resized colliders used by the world.
    by_name={b.name:b for b in boxes}
    gaps=tuple(replace(g,clear_span=round(math.hypot(g.end[0]-g.start[0],g.end[2]-g.start[2])-
                         TUNING.metres(TUNING.bridge_length_h)*scale,4)) for g in stage.gaps)
    return replace(stage,boxes=boxes,recoveries=tuple(by_name[b.name] for b in stage.recoveries),gaps=gaps)


def patience_stage():
    import json
    from pathlib import Path
    d=json.loads((Path(__file__).resolve().parents[2]/'assets/platformer/stage2.json').read_text(encoding='utf8'))
    scale=d.get('platform_scale',1.0)
    main=tuple(platform(n,p,w*scale,h*scale) for n,p,w,h,_ in d['platforms'])
    retry=tuple(platform(n,p,w*scale,h*scale) for n,p,w,h,_ in d.get('retry_platforms',[]))
    boxes=(BRANCH_STAGES[0].boxes[0],)+main[:-1]+retry+main[-1:]
    positions={n:tuple(p) for n,p,*_ in d['platforms']}
    hazards=[PulseSpike(**t,**d['trap_timing']) for t in d['traps']]
    b=d['boost']
    gates=[]
    names=[None]+[n for n,*_ in d['platforms']]
    for i,(pad,target) in enumerate(zip(b['pads'],b['targets'])):
        a=positions[pad];end=positions[target];delta=(end[0]-a[0],0,end[2]-a[2])
        length=math.hypot(delta[0],delta[2]);root=tuple(a[j]+delta[j]/length*b['root_offset'] for j in range(3))
        gates.append(BoostGate(names.index(pad),names.index(target),len(hazards)))
        hazards.append(PulseSpike('도약 가시 '+str(i+1),root,size=tuple(b['size']),
            permanent=True,launch_direction=delta,model_role='Root_Thorn'))
    x,y,z=d['flowers']['pos'];w,h,depth=d['flowers']['size']
    goal=StaticBox('Flowers',(x-w/2,y,z-depth/2),(x+w/2,y+h,z+depth/2))
    route=(tuple(d['spawn']),)+tuple(tuple(p) for _,p,*_ in d['platforms'])
    return Stage(d['name'],tuple(d['spawn']),boxes,goal,route,precision=True,
        hazards=tuple(hazards),ropes=tuple(Rope(**r) for r in d['ropes']),
        monkeys=tuple(Monkey(**m,aimed=False,interval=COURSE_TUNING.monkey_interval,
                           speed=COURSE_TUNING.banana_speed) for m in d['monkeys']),
        routes=(route,),route_names=('ascent',),sections=tuple(d['sections']),boosts=tuple(gates),
        rope_landings=tuple((names.index(n),index) for n,index in d['rope_landings']),
        shortcut=(d['shortcut']['start'],d['shortcut']['end']),
        interior_trees=tuple(CourseTree(**t) for t in d['trees']),
        fallen_logs=tuple(FallenLog(**t) for t in d['logs']),
        scenery_colliders=tuple(StaticBox(**b) for b in d['walls']))


STAGES=(resize_challenge_platforms(rope_stage()),patience_stage())
