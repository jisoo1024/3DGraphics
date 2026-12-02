"""Capture the exported base through Pygame + the actual OpenGL renderer.

From python/: python -B -m platformer.preview_player_base
"""
import json
from pathlib import Path

import numpy as np
import pygame
from OpenGL.GL import (GL_RGB, GL_UNSIGNED_BYTE, GL_TEXTURE_2D,
                       GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_NEAREST,
                       glReadPixels, glBindTexture, glGetTexParameteriv)

from camera import look_at, perspective
from renderer import Renderer
from scene import ROOT
from .player_base import PlayerBaseAssets
from .controller import PlatformerController


def main():
    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.set_mode((560,620),pygame.OPENGL|pygame.DOUBLEBUF|pygame.HIDDEN)
    output = Path(ROOT)/'docs/player-base-validation'
    output.mkdir(parents=True,exist_ok=True)
    try:
        renderer = Renderer(560,620)
        renderer.materials_enabled = True
        renderer.fog = np.array((.14,.19,.22))
        kit = PlayerBaseAssets(renderer)
        body = kit.instance()
        report = dict(texture_filters=[],captures=[],collision_matches_controller=True)
        for mesh in kit.model.meshes:
            for p in mesh:
                glBindTexture(GL_TEXTURE_2D,p.gpu['tex'])
                filters = [int(glGetTexParameteriv(GL_TEXTURE_2D,v))
                           for v in (GL_TEXTURE_MIN_FILTER,GL_TEXTURE_MAG_FILTER)]
                assert filters == [GL_NEAREST,GL_NEAREST]
                report['texture_filters'].append(filters)
        font = pygame.font.Font(None,24)

        def capture(name, eye, state=None, time=0):
            body.state = None
            if state:
                body.play(state)
                body.update(time)
            eye = np.array(eye)
            target = np.array((0,.72,0))
            renderer.render([body],look_at(eye,target),perspective(34,560/620,.01,100),eye,target)
            pixels = glReadPixels(0,0,560,620,GL_RGB,GL_UNSIGNED_BYTE)
            result = pygame.image.frombytes(pixels,(560,620),'RGB',True)
            result.blit(font.render(name,True,(225,236,240)),(20,20))
            pygame.image.save(result,str(output/(name+'.png')))
            report['captures'].append(name+'.png')
            pygame.display.flip()
            return result

        views = [capture(n,e) for n,e in (
            ('Front',(0,.85,3.4)),('Three-quarter',(2,.98,3)),
            ('Side',(3.4,.85,0)),('Back',(0,.85,-3.4)))]
        sheet = pygame.Surface((560*4,620))
        for i,view in enumerate(views):sheet.blit(view,(i*560,0))
        pygame.image.save(sheet,str(output/'turnaround.png'))
        # Debug overlay is generated separately; it never enters render meshes.
        eye = np.array((2,.98,3))
        target = np.array((0,.72,0))
        rig = capture('Rig',eye)
        vp = perspective(34,560/620,.01,100) @ look_at(eye,target)
        def project(point):
            clip = vp @ np.r_[point,1]
            ndc = clip[:2]/clip[3]
            return (round((ndc[0]+1)*280),round((1-ndc[1])*310))
        lo,hi = body.collider()
        corners = [np.array((x,y,z)) for x in (lo[0],hi[0])
                   for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
        for i in range(8):
            for bit in (1,2,4):
                j = i ^ bit
                if i < j:pygame.draw.line(rig,(95,231,175),project(corners[i]),project(corners[j]),2)
        for name in body.metadata['attachment_points']:
            point = project(body.attachment(name))
            pygame.draw.circle(rig,(255,198,90),point,4)
            # Stack the legend to keep coincident Hair/Hat sockets readable.
            index = list(body.metadata['attachment_points']).index(name)
            end = (10,380+index*23)
            pygame.draw.line(rig,(160,140,90),point,end,1)
            rig.blit(font.render(name,True,(255,214,144)),end)
        rig.blit(font.render('Fixed AABB 0.64 x 1.40 x 0.64',True,(95,231,175)),(20,52))
        pygame.image.save(rig,str(output/'Rig.png'))
        states = []
        for name,time in [('Idle',1),('Walk',.1),('Jump',.18),('Fall',.3),('Land',.08)]:
            states.append(capture(name,(1.5,1,3.1),name,time))
            controller = PlatformerController((),spawn=(0,0,0))
            for heading in (0,.7,1.57):
                body.heading = heading
                for a,b in zip(body.collider(),controller.bounds()):
                    np.testing.assert_allclose(a,b)
            body.heading = 0
        sheet = pygame.Surface((560*5,620))
        for i,view in enumerate(states):sheet.blit(view,(i*560,0))
        pygame.image.save(sheet,str(output/'animations.png'))
        (output/'render-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('Verified actual OpenGL nearest sampling; saved turnaround and five animation previews')
    finally:
        pygame.quit()


if __name__ == '__main__':main()
