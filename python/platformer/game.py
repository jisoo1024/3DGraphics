"""3D Forest of Patience. From python/: uv run python -m platformer."""
from .config import DEFAULTS
import argparse
import logging
import json
from pathlib import Path

import numpy as np
import pygame
from OpenGL.GL import GL_RGB, GL_UNSIGNED_BYTE, glReadPixels

from renderer import Renderer
from .audio import Audio
from .autoplay import KeyboardPilot
from .camera import GameCamera
from .input import MouseLook, MovementInput
from .progress import Screen
from .resources import Resources
from .save import SaveStore
from .session import Session
from .session import WORLD_SCREENS, MODALS
from .village import CREATION_STAGE
from .village_visual import VillageVisual
from .stages import STAGES
from .ui import UI
from .visuals import StageVisual
from .world import StageWorld
from .selection import SelectionVisual
from .character import display_name
from camera import look_at, ortho


def run(args):
    width, height = getattr(args, 'size', (1280, 720))
    width, height = max(480, width), max(360, height)
    pygame.display.init()
    pygame.font.init()
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
    flags = pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE | (pygame.HIDDEN if args.hidden else 0)
    pygame.display.set_mode((width, height), flags)
    window = pygame.Window.from_display_module()
    window.minimum_size = (480, 360)
    pygame.display.set_caption("3D 인내의 숲")
    pygame.key.set_repeat()
    pygame.key.stop_text_input()  # SDL IME is enabled only by nickname forms.
    renderer = Renderer(width, height)
    renderer.materials_enabled = True
    renderer.fog = np.array((0.53, 0.72, 0.66))
    resources = Resources(renderer, args.resources)
    session = Session(SaveStore(args.save))
    camera = GameCamera()
    mouse = MouseLook(camera, capture=False)
    movement_input = MovementInput()
    ui = UI(renderer, width, height)
    audio = Audio(Path(args.resources) / "audio/platformer" if args.resources else None)
    preview = StageWorld(CREATION_STAGE)
    view_world = preview
    visual = VillageVisual(resources, preview)
    selection_visual=SelectionVisual(resources)
    camera.target[:] = preview.player.pos + (0, 0.9, 0)
    clock = pygame.time.Clock()
    running, debug = True, args.debug
    frames, scene_key, previous_screen = 0, None, None
    camera_world = None
    creation_camera = False
    pilot = KeyboardPilot() if args.autoplay else None
    if args.play or pilot:
        started = session.start()
        if started and args.stage==2:
            session.progress.stage_index=1
            session.load_stage()
    elif args.screen == "paused":
        session.start()
        session.progress.pause()
    elif args.screen != "lobby":
        session.action(args.screen)
    run_worlds=[]
    captures=Path(args.capture_dir) if args.capture_dir else None
    if captures:captures.mkdir(parents=True,exist_ok=True)
    try:
        while running:
            dt = clock.tick(args.fps) / 1000
            if pilot:
                dt = 1 / 30  # reproducible simulation, independent of GPU speed
            for event in pygame.event.get():
                screen = session.progress.screen
                if screen in WORLD_SCREENS:
                    was_open=ui.chat.opened
                    if ui.chat.handle(event,display_name(session.profile)):
                        movement_input.clear(session.world.player)
                        if ui.chat.opened!=was_open:
                            mouse.set_capture(not ui.chat.opened and not args.hidden)
                            if ui.chat.opened:pygame.key.start_text_input()
                            else:pygame.key.stop_text_input()
                        continue
                if ui.handle_text(event, session):
                    continue
                consumed, action = ui.handle_pointer(event)
                if consumed:
                    if action == "quit":
                        running = False
                    elif action:
                        old_meso = session.profile["meso"]
                        ui.activate(session, action)
                        if session.profile["meso"] < old_meso:
                            audio.play("purchase")
                    continue
                if event.type == pygame.QUIT:
                    running = False
                elif event.type in (pygame.VIDEORESIZE, pygame.WINDOWSIZECHANGED):
                    width, height = pygame.display.get_window_size()
                    renderer.width, renderer.height = width, height
                    ui.resize(width, height)
                elif event.type == pygame.WINDOWFOCUSLOST:
                    ui.pressed = None
                    mouse.handle(event)
                    session.progress.pause()
                    if session.world:
                        movement_input.clear(session.world.player)
                elif event.type == pygame.WINDOWFOCUSGAINED:
                    mouse.handle(event)
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    if screen in WORLD_SCREENS:
                        session.progress.pause()
                    elif screen == Screen.PAUSED:
                        session.progress.resume()
                    elif screen in MODALS or screen == Screen.RENAME_CONFIRM:
                        session.action("back")
                    elif screen == Screen.RESULTS:
                        session.lobby()
                elif (event.type == pygame.KEYDOWN and event.key in (pygame.K_i,pygame.K_u)
                      and not getattr(event,'repeat',False)):
                    session.action('inventory' if event.key==pygame.K_i else 'equipment')
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F3:
                    debug = not debug
                elif screen in WORLD_SCREENS:
                    if not ui.chat.opened:
                        mouse.handle(event)
                        movement_input.handle(event, session.world, session.interact, session.portal)
            if not running:
                break
            screen = session.progress.screen
            if screen != previous_screen:
                if ui.chat.opened and screen not in WORLD_SCREENS:
                    ui.chat.close();pygame.key.stop_text_input()
                if screen in WORLD_SCREENS:
                    mouse.set_capture(not args.hidden)
                else:
                    mouse.set_capture(False)
                if session.world:
                    movement_input.clear(session.world.player)
                previous_screen = screen
            options = session.profile["options"]
            camera.sensitivity = options["sensitivity"]
            renderer.shadows_enabled = options["shadows"]
            audio.volumes(options)
            music_key = session.music_scene
            if music_key != scene_key:
                audio.music(music_key)
                scene_key = music_key
            audio.pause(screen in (Screen.PAUSED, Screen.SETTINGS, Screen.HELP) and session.progress.active)
            keys = pygame.key.get_pressed()
            forward = camera.forward_xz()
            right = np.array((-forward[2], 0, forward[0]))
            movement = forward * (int(keys[pygame.K_w]) - int(keys[pygame.K_s]))
            movement += right * (int(keys[pygame.K_d]) - int(keys[pygame.K_a]))
            move = pilot.controls(session.world) if pilot and screen == Screen.PLAYING else movement[[0, 2]]
            if ui.chat.opened:
                move=np.zeros(2)
                movement_input.clear(session.world.player)
            if session.world:
                movement_input.apply(session.world.player)
            session.update(dt, move, pilot.climb if pilot and screen == Screen.PLAYING else movement_input.climb)
            screen = session.progress.screen
            next_music = session.music_scene
            if next_music != scene_key:
                audio.music(next_music)
                scene_key = next_music
            desired_world = session.world if session.world is not None else preview
            if desired_world is not view_world:
                view_world = desired_world
                if captures and view_world is not preview:run_worlds.append(view_world)
                visual = VillageVisual(resources, view_world) if view_world.stage.kind == 'town' else StageVisual(resources, view_world)
                camera.target[:] = view_world.player.pos + (0, 0.9, 0)
                camera.yaw = 0
                if creation_camera:
                    camera.dist = DEFAULTS.camera_distance
                    creation_camera = False
            if screen == Screen.RESULTS and previous_screen != Screen.RESULTS:
                audio.play("clear")
            for name in view_world.events:
                audio.play(name)
            view_world.events.clear()
            # Thin floating steps must not collapse the orbit arm during a jump.
            # Floors and tall solid walls still block the camera.
            if camera_world is not view_world:
                camera.boxes = tuple(b for b in view_world.stage.boxes if b.hi[1]-b.lo[1]>.6)
                camera_world = view_world
            if screen in WORLD_SCREENS:
                camera.follow(view_world.player.pos, dt, height=0.9)
            elif screen == Screen.CREATE:
                camera.dist = 3.8
                creation_camera = True
                camera.target[:] = view_world.player.pos+(0, .8, 0)
            selecting=session.front_screen and screen!=Screen.CREATE and not (screen in MODALS and session.progress.return_screen==Screen.CREATE)
            if selecting:
                drawn=selection_visual.sync(session,dt)
                selection_y=1.6 if width<900 else 1.35+.44*6.4*height/width
                view=look_at((0,selection_y,16),(0,selection_y,0));half=6.4*height/width
                proj=ortho(-6.4,6.4,-half,half,.1,60)
            else:
                drawn = visual.sync(dt if screen in WORLD_SCREENS or screen == Screen.CREATE else 0, ui.preview_profile(session))
                view, proj = camera.view(), camera.proj(width / height)
                if getattr(visual,'view_trees',None):
                    from .tree_visibility import update_tree_visibility
                    update_tree_visibility(visual.view_trees,camera.eye,view_world.player.pos+(0,.9,0))
            p = view_world.player
            selected = visual.player.body if p.invulnerability_left > 0 else None
            old_fog=renderer.fog.copy()
            if selecting:renderer.fog=np.array((.53,.72,.78))
            renderer.render(drawn, view, proj, np.array((0,3.15,16)) if selecting else camera.eye, p.pos, selected=selected)
            renderer.fog=old_fog
            if p.invulnerability_left > 0 and int(view_world.time * 10) % 2 == 0:
                lo, hi = p.bounds()
                renderer.draw_boxes([(lo - 0.05, hi + 0.05)], view, proj, color=(1, 0.9, 0.45))
            if debug:
                renderer.draw_boxes([(np.array(b.lo), np.array(b.hi)) for b in view_world.stage.boxes]
                                    + [p.bounds()], view, proj)
            ui.projection = (view, proj)
            ui.draw(session, view_world, clock.get_fps(), debug)
            frames += 1
            if captures and (frames%120==1 or screen==Screen.RESULTS):
                pixels=glReadPixels(0,0,width,height,GL_RGB,GL_UNSIGNED_BYTE)
                name=f'stage{session.progress.stage_index+1}_{frames:05d}.png'
                pygame.image.save(pygame.image.frombytes(pixels,(width,height),'RGB',True),str(captures/name))
            if (args.frames and frames >= args.frames) or (pilot and screen == Screen.RESULTS):
                if args.screenshot:
                    pixels = glReadPixels(0, 0, width, height, GL_RGB, GL_UNSIGNED_BYTE)
                    Path(args.screenshot).parent.mkdir(parents=True, exist_ok=True)
                    pygame.image.save(pygame.image.frombytes(pixels, (width, height), "RGB", True), args.screenshot)
                running = False
            pygame.display.flip()
        print(f"Rendered {frames} frames; screen={session.progress.screen.value}; "
              f"stage={session.progress.stage_index + 1}; time={session.progress.elapsed:.3f}")
        if captures:
            report={'frames':frames,'screen':session.progress.screen.value,'autoplay_input_only':bool(pilot),
                    'input_mode':'WASD_press_release' if pilot else 'manual',
                    'elapsed':session.progress.elapsed,'stages':[{
                        'name':w.stage.name,'completed':w.completed,'time':w.time,
                        'hits':w.player.hit_count,'out_of_bounds_resets':w.player.respawn_count,
                        'highest_y':w.highest_y,'final_position':w.player.pos.tolist()} for w in run_worlds]}
            (captures/'run.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    finally:
        mouse.set_capture(False)
        session.save()
        audio.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--size", type=int, nargs=2, metavar=("WIDTH", "HEIGHT"), default=(1280, 720),
                        help="Initial resizable window size (minimum 480 x 360)")
    parser.add_argument("--frames", type=int, default=0)
    parser.add_argument("--hidden", action="store_true")
    parser.add_argument("--screenshot")
    parser.add_argument("--save", help="Override save file path")
    parser.add_argument("--resources", help="Override assets root; an empty directory tests fallback art/audio")
    parser.add_argument("--play", action="store_true", help="Start challenge immediately")
    parser.add_argument("--screen", choices=("lobby", "shop", "settings", "help", "paused"), default="lobby",
                        help="Open a menu for rendering verification")
    parser.add_argument("--autoplay", action="store_true", help="Verify both courses with scripted movement inputs")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument('--stage',type=int,choices=(1,2),default=1,help='Start at this stage with --play or --autoplay')
    parser.add_argument('--capture-dir',help='Save gameplay frames and a verification report')
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        run(parser.parse_args())
    finally:
        pygame.quit()
