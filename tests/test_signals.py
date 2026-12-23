import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import signals as sg


def rotation(axis, degrees):
    a = np.radians(degrees)
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4)
    i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]
    m[i, i] = m[j, j] = c
    m[i, j], m[j, i] = -s, s
    return m


class SignalsTest(unittest.TestCase):
    def test_head_angles_one_axis_at_a_time(self):
        for axis, name in (('x', 'head_pitch'), ('y', 'head_yaw'), ('z', 'head_roll')):
            angles = sg.head_angles(rotation(axis, 20))
            for key, value in angles.items():
                self.assertAlmostEqual(value, 20 if key == name else 0, places=5)

    def test_head_angles_ignore_scale(self):
        matrix = rotation('y', 15)
        matrix[:3, :3] *= 3
        self.assertAlmostEqual(sg.head_angles(matrix)['head_yaw'], 15, places=5)

    def test_blink_counted_once_and_survives_missing_frames(self):
        blink = [0.1, 0.6, 0.4, 0.7, np.nan, 0.2, 0.1, 0.8, 0.1]
        self.assertEqual(sg.count_blinks(blink), [1, 7])

    def test_speed(self):
        result = sg.speed([[0, 0], [3, 4], [np.nan, np.nan]], fps=10)
        self.assertTrue(np.isnan(result[0]))
        self.assertEqual(result[1], 50)
        self.assertTrue(np.isnan(result[2]))

    def test_deviation_uses_only_the_baseline(self):
        result = sg.deviation_from_baseline([1, 1, 1, 3], baseline_frames=3, min_scale=0.5)
        np.testing.assert_allclose(result, [0, 0, 0, 4])

    def test_deviation_without_baseline_is_nan(self):
        self.assertTrue(np.isnan(sg.deviation_from_baseline([np.nan, 2], 1, 0.1)).all())

    def test_gaze_sign(self):
        signals = sg.face_signals({'eyeLookOutLeft': 1, 'eyeLookInRight': 1})
        self.assertEqual(signals['gaze_x'], 1)

    def test_level_shoulders(self):
        self.assertEqual(sg.shoulder_tilt((200, 50), (100, 50)), 0)


if __name__ == '__main__':
    unittest.main()
