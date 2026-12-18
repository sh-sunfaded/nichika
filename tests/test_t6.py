"""FREEZE-T6.md の凍結ブロックと、THEORY-TRUST.md 第8.14節の登録ブロック(rev2)の封印の検査。"""
import hashlib
import importlib.util
import json
import math
import os
import random
import sys
import unittest

from nichika import rev1, t1, t2, t3, t4, t5, t6

_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))


def _read(name):
    with open(os.path.join(_ROOT, name), encoding="utf-8") as fh:
        return fh.read()


def _block(name):
    text = _read(name)
    start = text.index("```json\n") + len("```json\n")
    end = text.index("\n```", start)
    return json.loads(text[start:end])


def _assert_close(case, got, want, path="plan"):
    """浮動小数だけ相対 1e-12 の幅を許し、ほかは完全一致を求める(環境による末尾の桁の差を吸収する。FREEZE-T5.md の追記と同じ扱い)。"""
    if isinstance(want, float) or isinstance(got, float):
        case.assertIsInstance(got, (int, float), path)
        case.assertIsInstance(want, (int, float), path)
        case.assertTrue(math.isclose(got, want, rel_tol=1e-12, abs_tol=1e-15), f"{path}: {got!r} != {want!r}")
    elif isinstance(want, dict):
        case.assertIsInstance(got, dict, path)
        case.assertEqual(sorted(got), sorted(want), path)
        for k in want:
            _assert_close(case, got[k], want[k], f"{path}.{k}")
    elif isinstance(want, list):
        case.assertIsInstance(got, list, path)
        case.assertEqual(len(got), len(want), path)
        for i, (g, w) in enumerate(zip(got, want)):
            _assert_close(case, g, w, f"{path}[{i}]")
    else:
        case.assertEqual(got, want, path)


def _registration_body(heading):
    text = _read("THEORY-TRUST.md")
    h = text.index(heading)
    s = text.index("```text\n", h) + len("```text\n")
    e = text.index("\n```", s)
    return text[s:e + 1]


def _sha(body):
    return hashlib.sha256(body.encode()).hexdigest()


