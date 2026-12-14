"""FREEZE-T3.md の凍結ブロックと、THEORY-TRUST.md 第8.6節の登録ブロックの封印の検査。"""
import hashlib
import json
import os
import unittest

from nichika import t1, t2, t3

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _read(name):
    with open(os.path.join(_ROOT, name), encoding="utf-8") as fh:
        return fh.read()


def _block(name):
    text = _read(name)
    start = text.index("```json\n") + len("```json\n")
    end = text.index("\n```", start)
    return json.loads(text[start:end])


def _registration_body(heading):
    text = _read("THEORY-TRUST.md")
    h = text.index(heading)
    s = text.index("```text\n", h) + len("```text\n")
    e = text.index("\n```", s)
    return text[s:e + 1]


def _diff(lo, hi):
    return {"ci_low": lo, "ci_high": hi}


class TestT3Freeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.block = _block("FREEZE-T3.md")

    def test_version(self):
        self.assertEqual(self.block["version"], t3.VERSION)

    def test_analysis_files(self):
        for path, want in self.block["analysis_files"].items():
            with open(os.path.join(_ROOT, path), "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), want, path)

    def test_constants(self):
        b = self.block
        self.assertEqual(b["registration"], t3.REGISTRATION)
        self.assertEqual(b["selection"], [dict(r) for r in t3.SELECTION])
        self.assertEqual(b["p6_intervals"], {k: list(v) for k, v in t3.P6_INTERVALS.items()})
        self.assertEqual(b["p5_expected"], t3.P5_EXPECTED)
        self.assertEqual(b["p6_critical"], t3.P6_CRITICAL)
        self.assertEqual(b["control_seed_base"], t3.CONTROL_SEED_BASE)
        self.assertEqual(b["boot_seed"], t3.BOOT_SEED)
        self.assertEqual(b["protocol"]["r"], 500)
        self.assertEqual(t3.R, 500)

    def test_registration_block_sealed(self):
        body = _registration_body("### 8.6 登録ブロック (T3)")
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), t3.REGISTRATION["block_sha256"])
        for row in t3.SELECTION:
            lo, hi = t3.P6_INTERVALS[row["subject"]]
            self.assertIn(f"{row['point']} {row['subject']}: {lo} 以上 {hi} 以下", body)
            self.assertIn(f"{row['M_plain']:.6f}", body)
            self.assertIn(f"{row['M_kappa']:.6f}", body)
        self.assertIn(f"{t3.P5_EXPECTED:.4f}", body)
        self.assertIn(f"X <= {t3.P6_CRITICAL}", body)

    def test_earlier_registrations_untouched(self):
        self.assertEqual(hashlib.sha256(_registration_body("### 8.2 登録ブロック").encode()).hexdigest(), t1.REGISTRATION["block_sha256"])
        self.assertEqual(hashlib.sha256(_registration_body("### 8.4 登録ブロック (T2)").encode()).hexdigest(), t2.REGISTRATION["block_sha256"])

    def test_p5_expected_is_sum_of_phi(self):
        self.assertAlmostEqual(sum(r["phi_D"] for r in t3.SELECTION), t3.P5_EXPECTED, places=3)

    def test_p6_critical(self):
        n = len(t3.prior_intervals(_ROOT)) + len(t3.SELECTION)
        self.assertEqual(t3.critical_hits(n), t3.P6_CRITICAL)
        self.assertLess(t3.binom_cdf(t3.P6_CRITICAL, n, 0.95), 0.05)
        self.assertGreaterEqual(t3.binom_cdf(t3.P6_CRITICAL + 1, n, 0.95), 0.05)

    def test_prior_intervals(self):
        p = t3.prior_intervals(_ROOT)
        self.assertEqual(len(p), 8)
        self.assertEqual(sum(x["inside"] for x in p), 8)

    def test_selection_meets_rule(self):
        fit = {"s": 0.01724, "sigma": 0.276, "rho": -0.075}
        den = fit["s"] * fit["sigma"] * (2 - 2 * fit["rho"]) ** 0.5
        subjects = [r["subject"] for r in t3.SELECTION]
        self.assertEqual(len(subjects), len(set(subjects)))
        self.assertTrue(set(subjects).isdisjoint(r["subject"] for r in t2.SELECTION))
        for r in t3.SELECTION:
            self.assertTrue(r["subject"] in t3.SEARCH_KEYS)
            self.assertGreaterEqual(abs(r["M_kappa"] - r["M_plain"]) / den, 2.0 - 1e-3)
            self.assertEqual(r["sign_pred"], -1 if r["M_kappa"] > r["M_plain"] else 1)

    def test_seed_bands_disjoint(self):
        spans = [(r["seed_base"], r["seed_base"] + t3.R) for r in t3.SELECTION]
        spans += [(b, b + t3.R) for b in t3.CONTROL_SEED_BASE.values()]
        spans.sort()
        for (a0, a1), (b0, _) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0)
        lo = min(s for s, _ in spans)
        self.assertGreater(lo, t2.BOOT_SEED)
        self.assertGreater(lo, max(c["seed_subject"] for c in t3.SEARCH_CANDIDATES))
        self.assertNotIn(t3.BOOT_SEED, [s for s, _ in spans])

    def _parts(self, accepted, diffs):
        return {r["subject"]: {"plain_summary": {"accepted": accepted[r["subject"]]}, "difference": diffs[r["subject"]]}
                for r in t3.SELECTION}

    def test_judge_rule(self):
        inside = {k: v[0] for k, v in t3.P6_INTERVALS.items()}
        good = {r["subject"]: (_diff(-0.3, -0.1) if r["sign_pred"] < 0 else _diff(0.1, 0.3)) for r in t3.SELECTION}
        j = t3.judge(self._parts(inside, good), _ROOT)
        self.assertEqual(j["P5"]["verdict"], t3.SUPPORTED)
        self.assertEqual(j["P6"]["verdict"], t3.SUPPORTED)
        self.assertEqual(j["P6"]["cumulative"]["n"], 8 + len(t3.SELECTION))
        one_undecidable = dict(good)
        one_undecidable[t3.SELECTION[-1]["subject"]] = _diff(-0.1, 0.02)
        self.assertEqual(t3.judge(self._parts(inside, one_undecidable), _ROOT)["P5"]["verdict"], t3.NOT_SUPPORTED)
        out = dict(inside)
        k = t3.SELECTION[0]["subject"]
        out[k] = t3.P6_INTERVALS[k][1] + 1
        self.assertEqual(t3.judge(self._parts(out, good), _ROOT)["P6"]["verdict"], t3.NOT_SUPPORTED)


class TestT3Search(unittest.TestCase):
    def test_candidates(self):
        self.assertEqual(len(t3.SEARCH_CANDIDATES), 36)
        self.assertEqual(t3.SEARCH_CANDIDATES[0]["seed_subject"], 23020)
        self.assertEqual(t3.SEARCH_CANDIDATES[0]["steps"], 7200)
        used = {c["seed_subject"] for c in t2.all_candidates()}
        self.assertTrue(used.isdisjoint(c["seed_subject"] for c in t3.SEARCH_CANDIDATES))

    def test_binomial(self):
        self.assertAlmostEqual(t3.binom_cdf(20, 20, 0.95), 1.0, places=12)
        self.assertEqual(t3.critical_hits(20), 16)


if __name__ == "__main__":
    unittest.main()
