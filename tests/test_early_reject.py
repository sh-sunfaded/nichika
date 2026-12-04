"""早期棄却((案A))の証明テスト(REDO-M1G第4節)。

縮小プロトコル(掃引角2・標本小・反復50)で全8段x(lambda)0/0.01/0.1について、
(best)あり(早期棄却)と(best)なし(全掃引角の完全評価)の(high_optimize)の結果
(params・accepts・opt_score・opt_cons_max・opt_ratio_min・penalty)が完全一致する
ことを検査する(決定不変の直接実証)。あわせて打ち切りが実際に起きていること
(打ち切り回数>0)と、受理が起きていること(受理>0)を観察点として数える。
どちらかが0ならこの検査は何も確かめていないので失敗させる。

縮小プロトコルでは反復50で受理が出るように、歪みの倍率(0.3)と歩幅(0.02)を
本測定の値(0.1・0.15)から強める。被験体の作り(同族歪みの実アフィン・乱数種123)と
掃引角以外の意味論は本測定と同じ。
"""
import random
import unittest

from nichika.rungs import (
    M1G_RUNGS,
    RUNGS,
    build_opt_cache,
    high_optimize,
    identity_params,
    make_kappa,
)
from nichika.subjects import ExactProductSubject

THETAS = (0.1, 0.2)
OPT_N_X = 5
OPT_N_G = 4
ITERS = 50
SIGMA = 0.02
LAMBDAS = (0.0, 0.01, 0.1)
CACHE_SEED = 7
ALL_RUNGS = RUNGS + M1G_RUNGS


def distorted_subject(seed: int = 123, scale: float = 0.3):
    """既知の同族歪み(実アフィン)を施した被験体((M1-g)予備実測と同じ作り)。"""
    rng = random.Random(seed)
    params = tuple(p + rng.gauss(0.0, scale) for p in identity_params("affine20"))
    kappa = make_kappa("affine20", params)
    base = ExactProductSubject()

    def subject(x):
        return kappa(tuple(base(x)))

    return subject


class TestEarlyReject(unittest.TestCase):
    """早期棄却を入れても最適化の結果(受理と受理時の値)が変わらないこと。"""

    @classmethod
    def setUpClass(cls):
        cls.subject = distorted_subject()
        cls.cache = build_opt_cache(
            cls.subject, thetas=THETAS, opt_n_x=OPT_N_X, opt_n_g=OPT_N_G, seed=CACHE_SEED, mode="product"
        )

    def _optimize(self, rung, lam, *, early_reject, abort_log=None):
        return high_optimize(
            self.subject,
            rung=rung,
            lam=lam,
            thetas=THETAS,
            iters=ITERS,
            sigma=SIGMA,
            seed=CACHE_SEED,
            mode="product",
            cache=self.cache,
            early_reject=early_reject,
            abort_log=abort_log,
        )

    def test_decision_invariant_over_all_rungs_and_lambdas(self):
        total_aborts = 0
        total_accepts = 0
        for rung in ALL_RUNGS:
            for lam in LAMBDAS:
                with self.subTest(rung=rung, lam=lam):
                    log = []
                    fast = self._optimize(rung, lam, early_reject=True, abort_log=log)
                    full = self._optimize(rung, lam, early_reject=False)
                    self.assertEqual(fast, full, msg=f"{rung} lambda={lam} で結果が変わった")
                    self.assertGreater(fast.accepts, 0, msg=f"{rung} lambda={lam} で受理が起きていない")
                    total_aborts += len(log)
                    total_accepts += fast.accepts
        self.assertGreater(total_aborts, 0, msg="打ち切りが1件も起きていない(検査が効いていない)")
        self.assertGreater(total_accepts, 0, msg="受理が1件も起きていない(検査が効いていない)")


if __name__ == "__main__":
    unittest.main()
