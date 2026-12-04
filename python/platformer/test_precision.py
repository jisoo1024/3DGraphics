"""Playability and physical fall regression tests for the live forest towers."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import numpy as np

from .autoplay import CoursePilot, KeyboardPilot
from .camera import GameCamera
from .controller import PlatformerController, StaticBox, MovementSettings
from .hazards import PulseSpike
from .progress import Screen
from .resources import Resources
from .save import SaveStore, defaults
from .session import Session
from .stages import STAGES, PLATFORM_WIDTH, jump_metrics
from .visuals import StageVisual
from .world import StageWorld, monkey_hand


class PrecisionTests(unittest.TestCase):
    def test_spaced_route_platforms_and_jumps_have_margin(self):
        for stage in (s for s in STAGES if not s.sections):
            for box in stage.boxes:
                if box.name.isdecimal():
                    size=np.array(box.hi)-box.lo
                    np.testing.assert_allclose(size[[0,2]],[PLATFORM_WIDTH,PLATFORM_WIDTH])
            # These are running-takeoff margins; rest-start reach is smaller.
            metrics=[jump_metrics(a,b,initial_speed=MovementSettings().move_speed,takeoff_distance=.9)
                     for index,(a,b) in enumerate(zip(stage.route,stage.route[1:]),1)
                     if not (stage.rope_route_start>=0 and index>=stage.rope_route_start)
                     and not any(g.landing_index==index for g in stage.boosts)]
            self.assertGreater(min(m['edge_to_overlap_margin'] for m in metrics),.25)
            self.assertGreater(max(m['rise'] for m in metrics),.5)
            self.assertGreater(max(m['distance'] for m in metrics),1.7)
            self.assertLess(min(m['distance'] for m in metrics),1.5)

    def test_visible_cap_matches_collider_and_body_fits_underneath(self):
        renderer=Mock();resources=Resources(renderer)
        for stage in STAGES:
            for box in stage.boxes[1:]:
                art,cap=resources.precision_platform(box)
                lo,hi=cap.aabb()
                np.testing.assert_allclose(lo[[0,2]],np.array(box.lo)[[0,2]],atol=1e-6)
                np.testing.assert_allclose(hi[[0,2]],np.array(box.hi)[[0,2]],atol=1e-6)
                self.assertAlmostEqual(hi[1],box.hi[1],places=6)
                self.assertLessEqual(art.aabb()[1][1],hi[1]-.039)
                self.assertAlmostEqual(art.aabb()[0][1],box.lo[1],places=6)

    def test_overlapping_edge_lands_without_centre_snap_but_miss_does_not(self):
        box=STAGES[0].boxes[3];half=MovementSettings().half_width
        for gap,lands in ((-.012,True),(.002,False)):
            x=box.hi[0]+half+gap;z=(box.lo[2]+box.hi[2])/2
            p=PlatformerController((box,),(x,box.hi[1]+2,z))
            p.velocity[1]=-100
            for _ in range(30):
                p.advance(1/120)
                if p.grounded:break
            self.assertEqual(p.grounded,lands)
            self.assertAlmostEqual(p.pos[0],x);self.assertAlmostEqual(p.pos[2],z)
            if lands:self.assertAlmostEqual(p.pos[1],box.hi[1])

    def test_extreme_fall_hits_highest_crossed_platform_independent_of_box_order(self):
        upper=StaticBox('upper',(-.4,7.8,-.4),(.4,8,.4))
        lower=StaticBox('lower',(-.4,2.8,-.4),(.4,3,.4))
        for boxes in ((lower,upper),(upper,lower)):
            p=PlatformerController(boxes,(.2,12,.1),MovementSettings(max_fall_speed=1800));p.velocity[1]=-1800
            p.advance(1/120)
            self.assertTrue(p.grounded);np.testing.assert_allclose(p.pos,[.2,8,.1])
            self.assertEqual(p.respawn_count,0)

    def test_falls_land_on_main_recovery_and_uncovered_floor_without_snapping(self):
        main=np.array(STAGES[0].route[5]);recovery=STAGES[0].recoveries[0]
        recovery_top=np.array([(recovery.lo[a]+recovery.hi[a])/2 if a!=1 else recovery.hi[1] for a in range(3)])
        for target in (main,recovery_top,np.array((20.,0.,20.))):
            p=PlatformerController(STAGES[0].boxes,target+(0,5,0))
            for _ in range(400):
                p.advance(1/120)
                if p.grounded:break
            self.assertTrue(p.grounded);self.assertEqual(p.respawn_count,0)
            np.testing.assert_allclose(p.pos,target,atol=1e-9)

    def test_hit_knocks_player_off_actual_edge_and_lands_on_floor(self):
        box=STAGES[0].boxes[1]
        p=PlatformerController((STAGES[0].boxes[0],box),
             (box.hi[0]-.02,box.hi[1],(box.lo[2]+box.hi[2])/2))
        start=p.pos.copy()
        self.assertTrue(p.damage(start-(1,0,0),'test hit'))
        self.assertFalse(p.damage(start-(1,0,0),'second hit'))
        for _ in range(180):p.advance(1/120)
        self.assertEqual(p.hit_count,1);self.assertTrue(p.grounded)
        self.assertAlmostEqual(p.pos[1],0);self.assertGreater(p.pos[0],start[0]+.4)
        self.assertEqual(p.respawn_count,0)

    def test_pulse_warning_is_safe_then_one_hit_during_immunity(self):
        pulse=PulseSpike('spike',(0,0,0))
        p=PlatformerController((STAGES[0].boxes[0],),(0,0,0),hazards=(pulse,))
        p.advance(.6);self.assertEqual(pulse.state(.6)[0],'warning');self.assertEqual(p.hit_count,0)
        p.advance(.35);self.assertEqual(p.hit_count,1)
        p.advance(.3);self.assertEqual(p.hit_count,1)
        self.assertGreater(p.invulnerability_left,0)
        self.assertEqual(pulse.state(2)[0],'safe')

    def test_all_art_loaded_shared_and_animation_follows_actual_player(self):
        renderer=Mock();resources=Resources(renderer);world=StageWorld(STAGES[0]);visual=StageVisual(resources,world)
        StageVisual(resources,StageWorld(STAGES[1]))  # stage two loads the spike and flower kit
        drawn=visual.sync(1/60,defaults())
        self.assertTrue(drawn)
        np.testing.assert_allclose(visual.player.body.pos,world.player.pos)
        lo,hi=visual.player.body.aabb();self.assertAlmostEqual(hi[0]-lo[0],.64,places=6)
        self.assertTrue({'Lupin','Banana','Root_Thorn','Goal_Flowers','Rope_Segment'}<=resources.forest.models.keys())
        self.assertTrue(visual.player.modular)
        self.assertIs(visual.player.body.model, resources._player_base.model)
        self.assertEqual(len(resources.background.models),5)
        world.player.grounded=False;world.player.velocity[1]=-2
        visual.sync(1/60,defaults());self.assertEqual(visual.player.body.state,'Fall')
        monkey=world.stage.monkeys[0];visual.monkeys[0].play('Attack_Throw');visual.monkeys[0].state_time=.14
        np.testing.assert_allclose(visual.monkeys[0].attachment('banana_hand'),monkey_hand(monkey,np.array(monkey.pos)+monkey.direction),atol=1e-6)
        # Session disposes transient hazard state before drawing the result screen.
        world.completed=True;world.dispose()
        self.assertTrue(visual.sync(0,defaults()))

    def test_fallback_scene_works_without_external_art(self):
        with tempfile.TemporaryDirectory() as directory:
            resources=Resources(Mock(),directory);world=StageWorld(STAGES[0]);visual=StageVisual(resources,world)
            self.assertTrue(visual.sync(1/60,defaults()))

    def test_two_full_stages_and_transition_at_multiple_render_rates(self):
        for fps in (30,60,120):
            with tempfile.TemporaryDirectory() as directory:
                game=Session(SaveStore(Path(directory)/'test.json'));game.create_character('Tester01');game.start();pilot=CoursePilot()
                completed=[];previous=game.world
                for _ in range(fps*100):
                    game.update(1/fps,pilot.controls(game.world),climb=pilot.climb)
                    if game.world is not previous:
                        completed.append(previous);previous=game.world
                    if game.progress.screen==Screen.RESULTS:break
                self.assertEqual(game.progress.screen,Screen.RESULTS,fps)
                self.assertEqual(len(completed),1)
                self.assertTrue(completed[0].completed);self.assertTrue(game.world.completed)
                self.assertEqual(completed[0].player.respawn_count+game.world.player.respawn_count,0)

    def test_keyboard_press_release_inputs_clear_each_stage_at_30_60_120fps(self):
        for fps in (30,60,120):
            for stage in STAGES:
                world=StageWorld(stage);pilot=KeyboardPilot()
                for _ in range(fps*(120 if stage.sections else 60)):
                    command=pilot.controls(world)
                    self.assertTrue(all(v in (-1,0,1) for v in command))
                    world.update(1/fps,command,climb=pilot.climb)
                    if world.completed:break
                self.assertTrue(world.completed,(fps,stage.name))
                self.assertEqual(world.player.respawn_count,0)
                # Live hazards may launch the player while the pilot waits;
                # completion also verifies recovery using movement inputs.

    def test_stage_two_floor_landing_preserves_stage_and_reclimbs(self):
        with tempfile.TemporaryDirectory() as directory:
            game=Session(SaveStore(Path(directory)/'test.json'));game.create_character('Tester01');game.start()
            game.progress.stage_index=1;game.load_stage();world=game.world
            # Set up a drop over an uncovered floor region, then only physics/input.
            world.player.pos[:]=(3,6,3.8);world.player.grounded=False
            for _ in range(240):
                game.update(1/120)
                if world.player.grounded:break
            self.assertEqual(game.progress.stage_index,1);self.assertIs(game.world,world)
            self.assertAlmostEqual(world.player.pos[1],0);self.assertEqual(world.player.respawn_count,0)
            pilot=CoursePilot()
            for _ in range(6000):
                game.update(1/60,pilot.controls(game.world),climb=pilot.climb)
                if game.progress.screen==Screen.RESULTS:break
            self.assertEqual(game.progress.screen,Screen.RESULTS)

    def test_only_complete_map_escape_uses_current_bottom_spawn(self):
        world=StageWorld(STAGES[1]);world.player.pos[:]=(world.stage.boxes[0].hi[0]+5,6,0)
        world.update(1/120)
        self.assertEqual(world.player.respawn_count,1)
        np.testing.assert_allclose(world.player.pos,world.stage.spawn)

    def test_each_recovery_ledge_can_rejoin_the_jump_route(self):
        for stage in STAGES:
            for box,index in zip(stage.recoveries,stage.rejoin_indices):
                start=((box.lo[0]+box.hi[0])/2,box.hi[1],(box.lo[2]+box.hi[2])/2)
                target=stage.route[index]
                goal=StaticBox('verify',(target[0]-.6,target[1],target[2]-.6),
                               (target[0]+.6,target[1]+1,target[2]+.6))
                world=StageWorld(replace(stage,spawn=start,route=(start,target),goal=goal,hazards=(),monkeys=()))
                pilot=KeyboardPilot()
                for _ in range(240):
                    world.update(1/60,pilot.controls(world),climb=pilot.climb)
                    if world.completed:break
                self.assertTrue(world.completed,(stage.name,box.name,index))
                self.assertEqual(world.player.respawn_count,0)
