"""第2標準タスク(回転の作用回帰)の検査。注入規程は案α(2026-12-03採決)。

案α: ベクトル引数への左掛け注入、作用回転qを固定して測定する。
厳密対象の輸送は共役 delta = q・gamma・q^-1 となり、共役は距離を保存する
ため較正比はそのまま2sin(theta/4)に一致する。
"""
import math
import random
import unittest

from nichika.measure import measure, measure_layers
from nichika.quat import normalize, perturb, qdist, qinv, qmul, rand_pure_unit, rotation_q
from nichika.subjects import ConstantSubject, ExactActionSubject, ExactProductSubject, MLPSubject
from nichika.verdict import VERDICT_A, VERDICT_D, VERDICT_NON_CLOSURE, classify

Q = normalize((0.3, 0.5, -0.2, 0.7))


def _profile(f, seed):
    return measure(f, thetas=(0.05, 0.1, 0.2, 0.4), seed=seed, mode="action", q=Q)


class TestTask2(unittest.TestCase):
    def test_exact_action_is_a(self):
        self.assertEqual(classify(_profile(ExactActionSubject(), 71)), VERDICT_A)

    def test_exact_action_calibration(self):
        per = _profile(ExactActionSubject(), 72)
        for theta, m in per.items():
            self.assertAlmostEqual(m.nontriv_med, 2.0 * math.sin(theta / 4.0), delta=0.02)

    def test_exact_action_transport_is_conjugation(self):
        """輸送法則の直接オラクル: delta = q・gamma・q^-1。"""
        rng = random.Random(73)
        f = ExactActionSubject()
        for _ in range(20):
            x = list(Q) + list(rand_pure_unit(rng))
            g = perturb(rng, 0.2)
            perturbed = list(x[:4]) + list(qmul(g, tuple(x[4:])))
            delta = qmul(tuple(f(perturbed)), qinv(tuple(f(x))))
            expected = qmul(qmul(Q, g), qinv(Q))
            self.assertAlmostEqual(qdist(delta, expected), 0.0, places=10)

    def test_random_action_is_non_closure(self):
        self.assertEqual(classify(_profile(MLPSubject([8, 12, 12, 4], seed=74), 75)), VERDICT_NON_CLOSURE)

    def test_constant_action_is_d(self):
        self.assertEqual(classify(_profile(ConstantSubject(), 76)), VERDICT_D)

    def test_mlp_trains_action(self):
        f = MLPSubject([8, 16, 4], seed=77)
        before = f.mean_squared_error(task="action", seed=78, n=60)
        f.train(steps=60, batch=8, lr=0.05, seed=79, task="action")
        after = f.mean_squared_error(task="action", seed=78, n=60)
        self.assertLess(after, before)

    def test_action_mode_requires_q(self):
        with self.assertRaises(ValueError):
            measure(ExactActionSubject(), thetas=(0.2,), seed=81, mode="action")

    def test_rotation_q_roundtrip(self):
        """rotation_qは指定した回転角の単位四元数を返す。"""
        q = rotation_q(1.4, (0.2, 0.5, 0.8))
        self.assertAlmostEqual(math.sqrt(sum(c * c for c in q)), 1.0, places=12)
        self.assertAlmostEqual(2.0 * math.acos(q[0]), 1.4, places=12)


class TestLayers(unittest.TestCase):
    def test_task1_layers_by_radius_tertile(self):
        """シフト層: 入力半径の三分位で3層に分け、層ごとに測定できる。"""
        out = measure_layers(ExactProductSubject(), thetas=(0.2,), n_x=12, n_g=8, seed=80)
        self.assertEqual(set(out), {"近傍", "中間", "遠方"})
        for name in ("近傍", "中間", "遠方"):
            self.assertIn(0.2, out[name])
            self.assertEqual(classify(out[name]), VERDICT_A)

    def test_layers_are_deterministic(self):
        a = measure_layers(ConstantSubject(), thetas=(0.2,), n_x=12, n_g=8, seed=82)
        b = measure_layers(ConstantSubject(), thetas=(0.2,), n_x=12, n_g=8, seed=82)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
