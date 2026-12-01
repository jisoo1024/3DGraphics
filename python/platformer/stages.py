"""Live precision towers. Edit route coordinates and obstacle timings here.

Y is height. level.py remains the legacy controller regression fixture.
"""
from dataclasses import dataclass
import math
from .controller import StaticBox, MovementSettings
from .hazards import PulseSpike

PLATFORM_RATIO=1.1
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


ROUTE_1=((0,0,1.2),(0,.65,0),(-1.5,1.35,-.9),(1.65,2.35,-1.4),
         (-1.85,3.15,-2.2),(1.75,4.45,-2.8),(.45,5.1,-4.4),
         (-2.45,6.35,-4.0),(2.15,7.25,-4.7),(2.5,8.1,-2.7),
         (-1.95,9.35,-2.15),(1.9,10.25,-.8),(.1,11.65,.5),(-1.8,12.4,1.8))
ROUTE_2=((0,0,1.2),(0,.8,0),(1.5,1.65,-1.0),(-1.6,2.8,-1.7),
         (1.95,3.65,-2.6),(-1.8,4.95,-3.15),(-.25,5.7,-4.7),
         (2.55,6.95,-4.0),(-2.05,7.85,-4.65),(-2.5,8.7,-2.65),
         (1.95,9.95,-2.15),(-1.85,10.85,-.7),(.1,12.2,.6),(1.8,13.05,1.8))


def make_stage(name,route,second=False):
    floor=StaticBox('Forest floor',(-7,-1,-7),(7,0,5),'#3e684c')
    main=tuple(platform(str(i),pos) for i,pos in enumerate(route[1:-1],1))
    summit=platform('Summit',route[-1],1.6,1.3,'#8eae59')
    recovery_positions=((-3.4,2.65,-.2),(3.7,5.45,-2),(-3.6,8.15,-.4)) if not second else (
        (3.6,2.9,-.2),(-3.7,5.65,-2),(3.6,8.45,-.4))
    recovery=tuple(platform('Recovery '+str(i+1),pos,1.15,.95,'#82a65b') for i,pos in enumerate(recovery_positions))
    x,y,z=route[-1]
    goal=StaticBox('Portal' if not second else 'Flowers',(x-.55,y,z-.45),(x+.55,y+1.5,z+.45))
    hazards=tuple(PulseSpike('예고 가시 '+str(i),(route[i][0],route[i][1],route[i][2]),
                              period=4.8+offset,phase=phase,model_role='Spear' if i==7 else 'Fixed_Spike')
                  for i,offset,phase in ((4,0,1.8),(7,.4,.7),(10,.2,2.9))) if second else ()
    monkeys=(Monkey((-4.6,5.9,-1.9),interval=5.2,speed=3.7,phase=1.1,range=5.8),
             Monkey((4.8,10.3,-2.3),interval=5.8,speed=4,phase=2.4,range=5.8)) if second else ()
    ropes=(Rope(-4.2,-3.2,0,3.0),) if second else ()
    return Stage(name,(0,0,2),(floor,)+main+(summit,)+recovery,goal,route,
                 hazards=hazards,monkeys=monkeys,ropes=ropes,precision=True,recoveries=recovery,
                 rejoin_indices=(4,5,10))


STAGES=(make_stage('1 · 이슬 발끝 숲',ROUTE_1),make_stage('2 · 가시 박자 숲',ROUTE_2,True))
