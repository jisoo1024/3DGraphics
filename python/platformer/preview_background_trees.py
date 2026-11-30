"""Render module lineup and stacked trees using the existing game renderer."""
from pathlib import Path

import numpy as np
import pygame
from OpenGL.GL import GL_RGB, GL_UNSIGNED_BYTE, glReadPixels

from camera import look_at, perspective
from renderer import Renderer
from scene import ROOT
from .background_trees import BackgroundTrees


def main():
    pygame.display.init()
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.set_mode((1280,960),pygame.OPENGL | pygame.DOUBLEBUF | pygame.HIDDEN)
    try:
        renderer=Renderer(1280,960); renderer.materials_enabled=True
        renderer.fog=np.array((.17,.23,.22))
        kit=BackgroundTrees(renderer)
        output=Path(ROOT)/'docs/background-trees-validation'; output.mkdir(parents=True,exist_ok=True)
        scenes=[
            ('stack',kit.assemble(mid_count=5), (9,7,15), (0,4.7,0)),
            ('seam',kit.assemble(mid_count=3,decorations=False), (2.6,2.6,3.6), (0,2.3,0)),
            ('modules',[kit.instance('Tree_Base',(-3,0,0)),kit.instance('Tree_Trunk_Mid',(-1,0,0)),
                        kit.instance('Tree_Top',(1,0,0)),kit.instance('Tree_Branch_Attach',(3,0,0)),
                        kit.instance('Tree_Vine_Attach',(4,1.5,0))], (5,4.7,11), (.4,.7,0)),
        ]
        for name,drawn,eye,target in scenes:
            eye=np.array(eye,dtype=float); target=np.array(target,dtype=float)
            renderer.render(drawn,look_at(eye,target),perspective(43,1280/960,.01,100),eye,target)
            pixels=glReadPixels(0,0,1280,960,GL_RGB,GL_UNSIGNED_BYTE)
            pygame.image.save(pygame.image.frombytes(pixels,(1280,960),'RGB',True),str(output/(name+'.png')))
            pygame.display.flip()
        print(f'Rendered 3 tree previews; {len(kit.models)} shared GLB models')
    finally:
        pygame.quit()


if __name__=='__main__':
    main()
