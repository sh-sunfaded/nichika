"""M1-c本測定ランナーの検査(高速パラメータで構造と再現性を見る)。"""
import json
import unittest

from nichika.m1c import run_m1c
from nichika.subjects import MLPSubject


def _small_kwargs():
    return {"thetas": (0.2,), "n_x": 10, "n_g": 8, "B": 40, "n_mse": 20}


class TestRunM1cProduct(unittest.TestCase):
    def setUp(self):
        self.report = run_m1c("product", 60, **_small_kwargs())

    def test_structure(self):
        self.assertEqual(self.report["task"], "product")
        self.assertEqual(self.report["steps"], 60)
        self.assertGreater(self.report["mse"], 0.0)
        self.assertIn(self.report["verdict"], ("A", "NON_CLOSURE", "D"))
        pt = self.report["per_theta"]["0.2"]
        for key in ("nontriv_med", "consistency_med", "hom_med", "cross_null_med", "cons_ci", "hom_ci", "dist_med"):
            self.assertIn(key, pt)
        self.assertEqual(len(pt["cons_ci"]), 2)
        self.assertEqual(len(pt["hom_ci"]), 2)
        self.assertIn("近傍", self.report["layers"])
        self.assertIn("遠方", self.report["layers"])

    def test_json_serializable(self):
        json.dumps(self.report, ensure_ascii=False)


class TestRunM1cAction(unittest.TestCase):
    def setUp(self):
        self.report = run_m1c("action", 60, **_small_kwargs())

    def test_q_layers(self):
        self.assertEqual(sorted(self.report["q_layers"]), ["0.4", "1.4", "2.8"])
        for layer in self.report["q_layers"].values():
            self.assertIn(layer["verdict"], ("A", "NON_CLOSURE", "D"))
            self.assertIn("0.2", layer["per_theta"])

    def test_unknown_task_raises(self):
        with self.assertRaises(ValueError):
            run_m1c("unknown", 60, **_small_kwargs())


class TestDeterminism(unittest.TestCase):
    def test_subject_seed_reproducible(self):
        """同一条件の再実行は同一の平均二乗誤差を返す(乱数種はstepsから機械的)。"""
        a = MLPSubject([8, 24, 24, 4], seed=160)
        a.train(steps=30, batch=4, lr=0.05, seed=260, task="product")
        b = MLPSubject([8, 24, 24, 4], seed=160)
        b.train(steps=30, batch=4, lr=0.05, seed=260, task="product")
        self.assertEqual(a.mean_squared_error(seed=360, n=10), b.mean_squared_error(seed=360, n=10))


if __name__ == "__main__":
    unittest.main()
