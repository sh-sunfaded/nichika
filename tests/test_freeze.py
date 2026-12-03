"""FREEZE.md封印ブロックの検査。SHA-256再計算と定数の突合。"""
import hashlib
import json
import os
import unittest

from nichika.measure import DEFAULT_THETAS, TASK2_ANGLES_RAD, TASK2_AXIS
from nichika import verdict

_FREEZE_PATH = os.path.join(os.path.dirname(__file__), "..", "FREEZE.md")


def _load_block():
    with open(_FREEZE_PATH, encoding="utf-8") as fh:
        text = fh.read()
    start = text.index("```json\n") + len("```json\n")
    end = text.index("\n```", start)
    return json.loads(text[start:end])


class TestFreeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.block = _load_block()

    def test_version(self):
        self.assertEqual(self.block["version"], "m1c-2026-12-03")

    def test_thresholds_match_code(self):
        t = self.block["thresholds"]
        self.assertEqual(t["consistency_ceiling"], verdict.CONSISTENCY_CEILING)
        self.assertEqual(t["hom_ceiling"], verdict.HOM_CEILING)
        self.assertEqual(t["nontrivial_ratio_floor"], verdict.NONTRIVIAL_RATIO_FLOOR)

    def test_sweep_matches_code(self):
        s = self.block["sweep"]
        self.assertEqual(s["thetas"], list(DEFAULT_THETAS))
        self.assertEqual(s["n_x"], 40)
        self.assertEqual(s["n_g"], 30)

    def test_cross_null_is_report_only(self):
        self.assertEqual(self.block["cross_null"]["role"], "report-only")
        self.assertEqual(self.block["cross_null"]["rule"], "(i+7)%n_g")

    def test_task2_matches_code(self):
        t2 = self.block["task2"]
        self.assertEqual(t2["mode"], "action")
        self.assertEqual(t2["angles_rad"], list(TASK2_ANGLES_RAD))
        self.assertEqual(t2["axis"], list(TASK2_AXIS))

    def test_calibration_formula(self):
        import math

        self.assertEqual(self.block["calibration"], "2*sin(theta/4)")
        self.assertAlmostEqual(verdict.calib(0.4), 2.0 * math.sin(0.4 / 4.0))

    def test_analysis_file_hashes(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        for rel, expected in self.block["analysis_files"].items():
            path = os.path.join(root, rel)
            actual = hashlib.sha256(open(path, "rb").read()).hexdigest()
            self.assertEqual(actual, expected, rel)


if __name__ == "__main__":
    unittest.main()
