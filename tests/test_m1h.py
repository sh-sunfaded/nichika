"""M1-h(漸近命題評価)の補間段・格子・集計の単体試験。"""
import json
import math
import os
import random
import unittest

from nichika import m1g, m1h
from nichika.quat import normalize
from nichika.rungs import (
    M1H_FREE_PREFIX,
    M1H_RUNGS,
    PARAMS_BY_RUNG,
    build_opt_cache,
    high_optimize,
    identity_distance,
    identity_params,
    make_kappa,
    n_params,
)

_RNG = random.Random(5)
_SAMPLE_US = [normalize(tuple(_RNG.gauss(0.0, 1.0) for _ in range(4))) for _ in range(20)]


class TestInterpolationRungs(unittest.TestCase):
    def test_param_counts(self):
        self.assertEqual({r: PARAMS_BY_RUNG[r] for r in M1H_RUNGS}, {"linear12": 12, "linear14": 14, "affine18": 18})
        for rung in M1H_RUNGS:
            self.assertEqual(n_params(rung), PARAMS_BY_RUNG[rung])
            self.assertEqual(len(identity_params(rung)), PARAMS_BY_RUNG[rung])

    def test_identity_init_is_exactly_identity(self):
        for rung in M1H_RUNGS:
            kappa = make_kappa(rung, identity_params(rung))
            for u in _SAMPLE_US:
                self.assertEqual(kappa(u), normalize(u))
            self.assertEqual(identity_distance(rung, identity_params(rung)), 0.0)

    def test_nested_in_affine20_prefix(self):
        """補間段は(affine20)ベクトルの先頭成分を自由にした部分族で、自由成分を動かすと同じ(kappa)になる。"""
        full = list(identity_params("affine20"))
        rng = random.Random(1)
        for rung in M1H_RUNGS:
            n = M1H_FREE_PREFIX[rung]
            free = tuple(p + rng.gauss(0.0, 0.1) for p in identity_params(rung))
            padded = tuple(free) + tuple(full[n:])
            ka, kb = make_kappa(rung, free), make_kappa("affine20", padded)
            for u in _SAMPLE_US:
                self.assertEqual(ka(u), kb(u))

    def test_wrong_param_count_raises(self):
        for rung in M1H_RUNGS:
            with self.assertRaises(ValueError):
                make_kappa(rung, (0.0,) * (PARAMS_BY_RUNG[rung] + 1))

    def test_linear_rungs_have_no_translation(self):
        """(linear12/14)は(b)が零固定: 零ベクトルでなく零(u)でも定数の引き寄せが入らない。"""
        for rung in ("linear12", "linear14"):
            self.assertEqual(M1H_FREE_PREFIX[rung], PARAMS_BY_RUNG[rung])
            self.assertLessEqual(PARAMS_BY_RUNG[rung], 16)

    def test_high_optimize_runs_on_interp_rungs(self):
        from nichika.subjects import ExactProductSubject

        f = ExactProductSubject()
        cache = build_opt_cache(f, opt_n_x=3, opt_n_g=3, seed=7, mode="product")
        for rung in M1H_RUNGS:
            opt = high_optimize(f, rung=rung, lam=0.0, iters=5, seed=7, cache=cache)
            self.assertEqual(len(opt.params), PARAMS_BY_RUNG[rung])


class TestGridAndCurve(unittest.TestCase):
    def test_curve_is_ascending_in_params(self):
        params = [m1h.PARAMS_BY_POINT[p] for p in m1h.CURVE_POINTS]
        self.assertEqual(params, sorted(params))
        self.assertEqual(len(set(m1h.CURVE_POINTS)), 12)
        self.assertEqual(set(m1h.CURVE_POINTS), set(m1g.CURVE_POINTS) | set(M1H_RUNGS))

    def test_seed_rule_extends_m1g(self):
        for k, g in enumerate(m1h.ADDED_GRID):
            self.assertEqual(g["seed_subject"], 9040 + 10 * k)
            self.assertEqual(g["seed_train"], 9140 + 10 * k)
        used = [g["seed_subject"] for g in m1h.GRID] + [g["seed_train"] for g in m1h.GRID]
        self.assertEqual(len(used), len(set(used)))

    def test_grid_reuses_m1g_points_unchanged(self):
        for old, new in zip(m1g.GRID, m1h.GRID[:4]):
            for k in ("key", "sizes", "seed_subject", "seed_train"):
                self.assertEqual(old[k], new[k])
            self.assertEqual(new["mode"], "interp_only")
        self.assertTrue(all(g["mode"] == "full" for g in m1h.GRID[4:]))

    def test_weight_counts_and_scale_spread(self):
        self.assertEqual(m1h.weight_count([8, 24, 24, 4]), 916)
        self.assertEqual(m1h.weight_count([8, 48, 48, 4]), 2980)
        scale = [m1h.subject_scale(g)["weights"] for g in m1h.GRID]
        self.assertEqual(len(set(scale)), len(scale))
        self.assertEqual(m1h.subject_scale(m1h.GRID[-1]), {"weights": 27220, "hidden_layers": 6, "hidden_width": 72})

    def test_added_points_count_in_guideline(self):
        self.assertEqual(len(m1h.ADDED_GRID) * 2, 10)
        self.assertEqual(len(m1h.GRID) * 2, 18)

    def test_iters_cover_all_rungs(self):
        for r in m1h.FULL_RUNGS:
            self.assertIn(r, m1h.ITERS_BY_RUNG)
        for r in M1H_RUNGS:
            self.assertEqual(m1h.ITERS_BY_RUNG[r], 400)


