"""Moving damage volumes, independent of OpenGL and the player's visual model."""
from dataclasses import dataclass
import math

import numpy as np


@dataclass(frozen=True)
class MovingHazard:
    name: str
    start: tuple[float, float, float]
    end: tuple[float, float, float]
    size: tuple[float, float, float]
    period: float = 4.0  # seconds for a full round trip
    phase: float = 0.0  # seconds into the cycle at scene start
    color: str = "#dc4268"

    def __post_init__(self):
        if not math.isfinite(self.period) or self.period <= 0:
            raise ValueError("Hazard period must be finite and positive")
        if any(not math.isfinite(x) or x <= 0 for x in self.size):
            raise ValueError("Hazard dimensions must be finite and positive")

    def position(self, time):
        cycle = ((time + self.phase) % self.period) / self.period
        fraction = 1 - abs(2 * cycle - 1)
        return np.asarray(self.start) + (np.asarray(self.end) - self.start) * fraction

    def bounds(self, time):
        center = self.position(time)
        half = np.asarray(self.size) / 2
        return center - half, center + half

    def hits(self, before, after, player_size, start_time, end_time):
        """Sweep in relative space; split at turnarounds to retain the full path.

        before/after are the player's feet positions. Minkowski expansion turns
        the two moving AABBs into a segment-versus-box test, including a hazard
        that crosses the entire player between two physics ticks.
        """
        half_period = self.period / 2
        first = math.floor((start_time + self.phase) / half_period) + 1
        cuts = [start_time]
        turn = first * half_period - self.phase
        while turn < end_time:
            cuts.append(turn)
            turn += half_period
        cuts.append(end_time)
        before, after = np.asarray(before), np.asarray(after)
        size = np.asarray(player_size)
        offset = np.array((0, size[1] / 2, 0))
        extent = (np.asarray(self.size) + size) / 2
        duration = end_time - start_time
        for t0, t1 in zip(cuts, cuts[1:]):
            a = 0 if duration == 0 else (t0 - start_time) / duration
            b = 0 if duration == 0 else (t1 - start_time) / duration
            p0 = before + (after - before) * a + offset - self.position(t0)
            p1 = before + (after - before) * b + offset - self.position(t1)
            if segment_box(p0, p1, extent):
                return True
        return False


def segment_box(start, end, extent):
    enter, leave = 0.0, 1.0
    for origin, delta, half in zip(start, end - start, extent):
        if abs(delta) < 1e-12:
            if abs(origin) > half:
                return False
        else:
            a, b = (-half - origin) / delta, (half - origin) / delta
            enter, leave = max(enter, min(a, b)), min(leave, max(a, b))
            if enter > leave:
                return False
    return True


@dataclass(frozen=True)
class PulseSpike:
    """Warning -> extend -> hold -> retract -> long safe pause."""
    name: str
    base: tuple
    period: float = 4.8
    phase: float = 0.0
    warning: float = .65
    extending: float = .2
    holding: float = .55
    retracting: float = .3
    size: tuple = (.22,.7,.22)
    color: str = '#b9dbd5'
    model_role: str = 'Fixed_Spike'
    launch_direction: tuple | None = None
    permanent: bool = False
    axis: int = 1
    contact_boost: bool = False
    boost_horizontal: float = 3.7
    boost_vertical: float = 10.6

    def __post_init__(self):
        if self.period<=self.warning+self.extending+self.holding+self.retracting:
            raise ValueError('Spike cycle needs a safe pause')
        if self.launch_direction is not None:
            if (len(self.launch_direction)!=3 or not all(math.isfinite(v) for v in self.launch_direction)
                    or self.launch_direction[1]!=0 or math.hypot(self.launch_direction[0],self.launch_direction[2])<1e-9):
                raise ValueError('Spike launch direction must be a nonzero finite horizontal vector')

    def state(self,time):
        if self.permanent:return 'extended',1.0
        t=(time+self.phase)%self.period
        if t<self.warning:return 'warning',0.0
        t-=self.warning
        if t<self.extending:return 'extending',t/self.extending
        t-=self.extending
        if t<self.holding:return 'extended',1.0
        t-=self.holding
        if t<self.retracting:return 'retracting',1-t/self.retracting
        return 'safe',0.0

    def bounds(self,time):
        half=np.asarray(self.size)/2
        lo=np.asarray(self.base,dtype=float)-half
        hi=np.asarray(self.base,dtype=float)+half
        lo[self.axis]=self.base[self.axis]
        hi[self.axis]=self.base[self.axis]+self.size[self.axis]*self.state(time)[1]
        return lo,hi

    def position(self,time):
        lo,hi=self.bounds(time)
        return (lo+hi)/2

    def hits(self,before,after,player_size,start_time,end_time,*,rising_only=False):
        # Piecewise linear tip and swept player: clip against six moving planes.
        cuts=[start_time,end_time]
        offsets=(0,self.warning,self.warning+self.extending,self.warning+self.extending+self.holding,
                 self.warning+self.extending+self.holding+self.retracting)
        for cycle in range(math.floor((start_time+self.phase)/self.period),math.floor((end_time+self.phase)/self.period)+1):
            cuts.extend(t for off in offsets if start_time<(t:=cycle*self.period+off-self.phase)<end_time)
        cuts=sorted(set(cuts));size=np.asarray(player_size);offset=np.array((0,size[1]/2,0))
        duration=max(end_time-start_time,1e-12)
        for t0,t1 in zip(cuts,cuts[1:]):
            if rising_only and not self.permanent and self.state((t0+t1)/2)[0]!='extending':continue
            if max(self.state(t0)[1],self.state(t1)[1],self.state((t0+t1)/2)[1])<=1e-9:continue
            a=np.asarray(before)+(np.asarray(after)-before)*((t0-start_time)/duration)+offset
            b=np.asarray(before)+(np.asarray(after)-before)*((t1-start_time)/duration)+offset
            lo0,hi0=self.bounds(t0);lo1,hi1=self.bounds(t1)
            if rising_only:hi0[self.axis]=hi1[self.axis]=self.base[self.axis]+self.size[self.axis]
            enter,leave=0.,1.
            for v0,v1 in zip(np.r_[a-lo0+size/2,hi0+size/2-a],np.r_[b-lo1+size/2,hi1+size/2-b]):
                dv=v1-v0
                if abs(dv)<1e-12:
                    if v0<0:leave=-1;break
                elif dv>0:enter=max(enter,-v0/dv)
                else:leave=min(leave,-v0/dv)
            if enter<=leave:return True
        return False
