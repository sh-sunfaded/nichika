"""FREEZE-REV1.md の凍結ブロックと、THEORY-TRUST.md 第8.10節の登録ブロックの封印の検査。"""
import hashlib
import importlib.util
import json
import math
import os
import random
import unittest

from nichika import rev1, t1, t2, t3, t4

_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))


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


def _checker():
    spec = importlib.util.spec_from_file_location("rev1_check", os.path.join(_ROOT, "theory", "rev1_check.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestRev1Freeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.block = _block("FREEZE-REV1.md")

    def test_version(self):
        self.assertEqual(self.block["version"], rev1.VERSION)

    def test_analysis_files(self):
        for path, want in self.block["analysis_files"].items():
            with open(os.path.join(_ROOT, path), "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), want, path)

    def test_constants(self):
        b = self.block
        self.assertEqual(b["registration"], rev1.REGISTRATION)
        self.assertEqual(b["fit"], rev1.FIT)
        self.assertEqual(b["selection"], rev1.selection(_ROOT))
        self.assertEqual(b["control_seed_base"], rev1.CONTROL_SEED_BASE)
        self.assertEqual(b["boot_seed"], rev1.BOOT_SEED)
        self.assertEqual(b["rules"]["p9_max_misses"], rev1.P9_MAX_MISSES)
        self.assertEqual(b["rules"]["p10_alpha"], rev1.P10_ALPHA)
        self.assertEqual(b["protocol"]["r"], 500)
        self.assertEqual(b["protocol"]["boot_b"], 2000)
        self.assertEqual(rev1.R, 500)
        self.assertEqual(rev1.REGISTRATION["commit"], b["registration"]["commit"])
        self.assertEqual(len(rev1.REGISTRATION["commit"]), 40)

    def test_registration_block_sealed(self):
        body = _registration_body("### 8.10 登録ブロック (rev1)")
        self.assertEqual(_sha(body), rev1.REGISTRATION["block_sha256"])
        self.assertNotIn("仮", body)
        self.assertIn(rev1.REGISTRATION["version"], body)
        for subj, m, lo, hi in rev1.INTERVALS:
            self.assertIn(f"  {subj:<13} {rev1.family(subj):<8} {m:.6f}", body)
            self.assertIn(f"{lo:3d}〜{hi}\n", body)
        self.assertIn("(both3x) 19被験体の r の平均は、他族13被験体の r の平均より大きい", body)
        self.assertIn(f"区間の外に出た被験体の数が{rev1.P9_MAX_MISSES}以下", body)

    def test_earlier_registrations_untouched(self):
        self.assertEqual(_sha(_registration_body("### 8.2 登録ブロック")), t1.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.4 登録ブロック (T2)")), t2.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.6 登録ブロック (T3)")), t3.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.8 登録ブロック (T4)")), t4.REGISTRATION["block_sha256"])

    def test_registration_parse_matches_constants(self):
        reg = _checker().registration(_ROOT)
        self.assertAlmostEqual(reg["a0"], rev1.FIT["a0"], places=6)
        self.assertAlmostEqual(reg["b"], rev1.FIT["b"], places=5)
        self.assertEqual([(r["subject"], r["M"], r["lo"], r["hi"]) for r in reg["rows"]], [tuple(x) for x in rev1.INTERVALS])
        self.assertEqual(reg["max_misses"], rev1.P9_MAX_MISSES)


class TestRev1Selection(unittest.TestCase):
    def test_targets_from_pool(self):
        c = json.loads(_read("t4-results/candidates.json"))
        pool = {p["subject"] for p in c["pool"]}
        done = {s["subject"] for s in c["selection"]}
        got = [r["subject"] for r in rev1.selection(_ROOT)]
        self.assertEqual(len(pool), 52)
        self.assertEqual(set(got), pool - done)
        self.assertEqual(len(got), 32)
        self.assertTrue(set(got).isdisjoint(t4.MEASURED))
        fams = [rev1.family(s) for s in got]
        self.assertEqual(fams.count("both3x"), 19)
        self.assertEqual(fams.count("width2x"), 13)

    def test_intervals_from_fit(self):
        for r, (subj, m, lo, hi) in zip(rev1.selection(_ROOT), rev1.INTERVALS):
            self.assertEqual(r["subject"], subj)
            self.assertEqual(round(r["M_plain"], 6), m)
            self.assertEqual(tuple(r["interval"]), (lo, hi))

    def test_seed_bands_disjoint(self):
        sel = rev1.selection(_ROOT)
        self.assertEqual([r["seed_base"] for r in sel], [rev1.SEED_START + rev1.SEED_STEP * i for i in range(32)])
        spans = [(r["seed_base"], r["seed_base"] + rev1.R) for r in sel]
        spans += [(b, b + rev1.R) for b in rev1.CONTROL_SEED_BASE.values()]
        spans.sort()
        for (a0, a1), (b0, _) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0)
        for lo, hi in rev1.EXISTING_BANDS:
            for s, e in spans:
                self.assertTrue(e <= lo or s > hi)
        self.assertGreater(min(s for s, _ in spans), t4.BOOT_SEED)
        self.assertGreaterEqual(rev1.BOOT_SEED, max(e for _, e in spans))


class TestRev1Judge(unittest.TestCase):
    def _rows(self, ks):
        return [{"subject": s, "family": rev1.family(s), "M_plain": m, "k": k, "interval": [lo, hi]}
                for (s, m, lo, hi), k in zip(rev1.INTERVALS, ks)]

    def test_p9_rule(self):
        center = [(lo + hi) // 2 for _, _, lo, hi in rev1.INTERVALS]
        self.assertEqual(rev1.judge(self._rows(center))["P9"]["verdict"], rev1.SUPPORTED)
        ks = list(center)
        for i in range(4):
            ks[i] = rev1.INTERVALS[i][3] + 1
        j = rev1.judge(self._rows(ks))
        self.assertEqual(j["P9"]["n_misses"], 4)
        self.assertEqual(j["P9"]["verdict"], rev1.SUPPORTED)
        ks[4] = rev1.INTERVALS[4][2] - 1
        self.assertEqual(rev1.judge(self._rows(ks))["P9"]["verdict"], rev1.NOT_SUPPORTED)
        edge = [lo for _, _, lo, _ in rev1.INTERVALS]
        self.assertEqual(rev1.judge(self._rows(edge))["P9"]["n_misses"], 0)

    def test_binomial_critical(self):
        tail = lambda x: sum(math.comb(32, k) * 0.05 ** k * 0.95 ** (32 - k) for k in range(x, 33))  # noqa: E731
        self.assertLessEqual(tail(rev1.P9_MAX_MISSES + 1), 0.05)
        self.assertGreater(tail(rev1.P9_MAX_MISSES), 0.05)
        self.assertAlmostEqual(tail(5), 0.020, places=3)
        self.assertAlmostEqual(tail(4), 0.074, places=3)

    def test_t_sf(self):
        self.assertAlmostEqual(rev1.t_sf(1.0, 1), 0.25, places=12)
        self.assertAlmostEqual(rev1.t_sf(1.812461, 10), 0.05, places=6)
        self.assertAlmostEqual(rev1.t_sf(2.0, 5) + rev1.t_sf(-2.0, 5), 1.0, places=12)
        self.assertAlmostEqual(rev1.t_sf(0.0, 7.3), 0.5, places=12)

    def test_resid_clipping(self):
        m = 0.15
        self.assertAlmostEqual(rev1.resid(0, m), rev1.Phi_inv(0.5 / 500) - rev1.FIT["a0"], places=9)
        self.assertAlmostEqual(rev1.resid(500, m), rev1.Phi_inv(499.5 / 500) - rev1.FIT["a0"], places=9)

    def test_p10_matches_independent_checker(self):
        chk = _checker()
        rng = random.Random(5)
        for shift in (0.6, 0.0, -0.3):
            ks = []
            for subj, m, _, _ in rev1.INTERVALS:
                z = rev1.FIT["a0"] + rev1.FIT["b"] * (0.15 - m) + (shift if rev1.family(subj) == "both3x" else 0.0) + rng.gauss(0, 0.32)
                ks.append(max(0, min(500, round(500 * rev1.Phi(z)))))
            j = rev1.judge(self._rows(ks))["P10"]
            xs = [rev1.resid(k, m) for (s, m, _, _), k in zip(rev1.INTERVALS, ks) if rev1.family(s) == "both3x"]
            ys = [rev1.resid(k, m) for (s, m, _, _), k in zip(rev1.INTERVALS, ks) if rev1.family(s) != "both3x"]
            self.assertEqual(len(xs), 19)
            self.assertEqual(len(ys), 13)
            self.assertAlmostEqual(chk.norm_inv(0.3), rev1.Phi_inv(0.3), places=9)
            self.assertAlmostEqual(chk.t_upper(j["t"], j["df"]), j["p_one_sided"], places=6)
            self.assertEqual(j["verdict"], rev1.SUPPORTED if j["p_one_sided"] < 0.05 else rev1.NOT_SUPPORTED)


if __name__ == "__main__":
    unittest.main()
