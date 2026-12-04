"""M1-e容量曲線ランナーとcapacity_curveの検査。"""
import json
import unittest

from nichika.capacity import capacity_curve
from nichika.m1e import run_m1e
from nichika.subjects import ExactProductSubject, MLPSubject
from nichika.verdict import VERDICT_A, classify


def _small_kwargs():
    return {"thetas": (0.2,), "n_x": 8, "n_g": 6, "opt_n_x": 5, "opt_n_g": 4, "iters": 10}


class TestCapacityCurve(unittest.TestCase):
    def test_exact_identity_stays_closed(self):
        """陽性対照は恒等段で閉じ、線形段も閉じたままである。"""
        r = capacity_curve(ExactProductSubject(), **_small_kwargs())
        self.assertTrue(all(m.consistency_med < 0.05 for m in r.linear_profile.values()))
        self.assertTrue(all(m.consistency_med < 0.05 for m in r.identity_profile.values()))

    def test_linear_never_worsens_median_consistency(self):
        """最適化の受理条件により線形段のmax-theta一貫性は恒等段の中央値を大きくしない。"""
        subject = MLPSubject([8, 12, 4], seed=53)
        r = capacity_curve(subject, seed=7, **_small_kwargs())
        id_cons = [m.consistency_med for m in r.identity_profile.values()]
        lin_cons = [m.consistency_med for m in r.linear_profile.values()]
        self.assertLessEqual(max(lin_cons), max(id_cons) + 0.05)

    def test_determinism(self):
        """同一乱数種は同一のゲージAを返す。"""
        kw = dict(_small_kwargs())
        a = capacity_curve(MLPSubject([8, 12, 4], seed=53), seed=11, **kw)
        b = capacity_curve(MLPSubject([8, 12, 4], seed=53), seed=11, **kw)
        self.assertEqual(a.A, b.A)

    def test_action_mode(self):
        """第2タスク(作用回帰・固定q)でも曲線が測れる。"""
        subject = MLPSubject([8, 24, 24, 4], seed=53)
        subject.train(steps=40, seed=54, task="action")
        r = capacity_curve(subject, mode="action", q=(1.0, 0.0, 0.0, 0.0), **_small_kwargs())
        self.assertEqual(len(r.linear_profile), 1)

    def test_ratio_guard_rejects_contraction(self):
        """較正比が下限を割る提案は恒等から動かない(収縮の偽回復排除)。"""
        r = capacity_curve(
            ExactProductSubject(), thetas=(0.2,), n_x=8, n_g=6, opt_n_x=3, opt_n_g=2, iters=0
        )
        self.assertEqual(
            r.A,
            tuple(tuple((1.0 if i == j else 0.0) for j in range(4)) for i in range(4)),
        )

    def test_unknown_mode_raises(self):
        with self.assertRaises(ValueError):
            capacity_curve(ExactProductSubject(), mode="unknown", **_small_kwargs())


class TestRunM1e(unittest.TestCase):
    def test_product_structure(self):
        report = run_m1e("product", steps=40, **_small_kwargs())
        self.assertEqual(report["task"], "product")
        self.assertEqual(report["version"], "m1e-2026-12-04")
        self.assertEqual(report["verdict_identity"], "NON_CLOSURE")
        self.assertIn(report["classification"], ("B", "UNSEPARATED_LINEAR"))
        for stage in ("identity_per_theta", "linear_per_theta"):
            pt = report[stage]["0.2"]
            for key in ("nontriv_med", "consistency_med", "hom_med", "cross_null_med"):
                self.assertIn(key, pt)
        self.assertEqual(len(report["A"]), 4)
        json.dumps(report, ensure_ascii=False)

    def test_action_uses_middle_angle(self):
        report = run_m1e("action", steps=20, **_small_kwargs())
        self.assertEqual(report["task2_angle_rad"], 1.4)

    def test_unknown_task_raises(self):
        with self.assertRaises(ValueError):
            run_m1e("unknown", steps=20, **_small_kwargs())

    def test_positive_control_classification_is_b(self):
        """厳密被験体は線形段で判定Aに相当し、分類(B)が返る。"""
        r = capacity_curve(ExactProductSubject(), **_small_kwargs())
        self.assertEqual(classify(r.linear_profile), VERDICT_A)


if __name__ == "__main__":
    unittest.main()
