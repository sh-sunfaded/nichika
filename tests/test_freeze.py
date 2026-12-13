"""FREEZE.md封印ブロックの検査。SHA-256再計算と定数の突合。"""
import hashlib
import json
import os
import unittest

from nichika import capacity, m1c, m1d, m1e, m1f, m1g, m1h, m2, m2r, m2r2, rungs, verdict
from nichika.measure import DEFAULT_THETAS, TASK2_ANGLES_RAD, TASK2_AXIS
from nichika.stats import B_DEFAULT, CI_LEVEL

_FREEZE_PATH = os.path.join(os.path.dirname(__file__), "..", "FREEZE.md")


def _load_blocks():
    with open(_FREEZE_PATH, encoding="utf-8") as fh:
        text = fh.read()
    blocks = {}
    pos = 0
    while True:
        start = text.find("```json\n", pos)
        if start < 0:
            break
        start += len("```json\n")
        end = text.index("\n```", start)
        block = json.loads(text[start:end])
        blocks[block["version"]] = block
        pos = end
    return blocks


class TestFreeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocks = _load_blocks()
        cls.block = cls.blocks["m1c-2026-12-03"]
        cls.stats_block = cls.blocks["m1c-stats-2026-12-03"]
        cls.m1d_block = cls.blocks["m1d-runner-2026-12-03"]
        cls.m1e_block = cls.blocks["m1e-runner-2026-12-04"]
        cls.m1f_block = cls.blocks["m1f-runner-2026-12-04"]
        cls.m1g_block = cls.blocks["m1g-runner-2026-12-04"]
        cls.m1h_block = cls.blocks["m1h-runner-2026-12-05"]
        cls.m2_block = cls.blocks["m2-runner-2026-12-05"]
        cls.m2r_block = cls.blocks["m2r-runner-2026-12-06"]
        cls.m2r2_block = cls.blocks["m2r2-runner-2026-12-14"]

    def test_block_count(self):
        self.assertEqual(len(self.blocks), 10)

    def test_version(self):
        self.assertEqual(self.block["version"], "m1c-2026-12-03")

    def test_thresholds_match_code(self):
        t = self.block["thresholds"]
        self.assertEqual(t["consistency_ceiling"], verdict.CONSISTENCY_CEILING)
        self.assertEqual(t["hom_ceiling"], verdict.HOM_CEILING)
        self.assertEqual(t["nontrivial_ratio_floor"], verdict.NONTRIVIAL_RATIO_FLOOR)

    def test_sweep_matches_code(self):
        s = self.block["sweep"]
        self.assertEqual(s["thetas"], list(DEFAULT_THETAS))
        self.assertEqual(s["n_x"], 40)
        self.assertEqual(s["n_g"], 30)

    def test_cross_null_is_report_only(self):
        self.assertEqual(self.block["cross_null"]["role"], "report-only")
        self.assertEqual(self.block["cross_null"]["rule"], "(i+7)%n_g")

    def test_task2_matches_code(self):
        t2 = self.block["task2"]
        self.assertEqual(t2["mode"], "action")
        self.assertEqual(t2["angles_rad"], list(TASK2_ANGLES_RAD))
        self.assertEqual(t2["axis"], list(TASK2_AXIS))

    def test_calibration_formula(self):
        import math

        self.assertEqual(self.block["calibration"], "2*sin(theta/4)")
        self.assertAlmostEqual(verdict.calib(0.4), 2.0 * math.sin(0.4 / 4.0))

    def test_analysis_file_hashes(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        for rel, expected in self.block["analysis_files"].items():
            path = os.path.join(root, rel)
            actual = hashlib.sha256(open(path, "rb").read()).hexdigest()
            self.assertEqual(actual, expected, rel)

    def test_stats_block_bootstrap_matches_code(self):
        b = self.stats_block["bootstrap"]
        self.assertEqual(b["B"], B_DEFAULT)
        self.assertEqual(b["ci"], CI_LEVEL)
        self.assertEqual(b["method"], "percentile")
        self.assertEqual(b["levels"]["unit"], {"consistency": "gamma", "hom": "pair"})

    def test_stats_block_runner_matches_code(self):
        r = self.stats_block["m1c_runner"]
        self.assertEqual(r["steps"], list(m1c.STEPS))
        self.assertEqual(r["sizes"], m1c.SIZES)
        self.assertEqual(r["batch"], m1c.BATCH)
        self.assertEqual(r["lr"], m1c.LR)
        self.assertEqual(r["task2_q"]["angles_rad"], list(TASK2_ANGLES_RAD))
        self.assertEqual(r["task2_q"]["axis"], list(TASK2_AXIS))
        s = r["seeds"]
        self.assertEqual(m1c._seed_subject(1200), 100 + 1200)
        self.assertEqual(s["subject"], "100+steps")
        self.assertEqual(m1c._seed_measure("action", 1200, 2), 500 + 20 + 1200)
        self.assertEqual(s["measure_task2"], "500+10*angle_index+steps")
        self.assertEqual(m1c._seed_bootstrap("product", 6000), 600 + 6000)
        self.assertEqual(s["bootstrap_task1"], "600+steps")

    def test_m1d_block_matches_code(self):
        b = self.m1d_block
        self.assertEqual(b["schedule"], list(m1d.SCHEDULE))
        self.assertEqual(b["training"]["batch"], m1d.BATCH)
        self.assertEqual(b["training"]["lr"], m1d.LR)
        self.assertTrue(b["training"]["continuous"])
        s = b["seeds"]
        self.assertEqual(s["subject"], m1d.SEED_SUBJECT)
        self.assertEqual(s["train"], m1d.SEED_TRAIN)
        self.assertEqual(s["mse"], m1d.SEED_MSE)
        self.assertEqual(s["measure_task1"], m1d.SEED_MEASURE_TASK1)
        self.assertEqual(s["measure_task2"], m1d.SEED_MEASURE_TASK2)
        self.assertEqual(s["bootstrap_task1"], m1d.SEED_BOOTSTRAP_TASK1)
        self.assertEqual(s["bootstrap_task2"], m1d.SEED_BOOTSTRAP_TASK2)
        self.assertEqual(b["task2"]["angle_index"], m1d.TASK2_ANGLE_INDEX)

    def test_m1e_block_matches_code(self):
        b = self.m1e_block
        self.assertEqual(b["subject"]["steps"], m1e.STEPS)
        self.assertEqual(b["subject"]["sizes"], m1e.SIZES)
        self.assertEqual(b["training"]["batch"], m1e.BATCH)
        self.assertEqual(b["training"]["lr"], m1e.LR)
        o = b["optimization"]
        self.assertEqual(o["iters"], m1e.ITERS)
        self.assertEqual(o["sigma"]["initial"], m1e.SIGMA)
        self.assertEqual(o["sigma"]["floor"], capacity.SIGMA_FLOOR)
        self.assertEqual(o["sigma"]["anneal"], "half per 100 iters")
        self.assertEqual(o["opt_n_x"], m1e.OPT_N_X)
        self.assertEqual(o["opt_n_g"], m1e.OPT_N_G)
        self.assertEqual(o["seed"], m1e.SEED_OPT)
        self.assertEqual(b["measurement"]["seed"], m1e.SEED_OPT + 1)
        self.assertEqual(o["ratio_guard"], "NONTRIVIAL_RATIO_FLOOR (0.05)")
        self.assertEqual(b["stages"], ["identity", "linear16"])

    def test_m1f_block_matches_code(self):
        b = self.m1f_block
        self.assertEqual(b["subject"]["steps"], m1f.STEPS)
        self.assertEqual(b["subject"]["sizes"], m1f.SIZES)
        self.assertEqual(b["training"]["batch"], m1f.BATCH)
        self.assertEqual(b["training"]["lr"], m1f.LR)
        self.assertEqual(b["task2"]["angle_index"], m1f.TASK2_ANGLE_INDEX)
        self.assertEqual(b["curve_points"], list(m1f.CURVE_POINTS))
        l16 = b["linear16"]
        self.assertEqual(l16["iters"], m1f.LINEAR_ITERS)
        self.assertEqual(l16["sigma"], m1f.LINEAR_SIGMA)
        self.assertEqual(l16["opt_n_x"], m1f.LINEAR_OPT_N_X)
        self.assertEqual(l16["opt_n_g"], m1f.LINEAR_OPT_N_G)
        self.assertEqual(l16["seed"], m1f.LINEAR_SEED_OPT)
        self.assertEqual(l16["measure_seed"], m1f.LINEAR_SEED_OPT + 1)
        o = b["optimization"]
        self.assertEqual(o["iters"], m1f.ITERS)
        self.assertEqual(o["sigma"]["initial"], m1f.SIGMA)
        self.assertEqual(o["sigma"]["floor"], capacity.SIGMA_FLOOR)
        self.assertEqual(o["opt_n_x"], m1f.OPT_N_X)
        self.assertEqual(o["opt_n_g"], m1f.OPT_N_G)
        self.assertEqual(o["lambdas"], list(m1f.LAMBDAS))
        self.assertEqual(o["seeds"]["opt_sample"], m1f.SEED_OPT)
        self.assertEqual(b["measurement"]["seed"], m1f.SEED_MEASURE)
        r = b["rungs"]
        for name in m1f.RUNGS:
            self.assertEqual(r[name]["params"], rungs.PARAMS_BY_RUNG[name])
        self.assertEqual(r["affine20"]["form"], "normalize(A*u + b)")
        self.assertEqual(r["hidden24"]["hidden_width"], 2)
        self.assertEqual(r["hidden48"]["hidden_width"], 4)
        self.assertEqual(r["hidden96"]["hidden_width"], 8)
        self.assertEqual(b["preregistration"], m1f.PREREGISTRATION)

    def test_m1g_block_matches_code(self):
        b = self.m1g_block
        self.assertEqual([g["key"] for g in b["grid"]], [g["key"] for g in m1g.GRID])
        for frozen, live in zip(b["grid"], m1g.GRID):
            self.assertEqual(frozen["sizes"], live["sizes"])
            self.assertEqual(frozen["seeds"]["subject"], live["seed_subject"])
            self.assertEqual(frozen["seeds"]["train"], live["seed_train"])
        self.assertEqual(b["training"]["steps"], m1g.STEPS)
        self.assertEqual(b["task2"]["angle_index"], m1g.TASK2_ANGLE_INDEX)
        self.assertEqual(b["curve_points"], list(m1g.CURVE_POINTS))
        self.assertEqual(b["iters_by_rung"], dict(m1g.ITERS_BY_RUNG))
        r = b["rungs"]
        for name in rungs.M1G_RUNGS:
            self.assertEqual(r[name]["params"], rungs.PARAMS_BY_RUNG[name])
        l16 = b["linear16"]
        self.assertEqual(l16["iters"], m1g.LINEAR_ITERS)
        self.assertEqual(l16["seed"], m1g.LINEAR_SEED_OPT)
        o = b["optimization"]
        self.assertEqual(o["lambdas"], list(m1g.LAMBDAS))
        self.assertEqual(o["opt_n_x"], m1g.OPT_N_X)
        self.assertEqual(o["opt_n_g"], m1g.OPT_N_G)
        self.assertEqual(o["seeds"]["opt_sample"], m1g.SEED_OPT)
        self.assertEqual(b["measurement"]["seed"], m1g.SEED_MEASURE)
        self.assertEqual(b["preregistration"], m1g.PREREGISTRATION)
        dp = b["preliminary_check"]["detection_power"]
        self.assertEqual(dp["identity_cons_max"], 0.125046)
        self.assertEqual(dp["iters"], 800)
        for name in rungs.M1G_RUNGS:
            self.assertTrue(dp["per_rung"][name]["recovered"])

    def test_m1h_block_matches_code(self):
        b = self.m1h_block
        self.assertEqual(b["grid_reused"], [g["key"] for g in m1h.GRID if g["mode"] == "interp_only"])
        self.assertEqual([g["key"] for g in b["grid_added"]], [g["key"] for g in m1h.ADDED_GRID])
        for frozen, live in zip(b["grid_added"], m1h.ADDED_GRID):
            self.assertEqual(frozen["sizes"], live["sizes"])
            self.assertEqual(frozen["seeds"]["subject"], live["seed_subject"])
            self.assertEqual(frozen["seeds"]["train"], live["seed_train"])
        self.assertEqual(b["training"]["steps"], m1h.STEPS)
        self.assertEqual(b["task2"]["angle_index"], m1g.TASK2_ANGLE_INDEX)
        self.assertEqual(b["curve_points"], list(m1h.CURVE_POINTS))
        self.assertEqual(b["iters_by_rung"], {k: v for k, v in m1h.ITERS_BY_RUNG.items()})
        for name in rungs.M1H_RUNGS:
            self.assertEqual(b["interpolation_rungs"][name]["params"], rungs.PARAMS_BY_RUNG[name])
            self.assertEqual(b["interpolation_rungs"][name]["params"], rungs.M1H_FREE_PREFIX[name])
        o = b["optimization"]
        self.assertEqual(o["lambdas"], list(m1h.LAMBDAS))
        self.assertEqual(o["opt_n_x"], m1g.OPT_N_X)
        self.assertEqual(o["opt_n_g"], m1g.OPT_N_G)
        self.assertEqual(o["seeds"]["opt_sample"], m1g.SEED_OPT)
        self.assertEqual(b["measurement"]["seed"], m1g.SEED_MEASURE)
        self.assertEqual(b["linear16"]["iters"], m1g.LINEAR_ITERS)
        self.assertEqual(b["acceptance"]["health_band_product"], [0.118, 0.221])
        self.assertEqual(b["evaluation"]["scaling_fit"][:12], "回復点(規模, 最小回復容量)"[:12])
        dp = b["preliminary_check"]["detection_power"]
        self.assertEqual(dp["identity_cons_max"], 0.125046)
        self.assertEqual(dp["iters"], 400)
        for name in rungs.M1H_RUNGS:
            self.assertTrue(dp["per_rung"][name]["recovered"])

    def test_m2_block_matches_code(self):
        b = self.m2_block
        pr = b["proposal"]
        self.assertEqual((pr["r"], pr["n_x"], pr["n_g"]), (m2.R, m2.N_X, m2.N_G))
        self.assertEqual(pr["thetas"], list(m2.THETAS))
        self.assertEqual(b["seeds"]["base"], m2.SEED_BASE)
        self.assertEqual(b["seeds"]["negative_control_subject"], m2.NEG_SEED)
        self.assertEqual(b["seeds"]["bootstrap"], m2.BOOT_SEED)
        self.assertEqual([s["key"] for s in b["subjects"]["main"]], list(m2.MAIN_POINTS))
        self.assertEqual([s["key"] for s in b["subjects"]["followup"]], list(m2.FOLLOWUP_POINTS))
        for s in b["subjects"]["main"] + b["subjects"]["followup"]:
            k = m2.load_kappa(s["key"])
            self.assertEqual((k["rung"], k["lam"]), (s["kappa_rung"], s["lam"]))
        self.assertEqual(b["interval"]["difference"].count("B=2000"), 1)
        self.assertEqual(m2.BOOT_B, 2000)
        self.assertEqual(b["judgments"]["main"], [m2.VERDICT_RISE, m2.VERDICT_NO_RISE])
        self.assertEqual(b["judgments"]["monotone"], [m2.VERDICT_MONOTONE, m2.VERDICT_NOT_MONOTONE])
        for key, val in b["preliminary_check"]["absorption_known"].items():
            self.assertAlmostEqual(m2.load_kappa(key)["absorption"], val, places=5)
        self.assertEqual(b["preliminary_check"]["detection_power"]["control_pos_rate"], 1.0)
        self.assertEqual(b["preliminary_check"]["detection_power"]["control_neg_rate"], 0.0)


    def test_m2r_block_matches_code(self):
        b = self.m2r_block
        root = os.path.join(os.path.dirname(__file__), "..")
        for rel, expected in b["analysis_files"].items():
            actual = hashlib.sha256(open(os.path.join(root, rel), "rb").read()).hexdigest()
            self.assertEqual(actual, expected, rel)
        self.assertNotIn("nichika/m2r.py", self.block["analysis_files"])
        pr = b["proposal"]
        self.assertEqual((pr["r"], pr["n_x"], pr["n_g"]), (m2r.R, m2r.N_X, m2r.N_G))
        self.assertEqual((pr["r"], pr["n_x"], pr["n_g"]), (m2.R, m2.N_X, m2.N_G))
        self.assertEqual(pr["thetas"], list(m2r.THETAS))
        self.assertEqual(b["modified_definition"]["identity_threshold"], m2r.IDENTITY_THRESHOLD)
        self.assertEqual(b["search"]["candidates"], [dict(c) for c in m2r.SEARCH_CANDIDATES])
        self.assertEqual(b["seeds"]["base_subjects"], list(m2r.SEED_BASE_SUBJECTS))
        self.assertEqual(b["seeds"]["base_controls"], dict(m2r.SEED_BASE_CONTROLS))
        self.assertEqual(b["seeds"]["negative_control_subject"], m2.NEG_SEED)
        self.assertEqual(b["seeds"]["bootstrap"], m2r.BOOT_SEED)
        self.assertEqual(b["interval"]["difference"].count("B=2000"), 1)
        self.assertEqual(m2r.BOOT_B, 2000)
        self.assertEqual([s["key"] for s in b["subjects"]["main"]], list(m2r.MAIN_POINTS))
        for s in b["subjects"]["main"]:
            k = m2r.load_kappa(s["key"])
            self.assertEqual((k["rung"], k["lam"]), (s["kappa_rung"], s["lam"]))
            self.assertEqual(m2r.params_sha(k["params"]), s["kappa_params_sha"])
            self.assertAlmostEqual(k["absorption"], s["absorption"], places=5)
            c = m2r.candidate(s["key"])
            self.assertEqual((c["sizes"], c["steps"], c["seed_subject"], c["seed_train"]), (s["sizes"], s["steps"], s["seed_subject"], s["seed_train"]))
        self.assertEqual(b["judgments"]["main"], [m2r.VERDICT_RISE, m2r.VERDICT_NO_RISE])
        self.assertEqual(b["judgments"]["main_rule"], m2r.MAIN_RULE)
        self.assertEqual(b["preliminary_check"]["detection_power"]["control_pos_rate"], 1.0)
        self.assertEqual(b["preliminary_check"]["detection_power"]["control_neg_rate"], 0.0)

    def test_m2r2_block_matches_code(self):
        b = self.m2r2_block
        root = os.path.join(os.path.dirname(__file__), "..")
        for rel, expected in b["analysis_files"].items():
            actual = hashlib.sha256(open(os.path.join(root, rel), "rb").read()).hexdigest()
            self.assertEqual(actual, expected, rel)
        self.assertNotIn("nichika/m2r2.py", self.block["analysis_files"])
        self.assertNotIn("nichika/m2r2.py", self.m2r_block["analysis_files"])
        self.assertEqual(b["search"]["candidates"], [dict(c) for c in m2r2.EXTRA_CANDIDATES])
        self.assertEqual(set(b["search"]["identity_cons_max"]), set(m2r2.EXTRA_KEYS))
        self.assertEqual(b["selection"]["selected"], m2r2.SECOND_POINTS[0])
        self.assertEqual([s["key"] for s in b["subjects"]["second"]], list(m2r2.SECOND_POINTS))
        for s in b["subjects"]["second"]:
            k = m2r2.load_kappa(s["key"])
            self.assertEqual((k["rung"], k["lam"]), (s["kappa_rung"], s["lam"]))
            self.assertEqual(m2r.params_sha(k["params"]), s["kappa_params_sha"])
            self.assertAlmostEqual(k["absorption"], s["absorption"], places=5)
            self.assertEqual(m2r2.proposal_seed_base(s["key"]), s["seed_base"])
            self.assertIn(s["seed_base"], m2r.SEED_BASE_SUBJECTS)
            c = m2r2.candidate(s["key"])
            self.assertEqual((c["sizes"], c["steps"], c["seed_subject"], c["seed_train"]), (s["sizes"], s["steps"], s["seed_subject"], s["seed_train"]))
        self.assertEqual(b["judgments"]["main"], [m2r.VERDICT_RISE, m2r.VERDICT_NO_RISE])
        self.assertEqual(b["judgments"]["main_rule"], m2r.MAIN_RULE)
        self.assertEqual(b["judgments"]["points"], list(m2r2.MAIN_POINTS))


if __name__ == "__main__":
    unittest.main()
