"""Replay web input tapes against the native Python simulation, including shots."""
from dataclasses import replace
import json
from pathlib import Path
import numpy as np
from .stages import STAGES
from .world import StageWorld


def main():
    out=Path(__file__).resolve().parents[2]/'docs/stage-validation'
    cases=json.loads((out/'inputs.json').read_text(encoding='utf8'));reports=[]
    for case in cases:
        base=STAGES[case['stageIndex']]
        if case['ropeOnly']:
            entry=base.route[base.rope_route_start-1]
            stage=replace(base,spawn=entry,route=(entry,)+base.route[base.rope_route_start:],rope_route_start=1,recoveries=(),rejoin_indices=())
        else:stage=replace(base,route=base.routes[case['lane']])
        world=StageWorld(stage);p=world.player;frames={f['tick']:f for f in case['frames']};samples=shots=0
        for tick,command in enumerate(case['inputs'],1):
            x,z,jump,climb,grab=command
            p.set_crouch_held(False)
            if grab:world.grab_rope()
            p.set_jump_held(jump);world.update(p.settings.fixed_dt,(x,z),climb)
            shots+=world.events.count('throw');world.events.clear()
            if tick not in frames:continue
            frame=frames[tick];samples+=1
            np.testing.assert_allclose(p.pos,frame['pos'],rtol=0,atol=1e-7)
            np.testing.assert_allclose(p.velocity,frame['velocity'],rtol=0,atol=1e-7)
            assert (stage.ropes.index(p.rope) if p.rope else -1) == frame['rope']
            assert p.hit_count==frame['hits'] and p.respawn_count==frame['respawns']
            assert p.checkpoint_index==frame['checkpoint']
            assert len(world.projectiles)==len(frame['projectiles'])
            for banana,expected in zip(world.projectiles,frame['projectiles']):
                np.testing.assert_allclose(banana.pos,expected['pos'],rtol=0,atol=1e-7)
                np.testing.assert_allclose(banana.velocity,expected['velocity'],rtol=0,atol=1e-7)
        assert world.completed
        reports.append(dict(stage=stage.name,lane=case['lane'],wait=case['wait'],rope_only=case['ropeOnly'],
                            ticks=len(case['inputs']),samples=samples,hits=p.hit_count,respawns=p.respawn_count,shots=shots,completed=world.completed))
        print(reports[-1],flush=True)
    (out/'python-report.json').write_text(json.dumps(dict(tolerance=1e-7,reports=reports),ensure_ascii=False,indent=2),encoding='utf8')


if __name__=='__main__':main()
