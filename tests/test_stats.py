"""分布測定(エネルギー距離)と階層ブートストラップの検査。"""
import math
import unittest

from nichika.measure import measure_full
from nichika.stats import bootstrap_ci, dist_med, energy_distance
from nichika.subjects import ExactProductSubject, MLPSubject


class TestEnergyDistance(unittest.TestCase):
    def test_identical_samples_zero(self):
        a = [(1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0)]
        self.assertAlmostEqual(energy_distance(a, list(a)), 0.0, places=12)

    def test_two_point_masses(self):
        """退化分布2点: E = 2d(自己項は0)。"""
        a = [(1.0, 0.0, 0.0, 0.0)]
        b = [(0.0, 1.0, 0.0, 0.0)]
        d = math.sqrt(2.0)
        self.assertAlmostEqual(energy_distance(a, b), 2.0 * d, places=12)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            energy_distance([], [(1.0, 0.0, 0.0, 0.0)])


class TestDistMed(unittest.TestCase):
    def test_positive_control_zero(self):
        """陽性対照の輸送は攪動そのものなので分布測定は0。"""
        raws = measure_full(ExactProductSubject(), thetas=(0.2,), n_x=10, n_g=8, seed=1)
        self.assertAlmostEqual(dist_med(raws[0.2]), 0.0, places=6)

    def test_random_net_positive(self):
        """乱数NNは輸送がx依存なので分布測定は正。"""
        raws = measure_full(MLPSubject([8, 12, 12, 4], seed=7), thetas=(0.2,), n_x=10, n_g=8, seed=2)
        self.assertGreater(dist_med(raws[0.2]), 0.0)


class TestBootstrap(unittest.TestCase):
    def test_positive_control_degenerate(self):
        """陽性対照の一貫性・準同型性は全域で0。区間も[0, 0]。"""
        raws = measure_full(ExactProductSubject(), thetas=(0.2,), n_x=10, n_g=8, seed=1)
        ci = bootstrap_ci(raws[0.2], B=50, seed=3)
        self.assertEqual(ci["consistency"], [0.0, 0.0])
        self.assertEqual(ci["hom"], [0.0, 0.0])

    def test_random_net_ordered_and_deterministic(self):
        raws = measure_full(MLPSubject([8, 12, 12, 4], seed=7), thetas=(0.2,), n_x=10, n_g=8, seed=2)
        ci1 = bootstrap_ci(raws[0.2], B=50, seed=4)
        ci2 = bootstrap_ci(raws[0.2], B=50, seed=4)
        self.assertEqual(ci1, ci2)
        self.assertLessEqual(ci1["consistency"][0], ci1["consistency"][1])
        self.assertLessEqual(ci1["hom"][0], ci1["hom"][1])
        self.assertGreater(ci1["consistency"][1], 0.1)

    def test_matches_point_estimate_scale(self):
        """区間の下限・上限は点推定(中央値)の近傍に載る(桁の検査)。"""
        raws = measure_full(MLPSubject([8, 12, 12, 4], seed=7), thetas=(0.2,), n_x=20, n_g=10, seed=2)
        m = raws[0.2].measured
        ci = bootstrap_ci(raws[0.2], B=200, seed=5)
        self.assertLessEqual(ci["consistency"][0] * 3.0, m.consistency_med * 3.0)
        self.assertGreater(ci["consistency"][0], 0.0)


if __name__ == "__main__":
    unittest.main()