def _checker():
    sys.path.insert(0, os.path.join(_ROOT, "theory"))
    spec = importlib.util.spec_from_file_location("t6_check", os.path.join(_ROOT, "theory", "t6_check.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestT6Freeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.block = _block("FREEZE-T6.md")

    def test_version(self):
        self.assertEqual(self.block["version"], t6.VERSION)

    def test_analysis_files(self):
        for path, want in self.block["analysis_files"].items():
            with open(os.path.join(_ROOT, path), "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), want, path)

    def test_constants(self):
        b = self.block
        self.assertEqual(b["registration"], t6.REGISTRATION)
        self.assertEqual(b["fit"], t6.FIT)
        self.assertEqual({k: v for k, v in t6.FIT.items() if k != "rho"}, {k: v for k, v in rev1.FIT.items() if k != "rho"})
        self.assertEqual(t6.FIT["rho"], 0.8494)
        self.assertEqual(round(t6.d_denominator(), 7), t6.D_DENOMINATOR_REGISTERED)
        self.assertEqual(b["control_seed_base"], t6.CONTROL_SEED_BASE)
        self.assertEqual(b["boot_seed"], t6.BOOT_SEED)
        self.assertEqual(b["rules"]["p14_rho"], t6.RHO_REGISTERED)
        self.assertEqual(b["protocol"]["r"], 500)
        self.assertEqual(b["protocol"]["boot_b"], 2000)
        self.assertEqual(t6.R, 500)
        self.assertEqual(len(t6.REGISTRATION["commit"]), 40)

    def test_plan_matches_freeze_and_table(self):
        p = t6.plan(_ROOT)
        _assert_close(self, json.loads(json.dumps(p)), self.block["plan"])
        got = [(r["point"], r["subject"], round(r["M_plain"], 6), r["kappa"]["rung"], r["kappa"]["lam"],
                round(r["kappa"]["M_kappa"], 6), r["seed_base"], tuple(r["interval_plain"]), tuple(r["interval_kappa"]))
               for r in p["pairs"]]
        self.assertEqual(got, list(t6.PAIRS_TABLE))

    def test_registration_block_sealed(self):
        body = _registration_body("### 8.14 登録ブロック (rev2)")
        self.assertEqual(_sha(body), t6.REGISTRATION["block_sha256"])
        self.assertIn(t6.REGISTRATION["version"], body)
        for pt, subj, m, rung, lam, mk, seed, (lo0, hi0), (lo1, hi1) in t6.PAIRS_TABLE:
            self.assertRegex(body, rf"  {pt}\s+{subj}\s+{t6.family(subj)}\s+{m:.6f}\s+{rung}\s+{lam:.2f}\s+{mk:.6f}\s+[0-9.]+"
                                   rf"\s+{seed}\s+{lo0}〜{hi0}\s+{lo1}〜{hi1}\n")
        self.assertIn(f"{t6.P14_INTERVAL_N19[0]}〜{t6.P14_INTERVAL_N19[1]}", body)
        self.assertIn(f"{t6.D_DENOMINATOR_REGISTERED}", body)

    def test_earlier_registrations_untouched(self):
        self.assertEqual(_sha(_registration_body("### 8.2 登録ブロック")), t1.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.4 登録ブロック (T2)")), t2.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.6 登録ブロック (T3)")), t3.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.8 登録ブロック (T4)")), t4.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.10 登録ブロック (rev1)")), rev1.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.12 登録ブロック (T5)")), t5.REGISTRATION["block_sha256"])

    def test_registration_parse_matches_constants(self):
        reg = _checker().registration(_ROOT)
        self.assertAlmostEqual(reg["a0"], t6.FIT["a0"], places=6)
        self.assertAlmostEqual(reg["c"], t6.FIT["c_both3x"], places=6)
        self.assertAlmostEqual(reg["b"], t6.FIT["b"], places=5)
        self.assertEqual(reg["rho"], t6.RHO_REGISTERED)
        self.assertAlmostEqual(reg["z975"], t6.Z975, places=6)
        self.assertEqual([(r["point"], r["subject"], r["M"], r["rung"], r["lam"], r["M_kappa"], r["seed"]) for r in reg["pairs"]],
                         [x[:7] for x in t6.PAIRS_TABLE])


class TestT6Selection(unittest.TestCase):
    def test_population(self):
        got = [x[1] for x in t6.PAIRS_TABLE]
        self.assertEqual(len(got), t6.N_MAX_PAIRS)
        self.assertEqual(set(got), set(t6.REV1_REMAINING) | set(t6.OUTSIDE))
        rev = {r["subject"] for r in rev1.selection(_ROOT)}
        t5_pairs = {x[1] for x in t5.PAIRS_TABLE}
        self.assertEqual(set(t6.REV1_REMAINING), rev - t5_pairs)
        self.assertTrue(set(got).isdisjoint(t5_pairs))
        self.assertTrue(set(got).isdisjoint({x[1] for x in t5.FAR_TABLE}))
        self.assertNotIn(t5.V4, got)
        self.assertTrue(set(t6.OUTSIDE).isdisjoint(t5.measured_subjects(_ROOT)))
        self.assertTrue(all(c["stage"] for c in t6.candidates(_ROOT)))
        self.assertEqual(len(t6.candidates(_ROOT)), t6.N_MAX_PAIRS)

    def test_pair_stages_unsaturated_and_ordered(self):
        ds = []
        for _, subj, m, _, _, mk, _, _, _ in t6.PAIRS_TABLE:
            fam = t6.family(subj)
            for mm in (m, mk):
                self.assertTrue(0.05 <= t6.Phi(t6.z_center(mm, fam)) <= 0.95, subj)
            ds.append(abs(mk - m) / t6.d_denominator())
        self.assertEqual(ds, sorted(ds, reverse=True))
        self.assertEqual(sum(1 for d in ds if d >= 2.0), 3)

    def test_intervals(self):
        for _, subj, m, _, _, mk, _, i0, i1 in t6.PAIRS_TABLE:
            self.assertEqual(t6.interval_of(m, t6.family(subj)), i0)
            self.assertEqual(t6.interval_of(mk, t6.family(subj)), i1)

    def test_seed_bands_disjoint(self):
        spans = [(x[6], x[6] + t6.R) for x in t6.PAIRS_TABLE]
        spans += [(b, b + t6.R) for b in t6.CONTROL_SEED_BASE.values()]
        spans.append((t6.BOOT_SEED, t6.BOOT_SEED + t6.R))
        spans.sort()
        for (a0, a1), (b0, _) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0)
        for lo, hi in t6.EXISTING_BANDS:
            for s, e in spans:
                self.assertTrue(e <= lo or s > hi)
        self.assertEqual([x[6] for x in t6.PAIRS_TABLE], [t6.SEED_START + t6.SEED_STEP * i for i in range(19)])
        self.assertEqual(min(s for s, _ in spans), 140000)


