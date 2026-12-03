"""判定器の検査。文言はFREEZE.mdの凍結版。"""
import unittest

from nichika.measure import measure
from nichika.subjects import ConstantSubject, ExactProductSubject, MLPSubject
from nichika.verdict import VERDICT_A, VERDICT_D, VERDICT_NON_CLOSURE, classify


class TestVerdict(unittest.TestCase):
    def _profile(self, f, seed):
        return measure(f, thetas=(0.05, 0.1, 0.2, 0.4), seed=seed)

    def test_exact_is_a(self):
        self.assertEqual(classify(self._profile(ExactProductSubject(), 41)), VERDICT_A)

    def test_constant_is_d(self):
        self.assertEqual(classify(self._profile(ConstantSubject((0.1, 0.2, 0.3, 0.4)), 42)), VERDICT_D)

    def test_random_is_non_closure(self):
        self.assertEqual(classify(self._profile(MLPSubject([8, 12, 4], seed=43), 44)), VERDICT_NON_CLOSURE)



    def test_hom_ceiling_frozen(self):
        """凍結定数(2026-12-03採決): 準同型性の閾値は0.10。"""
        from nichika.verdict import HOM_CEILING
        self.assertEqual(HOM_CEILING, 0.10)

    def test_all_theta_acceptance(self):
        """全区間条件(設計書1.7): 中央値が閾値内でも1区間で超えれば受理しない。"""
        from nichika.measure import MeasuredTheta
        good = lambda t: MeasuredTheta(theta=t, nontriv_med=0.1, consistency_med=0.01, hom_med=0.01, cross_null_med=1.4)
        bad = MeasuredTheta(theta=0.4, nontriv_med=0.1, consistency_med=0.5, hom_med=0.01, cross_null_med=1.4)
        prof = {t: good(t) for t in (0.05, 0.1, 0.2)}
        prof[0.4] = bad
        self.assertEqual(classify(prof), VERDICT_NON_CLOSURE)


if __name__ == "__main__":
    unittest.main()