def _curve(**verdicts):
    out = {}
    for name in m1h.CURVE_POINTS:
        out[name] = {"params": m1h.PARAMS_BY_POINT[name], "verdict": verdicts.get(name, "NON_CLOSURE"), "recovered_lambdas": [0.1] if verdicts.get(name) == "A" else []}
    return out


class TestMinRecovery(unittest.TestCase):
    def test_no_recovery_is_missing(self):
        r = m1h.min_recovery(_curve())
        self.assertIsNone(r["min_capacity"])
        self.assertEqual(r["status"], "no_recovery")

    def test_minimum_over_ascending_curve(self):
        r = m1h.min_recovery(_curve(affine18="A", affine20="A", hidden96="A"))
        self.assertEqual((r["min_capacity"], r["rung"]), (18, "affine18"))
        self.assertEqual(r["recovered_lambdas"], [0.1])

    def test_non_monotone_recovery_takes_smallest_recovered(self):
        """小さい段で回復し中間の段で回復しなくても、最小は小さい段のまま(欠測は無視)。"""
        r = m1h.min_recovery(_curve(linear12="A", hidden48="A"))
        self.assertEqual(r["min_capacity"], 12)

    def test_tie_at_equal_params_prefers_ladder_order(self):
        r = m1h.min_recovery(_curve(hidden96x2="A", hidden96="A"))
        self.assertEqual(r["rung"], "hidden96")

    def test_rung_summary_records_lambdas(self):
        stages = [
            {"rung": "affine18", "params_count": 18, "lam": 0.0, "verdict": "NON_CLOSURE", "opt_cons_max": 0.2},
            {"rung": "affine18", "params_count": 18, "lam": 0.01, "verdict": "A", "opt_cons_max": 0.1},
            {"rung": "affine18", "params_count": 18, "lam": 0.1, "verdict": "A", "opt_cons_max": 0.12},
        ]
        s = m1h.rung_summary(stages)["affine18"]
        self.assertEqual(s["verdict"], "A")
        self.assertEqual(s["recovered_lambdas"], [0.01, 0.1])


class TestPowerLaw(unittest.TestCase):
    def test_undecidable_under_two_points(self):
        for pts in ([], [(100, 10)]):
            f = m1h.power_law_fit(pts)
            self.assertEqual(f["judgment"], m1h.JUDGE_UNDECIDABLE)
            self.assertIsNone(f["exponent"])

    def test_two_points_gives_estimate_but_no_interval(self):
        f = m1h.power_law_fit([(100, 10), (10000, 100)])
        self.assertAlmostEqual(f["exponent"], 0.5)
        self.assertIsNone(f["ci_low"])
        self.assertEqual(f["judgment"], m1h.JUDGE_UNDECIDABLE)

    def test_exact_power_law_recovers_exponent(self):
        f = m1h.power_law_fit([(s, 3.0 * s**0.5) for s in (100, 400, 1600, 6400)])
        self.assertAlmostEqual(f["exponent"], 0.5, places=9)
        self.assertEqual(f["judgment"], m1h.JUDGE_SUBLINEAR)

    def test_linear_and_superlinear(self):
        self.assertEqual(m1h.power_law_fit([(s, 2.0 * s) for s in (100, 400, 1600)])["judgment"], m1h.JUDGE_LINEAR)
        self.assertEqual(m1h.power_law_fit([(s, s**1.5) for s in (100, 400, 1600)])["judgment"], m1h.JUDGE_SUPERLINEAR)

    def test_noisy_interval_straddling_one_is_linear(self):
        pts = [(100, 30), (200, 40), (400, 330), (800, 500), (1600, 1300)]
        f = m1h.power_law_fit(pts)
        self.assertLess(f["ci_low"], f["exponent"])
        self.assertGreater(f["ci_high"], f["exponent"])
        lo, hi = f["ci_low"], f["ci_high"]
        expected = m1h.JUDGE_SUBLINEAR if hi < 1 else m1h.JUDGE_SUPERLINEAR if lo > 1 else m1h.JUDGE_LINEAR
        self.assertEqual(f["judgment"], expected)

    def test_flat_capacity_is_sublinear(self):
        f = m1h.power_law_fit([(900, 16), (3000, 16), (7000, 16)])
        self.assertAlmostEqual(f["exponent"], 0.0, places=9)
        self.assertEqual(f["judgment"], m1h.JUDGE_SUBLINEAR)


