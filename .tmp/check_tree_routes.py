import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'python'))
from dataclasses import replace
from platformer.stages import STAGES
from platformer.world import StageWorld
from platformer.autoplay import KeyboardPilot
s=STAGES[0]
for route in s.routes:
    print('route',route[3],flush=True)
    w=StageWorld(replace(s,route=route,recoveries=(),rejoin_indices=()));pilot=KeyboardPilot()
    for i in range(650):
        w.update(1/30,pilot.controls(w),climb=pilot.climb)
        if w.completed:break
    print('result',w.completed,pilot.index,w.player.pos,flush=True)
