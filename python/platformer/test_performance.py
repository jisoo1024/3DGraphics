"""Quality and lifetime contracts for static batching (no GL context needed)."""
import unittest
from unittest.mock import Mock
import numpy as np
from camera import look_at,ortho,perspective
from scene import Instance
from .geometry import BoxModel
from .resources import Resources
from .static_batch import StaticSceneBatch


def triangles(model):return sum(len(p.indices)//3 for mesh in model.meshes for p in mesh)


class StaticBatchTests(unittest.TestCase):
    def test_keeps_triangles_uvs_normals_and_linear_material_colors(self):
        a=Instance(BoxModel((1,2,1),'#80a050'),(2,1,-3),s=2)
        b=Instance(BoxModel((1,1,1),'#c08050'),(-4,0,2),rot_y_deg=30)
        b.tint=np.array((.5,1,.75,1))
        model=StaticSceneBatch([a,b])
        self.assertEqual(triangles(model),triangles(a.model)+triangles(b.model))
        self.assertEqual(len(model.materials),1)  # palette is on vertices, no extra draws per colour
        expected=[];actual=[]
        for inst in (a,b):
            matrix=inst.matrix();tint=getattr(inst,'tint',np.ones(4))
            for p in inst.model.meshes[0]:
                for index in p.indices:
                    expected.append(tuple(np.round(np.r_[p.position[index]@matrix[:3,:3].T+matrix[:3,3],
                        p.normal[index]@np.linalg.inv(matrix[:3,:3]),p.uv[index],inst.model.materials[p.material]['color']*tint].astype(np.float32),5)))
        for mesh in model.meshes:
            for p in mesh:
                for index in p.indices:actual.append(tuple(np.round(np.r_[p.position[index],p.normal[index],p.uv[index],p.vertex_colors[index]],5)))
        self.assertCountEqual(expected,actual)

    def test_restarts_reuse_model_and_upload_instead_of_accumulating_resources(self):
        renderer=Mock();resources=Resources(renderer)
        source=BoxModel((1,1,1),'#80a050')
        a=resources.batch_static([Instance(source,(1,0,0))])[0]
        b=resources.batch_static([Instance(source,(1,0,0))])[0]
        self.assertIs(a.model,b.model);self.assertEqual(len(resources.scene_batches),1)
        self.assertIsNot(a,b)
        renderer.upload.assert_called_once()
        tinted=Instance(source,(1,0,0));tinted.tint=np.array((.5,1,1,1))
        c=resources.batch_static([tinted])[0]
        self.assertIsNot(a.model,c.model)

    def test_offscreen_shadow_caster_stays_inside_light_frustum(self):
        m=StaticSceneBatch([Instance(BoxModel((1,1,1),'#80a050'),(12,0,0))])
        def visible(vp):
            c=m.cull_corners@vp.T;w=c[:,:,3:4]
            return ~np.any(np.all(c[:,:,:3]<-w,axis=1)|np.all(c[:,:,:3]>w,axis=1),axis=1)
        view=look_at((0,2,5),(0,0,0))
        self.assertFalse(visible(perspective(55,1,.1,100)@view).any())
        self.assertTrue(visible(ortho(-24,24,-24,24,1,140)@look_at((0,40,30),(0,0,0))).all())

    def test_restarting_live_stages_reuses_baked_gpu_models(self):
        from .stages import STAGES
        from .world import StageWorld
        from .visuals import StageVisual
        renderer=Mock();resources=Resources(renderer)
        models=[StageVisual(resources,StageWorld(s)).static_draw[0].model for s in STAGES]
        uploaded=renderer.upload.call_count
        batch_count=len(resources.scene_batches)
        for _ in range(3):
            for stage,model in zip(STAGES,models):
                self.assertIs(StageVisual(resources,StageWorld(stage)).static_draw[0].model,model)
        self.assertEqual(len(resources.scene_batches),batch_count)
        self.assertEqual(renderer.upload.call_count,uploaded)


if __name__=='__main__':unittest.main()
