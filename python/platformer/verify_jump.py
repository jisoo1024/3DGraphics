"""Export current jump traces without overwriting historical tuning documentation."""
from dataclasses import asdict
import json
import math
from pathlib import Path
from .controller import MovementSettings, vertical_step
from .stages import STAGES


def main():
    out=Path(__file__).resolve().parents[2]/'docs/jump-validation'
    out.mkdir(exist_ok=True);s=MovementSettings();curves=[];links=[]
    for initial in (s.jump_speed,s.spike_vertical_speed,12,-17.9):
        y=0;v=initial;trace=[]
        for _ in range(240):
            dy,v=vertical_step(v,s.fixed_dt,s);y+=dy;trace.append([y,v])
        curves.append(dict(initial_velocity=initial,trace=trace))
    for number,stage in enumerate(STAGES,1):
        for i,(a,b) in enumerate(zip(stage.route,stage.route[1:]),1):
            kind=('rope' if stage.rope_route_start>=0 and i>=stage.rope_route_start else
                  'boost' if any(g.landing_index==i for g in stage.boosts) else 'jump')
            links.append(dict(stage=number,link=[i-1,i],kind=kind,
                              distance=math.hypot(b[0]-a[0],b[2]-a[2]),rise=b[1]-a[1]))
    data=dict(settings=asdict(s),links=links,curves=curves)
    (out/'python-report.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print(f'Wrote {len(links)} current links and {len(curves)} exact physics traces')


if __name__=='__main__':main()
