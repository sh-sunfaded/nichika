"""FREEZE-T4.md の凍結ブロックと、THEORY-TRUST.md 第8.8節の登録ブロックの封印の検査。"""
import hashlib
import json
import math
import os
import unittest

from nichika import t1, t2, t3, t4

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


def _sha(body):
    return hashlib.sha256(body.encode()).hexdigest()


def _Phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


class TestT4Freeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.block = _block("FREEZE-T4.md")

    def test_version(self):
        self.assertEqual(self.block["version"], t4.VERSION)

    def test_analysis_files(self):
        for path, want in self.block["analysis_files"].items():
            with open(os.path.join(_ROOT, path), "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), want, path)

    def test_constants(self):
        b = self.block
        self.assertEqual(b["registration"], t4.REGISTRATION)
        self.assertEqual(b["selection"], [dict(r) for r in t4.SELECTION])
        self.assertEqual(b["remeasure"], [{k: (list(v) if isinstance(v, tuple) else v) for k, v in r.items()} for r in t4.REMEASURE])
        self.assertEqual(b["p7_expected"], t4.P7_EXPECTED)
        self.assertEqual(b["control_seed_base"], t4.CONTROL_SEED_BASE)
        self.assertEqual(b["boot_seed"], t4.BOOT_SEED)
        self.assertEqual(b["protocol"]["r"], 500)
        self.assertEqual(b["protocol"]["boot_b"], 2000)
        self.assertEqual(t4.R, 500)
        self.assertEqual(t4.BOOT_B, 2000)

    def test_registration_block_sealed(self):
        body = _registration_body("### 8.8 登録ブロック (T4)")
        self.assertEqual(_sha(body), t4.REGISTRATION["block_sha256"])
        for row in t4.SELECTION:
            self.assertIn(f"{row['point']:<3} {row['subject']:<17} {row['family']:<10}", body)
            self.assertIn(f"{row['M_plain']:.6f}", body)
            if row["p7"]:
                self.assertIn(f"{row['p7']['M_kappa']:.6f}", body)
        for row in t4.REMEASURE:
            lo, hi = row["interval"]
            self.assertIn(f"{row['point']} {row['subject']}: {lo} 以上 {hi} 以下", body)
        self.assertIn(f"{t4.P7_EXPECTED:.4f}", body)

    def test_earlier_registrations_untouched(self):
        self.assertEqual(_sha(_registration_body("### 8.2 登録ブロック")), t1.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.4 登録ブロック (T2)")), t2.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.6 登録ブロック (T3)")), t3.REGISTRATION["block_sha256"])

    def test_p7_expected_is_sum_of_phi(self):
        self.assertAlmostEqual(sum(_Phi(r["p7"]["D"]) for r in t4.p7_rows()), t4.P7_EXPECTED, places=3)
        self.assertEqual(len(t4.p7_rows()), 8)

    def test_remeasure_matches_t3(self):
        for row in t4.REMEASURE:
            v = t3.selection_row(row["subject"])
            self.assertEqual(v["point"], row["point"])
            self.assertEqual(v["M_plain"], row["M_plain"])
            self.assertEqual(tuple(t3.P6_INTERVALS[row["subject"]]), tuple(row["interval"]))


class TestT4Selection(unittest.TestCase):
    def test_selection_reproducible(self):
        self.assertEqual(t4.select(_ROOT), [dict(r) for r in t4.SELECTION])

    def test_selection_meets_rule(self):
        subjects = [r["subject"] for r in t4.SELECTION]
        self.assertEqual(len(subjects), t4.N_INCREMENT)
        self.assertEqual(len(subjects), len(set(subjects)))
        self.assertTrue(set(subjects).isdisjoint(t4.MEASURED))
        for r in t4.SELECTION:
            self.assertGreaterEqual(r["loc_plain"], t4.UNSAT[0])
            self.assertLessEqual(r["loc_plain"], t4.UNSAT[1])
            if r["p7"]:
                self.assertGreaterEqual(r["p7"]["D"], 2.0 - 1e-3)
                self.assertEqual(r["p7"]["sign_pred"], -1 if r["p7"]["M_kappa"] > r["M_plain"] else 1)

    def test_measured_covers_earlier_subjects(self):
        earlier = {r["subject"] for r in t2.SELECTION} | {r["subject"] for r in t3.SELECTION}
        earlier |= set(json.loads(_read("t1-results/t1-report.json"))["subjects"])
        self.assertTrue(earlier <= t4.MEASURED)

    def test_seed_bands_disjoint(self):
        spans = [(r["seed_base"], r["seed_base"] + t4.R) for r in t4.SELECTION]
        spans += [(b, b + t4.R) for row in t4.REMEASURE for b in row["bands"]]
        spans += [(b, b + t4.R) for b in t4.CONTROL_SEED_BASE.values()]
        spans.sort()
        for (a0, a1), (b0, _) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0)
        self.assertGreaterEqual(min(s for s, _ in spans), 75000)
        self.assertGreater(min(s for s, _ in spans), t3.BOOT_SEED)
        self.assertNotIn(t4.BOOT_SEED, [s for s, _ in spans])
        self.assertGreaterEqual(t4.BOOT_SEED, max(e for _, e in spans))


