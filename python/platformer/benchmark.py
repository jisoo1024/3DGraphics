"""Reproducible real GL + HUD timings. No user save files, no quality reduction.

python -B -m platformer.benchmark --label before --scene stage2 --frames 180
Timings include glFinish (GPU completion); cProfile is a separate untimed run.
"""
import argparse
import cProfile
import ctypes
import gc
import hashlib
import io
import json
import platform
import pstats
import time
from pathlib import Path
import numpy as np
import pygame
from OpenGL.GL import glFinish,glGetString,GL_VENDOR,GL_RENDERER,GL_VERSION,glReadPixels,GL_RGB,GL_UNSIGNED_BYTE
import renderer as renderer_module
from renderer import Renderer
from scene import ROOT
from .camera import GameCamera
from .progress import Screen
from .resources import Resources
from .save import SaveStore
from .session import Session
from .stages import STAGES
from .ui import UI
from .village import CREATION_STAGE
from .village_visual import VillageVisual
from .visuals import StageVisual
from .world import StageWorld


def stats(values):
    a=np.asarray(values,float)
    return dict(mean_ms=float(a.mean()),p50_ms=float(np.percentile(a,50)),
                p95_ms=float(np.percentile(a,95)),p99_ms=float(np.percentile(a,99)),max_ms=float(a.max())) if len(a) else None


