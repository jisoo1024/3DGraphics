"""Stage 2 contracts and cross-runtime replay of real movement inputs."""
import json
from pathlib import Path
from dataclasses import replace
import unittest
import numpy as np
from .stages import STAGES
from .world import StageWorld
from .controller import PlatformerController,StaticBox,MovementSettings

ROOT=Path(__file__).resolve().parents[2]
class PatienceTests(unittest.TestCase):
    def test_expansion_and_legacy_spike_behavior(self):
        stage=STAGES[1]
        self.assertEqual(len(stage.boxes)-1,35)
        self.assertEqual(len(stage.ropes),5)
        self.assertEqual(len(stage.boosts),6)
        self.assertTrue(all(not h.contact_boost for h in stage.hazards))
        from .hazards import PulseSpike
        floor=StaticBox('floor',(-10,-1,-10),(10,0,10))
        root=PulseSpike('root',(0,0,0),permanent=True,launch_direction=(1,0,0))
        for x in (-1,1):
            p=PlatformerController((floor,),(0,0,0),hazards=(root,))
            p.velocity[0]=x*2;p.set_jump_held(True);p.advance(p.settings.fixed_dt,(x,0))
            self.assertEqual(p.velocity[1],p.settings.spike_vertical_speed)
            self.assertGreater(p.velocity[0]*x,0)
        p=PlatformerController((floor,),(0,0,0),hazards=(root,))
        p.advance(p.settings.fixed_dt)
        self.assertEqual(p.velocity[1],0);self.assertTrue(p.grounded)

    def test_web_trace_matches_every_python_tick(self):
        trace=json.loads((ROOT/'docs/patience-stage2/trace.json').read_text(encoding='utf8'))
        w=StageWorld(STAGES[1]);p=w.player
        for i,(command,expected) in enumerate(zip(trace['inputs'],trace['frames'])):
            p.set_crouch_held(command.get('crouch',False))
            if command.get('grab'):w.grab_rope()
            p.set_jump_held(command.get('jump',False))
            w.update(p.settings.fixed_dt,command.get('move',(0,0)),command.get('climb',0))
            if command.get('interact'):w.activate_goal('E')
            np.testing.assert_allclose(p.pos,expected['pos'],atol=1e-7,rtol=0,err_msg=str(i))
            np.testing.assert_allclose(p.velocity,expected['velocity'],atol=1e-7,rtol=0,err_msg=str(i))
            self.assertEqual(p.hit_count,expected['hits'],i)
            self.assertAlmostEqual(p.invulnerability_left,expected['immunity'],places=7)
            self.assertEqual(w.stage.ropes.index(p.rope) if p.rope else -1,expected['rope'])
            self.assertEqual(len(w.projectiles),len(expected['projectiles']),i)
            for b,e in zip(w.projectiles,expected['projectiles']):
                np.testing.assert_allclose(b.pos,e['pos'],atol=1e-7,rtol=0)
                np.testing.assert_allclose(b.velocity,e['velocity'],atol=1e-7,rtol=0)
        self.assertTrue(w.completed);self.assertEqual(p.respawn_count,0)
        (ROOT/'docs/patience-stage2/python-report.json').write_text(json.dumps(dict(ticks=len(trace['inputs']),completed=True,tolerance=1e-7,respawns=0,hits=p.hit_count),indent=2),encoding='utf8')

    def test_shortcut_running_takeoff_and_early_miss(self):
        for run,success in ((22,True),(10,False)):
            box=next(b for b in STAGES[1].boxes if b.name=='Right upper')
            spawn=tuple(box.hi[a] if a==1 else (box.hi[a]+box.lo[a])/2 for a in range(3))
            p=PlatformerController(STAGES[1].boxes,spawn)
            for _ in range(run):p.advance(p.settings.fixed_dt,(-1,0))
            p.set_jump_held(True);p.advance(p.settings.fixed_dt,(-1,0))
            for _ in range(150):
                if p.grounded:break
                p.advance(p.settings.fixed_dt,(-1,0))
            self.assertEqual(any(b.name=='Left upper' for b in p.supports()),success)

    def test_crouch_spear_and_solid_headroom(self):
        h=STAGES[1].hazards[1];t=h.warning+h.extending-h.phase+.01+h.period
        pos=(h.base[0]+h.size[0]/2,next(b for b in STAGES[1].boxes if b.name=='Crouch corridor').hi[1],h.base[2])
        self.assertTrue(h.hits(pos,pos,(.64,1.4,.64),t,t+.01))
        self.assertFalse(h.hits(pos,pos,(.64,.7,.64),t,t+.01))
        floor=StaticBox('floor',(-5,-1,-5),(5,0,5));roof=StaticBox('roof',(-1,.8,-1),(1,1,1))
        p=PlatformerController((floor,roof),(0,0,0));p.set_crouch_held(True);p.advance(.2)
        self.assertAlmostEqual(p.body_height,.7);self.assertEqual(p.pos[1],0)
        p.set_crouch_held(False);p.advance(.2);self.assertAlmostEqual(p.body_height,.7)
        p._move_axis(0,2);p.advance(.2);self.assertAlmostEqual(p.body_height,1.4)

    def test_general_hit_rope_release_and_immunity(self):
        w=StageWorld(STAGES[1]);r=w.stage.ropes[0];p=w.player;p.pos[:]=(r.x,r.bottom,r.z)
        self.assertTrue(w.grab_rope());p.velocity[0]=2
        self.assertTrue(p.damage(p.pos.copy()));self.assertLess(p.velocity[0],0);self.assertGreater(p.velocity[1],0)
        self.assertIsNone(p.rope);self.assertFalse(w.grab_rope())
        self.assertEqual(p.invulnerability_left,1.5)
        before=p.velocity.copy()
        for _ in range(179):
            self.assertFalse(p.damage((100,0,0)));p.invulnerability_left-=p.settings.fixed_dt
        np.testing.assert_array_equal(before,p.velocity)

if __name__=='__main__':unittest.main()

