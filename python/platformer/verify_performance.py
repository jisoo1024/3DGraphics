"""Real GL regression: original vs batched scene pixels and exact HUD uploads."""
import json
from pathlib import Path
import numpy as np
import pygame
from OpenGL.GL import *
from renderer import Renderer
from camera import look_at,perspective
from scene import ROOT
from .resources import Resources
from .stages import STAGES
from .world import StageWorld
from .visuals import StageVisual
from .ui import UI


def main():
 pygame.init()
 pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
 pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
 pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_CORE)
 pygame.display.set_mode((1280,720),pygame.OPENGL|pygame.DOUBLEBUF|pygame.HIDDEN)
 try:
  renderer=Renderer(1280,720);resources=Resources(renderer);world=StageWorld(STAGES[1]);visual=StageVisual(resources,world)
  drawn=visual.sync(0,{});dynamic=drawn[len(visual.static_draw):];results=[]
  center=world.player.pos;target=center+(0,1,0);proj=perspective(55,1280/720,.1,300)
  for offset in [(0,5,9),(9,5,0),(0,5,-9),(-9,5,0)]:
   eye=target+offset;view=look_at(eye,target)
   images=[]
   for instances in [visual.static+dynamic,drawn]:
    renderer.render(instances,view,proj,eye,center);glFinish()
    images.append(np.frombuffer(glReadPixels(0,0,1280,720,GL_RGB,GL_UNSIGNED_BYTE),np.uint8).copy())
   delta=np.abs(images[0].astype(int)-images[1].astype(int))
   results.append(dict(camera=offset,mean_channel_difference=float(delta.mean()),max_channel_difference=int(delta.max()),changed_channels=int(np.count_nonzero(delta))))
   # Float32 baked transforms can differ by a few rasterization-edge pixels.
   assert delta.mean()<.1,results[-1]
  ui=UI(renderer,1280,720)
  def check_hud():
   ui.upload();glBindTexture(GL_TEXTURE_2D,ui.texture)
   pixels=glGetTexImage(GL_TEXTURE_2D,0,GL_RGBA,GL_UNSIGNED_BYTE)
   assert bytes(pixels)==pygame.image.tobytes(ui.surface,'RGBA')
  ui.surface.fill((21,43,65,87));check_hud();check_hud()
  ui.surface.fill((230,40,60,180),pygame.Rect(121,33,15,22));check_hud()
  ui.resize(960,640);ui.surface.fill((4,80,130,240));check_hud()
  Path(ROOT,'docs/performance/python-quality.json').write_text(json.dumps(dict(cameras=results,hud='full, unchanged, partial region, resize: exact GPU texture bytes'),indent=2))
  print('PASS four camera comparisons and exact full/unchanged/partial/resized HUD GPU uploads',results)
 finally:pygame.quit()


if __name__=='__main__':main()
