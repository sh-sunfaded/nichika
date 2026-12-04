"""M1-f高段容量曲線ランナーの検査。部品分割実行は単一実行と完全一致する。"""
import json
import unittest

from nichika.m1f import (
    cutoff_condition_1,
    classify_curve,
    assemble_report,
    high_stages,
    identity_profile_of,
    linear16_repro,
    remeasure_linear16,
    run_m1f,
    task_q,
    train_subject,
)
from nichika.measure import TASK2_ANGLES_RAD, TASK2_AXIS
from nichika.quat import rotation_q


def _small_kwargs():
    return {
        "steps": 20,
        "thetas": (0.2,),
        "n_x": 6,
        "n_g": 5,
        "opt_n_x": 4,
        "opt_n_g": 3,
        "iters": 5,
        "linear_iters": 5,
        "rungs": ("affine20",),
    }


class TestTaskQ(unittest.TestCase):
    def test_product_is_none(self):
        self.assertIsNone(task_q("product"))

    def test_action_is_middle_angle(self):
        expected = rotation_q(TASK2_ANGLES_RAD[1], TASK2_AXIS)
        self.assertEqual(task_q("action"), expected)

    def test_unknown_raises(self):
        with self.assertRaises(ValueError):
            task_q("unknown")


class TestClassifyAndCutoff(unittest.TestCase):
    def test_classify_curve(self):
        self.assertEqual(classify_curve([("linear16", "NON_CLOSURE")]), "C")
        self.assertEqual(
            classify_curve([("linear16", "NON_CLOSURE"), ("affine20", "A")]), "B"
        )
        self.assertEqual(classify_curve([("hidden48", "A")]), "B")

    def test_cutoff_condition_1(self):
        self.assertTrue(cutoff_condition_1("product", "C"))
        self.assertFalse(cutoff_condition_1("product", "B"))
        self.assertFalse(cutoff_condition_1("action", "C"))


class TestRunM1f(unittest.TestCase):
    def test_smoke_product(self):
        report = run_m1f("product", **_small_kwargs())
        self.assertEqual(report["version"], "m1f-2026-12-04")
        self.assertEqual(report["task"], "product")
        self.assertIsNone(report["task2_angle_rad"])
        self.assertIn(report["classification"], ("B", "C"))
        self.assertEqual(len(report["curve_points"]), 5)
        self.assertEqual(report["seeds"]["measure"], 9802)
        self.assertIn("preregistration", report)
        json.dumps(report, ensure_ascii=False)

    def test_smoke_action_angle(self):
        report = run_m1f("action", **_small_kwargs())
        self.assertEqual(report["task2_angle_rad"], 1.4)
        self.assertIn(report["classification"], ("B", "C"))

    def test_unknown_task_raises(self):
        with self.assertRaises(ValueError):
            run_m1f("unknown", **_small_kwargs())

    def test_split_run_equals_single_run(self):
        """部品(学習・16点再現・再測定・高段・恒等・組立)はrun_m1fと完全一致する。"""
        kw = _small_kwargs()
        single = run_m1f("product", **kw)
        subject = train_subject("product", kw["steps"])
        curve16, repro16 = linear16_repro(
            subject, "product", thetas=kw["thetas"], n_x=kw["n_x"], n_g=kw["n_g"], linear_iters=kw["linear_iters"]
        )
        profile16, verdict16 = remeasure_linear16(
            subject, curve16, "product", thetas=kw["thetas"], n_x=kw["n_x"], n_g=kw["n_g"]
        )
        stages = high_stages(
            subject, "affine20", "product",
            lambdas=(0.0, 0.01, 0.1), thetas=kw["thetas"],
            opt_n_x=kw["opt_n_x"], opt_n_g=kw["opt_n_g"], n_x=kw["n_x"], n_g=kw["n_g"], iters=kw["iters"],
        )
        identity_profile = identity_profile_of(
            subject, "product", thetas=kw["thetas"], n_x=kw["n_x"], n_g=kw["n_g"]
        )
        split = assemble_report(
            "product", kw["steps"], thetas=kw["thetas"], lambdas=(0.0, 0.01, 0.1),
            repro16=repro16, profile16=profile16, verdict16=verdict16,
            identity_profile=identity_profile, stages=stages,
        )
        self.assertEqual(split, single)


if __name__ == "__main__":
    unittest.main()
