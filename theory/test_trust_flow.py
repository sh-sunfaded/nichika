"""理論文書(THEORY-TRUST.md)の数値と小スクリプトの整合を確かめる小テスト。

実行: python3 -m unittest discover -s theory -v
(CIは tests/ だけを走らせるので、この試験はCIの対象外。手元で走らせる。)
"""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import trust_flow as tf  # noqa: E402


class TestSources(unittest.TestCase):
    """第3節の材料が正本の値と一致すること(指示書3.1・3.2の写し)。"""

    def test_existing_arms_match_task_section3(self):
        arms = {(r["point"], r["arm"]): r for r in tf.existing_arms()}
        expect = {
            ("width2x", "plain"): (0.262, 0.166747),
            ("width2x", "kappa"): (0.366, 0.147270),
            ("both2x", "plain"): (0.912, 0.126574),
            ("both2x", "kappa"): (0.800, 0.137286),
            ("width3x", "plain"): (0.772, 0.140228),
            ("width3x", "kappa"): (0.676, 0.144516),
            ("both3x", "plain"): (1.000, 0.085899),
            ("both3x", "kappa"): (1.000, 0.100497),
            ("both2x_s10800", "plain"): (0.358, 0.153846),
            ("both2x_s10800", "kappa"): (0.436, 0.149597),
            ("both2x_s11400", "plain"): (0.440, 0.150175),
            ("both2x_s11400", "kappa"): (0.352, 0.149223),
        }
        self.assertEqual(set(arms), set(expect))
        for key, (rate, m) in expect.items():
            r = arms[key]
            self.assertEqual(r["n"], 500, key)
            self.assertAlmostEqual(r["k"] / r["n"], rate, places=6, msg=key)
            self.assertAlmostEqual(r["M"], m, places=5, msg=key)

    def test_reduction_to_consistency_condition(self):
        """受理の4条件のうち準同型性は全腕で閾値0.10の1/10未満(拘束しない)。"""
        for key, v in tf.profiles().items():
            self.assertLess(v["hom_max"], 0.01, key)

    def test_target_positions(self):
        pos = {t["name"]: t for t in tf.targets_from_search()}
        self.assertAlmostEqual(pos["width2x_s21600"]["M_plain"], 0.150779, places=6)
        self.assertAlmostEqual(pos["width2x_s21600"]["M_kappa"], 0.149023, places=6)
        self.assertAlmostEqual(pos["width2x_s19200"]["M_plain"], 0.151492, places=6)
        self.assertAlmostEqual(pos["width2x_s19200"]["M_kappa"], 0.148608, places=6)
        self.assertAlmostEqual(pos["both2x_s10800b"]["M_plain"], 0.157827, places=6)
        self.assertIsNone(pos["both2x_s10800b"]["M_kappa"])

    def test_band_is_position_selection(self):
        """探索の非閉包16構成で、回復点ありは閾値に最も近い4構成だけ(第5.3節)。"""
        rows = [r for r in tf.band_table() if r["nonclosed"]]
        self.assertEqual(len(rows), 16)
        rec = [r for r in rows if r["status"] == "recovered"]
        non = [r for r in rows if r["status"] != "recovered"]
        self.assertEqual(len(rec), 4)
        self.assertLess(max(r["M_identity"] for r in rec), min(r["M_identity"] for r in non))


class TestModel(unittest.TestCase):
    def test_fit_recovers_synthetic(self):
        rng = random.Random(7)
        a0, b0 = -0.1, 60.0
        xs = [i * 0.004 - 0.03 for i in range(16)]
        ns = [4000] * len(xs)
        ks = [sum(1 for _ in range(n) if rng.random() < tf.Phi(a0 + b0 * x)) for x, n in zip(xs, ns)]
        a, b = tf.fit_probit(xs, ks, ns)
        self.assertAlmostEqual(a, a0, delta=0.05)
        self.assertAlmostEqual(b, b0, delta=4.0)

    def test_phi_inv(self):
        for p in (0.025, 0.3, 0.5, 0.9):
            self.assertAlmostEqual(tf.Phi(tf.Phi_inv(p)), p, places=9)

    def test_determinacy_definition(self):
        d = tf.determinacy(0.0, 50.0, 0.15, 0.14, 0.25, 0.0)
        self.assertAlmostEqual(d, 50.0 * 0.01 / (0.25 * math.sqrt(2.0)))


class TestRegisteredNumbers(unittest.TestCase):
    """第8節の事前登録の数値が、固定乱数種の再計算で再現すること。"""

    @classmethod
    def setUpClass(cls):
        cls.out = tf.predict(tf.existing_arms(), tf.targets_from_search())

    def test_curve(self):
        self.assertAlmostEqual(self.out["beta"], 0.00141, places=5)
        self.assertAlmostEqual(self.out["s"], 0.01724, places=5)
        self.assertAlmostEqual(self.out["sd_re"], 0.276, places=3)

    def test_p1_intervals(self):
        t = self.out["targets"]
        self.assertEqual([round(v * 500) for v in t["width2x_s21600"]["plain_pi"]], [120, 337])
        self.assertEqual([round(v * 500) for v in t["width2x_s19200"]["plain_pi"]], [112, 333])
        self.assertEqual([round(v * 500) for v in t["both2x_s10800b"]["plain_pi"]], [66, 264])

    def test_p2_interval(self):
        lo, hi = self.out["pooled_plain"]["pi"]
        self.assertEqual([round(lo * 1500), round(hi * 1500)], [401, 818])

    def test_no_sign_prediction_for_targets(self):
        for key in ("width2x_s21600", "width2x_s19200"):
            self.assertLess(self.out["targets"][key]["D"], 2.0, key)


if __name__ == "__main__":
    unittest.main()
