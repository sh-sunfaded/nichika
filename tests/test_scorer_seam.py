"""(nichika-scorer)の縫い目の等価試験(TASK-SCORER第4節、決定20)。

縮小プロトコル(掃引角2・標本5x4・反復50)で、(high_optimize)の(scorer)あり/なしの結果
(params・accepts・opt_score・opt_cons_max・opt_ratio_min・penalty)が
全8段x(lambda)0/0.01/0.1の24条件で完全一致することを検査する。
(nichika_scorer)が無い機械ではスキップする(現行の純標準ライブラリ検収を保つ)。
"""
import os
import unittest

from nichika.rungs import M1G_RUNGS, RUNGS, build_opt_cache, high_optimize

from test_early_reject import ALL_RUNGS, CACHE_SEED, ITERS, LAMBDAS, OPT_N_G, OPT_N_X, SIGMA, THETAS, distorted_subject

try:
    from nichika_scorer import GaugeScorer
except ImportError:
    GaugeScorer = None

# CI(と検収機)は(NICHIKA_REQUIRE_SCORER=1)で未導入を失敗にする(前提化)。
REQUIRED = os.environ.get("NICHIKA_REQUIRE_SCORER") == "1"


class TestScorerRequired(unittest.TestCase):
    def test_installed_when_required(self):
        if REQUIRED:
            self.assertIsNotNone(GaugeScorer, "nichika_scorerが前提だが未導入")


@unittest.skipIf(GaugeScorer is None, "nichika_scorer未導入")
class TestScorerSeam(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subject = distorted_subject()
        cls.cache = build_opt_cache(
            cls.subject, thetas=THETAS, opt_n_x=OPT_N_X, opt_n_g=OPT_N_G, seed=CACHE_SEED, mode="product"
        )

    def _run(self, rung, lam, scorer=None, early_reject=True):
        return high_optimize(
            self.subject, rung=rung, lam=lam, thetas=THETAS, iters=ITERS, sigma=SIGMA,
            seed=CACHE_SEED, mode="product", cache=self.cache, scorer=scorer, early_reject=early_reject,
        )

    def test_equivalence_24_conditions(self):
        self.assertEqual(len(ALL_RUNGS), 8)
        n = 0
        accepts = 0
        for rung in ALL_RUNGS:
            for lam in LAMBDAS:
                with self.subTest(rung=rung, lam=lam):
                    base = self._run(rung, lam)
                    scorer = GaugeScorer(rung=rung, lam=lam, thetas=list(THETAS), cache=self.cache)
                    fast = self._run(rung, lam, scorer=scorer)
                    self.assertEqual(fast, base, msg=f"{rung} lambda={lam}")
                    n += 1
                    accepts += base.accepts
        self.assertEqual(n, 24)
        self.assertGreater(accepts, 0, msg="受理が1件も起きていない(検査が効いていない)")

    def test_full_evaluation_path_also_matches(self):
        """(early_reject=False)((score)入口)でも一致する。"""
        for rung in ("hidden24", "hidden96x2"):
            scorer = GaugeScorer(rung=rung, lam=0.01, thetas=list(THETAS), cache=self.cache)
            self.assertEqual(
                self._run(rung, 0.01, scorer=scorer, early_reject=False), self._run(rung, 0.01)
            )

    def test_default_is_python_canonical(self):
        """(scorer)を渡さなければ従来どおり(引数の既定は(None))。"""
        import inspect

        self.assertIsNone(inspect.signature(high_optimize).parameters["scorer"].default)
        self.assertFalse(inspect.signature(__import__("nichika.rungs", fromlist=["x"]).high_curve).parameters["use_scorer"].default)


if __name__ == "__main__":
    unittest.main()
