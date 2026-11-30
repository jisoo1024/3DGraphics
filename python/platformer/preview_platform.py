"""Render the exported platform through the game's actual OpenGL renderer.

Run from python/: .venv/Scripts/python -m platformer.preview_platform
"""
from pathlib import Path

import numpy as np
import pygame
from OpenGL.GL import GL_RGB, GL_UNSIGNED_BYTE, glReadPixels

from camera import look_at, perspective
from renderer import Renderer
from scene import ROOT
from .controller import StaticBox
from .resources import Resources


def main():
    pygame.display.init()
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.set_mode((960,720), pygame.OPENGL | pygame.DOUBLEBUF | pygame.HIDDEN)
    try:
        renderer = Renderer(960,720)
        renderer.materials_enabled = True
        renderer.fog = np.array((.17,.23,.22))
        art = Resources(renderer).platform(StaticBox('1',(-.5,-.3,-.2),(.5,0,.2)))
        target = np.array((0,-.3,0))
        output = Path(ROOT) / 'docs/platform-validation'
        output.mkdir(parents=True,exist_ok=True)
        for name, eye in [('platform-top',(1.7,1.4,2)), ('platform-side',(1.7,.25,2))]:
            eye = np.array(eye)
            renderer.render([art],look_at(eye,target),perspective(42,960/720,.01,100),eye,target)
            pixels = glReadPixels(0,0,960,720,GL_RGB,GL_UNSIGNED_BYTE)
            pygame.image.save(pygame.image.frombytes(pixels,(960,720),'RGB',True),str(output/(name+'.png')))
            pygame.display.flip()
        print('Rendered exported GLB in game renderer: top and side previews')
    finally:
        pygame.quit()


if __name__ == '__main__':
    main()
