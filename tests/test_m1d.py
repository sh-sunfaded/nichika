"""M1-dドリフト観測ランナーとチェックポイント学習の検査。"""
import json
import unittest

from nichika.m1d import run_m1d
from nichika.subjects import MLPSubject


def _small_kwargs():
    return {"schedule": (20, 40), "thetas": (0.2,), "n_x": 10, "n_g": 8, "B": 40, "n_mse": 10}


class TestTrainWithCheckpoints(unittest.TestCase):
    def test_equals_single_run(self):
        """分割チェックポイントの連続学習は同ステップ数の一括学習と同じ重みに到達する。"""
        a = MLPSubject([8, 24, 24, 4], seed=1)
        a.train(steps=40, seed=2)
        b = MLPSubject([8, 24, 24, 4], seed=1)
        final = {}
        b.train_with_checkpoints((20, 40), seed=2, on_checkpoint=lambda s, cp: final.update({s: cp}))
        self.assertEqual(a.mean_squared_error(seed=3, n=20), final[40].mean_squared_error(seed=3, n=20))

    def test_checkpoint_isolated_from_later_training(self):
        """チェックポイント取得後の学習は複製を書き換えない。"""
        b = MLPSubject([8, 24, 24, 4], seed=1)
        cps = {}
        b.train_with_checkpoints((20, 40), seed=2, on_checkpoint=lambda s, cp: cps.update({s: cp}))
        mse_before = cps[20].mean_squared_error(seed=3, n=20)
        self.assertNotEqual(mse_before, cps[40].mean_squared_error(seed=3, n=20))

    def test_bad_schedule_raises(self):
        b = MLPSubject([8, 24, 24, 4], seed=1)
        with self.assertRaises(ValueError):
            b.train_with_checkpoints((40, 40), seed=2)


class TestRunM1d(unittest.TestCase):
    def test_product_structure(self):
        report = run_m1d("product", **_small_kwargs())
        self.assertEqual(report["task"], "product")
        self.assertEqual([p["steps"] for p in report["points"]], [20, 40])
        for p in report["points"]:
            self.assertIn(p["verdict"], ("A", "NON_CLOSURE", "D"))
            pt = p["per_theta"]["0.2"]
            for key in ("nontriv_med", "consistency_med", "hom_med", "cross_null_med", "cons_ci", "hom_ci", "dist_med"):
                self.assertIn(key, pt)
        json.dumps(report, ensure_ascii=False)

    def test_action_middle_angle(self):
        report = run_m1d("action", **_small_kwargs())
        self.assertEqual(report["task2_angle_rad"], 1.4)
        self.assertEqual(len(report["points"]), 2)

    def test_unknown_task_raises(self):
        with self.assertRaises(ValueError):
            run_m1d("unknown", **_small_kwargs())


if __name__ == "__main__":
    unittest.main()
