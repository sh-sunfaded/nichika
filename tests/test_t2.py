"""FREEZE-T2.md の凍結ブロックと、THEORY-TRUST.md 第8.4節の登録ブロックの封印の検査。"""
import hashlib
import json
import os
import unittest

from nichika import t1, t2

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


class TestT2Freeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.block = _block("FREEZE-T2.md")

    def test_version(self):
        self.assertEqual(self.block["version"], t2.VERSION)

    def test_analysis_files(self):
        for path, want in self.block["analysis_files"].items():
            with open(os.path.join(_ROOT, path), "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), want, path)

    def test_constants(self):
        b = self.block
        self.assertEqual(b["registration"], t2.REGISTRATION)
        self.assertEqual(b["selection"], [dict(r) for r in t2.SELECTION])
        self.assertEqual(b["p4_intervals"], {k: list(v) for k, v in t2.P4_INTERVALS.items()})
        self.assertEqual(b["p3_expected"], t2.P3_EXPECTED)
        self.assertEqual(b["control_seed_base"], t2.CONTROL_SEED_BASE)
        self.assertEqual(b["boot_seed"], t2.BOOT_SEED)
        self.assertEqual(b["protocol"]["r"], 500)
        self.assertEqual(t2.R, 500)

    def test_registration_block_sealed(self):
        body = _registration_body("### 8.4 登録ブロック (T2)")
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), t2.REGISTRATION["block_sha256"])
        for row in t2.SELECTION:
            lo, hi = t2.P4_INTERVALS[row["subject"]]
            self.assertIn(f"{row['point']} {row['subject']}: {lo} 以上 {hi} 以下", body)
            self.assertIn(f"{row['M_plain']:.6f}", body)
            self.assertIn(f"{row['M_kappa']:.6f}", body)
        self.assertIn(f"{t2.P3_EXPECTED:.4f}", body)

    def test_t1_registration_untouched(self):
        body = _registration_body("### 8.2 登録ブロック")
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), t1.REGISTRATION["block_sha256"])

    def test_p3_expected_is_sum_of_phi(self):
        self.assertAlmostEqual(sum(r["phi_D"] for r in t2.SELECTION), t2.P3_EXPECTED, places=3)

    def test_selection_meets_rule(self):
        fit = {"s": 0.01724, "sigma": 0.276, "rho": -0.075}
        den = fit["s"] * fit["sigma"] * (2 - 2 * fit["rho"]) ** 0.5
        subjects = [r["subject"] for r in t2.SELECTION]
        self.assertEqual(len(subjects), len(set(subjects)))
        self.assertGreaterEqual(len(subjects), 3)
        for r in t2.SELECTION:
            self.assertGreaterEqual(abs(r["M_kappa"] - r["M_plain"]) / den, 2.0 - 1e-3)
            self.assertEqual(r["sign_pred"], -1 if r["M_kappa"] > r["M_plain"] else 1)

    def test_seed_bands_disjoint(self):
        spans = [(r["seed_base"], r["seed_base"] + t2.R) for r in t2.SELECTION]
        spans += [(b, b + t2.R) for b in t2.CONTROL_SEED_BASE.values()]
        spans.sort()
        for (a0, a1), (b0, _) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0)
        lo = min(s for s, _ in spans)
        self.assertGreater(lo, max(t1.SEED_BASE.values()) + t1.R)
        self.assertGreater(lo, t1.BOOT_SEED)
        self.assertNotIn(t2.BOOT_SEED, [s for s, _ in spans])

    def test_sign_outcome(self):
        self.assertEqual(t2.sign_outcome(_diff(-0.2, -0.05), -1), t2.MATCH)
        self.assertEqual(t2.sign_outcome(_diff(0.05, 0.2), -1), t2.MISMATCH)
        self.assertEqual(t2.sign_outcome(_diff(0.05, 0.2), 1), t2.MATCH)
        self.assertEqual(t2.sign_outcome(_diff(-0.1, 0.0), -1), t2.UNDECIDABLE)
        self.assertEqual(t2.sign_outcome(_diff(0.0, 0.1), 1), t2.UNDECIDABLE)

    def _parts(self, accepted, diffs):
        return {r["subject"]: {"plain_summary": {"accepted": accepted[r["subject"]]}, "difference": diffs[r["subject"]]}
                for r in t2.SELECTION}

    def test_judge_rule(self):
        inside = {k: v[0] for k, v in t2.P4_INTERVALS.items()}
        good = {r["subject"]: (_diff(-0.3, -0.1) if r["sign_pred"] < 0 else _diff(0.1, 0.3)) for r in t2.SELECTION}
        j = t2.judge(self._parts(inside, good))
        self.assertEqual(j["P3"]["verdict"], t2.SUPPORTED)
        self.assertEqual(j["P4"]["verdict"], t2.SUPPORTED)
        one_undecidable = dict(good)
        one_undecidable[t2.SELECTION[-1]["subject"]] = _diff(-0.1, 0.02)
        self.assertEqual(t2.judge(self._parts(inside, one_undecidable))["P3"]["verdict"], t2.NOT_SUPPORTED)
        out = dict(inside)
        k = t2.SELECTION[0]["subject"]
        out[k] = t2.P4_INTERVALS[k][1] + 1
        self.assertEqual(t2.judge(self._parts(out, good))["P4"]["verdict"], t2.NOT_SUPPORTED)

    def test_choose_expand_steps(self):
        keys = [c["key"] for c in t2.SCREEN_CANDIDATES]
        steps = [c["steps"] for c in t2.SCREEN_CANDIDATES]
        self.assertEqual(t2.choose_expand_steps({keys[0]: 0.127042, keys[1]: 0.147188, keys[2]: 0.101598, keys[3]: 0.107968}), steps[0])
        self.assertIsNone(t2.choose_expand_steps({k: 0.2 for k in keys}))


if __name__ == "__main__":
    unittest.main()