class TestT6Judge(unittest.TestCase):
    def _pairs(self, rng, rho):
        rows = []
        for _, subj, m, _, _, mk, _, _, _ in t6.PAIRS_TABLE:
            fam = t6.family(subj)
            e0 = rng.gauss(0, 1)
            e1 = rho * e0 + math.sqrt(1 - rho * rho) * rng.gauss(0, 1)
            ks = [max(0, min(500, round(500 * t6.Phi(t6.z_center(mm, fam) + 0.32 * e)))) for mm, e in ((m, e0), (mk, e1))]
            rows.append({"subject": subj, "family": fam, "M_plain": m, "M_kappa": mk, "k_plain": ks[0], "k_kappa": ks[1]})
        return rows

    def test_fisher_interval(self):
        lo, hi = t6.fisher_interval(19)
        self.assertEqual((round(lo, 4), round(hi, 4)), t6.P14_INTERVAL_N19)

    def test_p14_matches_independent_checker(self):
        chk = _checker()
        reg = chk.registration(_ROOT)
        for seed, rho in ((3, 0.85), (4, 0.0), (5, 0.99)):
            rows = self._pairs(random.Random(seed), rho)
            j = t6.judge(rows)["P14"]
            xs = [chk.resid(reg, r["k_plain"], r["M_plain"], r["family"]) for r in rows]
            ys = [chk.resid(reg, r["k_kappa"], r["M_kappa"], r["family"]) for r in rows]
            self.assertAlmostEqual(chk.base.corr(xs, ys), j["rho_hat"], places=5)
            lo, hi = chk.base.fisher(reg["rho"], len(rows), reg["z975"])
            self.assertAlmostEqual(lo, j["interval"][0], places=6)
            self.assertAlmostEqual(hi, j["interval"][1], places=6)
            self.assertEqual(j["verdict"], t6.SUPPORTED if lo <= j["rho_hat"] <= hi else t6.NOT_SUPPORTED)

    def test_verdict_words(self):
        rows = self._pairs(random.Random(7), 0.85)
        self.assertIn(t6.judge(rows)["P14"]["verdict"], ("支持", "不支持"))
        self.assertIsNone(t6.judge(rows[:3])["P14"])

    def test_split_report(self):
        items = [{"key": f"J{i}", "family": "f", "delta_M": d, "r_plain": float(i), "r_kappa": float(i * i)}
                 for i, d in enumerate([0.03, 0.01, 0.02, 0.01, 0.05])]
        s = t6.split_report(items)
        self.assertEqual(s["small"]["keys"], ["J1", "J3", "J2"])
        self.assertEqual(s["large"]["keys"], ["J0", "J4"])
        self.assertIsNone(s["large"]["rho_hat"])
        self.assertEqual(s["by_family"]["f"]["n"], 5)


if __name__ == "__main__":
    unittest.main()
