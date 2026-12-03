"""四元数演算のオラクル検査。"""
import math
import random
import unittest

from nichika.quat import (
    E, perturb, qdist, qinv, qmean, qmul, qnorm, rand_unit_q,
)


class TestQuat(unittest.TestCase):
    def test_mul_associativity(self):
        rng = random.Random(7)
        for _ in range(50):
            a, b, c = rand_unit_q(rng), rand_unit_q(rng), rand_unit_q(rng)
            self.assertAlmostEqual(qdist(qmul(qmul(a, b), c), qmul(a, qmul(b, c))), 0.0, places=10)

    def test_identity(self):
        rng = random.Random(8)
        q = rand_unit_q(rng)
        self.assertAlmostEqual(qdist(qmul(E, q), q), 0.0, places=12)
        self.assertAlmostEqual(qdist(qmul(q, E), q), 0.0, places=12)

    def test_inverse_roundtrip(self):
        rng = random.Random(9)
        q = rand_unit_q(rng)
        self.assertAlmostEqual(qdist(qmul(q, qinv(q)), E), 0.0, places=12)

    def test_rand_unit_norm(self):
        rng = random.Random(10)
        for _ in range(20):
            self.assertAlmostEqual(qnorm(rand_unit_q(rng)), 1.0, places=12)

    def test_perturb_calibration(self):
        """較正オラクル: 攪動(h=θ/2)の中心距離は 2sin(θ/4)。"""
        rng = random.Random(11)
        for theta in (0.05, 0.2, 0.4):
            g = perturb(rng, theta)
            self.assertAlmostEqual(qdist(g, E), 2.0 * math.sin(theta / 4.0), places=6)

    def test_mean_of_identical(self):
        rng = random.Random(12)
        q = rand_unit_q(rng)
        self.assertAlmostEqual(qdist(qmean([q, q, q]), q), 0.0, places=12)


if __name__ == "__main__":
    unittest.main()
