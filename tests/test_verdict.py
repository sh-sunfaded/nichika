"""判定(仮)の検査。文言は凍結前・仮である点はREADMEに明記。"""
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


if __name__ == "__main__":
    unittest.main()
