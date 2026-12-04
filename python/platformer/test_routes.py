"""Branch separation, actual broken bridge collisions and input-only clears."""
from dataclasses import replace,asdict
import json
from pathlib import Path
import unittest
import numpy as np
from .autoplay import KeyboardPilot, CoursePilot
from .controller import PlatformerController, StaticBox, MovementSettings
from .stages import STAGES, jump_metrics
from .world import StageWorld


def landing(stage, point):
    return next(b for b in stage.boxes[1:] if abs(b.hi[1]-point[1])<1e-6
                and np.allclose([(b.lo[a]+b.hi[a])/2 for a in (0,2)],[point[a] for a in (0,2)]))


class BranchRoutesTests(unittest.TestCase):
    def test_web_export_matches_live_python_courses(self):
        exported=json.loads((Path(__file__).resolve().parents[2]/'web/shared/course.json').read_text(encoding='utf-8'))
        self.assertEqual(exported['stages'],json.loads(json.dumps([asdict(s) for s in STAGES])))

    def test_large_map_has_four_cardinal_corridors_and_open_bridge_spans(self):
        for stage in (s for s in STAGES if s.gaps):
            floor=stage.boxes[0]
            self.assertAlmostEqual((floor.hi[0]-floor.lo[0])*(floor.hi[2]-floor.lo[2]),52*52)
            self.assertEqual(len(stage.routes),4);self.assertEqual(len(stage.gaps),4)
            self.assertEqual(set(stage.route_names),{'west','east','north','south'})
            for path in stage.routes:
                self.assertEqual(stage.route[:3],path[:3]);self.assertEqual(stage.route[16:],path[16:])
            for i,path in enumerate(stage.routes):
                delta=np.array(path[3])-path[2]
                self.assertEqual(np.count_nonzero(np.abs(delta[[0,2]])>1e-6),1)
                for other in stage.routes[i+1:]:
                    distance=np.linalg.norm(np.maximum(0,np.abs((np.array(path[3])-other[3])[[0,2]])-2*(.704+.32)))
                    self.assertGreater(distance,0)  # compact corridors retain distinct landing regions
            for gap in stage.gaps:
                a,b=landing(stage,gap.start),landing(stage,gap.end)
                axis=0 if abs(gap.end[0]-gap.start[0])>abs(gap.end[2]-gap.start[2]) else 2
                self.assertAlmostEqual(max(a.lo[axis],b.lo[axis])-min(a.hi[axis],b.hi[axis]),gap.clear_span)
                midpoint=(np.array(gap.start)+gap.end)/2
                self.assertFalse(any(abs(box.hi[1]-midpoint[1])<.1
                    and all(box.lo[i]<midpoint[i]<box.hi[i] for i in (0,2)) for box in stage.boxes))

    def test_required_links_fit_the_new_running_jump_budget(self):
        s=MovementSettings()
        for stage in (s for s in STAGES if not s.sections):
            for route in stage.routes:
                for index,(start,target) in enumerate(zip(route[1:],route[2:]),2):
                    if (stage.rope_route_start>=0 and index>=stage.rope_route_start) or any(g.landing_index==index for g in stage.boosts):continue
                    metrics=jump_metrics(start,target,initial_speed=s.move_speed)
                    self.assertLess(metrics['rise'],s.jump_height)
                    a,b=landing(stage,start),landing(stage,target)
                    # Full collision geometry, including both takeoff and landing edges.
                    distance=np.linalg.norm([max(0,abs(target[k]-start[k])-
                        (a.hi[k]-a.lo[k]+b.hi[k]-b.lo[k])/2-2*s.half_width) for k in (0,2)])
                    self.assertLess(distance,s.move_speed*metrics['flight_time'],(stage.name,start,target))

    def test_each_bridge_requires_jump_and_can_be_jumped(self):
        for stage in STAGES:
            for gap in stage.gaps:
                p=PlatformerController(stage.boxes,gap.start)
                direction=(np.array(gap.end)-gap.start)[[0,2]];direction/=np.linalg.norm(direction)
                for _ in range(90):p.advance(1/120,direction)
                self.assertLess(p.pos[1],gap.start[1]-.4)
                x,y,z=gap.end
                goal=StaticBox('bridge exit',(x-.7,y,z-.7),(x+.7,y+1,z+.7))
                w=StageWorld(replace(stage,spawn=gap.start,route=(gap.start,gap.end),goal=goal,hazards=(),monkeys=(),recoveries=(),rejoin_indices=()))
                pilot=CoursePilot()
                for _ in range(400):
                    w.update(1/120,pilot.controls(w),climb=pilot.climb)
                    if w.completed:break
                self.assertTrue(w.completed,(stage.name,gap.name))
                self.assertEqual(w.player.respawn_count,0)

    def test_four_branches_clear_with_keyboard_inputs_and_active_obstacles(self):
        for fps in (30,60,120):
            for stage in (s for s in STAGES if not s.sections):
                for route in stage.routes:
                    world=StageWorld(replace(stage,route=route,recoveries=(),rejoin_indices=()))
                    pilot=KeyboardPilot()
                    for _ in range(fps*90):
                        world.update(1/fps,pilot.controls(world),climb=pilot.climb)
                        if world.completed:break
                    self.assertTrue(world.completed,(fps,stage.name,route[3],world.player.pos,pilot.index))
                    self.assertEqual(world.player.respawn_count,0)
                    self.assertEqual(pilot.visited,list(range(1,len(route)-1)))


if __name__=='__main__':unittest.main()