class TestAssemble(unittest.TestCase):
    def _part(self, key, mode, recovered_rung=None):
        stages = []
        for rung in (m1h.rungs_for({"mode": mode})):
            for lam in (0.0, 0.01, 0.1):
                stages.append({"rung": rung, "params_count": PARAMS_BY_RUNG[rung], "lam": lam,
                               "verdict": "A" if rung == recovered_rung and lam == 0.1 else "NON_CLOSURE", "opt_cons_max": 0.1})
        part = {"point_key": key, "mode": mode, "stages": stages, "identity_per_theta": {"0.05": {"consistency_med": 0.2}}}
        if mode == "full":
            part["linear16"] = {"verdict": "NON_CLOSURE"}
        return part

    def test_assemble_and_identity_check(self):
        parts, m1g_points = {}, []
        for g in m1h.GRID:
            rec = {"width2x": "affine18", "depth3x": "hidden96"}.get(g["key"])
            parts[g["key"]] = self._part(g["key"], g["mode"], rec)
            if g["mode"] == "interp_only":
                m1g_points.append({
                    "point_key": g["key"],
                    "linear16": {"verdict": "NON_CLOSURE"},
                    "stages": [{"rung": r, "params_count": PARAMS_BY_RUNG[r], "lam": 0.0, "verdict": "NON_CLOSURE", "opt_cons_max": 0.1} for r in m1g.CURVE_POINTS[1:]],
                    "identity_per_theta": {"0.05": {"consistency_med": 0.2 if g["key"] != "both2x" else 0.3}},
                })
        rep = m1h.assemble_task_report("product", parts, {"points": m1g_points})
        by = {r["point_key"]: r for r in rep["points"]}
        self.assertEqual(by["width2x"]["min_recovery"]["min_capacity"], 18)
        self.assertEqual(by["depth3x"]["min_recovery"]["min_capacity"], 96)
        self.assertEqual(by["current"]["classification"], "C")
        self.assertTrue(by["current"]["identity_matches_m1g"])
        self.assertFalse(by["both2x"]["identity_matches_m1g"])
        self.assertNotIn("identity_matches_m1g", by["depth1p5x"])
        weights = [r["weights"] for r in rep["recovery_table"]]
        self.assertEqual(weights, sorted(weights))
        self.assertEqual(rep["scaling"]["n"], 2)
        self.assertEqual(rep["scaling"]["judgment"], m1h.JUDGE_UNDECIDABLE)


class TestPreliminaryGolden(unittest.TestCase):
    """予備実測の黄金値(FREEZEブロック7のpreliminary_check)の再現。"""

    def test_detection_power_values(self):
        import importlib.util

        path = os.path.join(os.path.dirname(__file__), "..", "scripts", "m1g_preflight.py")
        spec = importlib.util.spec_from_file_location("m1g_preflight", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        from nichika.measure import DEFAULT_THETAS

        subject = mod.distorted_subject()
        cache = build_opt_cache(subject, thetas=DEFAULT_THETAS, opt_n_x=40, opt_n_g=30, seed=9800, mode="product")
        base = high_optimize(subject, rung="linear12", lam=0.0, thetas=DEFAULT_THETAS, iters=0, seed=9800, cache=cache)
        self.assertEqual(base.opt_cons_max, 0.125046)
        expected = {"linear12": (0.083819, 19), "linear14": (0.087374, 16), "affine18": (0.080616, 11)}
        for rung, (cons, accepts) in expected.items():
            opt = high_optimize(subject, rung=rung, lam=0.0, thetas=DEFAULT_THETAS, iters=400, seed=9800, cache=cache)
            self.assertEqual((opt.opt_cons_max, opt.accepts), (cons, accepts), rung)
            self.assertLess(opt.opt_cons_max, 0.8 * base.opt_cons_max)


if __name__ == "__main__":
    unittest.main()
