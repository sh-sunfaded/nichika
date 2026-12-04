"""M1-g容量の漸近形ランナーの検査(仕様会議第2回・設計書1.24採決)。"""
import unittest

from nichika import m1f, m1g
from nichika.rungs import M1G_RUNGS, RUNGS


class TestConstants(unittest.TestCase):
    def test_grid_is_4_point_lattice(self):
        """決定2: 4点格子(現行・深さx2・幅x2・両x2)。決定6: 学習は19200ステップ。"""
        self.assertEqual([g["key"] for g in m1g.GRID], ["current", "depth2x", "width2x", "both2x"])
        by_key = {g["key"]: g for g in m1g.GRID}
        self.assertEqual(by_key["current"]["sizes"], [8, 24, 24, 4])
        self.assertEqual(by_key["depth2x"]["sizes"], [8, 24, 24, 24, 24, 4])
        self.assertEqual(by_key["width2x"]["sizes"], [8, 48, 48, 4])
        self.assertEqual(by_key["both2x"]["sizes"], [8, 48, 48, 48, 48, 4])
        self.assertEqual(m1g.STEPS, 19200)
        self.assertEqual(by_key["current"]["seed_subject"], 9000)
        self.assertEqual(by_key["current"]["seed_train"], 9100)
        seeds = [(g["seed_subject"], g["seed_train"]) for g in m1g.GRID]
        self.assertEqual(len(set(seeds)), 4)

    def test_curve_points_9(self):
        """決定3: 既存5点に漸近段4点(幅延長2段+2層隠れ2段)を加えた9点。"""
        self.assertEqual(
            m1g.CURVE_POINTS,
            ("linear16", "affine20", "hidden24", "hidden48", "hidden96", "hidden192", "hidden384", "hidden96x2", "hidden192x2"),
        )
        self.assertEqual(m1g.PARAMS_BY_POINT["hidden192"], 192)
        self.assertEqual(m1g.PARAMS_BY_POINT["hidden384"], 384)
        self.assertEqual(m1g.PARAMS_BY_POINT["hidden96x2"], 96)
        self.assertEqual(m1g.PARAMS_BY_POINT["hidden192x2"], 192)

    def test_iters_by_rung_keeps_old_rungs_at_400(self):
        """旧4段は(M1-f)と同一の400を厳守(再利用整合)。漸近段は400以上。"""
        for rung in RUNGS:
            if rung == "affine20":
                continue
            self.assertEqual(m1g.ITERS_BY_RUNG[rung], m1f.ITERS)
        for rung in M1G_RUNGS:
            self.assertGreaterEqual(m1g.ITERS_BY_RUNG[rung], m1f.ITERS)
        self.assertEqual(m1g.ITERS_BY_RUNG["affine20"], m1f.ITERS)
        self.assertEqual(set(m1g.ITERS_BY_RUNG), set(m1f.RUNGS) | set(M1G_RUNGS))

    def test_protocol_constants_match_m1f(self):
        """測定方式は第1回の方法を踏襲(種・標本・(λ)格子の共用)。"""
        self.assertEqual(m1g.LAMBDAS, m1f.LAMBDAS)
        self.assertEqual(m1g.SEED_OPT, m1f.SEED_OPT)
        self.assertEqual(m1g.SEED_MEASURE, m1f.SEED_MEASURE)
        self.assertEqual(m1g.OPT_N_X, m1f.OPT_N_X)
        self.assertEqual(m1g.OPT_N_G, m1f.OPT_N_G)
        self.assertEqual(m1g.LINEAR_SEED_OPT, m1f.LINEAR_SEED_OPT)
        self.assertEqual(m1g.LINEAR_ITERS, m1f.LINEAR_ITERS)

    def test_preregistration_wording(self):
        """決定4: 全点回復なし=漸近域拡大の登録、回復点は(B)扱いで漸近命題評価へ。"""
        self.assertIn("(C)の範囲が漸近域まで拡大", m1g.PREREGISTRATION)
        self.assertIn("(B)扱い", m1g.PREREGISTRATION)
        self.assertIn("劣線形", m1g.PREREGISTRATION)
        self.assertIn("1.11の定量供給予測", m1g.PREREGISTRATION)


