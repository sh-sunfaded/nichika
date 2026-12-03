"""容量探針の検査。両側ラッパーの不変性定理(距離保存)を機械保証する。"""
import unittest

from nichika.capacity import capacity_probe
from nichika.subjects import ExactProductSubject, MLPSubject


class TestCapacity(unittest.TestCase):
    def test_exact_identity_is_optimal(self):
        """陽性対照は恒等で既に閉じている(一貫性ほぼ0)。"""
        r = capacity_probe(ExactProductSubject(), theta=0.2, seed=51, iters=10)
        self.assertLess(r.identity_consistency, 0.02)

    def test_two_sided_wrapper_invariance(self):
        """不変性定理: 両側ラッパーは一貫性を変えられない(共役は距離保存)。"""
        for subject, seed in ((ExactProductSubject(), 52), (MLPSubject([8, 12, 4], seed=53), 54)):
            r = capacity_probe(subject, theta=0.2, seed=seed, iters=25)
            self.assertAlmostEqual(r.two_sided_consistency, r.identity_consistency, delta=1e-6)

    def test_linear_wrapper_never_worsens(self):
        """固定線形写像の山登りは受理条件により恒等より悪くならない。"""
        r = capacity_probe(MLPSubject([8, 12, 4], seed=55), theta=0.2, seed=56, iters=20)
        self.assertLessEqual(r.linear_consistency, r.identity_consistency + 1e-6)


if __name__ == "__main__":
    unittest.main()
