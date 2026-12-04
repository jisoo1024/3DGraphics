import unittest
from unittest.mock import Mock
import numpy as np
from .forest_assets import ForestAssets
from .portal_visual import portal_instance

class PortalVisualTests(unittest.TestCase):
    def test_light_plume_is_volumetric_translucent_and_keeps_trigger(self):
        portal=portal_instance(ForestAssets(Mock()),(2,3,4))
        size=np.ptp(portal.model.bounds,axis=0)
        self.assertGreater(size[2],1.4)
        self.assertGreater(size[1],2.4)
        self.assertEqual(portal.metadata['collider_type'],'trigger_AABB')
        self.assertEqual(portal.metadata['collider_min'],[-.7,0,-.4])
        self.assertTrue(all(m['alphaMode']=='BLEND' for m in portal.model.json['materials']))
        self.assertTrue(all(m['emissiveFactor'][0]>0 for m in portal.model.json['materials']))
        self.assertLess(portal.opacity,1)
        self.assertGreater(portal.emission,1)
        self.assertFalse(portal.casts_shadow)