class TestScope(unittest.TestCase):
    def test_scope_all_c_extends_asymptotic(self):
        self.assertEqual(m1g.scope_registration({"current": "C", "depth2x": "C", "width2x": "C", "both2x": "C"}), m1g.SCOPE_EXTENDED)

    def test_scope_any_b_switches_to_proposition(self):
        self.assertEqual(m1g.scope_registration({"current": "C", "depth2x": "B", "width2x": "C", "both2x": "C"}), m1g.SCOPE_PROPOSITION)


class TestSmoke(unittest.TestCase):
    """縮小プロトコルで配管・決定論・組立を検査する(本測定は実機で全規模)。"""

    def _tiny_kwargs(self):
        return dict(
            steps=200,
            thetas=(0.1, 0.2),
            n_x=5,
            n_g=4,
            opt_n_x=5,
            opt_n_g=4,
            iters_by_rung={r: 3 for r in m1g.ITERS_BY_RUNG},
            lambdas=(0.0,),
            linear_iters=3,
        )

    def test_run_point_smoke_product(self):
        report = m1g.run_m1g_point(m1g.GRID[0], "product", **self._tiny_kwargs())
        self.assertEqual(report["point_key"], "current")
        self.assertEqual(report["curve_points"], list(m1g.CURVE_POINTS))
        self.assertEqual(len(report["stages"]), len(m1f.RUNGS) + len(M1G_RUNGS))
        self.assertIn(report["classification"], ("B", "C"))
        self.assertIn(report["scope"], (m1g.SCOPE_EXTENDED, m1g.SCOPE_PROPOSITION))
        import json

        json.dumps(report)

    def test_run_point_smoke_action_angle(self):
        report = m1g.run_m1g_point(m1g.GRID[3], "action", **self._tiny_kwargs())
        self.assertEqual(report["point_key"], "both2x")
        self.assertEqual(report["task2_angle_rad"], 1.4)

    def test_unknown_task_raises(self):
        with self.assertRaises(ValueError):
            m1g.run_m1g_point(m1g.GRID[0], "unknown", **self._tiny_kwargs())

    def test_split_run_equals_single_run(self):
        """部品(学習・linear16・高段・恒等)の分割実行は一括実行と完全一致。"""
        kwargs = self._tiny_kwargs()
        subject = m1g.train_grid_subject(m1g.GRID[0], "product", steps=kwargs["steps"])
        curve16, repro16 = m1g.linear16_repro(subject, "product", thetas=kwargs["thetas"], n_x=kwargs["n_x"], n_g=kwargs["n_g"], linear_iters=kwargs["linear_iters"])
        profile16, verdict16 = m1g.remeasure_linear16(subject, curve16, "product", thetas=kwargs["thetas"], n_x=kwargs["n_x"], n_g=kwargs["n_g"])
        stages = m1g.high_stages(subject, "product", thetas=kwargs["thetas"], n_x=kwargs["n_x"], n_g=kwargs["n_g"], opt_n_x=kwargs["opt_n_x"], opt_n_g=kwargs["opt_n_g"], iters_by_rung=kwargs["iters_by_rung"], lambdas=kwargs["lambdas"])
        identity_profile = m1g.identity_profile_of(subject, "product", thetas=kwargs["thetas"], n_x=kwargs["n_x"], n_g=kwargs["n_g"])
        split = m1g.assemble_point_report(
            m1g.GRID[0], "product", steps=kwargs["steps"], repro16=repro16, profile16=profile16,
            verdict16=verdict16, identity_profile=identity_profile, stages=stages,
        )
        single = m1g.run_m1g_point(m1g.GRID[0], "product", **kwargs)
        self.assertEqual(split, single)

    def test_assemble_task_report(self):
        kwargs = self._tiny_kwargs()
        point = m1g.run_m1g_point(m1g.GRID[0], "product", **kwargs)
        task_report = m1g.assemble_task_report("product", [point])
        self.assertEqual(task_report["task"], "product")
        self.assertEqual(task_report["steps"], m1g.STEPS)
        self.assertEqual(len(task_report["points"]), 1)
        self.assertEqual(task_report["preregistration"], m1g.PREREGISTRATION)
        self.assertIn("scope", task_report)


if __name__ == "__main__":
    unittest.main()
