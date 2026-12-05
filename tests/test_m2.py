"""M2受理率ベンチの単体試験(吸収率・(kappa)の読み込み・集計・対応測定の乱数の対応)。"""
import json
import os
import random
import unittest

from nichika import m2
from nichika.measure import measure_full
from nichika.rungs import make_kappa
from nichika.subjects import ExactProductSubject

ROOT = os.path.join(os.path.dirname(__file__), "..")


def _arm(seeds, flags):
    return [{"seed": s, "accepted": f, "verdict": "A" if f else "NON_CLOSURE", "cons_max": 0.1, "hom_max": 0.0} for s, f in zip(seeds, flags)]


class TestAbsorption(unittest.TestCase):
    def test_formula(self):
        self.assertAlmostEqual(m2.absorption(0.2, 0.15), 0.25)
        self.assertEqual(m2.absorption(0.2, 0.2), 0.0)
        self.assertLess(m2.absorption(0.12, 0.13), 0.0)

    def test_known_values_from_m1h(self):
        """(M1-h)/(M1-g)の既知の値: 幅x2の恒等0.166747から回復段0.14727、両x2の恒等0.126574から0.137286。"""
        k = m2.load_kappa("width2x")
        self.assertEqual((k["rung"], k["lam"], k["source"]), ("affine20", 0.1, "m1g-results/m1g-report.json"))
        self.assertEqual((k["identity_cons"], k["recovered_cons"]), (0.166747, 0.14727))
        self.assertAlmostEqual(k["absorption"], (0.166747 - 0.14727) / 0.166747)
        b = m2.load_kappa("both2x")
        self.assertEqual((b["rung"], b["lam"]), ("linear12", 0.0))
        self.assertEqual((b["identity_cons"], b["recovered_cons"]), (0.126574, 0.137286))
        self.assertLess(b["absorption"], 0.0)

    def test_consistency_max_reads_max_over_thetas(self):
        self.assertEqual(m2.consistency_max({"0.05": {"consistency_med": 0.1}, "0.1": {"consistency_med": 0.3}}), 0.3)


class TestKappaLoading(unittest.TestCase):
    def test_params_match_stored_parts(self):
        with open(os.path.join(ROOT, "m1h-results", "parts", "both2x_product.json"), encoding="utf-8") as fh:
            part = json.load(fh)
        stored = next(s for s in part["stages"] if s["rung"] == "linear12" and s["lam"] == 0.0)
        self.assertEqual(m2.load_kappa("both2x")["params"], stored["params"])
        with open(os.path.join(ROOT, "m1g-results", "m1g-report.json"), encoding="utf-8") as fh:
            g = json.load(fh)
        p = next(p for p in g["tasks"][0]["points"] if p["point_key"] == "width2x")
        stored = next(s for s in p["stages"] if s["rung"] == "affine20" and s["lam"] == 0.1)
        self.assertEqual(m2.load_kappa("width2x")["params"], stored["params"])

    def test_all_four_points_have_kappa_with_recovered_lambda(self):
        for key in m2.SUBJECT_POINTS:
            k = m2.load_kappa(key)
            self.assertIn(k["lam"], k["recovered_lambdas"])

    def test_kappa_subject_applies_kappa_after_base(self):
        k = m2.load_kappa("width2x")
        base = ExactProductSubject()
        sub = m2.kappa_subject(base, k["rung"], k["params"])
        x = [0.5, 0.5, 0.5, 0.5, 0.1, 0.7, 0.2, 0.6]
        self.assertEqual(sub(x), make_kappa(k["rung"], tuple(k["params"]))(tuple(base(x))))


class TestPairing(unittest.TestCase):
    def test_same_seed_gives_same_samples_for_plain_and_kappa(self):
        k = m2.load_kappa("width2x")
        base = ExactProductSubject()
        sub = m2.kappa_subject(base, k["rung"], k["params"])
        a = measure_full(base, thetas=m2.THETAS, n_x=m2.N_X, n_g=m2.N_G, seed=12345, mode="product")
        b = measure_full(sub, thetas=m2.THETAS, n_x=m2.N_X, n_g=m2.N_G, seed=12345, mode="product")
        for t in m2.THETAS:
            self.assertEqual(a[t].xs, b[t].xs)
            self.assertEqual(a[t].gammas, b[t].gammas)

    def test_proposal_seeds_are_independent_and_unique(self):
        seeds = [m2.proposal_seed(k, i) for k in m2.PART_KEYS for i in range(m2.R)]
        self.assertEqual(len(seeds), len(set(seeds)))

    def test_arms_share_seeds(self):
        base = ExactProductSubject()
        a = m2.run_arm(base, "control_pos", r=3)
        b = m2.run_arm(base, "control_pos", r=3)
        self.assertEqual(a, b)
        self.assertEqual([p["seed"] for p in a], [m2.proposal_seed("control_pos", i) for i in range(3)])

    def test_paired_difference_rejects_unpaired(self):
        with self.assertRaises(ValueError):
            m2.paired_difference(_arm([1, 2], [True, False]), _arm([1, 3], [True, False]))
        with self.assertRaises(ValueError):
            m2.paired_difference(_arm([1, 2], [True, False]), _arm([1], [True]))


