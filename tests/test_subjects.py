"""被験体(陽性・消極・MLP)のオラクル検査。"""
import random
import unittest

from nichika.quat import E, perturb, qdist, qinv, qmul, rand_unit_q
from nichika.subjects import ConstantSubject, ExactProductSubject, MLPSubject


def act(g, x):
    return list(qmul(g, tuple(x[:4]))) + list(x[4:])


class TestSubjects(unittest.TestCase):
    def test_exact_transport_is_gamma(self):
        """閉包オラクル: 陽性対照の輸送は攪動そのもの。"""
        rng = random.Random(21)
        f = ExactProductSubject()
        for _ in range(20):
            q1, q2 = rand_unit_q(rng), rand_unit_q(rng)
            x = list(q1) + list(q2)
            g = perturb(rng, 0.2)
            delta = qmul(tuple(f(act(g, x))), qinv(tuple(f(x))))
            self.assertAlmostEqual(qdist(delta, g), 0.0, places=10)

    def test_constant_collapses(self):
        f = ConstantSubject((0.3, 0.4, -0.5, 0.2))
        rng = random.Random(22)
        outs = {tuple(round(c, 9) for c in f(list(rand_unit_q(rng)) + list(rand_unit_q(rng)))) for _ in range(10)}
        self.assertEqual(len(outs), 1)

    def test_mlp_unit_output(self):
        rng = random.Random(23)
        f = MLPSubject([8, 12, 4], seed=23)
        out = f([0.1] * 8)
        self.assertEqual(len(out), 4)
        n = sum(c * c for c in out) ** 0.5
        self.assertAlmostEqual(n, 1.0, places=9)

    def test_training_reduces_error(self):
        f = MLPSubject([8, 16, 4], seed=24)
        before = f.mean_squared_error(seed=25, n=100)
        f.train(steps=60, batch=8, lr=0.05, seed=26)
        after = f.mean_squared_error(seed=25, n=100)
        self.assertLess(after, before)


if __name__ == "__main__":
    unittest.main()