def memory():
    class Counters(ctypes.Structure):
        _fields_=[('cb',ctypes.c_ulong),('faults',ctypes.c_ulong)]+[(n,ctypes.c_size_t) for n in
            ('peak_rss','rss','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile','private')]
    try:
        c=Counters();c.cb=ctypes.sizeof(c)
        get=ctypes.windll.psapi.GetProcessMemoryInfo
        get.argtypes=[ctypes.c_void_p,ctypes.POINTER(Counters),ctypes.c_ulong]
        ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
        if not get(ctypes.windll.kernel32.GetCurrentProcess(),ctypes.byref(c),c.cb):return None
        return dict(rss_mib=c.rss/2**20,private_mib=c.private/2**20)
    except (AttributeError,OSError):return None


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--label',required=True);ap.add_argument('--scene',choices=('creation','town','stage2'),default='stage2')
    ap.add_argument('--frames',type=int,default=180);ap.add_argument('--warmup',type=int,default=20)
    ap.add_argument('--profile-frames',type=int,default=30)
    args=ap.parse_args();root=Path(ROOT);out=root/'docs/performance';out.mkdir(exist_ok=True)
    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF|pygame.HIDDEN)
    try:
        start=time.perf_counter();r=Renderer(1280,720);r.materials_enabled=True;r.fog=np.array((.53,.72,.66))
        resources=Resources(r);save=root/'.tmp'/f'perf-{args.label}-{args.scene}.json'
        session=Session(SaveStore(save))
        if not session.profile.get('character'):session.create_character('PerfHero')
        if args.scene=='stage2':session.start();session.progress.stage_index=1;session.load_stage()
        if args.scene=='creation':
            session.progress.screen=Screen.CREATE;session.world=None
            world=StageWorld(CREATION_STAGE)
        else:world=session.world
        visual=StageVisual(resources,world) if args.scene=='stage2' else VillageVisual(resources,world)
        camera=GameCamera();camera.target[:]=world.player.pos+(0,.9,0)
        camera.boxes=tuple(b for b in world.stage.boxes if b.hi[1]-b.lo[1]>.6)
        if args.scene=='creation':camera.dist=3.8;camera.target[:]=world.player.pos+(0,.8,0)
        ui=UI(r,1280,720);setup=time.perf_counter()-start
        metrics={k:[] for k in ('frame','update','visual','render_submit','hud','gpu_wait','present')}
        draws=[];counts=[0];input_delays=[];pending=[];held=False
        real_draw=renderer_module.glDrawElements
        def counted(*a):counts[0]+=1;return real_draw(*a)
        renderer_module.glDrawElements=counted
        def frame(record=False,index=0):
            nonlocal held
            times=[time.perf_counter()];counts[0]=0
            for event in pygame.event.get():
                if event.type==pygame.KEYDOWN and event.key==pygame.K_d:
                    held=True;pending.append(event.posted_ns)
                if event.type==pygame.KEYUP and event.key==pygame.K_d:held=False
            if args.scene!='creation':session.update(1/60,(1 if held else 0,0))
            times.append(time.perf_counter())
            if args.scene!='creation':camera.follow(world.player.pos,1/60,height=.9)
            drawn=visual.sync(1/60,ui.preview_profile(session));times.append(time.perf_counter())
            view,proj=camera.view(),camera.proj(1280/720)
            r.render(drawn,view,proj,camera.eye,world.player.pos);times.append(time.perf_counter())
            ui.projection=(view,proj);ui.draw(session,world,60,False);times.append(time.perf_counter())
            glFinish();times.append(time.perf_counter())
            for posted in pending:input_delays.append((time.perf_counter_ns()-posted)/1e6)
            pending.clear()
            pygame.display.flip();times.append(time.perf_counter())
            if record:
                metrics['frame'].append((times[-1]-times[0])*1000)
                for k,a,b in [('update',0,1),('visual',1,2),('render_submit',2,3),('hud',3,4),('gpu_wait',4,5),('present',5,6)]:
                    metrics[k].append((times[b]-times[a])*1000)
                draws.append(counts[0])
                if args.scene!='creation' and index%60==19:
                    pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_d,posted_ns=time.perf_counter_ns()))
                if index%60==23:pygame.event.post(pygame.event.Event(pygame.KEYUP,key=pygame.K_d))
        for _ in range(args.warmup):frame()
        gc.collect();mem=[dict(frame=0,memory=memory())]
        for i in range(args.frames):
            frame(True,i)
            if (i+1)%60==0:mem.append(dict(frame=i+1,memory=memory()))
        gc.collect();mem.append(dict(frame=args.frames,memory=memory(),after_gc=True))
        data=glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE)
        pygame.image.save(pygame.image.frombytes(data,(1280,720),'RGB',True),str(out/f'python-{args.label}-{args.scene}.png'))
        profiler=cProfile.Profile();profiler.enable()
        for _ in range(args.profile_frames):frame()
        profiler.disable();profiler.dump_stats(str(out/f'python-{args.label}-{args.scene}.pstats'))
        buf=io.StringIO();pstats.Stats(profiler,stream=buf).strip_dirs().sort_stats('cumulative').print_stats(35)
        (out/f'python-{args.label}-{args.scene}-profile.log').write_text(buf.getvalue(),encoding='utf-8')
        report=dict(scene=args.scene,resolution=[1280,720],frames=args.frames,warmup=args.warmup,simulation_dt=1/60,
            gpu_completion_in_frame=True,setup_seconds=setup,python=platform.python_version(),
            gl={str(k):glGetString(v).decode() for k,v in [('vendor',GL_VENDOR),('renderer',GL_RENDERER),('version',GL_VERSION)]},
            timings={k:stats(v) for k,v in metrics.items()},fps=1000/np.mean(metrics['frame']),
            input_queue_to_gpu_complete=stats(input_delays),memory_samples=mem,
            frame_blocks=[stats(metrics['frame'][i:i+60]) for i in range(0,args.frames,60)],
            indexed_draws_per_frame=stats(draws),instances=len(visual.sync(0,ui.preview_profile(session))),
            source_sha256={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in
                ('python/renderer.py','python/platformer/ui.py','python/platformer/visuals.py','python/platformer/controller.py','web/shared/course.json')})
        (out/f'python-{args.label}-{args.scene}.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report,indent=2),flush=True)
    finally:pygame.quit()


if __name__=='__main__':main()