def _diff(lo, hi):
    return {"ci_low": lo, "ci_high": hi}


class TestT4Judge(unittest.TestCase):
    def _parts(self, diffs, bands):
        parts = {r["point"]: {"difference": diffs[r["point"]]} for r in t4.p7_rows()}
        for row in t4.REMEASURE:
            parts[row["point"]] = {"bands": [{"summary": {"accepted": k}} for k in bands[row["point"]]]}
        return parts

    def test_judge_rule(self):
        good = {r["point"]: (_diff(-0.3, -0.1) if r["p7"]["sign_pred"] < 0 else _diff(0.1, 0.3)) for r in t4.p7_rows()}
        inside = {row["point"]: [row["interval"][0]] * 3 for row in t4.REMEASURE}
        j = t4.judge(self._parts(good, inside))
        self.assertEqual(j["P7"]["verdict"], t4.SUPPORTED)
        self.assertEqual(j["P8"]["verdict"], t4.SUPPORTED)
        one_undecidable = dict(good)
        one_undecidable[t4.p7_rows()[-1]["point"]] = _diff(-0.1, 0.02)
        self.assertEqual(t4.judge(self._parts(one_undecidable, inside))["P7"]["verdict"], t4.NOT_SUPPORTED)
        v2 = t4.REMEASURE[0]
        two_of_three = dict(inside)
        two_of_three[v2["point"]] = [v2["interval"][1], v2["interval"][1] + 1, v2["interval"][0]]
        j = t4.judge(self._parts(good, two_of_three))
        self.assertEqual(j["P8"]["per_point"][v2["point"]]["outcome"], t4.RETURNED)
        self.assertEqual(j["P8"]["verdict"], t4.SUPPORTED)
        one_of_three = dict(inside)
        one_of_three[v2["point"]] = [v2["interval"][1] + 1, v2["interval"][1] + 1, v2["interval"][0]]
        self.assertEqual(t4.judge(self._parts(good, one_of_three))["P8"]["verdict"], t4.NOT_SUPPORTED)


class TestT4Residuals(unittest.TestCase):
    def test_prior_residuals(self):
        fit = t2.theory_fit(_ROOT)
        rows = t4.prior_rows(_ROOT)
        self.assertEqual(len(rows), 21)
        want = [-0.045, -0.451, 0.057, -0.453, 0.263, 0.397, -0.081, -0.356, 0.003, 0.900, 0.360, 1.130, 0.186, 0.165,
                -0.436, -0.101, -0.170, 0.338, 0.264, -0.067, 0.227]
        got = [t4.u_g(r["accepted"], r["n"], r["M_plain"], fit) for r in rows]
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, delta=0.0015)
        agg = t4.aggregate(got, fit["sigma"])
        self.assertLess(agg["p_upper"], 0.0025)
        self.assertGreater(agg["p_upper"], 0.0015)
        self.assertTrue(agg["rejected"])

    def test_chi2(self):
        self.assertAlmostEqual(t4.chi2_sf(2.0, 2), math.exp(-1.0), places=10)
        self.assertAlmostEqual(t4.chi2_sf(31.410, 20), 0.05, places=3)
        self.assertAlmostEqual(t4.chi2_sf(3.841, 1), 0.05, places=3)


if __name__ == "__main__":
    unittest.main()
