"""高段ゲージ族の検査。恒等初期化・既知値・検出力・恒等減衰・標本キャッシュ。"""
import random
import unittest

from nichika.quat import normalize
from nichika.rungs import (
    HIDDEN_WIDTHS,
    PARAMS_BY_RUNG,
    RUNGS,
    build_opt_cache,
    high_optimize,
    identity_distance,
    identity_params,
    make_kappa,
    n_params,
)
from nichika.subjects import ExactProductSubject

_SAMPLE_US = (
    (1.0, 0.0, 0.0, 0.0),
    (0.6, 0.8, 0.0, 0.0),
    (-0.5, 0.3, -0.2, 0.1),
    (0.1, -0.4, 0.9, 0.05),
)


def _distorted_subject(seed=123, scale=0.1):
    """既知の同族歪み(実アフィン)を施した被験体(検出力の陽性対照)。"""
    rng = random.Random(seed)
    params = tuple(p + rng.gauss(0.0, scale) for p in identity_params("affine20"))
    kappa = make_kappa("affine20", params)

    def subject(x):
        return kappa(tuple(ExactProductSubject()(x)))

    return subject


class TestParamsAndIdentity(unittest.TestCase):
    def test_param_counts(self):
        self.assertEqual(PARAMS_BY_RUNG, {"affine20": 20, "hidden24": 24, "hidden48": 48, "hidden96": 96})
        self.assertEqual(HIDDEN_WIDTHS, (2, 4, 8))
        for rung, params in PARAMS_BY_RUNG.items():
            self.assertEqual(n_params(rung), params)
            self.assertEqual(len(identity_params(rung)), params)
        with self.assertRaises(ValueError):
            n_params("unknown")

    def test_affine_identity_kappa_is_identity(self):
        kappa = make_kappa("affine20", identity_params("affine20"))
        for u in _SAMPLE_US:
            self.assertAlmostEqual(kappa(normalize(u))[0], normalize(u)[0], delta=1e-12)
            self.assertAlmostEqual(sum((a - b) ** 2 for a, b in zip(kappa(normalize(u)), normalize(u))), 0.0, delta=1e-12)

    def test_hidden_identity_kappa_is_identity(self):
        for rung in ("hidden24", "hidden48", "hidden96"):
            kappa = make_kappa(rung, identity_params(rung))
            for u in _SAMPLE_US:
                v = normalize(u)
                self.assertAlmostEqual(sum((a - b) ** 2 for a, b in zip(kappa(v), v)), 0.0, delta=1e-10)

    def test_affine_known_value(self):
        """A=恒等・b=(0.5,0,0,0)なら実部側へ引き寄せられた既知値を返す。"""
        params = identity_params("affine20")
        params = params[:16] + (0.5, 0.0, 0.0, 0.0)
        kappa = make_kappa("affine20", params)
        self.assertEqual(kappa((0.0, 1.0, 0.0, 0.0)), normalize((0.5, 1.0, 0.0, 0.0)))

    def test_hidden_relu_pair_contributes_exact_identity(self):
        """ReLU対の片側だけなら成分別ReLUとして振る舞う(ReLU(z)-ReLU(-z)=zの確認)。"""
        base = identity_params("hidden24")
        unit1_zeroed = base[:12] + (0.0,) * 12
        kappa = make_kappa("hidden24", unit1_zeroed)
        self.assertEqual(kappa((-0.5, 0.3, -0.2, 0.1)), normalize((0.0, 0.3, 0.0, 0.1)))

    def test_identity_distance(self):
        for rung in RUNGS:
            self.assertEqual(identity_distance(rung, identity_params(rung)), 0.0)
        shifted = identity_params("affine20")[:16] + (1.0, 0.0, 0.0, 0.0)
        self.assertEqual(identity_distance("affine20", shifted), 1.0)

    def test_wrong_param_count_raises(self):
        with self.assertRaises(ValueError):
            make_kappa("affine20", (0.0,) * 19)
        with self.assertRaises(ValueError):
            make_kappa("hidden24", (0.0,) * 13)


class TestOptimization(unittest.TestCase):
    def _small(self, rung, lam, iters, subject, seed=7):
        return high_optimize(
            subject, rung=rung, lam=lam, opt_n_x=8, opt_n_g=6, iters=iters, sigma=0.15, seed=seed
        )

    def test_detection_power_affine(self):
        """同族歪みは恒等ゲージで一貫性を壊し、アフィン段の山登りは回復させる。"""
        subject = _distorted_subject()
        base = self._small("affine20", 0.0, 0, subject)
        recovered = self._small("affine20", 0.0, 400, subject)
        self.assertGreater(base.opt_cons_max, 0.05)
        self.assertLess(recovered.opt_cons_max, 0.8 * base.opt_cons_max)

    def test_detection_power_hidden(self):
        """隠れ四元数層も同族歪みの回復に使える(単位の成長)。"""
        subject = _distorted_subject()
        base = self._small("hidden24", 0.0, 0, subject)
        recovered = self._small("hidden24", 0.0, 400, subject)
        self.assertLess(recovered.opt_cons_max, base.opt_cons_max)

    def test_lambda_zero_accepts_moves(self):
        """lambda=0は恒等減衰なし。歪み被験体で山登りは恒等から離れる。"""
        subject = _distorted_subject()
        opt = self._small("affine20", 0.0, 400, subject)
        self.assertGreater(opt.accepts, 0)
        self.assertGreater(opt.penalty, 0.01)

    def test_lambda_constraint_binds(self):
        """lambdaが大きいほど最適化標本の罰項(恒等距離)は小さい(恒等減衰の拘束)。"""
        subject = _distorted_subject()
        free = self._small("affine20", 0.0, 400, subject)
        bound = self._small("affine20", 1.0, 400, subject)
        self.assertLess(bound.penalty, free.penalty)
        self.assertLessEqual(bound.accepts, free.accepts)

    def test_cache_reuse_matches_rebuild(self):
        """事前計算した標本キャッシュは都度再構築と同一の結果を返す。"""
        subject = _distorted_subject()
        cache = build_opt_cache(subject, opt_n_x=8, opt_n_g=6, seed=7)
        with_cache = high_optimize(
            subject, rung="affine20", lam=0.0, opt_n_x=8, opt_n_g=6, iters=400, sigma=0.15, seed=7, cache=cache
        )
        without = self._small("affine20", 0.0, 400, subject)
        self.assertEqual(with_cache, without)

    def test_build_opt_cache_structure_and_determinism(self):
        """キャッシュは掃引角x攪動x入力の(F(g・x), F(x))対で、乱数種で完全決定論。"""
        subject = _distorted_subject()
        cache = build_opt_cache(subject, thetas=(0.1, 0.2), opt_n_x=5, opt_n_g=4, seed=11)
        self.assertEqual(sorted(cache.keys()), [0.1, 0.2])
        for t, gammas in cache.items():
            self.assertEqual(len(gammas), 4)
            for pairs in gammas:
                self.assertEqual(len(pairs), 5)
                for a, b in pairs:
                    self.assertEqual(len(a), 4)
                    self.assertEqual(len(b), 4)
        again = build_opt_cache(subject, thetas=(0.1, 0.2), opt_n_x=5, opt_n_g=4, seed=11)
        self.assertEqual(cache, again)


if __name__ == "__main__":
    unittest.main()
