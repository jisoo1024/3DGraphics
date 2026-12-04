"""Wider landing links with unchanged footprints and no floating rope tutorial."""
import math
import unittest
import numpy as np
from .stages import STAGES,PLATFORM_WIDTH,COURSE_TUNING


class PlatformSpacingTests(unittest.TestCase):
    def test_both_courses_and_the_rope_approach_have_wider_links(self):
        first,second=STAGES
        self.assertAlmostEqual(math.dist(first.route[3][::2],first.route[4][::2]),1.98)
        self.assertEqual(len(second.sections),5)
        for a,b in zip(first.route[17:23],first.route[18:24]):
            self.assertAlmostEqual(abs(b[2]-a[2]),2.1)
        for box in first.boxes:
            if box.name.isdecimal():
                np.testing.assert_allclose(np.asarray(box.hi)[[0,2]]-np.asarray(box.lo)[[0,2]],PLATFORM_WIDTH)

    def test_rope_transfer_reach_and_landing_clearances_are_preserved(self):
        stage=STAGES[0]
        self.assertEqual(stage.hints,())
        self.assertEqual(COURSE_TUNING.rope_spacing,1.0)
        for a,b in zip(stage.ropes,stage.ropes[1:]):
            self.assertLess(math.hypot(b.x-a.x,b.z-a.z),1.2)