class TestAggregation(unittest.TestCase):
    def test_rate_and_summary(self):
        arm = _arm(range(10), [True] * 3 + [False] * 7)
        self.assertEqual(m2.acceptance_rate(arm), 0.3)
        s = m2.arm_summary(arm)
        self.assertEqual((s["n"], s["accepted"]), (10, 3))
        self.assertLess(s["wilson"][0], 0.3)
        self.assertGreater(s["wilson"][1], 0.3)

    def test_wilson_bounds(self):
        lo, hi = m2.wilson_interval(0, 50)
        self.assertEqual(lo, 0.0)
        self.assertGreater(hi, 0.0)
        lo, hi = m2.wilson_interval(50, 50)
        self.assertAlmostEqual(hi, 1.0, places=12)

    def test_paired_difference_counts_and_ci(self):
        seeds = list(range(100))
        plain = _arm(seeds, [i < 20 for i in seeds])
        kap = _arm(seeds, [i < 50 for i in seeds])
        d = m2.paired_difference(plain, kap)
        self.assertEqual((d["gained"], d["lost"], d["n"]), (30, 0, 100))
        self.assertAlmostEqual(d["diff"], 0.3)
        self.assertGreater(d["ci_low"], 0.0)
        self.assertEqual(m2.rise_verdict(d), m2.VERDICT_RISE)

    def test_no_rise_when_interval_covers_zero(self):
        seeds = list(range(100))
        plain = _arm(seeds, [i % 2 == 0 for i in seeds])
        kap = _arm(seeds, [i % 2 == 0 or i == 1 for i in seeds])
        d = m2.paired_difference(plain, kap)
        self.assertEqual(m2.rise_verdict(d), m2.VERDICT_NO_RISE)
        decrease = m2.paired_difference(kap, plain)
        self.assertEqual(m2.rise_verdict(decrease), m2.VERDICT_NO_RISE)

    def test_paired_difference_is_deterministic(self):
        seeds = list(range(60))
        p, k = _arm(seeds, [i < 10 for i in seeds]), _arm(seeds, [i < 25 for i in seeds])
        self.assertEqual(m2.paired_difference(p, k), m2.paired_difference(p, k))

    def test_monotone_correspondence(self):
        rows = [
            {"point_key": "a", "absorption": 0.1, "improvement": 0.05},
            {"point_key": "b", "absorption": 0.2, "improvement": 0.10},
            {"point_key": "c", "absorption": 0.3, "improvement": 0.20},
        ]
        self.assertEqual(m2.monotone_correspondence(rows)["verdict"], m2.VERDICT_MONOTONE)
        rows[2]["improvement"] = 0.0
        r = m2.monotone_correspondence(rows)
        self.assertEqual(r["verdict"], m2.VERDICT_NOT_MONOTONE)
        self.assertEqual((r["concordant_pairs"], r["pairs"]), (1, 3))
        rows[2]["improvement"] = 0.10  # 同順位は一致に数えない
        self.assertEqual(m2.monotone_correspondence(rows)["verdict"], m2.VERDICT_NOT_MONOTONE)

    def test_assemble_without_followup(self):
        def part(plain_flags, kap_flags):
            seeds = list(range(40))
            p, k = _arm(seeds, plain_flags), _arm(seeds, kap_flags)
            d = m2.paired_difference(p, k)
            return {"plain_summary": m2.arm_summary(p), "kappa_summary": m2.arm_summary(k), "difference": d, "verdict": m2.rise_verdict(d)}

        ctrl = {"summary": m2.arm_summary(_arm(range(10), [True] * 10))}
        parts = {
            "width2x": part([i < 10 for i in range(40)], [i < 30 for i in range(40)]),
            "both2x": part([True] * 40, [True] * 40),
            "control_pos": ctrl,
            "control_neg": {"summary": m2.arm_summary(_arm(range(10), [False] * 10))},
        }
        rep = m2.assemble_report(parts)
        self.assertEqual(rep["main_verdicts"], {"width2x": m2.VERDICT_RISE, "both2x": m2.VERDICT_NO_RISE})
        self.assertEqual(rep["main_verdict"], m2.VERDICT_NO_RISE)
        self.assertNotIn("monotone_correspondence", rep)
        self.assertEqual(len(rep["absorption_table"]), 4)


class TestControls(unittest.TestCase):
    """予備実測の黄金値: 陽性対照は全受理、陰性対照は全棄却(凍結の標本規模)。"""

    def test_controls_separate(self):
        pos = m2.run_arm(m2.control_subject("control_pos"), "control_pos", r=100)
        neg = m2.run_arm(m2.control_subject("control_neg"), "control_neg", r=100)
        self.assertEqual(m2.acceptance_rate(pos), 1.0)
        self.assertEqual(m2.acceptance_rate(neg), 0.0)


if __name__ == "__main__":
    unittest.main()
