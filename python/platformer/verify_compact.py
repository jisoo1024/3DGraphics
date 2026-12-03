"""Audit provisional H-based tuning against the saved pre-edit measurements."""
from dataclasses import asdict
import json
import math
from pathlib import Path
from .tuning import TUNING
from .config import DEFAULTS
from .controller import MovementSettings
from .stages import STAGES, PLATFORM_WIDTH, PLATFORM_THICKNESS


def metrics(data):
    height=data['jump_height'];apex=data['time_to_apex'];gravity=2*height/apex**2
    flight=apex*(1+1/math.sqrt(data['fall_gravity_multiplier']))
    return dict(height=height,apex_seconds=apex,airtime=flight,range=data['move_speed']*flight,
                gravity=gravity,fall_gravity=gravity*data['fall_gravity_multiplier'],
                air_acceleration=data['air_acceleration'],spike_height=data['spike_vertical_speed']**2/(2*gravity))


def main():
    root=Path(__file__).resolve().parents[2];out=root/'docs/compact-validation';out.mkdir(exist_ok=True)
    before=json.loads((out/'before.json').read_text(encoding='utf8'))
    current=json.loads((root/'docs/stage-validation/web-report.json').read_text(encoding='utf8'))
    settings=asdict(MovementSettings());h=TUNING.avatar_height
    for key in ('move_speed','ground_acceleration','ground_deceleration'):
        assert before['movement'][key]==settings[key]
    lengths=dict(character_height=h,platform_width=PLATFORM_WIDTH,platform_thickness=PLATFORM_THICKNESS,
                 rope_spacing=TUNING.metres(TUNING.rope_spacing_h),rope_rise=TUNING.metres(TUNING.rope_rise_h),
                 monkey_height=1.1*DEFAULTS.monkey_scale,banana_length=.4*DEFAULTS.banana_scale,
                 banana_radius=DEFAULTS.banana_radius,spike_width=TUNING.metres(TUNING.spike_width_h),
                 spike_height=TUNING.metres(TUNING.spike_height_h),camera_distance=DEFAULTS.camera_distance)
    report=dict(reference_status='Neither linked reference could be viewed; all applied ratios are provisional design choices.',
                observed_reference_ratios=None,tuning=asdict(TUNING),
                applied_ratios={key:dict(metres=value,relative_to_height=value/h) for key,value in lengths.items()},
                before=metrics(before['movement']),after=metrics(settings),
                observed_spike_before=before['observed_impulses']['after'],observed_spike_after=current['observed_impulses']['after'],
                stages=[dict(name=s.name,ropes=[asdict(r) for r in s.ropes],boosts=[dict(takeoff=s.route[g.takeoff_index],landing=s.route[g.landing_index]) for g in s.boosts],
                             links=[dict(start=a,end=b,distance=math.hypot(b[0]-a[0],b[2]-a[2]),rise=b[1]-a[1]) for a,b in zip(s.route,s.route[1:])]) for s in STAGES])
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(before=report['before'],after=report['after'],ratios=report['applied_ratios']),indent=2))


if __name__=='__main__':main()
