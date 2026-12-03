"""測定本体のオラクル検査。自明コサイクルの罠の回帰試験を含む。"""
import unittest

from nichika.measure import measure
from nichika.subjects import ConstantSubject, ExactProductSubject, MLPSubject
from nichika.quat import perturb, qdist, qinv, qmul, rand_unit_q
import math
import random


class TestMeasure(unittest.TestCase):
    def test_exact_subject_closes(self):
        """陽性対照: 一貫性・準同型性ともほぼ0。"""
        per = measure(ExactProductSubject(), thetas=(0.2,), seed=31)
        m = per[0.2]
        self.assertLess(m.consistency_med, 0.02)
        self.assertLess(m.hom_med, 0.02)

    def test_exact_calibration_value(self):
        """較正点: 陽性対照の非自明性は 2sin(θ/4) に一致。"""
        per = measure(ExactProductSubject(), thetas=(0.2,), seed=32)
        self.assertAlmostEqual(per[0.2].nontriv_med, 2.0 * math.sin(0.05), delta=0.02)

    def test_exact_cross_null_has_information(self):
        per = measure(ExactProductSubject(), thetas=(0.2,), seed=33)
        self.assertGreater(per[0.2].cross_null_med, 1.0)

    def test_constant_collapses_to_zero(self):
        per = measure(ConstantSubject((0.3, 0.4, -0.5, 0.2)), thetas=(0.2,), seed=34)
        m = per[0.2]
        self.assertLess(m.nontriv_med, 1e-6)
        self.assertLess(m.consistency_med, 1e-6)

    def test_random_net_fails_consistency(self):
        """罠の回帰試験: 乱数被験体は一貫性で失格する。

        素朴な合成一致rでは任意の被験体が通ってしまう(自明コサイクルの罠)。
        一貫性が陽性対照と乱数被験体を分離することを機械保証する。
        """
        per = measure(MLPSubject([8, 12, 4], seed=35), thetas=(0.2,), seed=36)
        m = per[0.2]
        self.assertGreater(m.consistency_med, 0.5)

    def test_deterministic_given_seed(self):
        f = MLPSubject([8, 12, 4], seed=37)
        a = measure(f, thetas=(0.1,), n_x=10, n_g=8, seed=38)
        b = measure(f, thetas=(0.1,), n_x=10, n_g=8, seed=38)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
