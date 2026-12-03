"""Live branching forest courses. Edit route coordinates and obstacle timings here.

Y is height. level.py remains the legacy controller regression fixture.
"""
from dataclasses import dataclass
import math
from .controller import StaticBox, MovementSettings
from .hazards import PulseSpike

PLATFORM_RATIO=2.2
PLATFORM_WIDTH=2*MovementSettings().half_width*PLATFORM_RATIO
PLATFORM_DEPTH=PLATFORM_WIDTH
PLATFORM_THICKNESS=.24


@dataclass(frozen=True)
class Monkey:
    pos: tuple
    interval: float = 4.8
    speed: float = 4.2
    range: float = 7.5
    direction: tuple | None = None
    phase: float = 0


@dataclass(frozen=True)
class Rope:
    x: float
    z: float
    bottom: float
    top: float


@dataclass(frozen=True)
class RouteGap:
    name: str
    start: tuple
    end: tuple
    clear_span: float = 2.4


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


def platform(name,pos,width=PLATFORM_WIDTH,depth=PLATFORM_DEPTH,color='#638b42'):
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
    flight=(s.jump_speed+math.sqrt(disc))/s.gravity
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
WEST_ROUTE=((0,0,1.2),(0,.65,0),(0,2.55,-3.4))+tuple(
    (x,y,round(z-3.4,4)) for x,y,z in (
    (-5.4,3.4,0),(-9,4.25,0),(-12.6,5.1,0),(-16.2,5.95,0),(-20.4,5.95,0),
    (-20.4,7.35,-5.2),(-17,8.3,-7.2),(-13.6,9.25,-9.2),(-10.2,10.2,-11.2),
    (-6.8,11.15,-11.2),(-3.4,12.1,-9.2),(0,13.05,-7.2),(0,14,-3.8))
    )+((0,14.95,-3.4),(0,16.35,-7.4))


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
            width=(1.8 if along_x else 1.6) if bridge else 2.0 if i in (2,16) else PLATFORM_WIDTH
            depth=(1.6 if along_x else 1.8) if bridge else 2.0 if i in (2,16) else PLATFORM_DEPTH
            platforms.append(platform(label,pos,width,depth,
                                      '#a47e51' if bridge else ('#638b42','#719c68','#7199ac','#ad9465')[lane]))
    main=tuple(platforms)
    summit=platform('Summit',route[-1],2.2,2.0,'#8eae59')
    side=1 if second else -1
    recovery_positions=((route[5][0],route[5][1]-.95,route[5][2]+1.8),
                        (side*22.2,route[8][1]-1.05,route[8][2]),
                        (route[13][0]+side*2.4,route[13][1]-1.3,route[13][2]))
    recovery=tuple(platform('Recovery '+str(i+1),pos,1.15,.95,'#82a65b') for i,pos in enumerate(recovery_positions))
    x,y,z=route[-1]
    goal=StaticBox('Portal' if not second else 'Flowers',(x-.55,y,z-.45),(x+.55,y+1.5,z+.45))
    hazards=tuple(PulseSpike('예고 가시 '+str(i),(route[i][0],route[i][1],route[i][2]),
                              period=4.8+offset,phase=phase,model_role='Spear' if i==7 else 'Fixed_Spike')
                  for i,offset,phase in ((4,0,1.8),(7,.4,.7),(10,.2,2.9))) if second else ()
    monkeys=(Monkey((-22.6,8,-8.6),interval=5.2,speed=3.7,phase=1.1,range=5.8),
             Monkey((22.6,8,-8.6),interval=5.8,speed=4,phase=2.4,range=5.8)) if second else ()
    ropes=(Rope(recovery_positions[0][0],recovery_positions[0][2],0,recovery_positions[0][1]),) if second else ()
    compass=dict(west='서쪽',east='동쪽',north='북쪽',south='남쪽')
    gaps=tuple(RouteGap(compass[direction]+' 끊어진 다리',path[6],path[7]) for direction,path in zip(route_names,routes))
    return Stage(name,(0,0,2),(floor,)+main+(summit,)+recovery,goal,route,
                 hazards=hazards,monkeys=monkeys,ropes=ropes,precision=True,recoveries=recovery,
                 rejoin_indices=(5,8,13),routes=routes,gaps=gaps,route_names=route_names)


STAGES=(make_stage('1 · 이슬 발끝 숲',ROUTE_1),make_stage('2 · 가시 박자 숲',ROUTE_2,True))
