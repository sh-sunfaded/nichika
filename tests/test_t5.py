"""FREEZE-T5.md の凍結ブロックと、THEORY-TRUST.md 第8.12節の登録ブロックの封印の検査。"""
import hashlib
import importlib.util
import json
import math
import os
import random
import unittest

from nichika import rev1, t1, t2, t3, t4, t5

_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))


def _read(name):
    with open(os.path.join(_ROOT, name), encoding="utf-8") as fh:
        return fh.read()


def _block(name):
    text = _read(name)
    start = text.index("```json\n") + len("```json\n")
    end = text.index("\n```", start)
    return json.loads(text[start:end])


def _addendum(name):
    """凍結ブロックの後ろの「## 追記」の json ブロック。なければ空。凍結ブロックそのものは読まない。"""
    text = _read(name)
    if "\n## 追記" not in text:
        return {}
    h = text.index("\n## 追記")
    start = text.index("```json\n", h) + len("```json\n")
    end = text.index("\n```", start)
    return json.loads(text[start:end])


def _assert_close(case, got, want, path="plan"):
    """浮動小数だけ相対 1e-12 の幅を許し、ほかは完全一致を求める(環境による末尾の桁の差を吸収する)。"""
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
    spec = importlib.util.spec_from_file_location("t5_check", os.path.join(_ROOT, "theory", "t5_check.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestT5Freeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.block = _block("FREEZE-T5.md")

    def test_version(self):
        self.assertEqual(self.block["version"], t5.VERSION)

    def test_analysis_files(self):
        # 凍結後に直したファイルは、FREEZE-T5.md の「## 追記」に凍結時と現在の両方のハッシュを記録する。
        # 追記で置き換えてよいのは検査のファイル (tests/test_t5.py) だけで、凍結時のハッシュが凍結ブロックと一致すること。
        replaced = _addendum("FREEZE-T5.md").get("replaced_files", {})
        self.assertLessEqual(set(replaced), {"tests/test_t5.py"})
        for path, want in self.block["analysis_files"].items():
            if path in replaced:
                self.assertEqual(replaced[path]["frozen"], want, path)
                want = replaced[path]["current"]
            with open(os.path.join(_ROOT, path), "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), want, path)

    def test_constants(self):
        b = self.block
        self.assertEqual(b["registration"], t5.REGISTRATION)
        self.assertEqual(b["fit"], t5.FIT)
        self.assertEqual(b["fit"], rev1.FIT)
        self.assertEqual(b["control_seed_base"], t5.CONTROL_SEED_BASE)
        self.assertEqual(b["boot_seed"], t5.BOOT_SEED)
        self.assertEqual(b["v4_bands"], list(t5.V4_BANDS))
        self.assertEqual(b["rules"]["p11_rho"], t5.RHO_REGISTERED)
        self.assertEqual(b["rules"]["p12_min_inside"], t5.P12_MIN_INSIDE)
        self.assertEqual(b["rules"]["p13_null"], t5.P13_NULL)
        self.assertEqual(b["rules"]["p13_alpha"], t5.P13_ALPHA)
        self.assertEqual(b["protocol"]["r"], 500)
        self.assertEqual(b["protocol"]["boot_b"], 2000)
        self.assertEqual(t5.R, 500)
        self.assertEqual(len(t5.REGISTRATION["commit"]), 40)

    def test_plan_matches_freeze_and_tables(self):
        p = t5.plan(_ROOT)
        _assert_close(self, json.loads(json.dumps(p)), self.block["plan"])
        got = [(r["point"], r["subject"], round(r["M_plain"], 6), r["kappa"]["rung"], r["kappa"]["lam"],
                round(r["kappa"]["M_kappa"], 6), r["seed_base"]) for r in p["pairs"]]
        self.assertEqual(got, [tuple(x) for x in t5.PAIRS_TABLE])
        self.assertEqual(tuple(p["v4"]["interval"]), t5.V4_INTERVAL)
        far = [(r["point"], r["subject"], round(r["M_plain"], 6), r["seed_base"], r["interval"][0], r["interval"][1]) for r in p["far"]]
        self.assertEqual(far, [tuple(x) for x in t5.FAR_TABLE])

    def test_registration_block_sealed(self):
        body = _registration_body("### 8.12 登録ブロック (T5)")
        self.assertEqual(_sha(body), t5.REGISTRATION["block_sha256"])
        self.assertNotIn("仮", body)
        self.assertIn(t5.REGISTRATION["version"], body)
        for pt, subj, m, rung, lam, mk, seed in t5.PAIRS_TABLE:
            self.assertRegex(body, rf"  {pt}\s+{subj}\s+{t5.family(subj)}\s+{m:.6f}\s+{rung}\s+{lam:.2f}\s+{mk:.6f}\s+[0-9.]+\s+{seed}\s")
        for pt, subj, m, seed, lo, hi in t5.FAR_TABLE:
            self.assertRegex(body, rf"  {pt}\s+{subj}\s+\S+\s+{m:.6f}\s+.*{seed}\s+{lo}〜{hi}\n")
        self.assertIn(f"下限 {t5.V4_INTERVAL[0]}、上限 {t5.V4_INTERVAL[1]}", body)
        self.assertIn(f"{t5.P11_INTERVAL_N20[0]}〜{t5.P11_INTERVAL_N20[1]}", body)

    def test_earlier_registrations_untouched(self):
        self.assertEqual(_sha(_registration_body("### 8.2 登録ブロック")), t1.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.4 登録ブロック (T2)")), t2.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.6 登録ブロック (T3)")), t3.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.8 登録ブロック (T4)")), t4.REGISTRATION["block_sha256"])
        self.assertEqual(_sha(_registration_body("### 8.10 登録ブロック (rev1)")), rev1.REGISTRATION["block_sha256"])

    def test_registration_parse_matches_constants(self):
        reg = _checker().registration(_ROOT)
        self.assertAlmostEqual(reg["a0"], t5.FIT["a0"], places=6)
        self.assertAlmostEqual(reg["c"], t5.FIT["c_both3x"], places=6)
        self.assertAlmostEqual(reg["b"], t5.FIT["b"], places=5)
        self.assertEqual(reg["rho"], t5.RHO_REGISTERED)
        self.assertAlmostEqual(reg["z975"], t5.Z975, places=6)
        self.assertEqual(reg["p12_min"], t5.P12_MIN_INSIDE)
        self.assertEqual((reg["p13_null"], reg["p13_alpha"]), (t5.P13_NULL, t5.P13_ALPHA))
        self.assertEqual([(r["point"], r["subject"], r["M"], r["rung"], r["lam"], r["M_kappa"]) for r in reg["pairs"]],
                         [x[:6] for x in t5.PAIRS_TABLE])
        self.assertEqual((reg["v4"]["subject"], reg["v4"]["M"], reg["v4"]["lo"], reg["v4"]["hi"]), (t5.V4, t5.V4_M) + t5.V4_INTERVAL)
        self.assertEqual([(r["point"], r["subject"], r["M"], r["lo"], r["hi"]) for r in reg["far"]],
                         [(x[0], x[1], x[2], x[4], x[5]) for x in t5.FAR_TABLE])


class TestT5Selection(unittest.TestCase):
    def test_pairs_from_rev1_subjects(self):
        rev = {r["subject"] for r in rev1.selection(_ROOT)}
        got = [x[1] for x in t5.PAIRS_TABLE]
        self.assertEqual(len(got), t5.N_PAIRS)
        self.assertEqual(len(set(got)), t5.N_PAIRS)
        self.assertTrue(set(got) <= rev)

    def test_pair_stages_unsaturated(self):
        for _, subj, m, _, _, mk, _ in t5.PAIRS_TABLE:
            fam = t5.family(subj)
            for mm in (m, mk):
                self.assertTrue(0.05 <= t5.Phi(t5.z_center(mm, fam)) <= 0.95, subj)

    def test_far_points_unmeasured(self):
        measured = t5.measured_subjects(_ROOT)
        far = [x[1] for x in t5.FAR_TABLE]
        self.assertEqual(len(far), t5.N_FAR)
        self.assertTrue(set(far).isdisjoint(measured))
        self.assertNotIn(t5.V4, far)
        gaps = [abs(0.15 - x[2]) for x in t5.FAR_TABLE]
        self.assertEqual(gaps, sorted(gaps, reverse=True))

    def test_v4_interval(self):
        self.assertEqual(t5.interval_of(t5.V4_M, "both3x"), t5.V4_INTERVAL)
        self.assertAlmostEqual(t5.z_center(t5.V4_M, "both3x"), -0.0143, places=4)

    def test_seed_bands_disjoint(self):
        spans = []
        for x in t5.PAIRS_TABLE:
            spans.append((x[6], x[6] + t5.R))
        spans += [(b, b + t5.R) for b in t5.CONTROL_SEED_BASE.values()]
        spans.append((t5.BOOT_SEED, t5.BOOT_SEED + t5.R))
        spans += [(b, b + t5.R) for b in t5.V4_BANDS]
        spans += [(x[3], x[3] + t5.R) for x in t5.FAR_TABLE]
        spans.sort()
        for (a0, a1), (b0, _) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0)
        for lo, hi in t5.EXISTING_BANDS:
            for s, e in spans:
                self.assertTrue(e <= lo or s > hi)
        self.assertEqual([x[6] for x in t5.PAIRS_TABLE], [t5.SEED_START + t5.SEED_STEP * i for i in range(20)])
        self.assertEqual([x[3] for x in t5.FAR_TABLE], [t5.FAR_SEED_START + t5.SEED_STEP * i for i in range(8)])
        self.assertEqual(max(e for _, e in spans), 137000)


class TestT5Judge(unittest.TestCase):
    def _pairs(self, rng, rho):
        rows = []
        for _, subj, m, _, _, mk, _ in t5.PAIRS_TABLE:
            fam = t5.family(subj)
            e0 = rng.gauss(0, 1)
            e1 = rho * e0 + math.sqrt(1 - rho * rho) * rng.gauss(0, 1)
            ks = [max(0, min(500, round(500 * t5.Phi(t5.z_center(mm, fam) + 0.32 * e)))) for mm, e in ((m, e0), (mk, e1))]
            rows.append({"subject": subj, "family": fam, "M_plain": m, "M_kappa": mk, "k_plain": ks[0], "k_kappa": ks[1]})
        return rows

    def test_fisher_interval(self):
        lo, hi = t5.fisher_interval(20)
        self.assertEqual((round(lo, 4), round(hi, 4)), t5.P11_INTERVAL_N20)

    def test_binomial(self):
        self.assertEqual(t5.p13_critical(8), t5.P13_CRITICAL_N8)
        self.assertAlmostEqual(t5.binom_sf(3, 8, 0.05), 0.0058, places=4)
        self.assertAlmostEqual(t5.binom_sf(2, 8, 0.05), 0.0572, places=4)
        self.assertAlmostEqual(t5.binom_sf(0, 8, 0.05), 1.0, places=12)

    def test_p12_rule(self):
        lo, hi = t5.V4_INTERVAL
        far = [{"subject": x[1], "k": (x[4] + x[5]) // 2, "interval": [x[4], x[5]]} for x in t5.FAR_TABLE]
        rows = self._pairs(random.Random(1), 0.6)
        for ks, want in (([lo, hi, hi + 1], t5.SUPPORTED), ([lo - 1, hi, hi + 1], t5.NOT_SUPPORTED), ([200, 200, 200], t5.SUPPORTED)):
            j = t5.judge(rows, {"ks": ks, "interval": [lo, hi]}, far)
            self.assertEqual(j["P12"]["verdict"], want)

    def test_p13_rule(self):
        rows = self._pairs(random.Random(1), 0.6)
        far = [{"subject": x[1], "k": (x[4] + x[5]) // 2, "interval": [x[4], x[5]]} for x in t5.FAR_TABLE]
        self.assertEqual(t5.judge(rows, None, far)["P13"]["verdict"], t5.SUPPORTED)
        far[0]["k"] = 0
        far[1]["k"] = 0
        j = t5.judge(rows, None, far)
        self.assertEqual(j["P13"]["n_misses"], 2)
        self.assertEqual(j["P13"]["verdict"], t5.SUPPORTED)
        far[2]["k"] = 0
        self.assertEqual(t5.judge(rows, None, far)["P13"]["verdict"], t5.NOT_SUPPORTED)

    def test_resid_clipping(self):
        self.assertAlmostEqual(t5.resid(0, 0.15, "width2x"), t5.Phi_inv(0.5 / 500) - t5.FIT["a0"], places=9)
        self.assertAlmostEqual(t5.resid(500, 0.15, "both3x"), t5.Phi_inv(499.5 / 500) - t5.FIT["a0"] - t5.FIT["c_both3x"], places=9)

    def test_p11_matches_independent_checker(self):
        chk = _checker()
        reg = chk.registration(_ROOT)
        for seed, rho in ((3, 0.6), (4, 0.0), (5, 0.95)):
            rows = self._pairs(random.Random(seed), rho)
            j = t5.judge(rows, None, [])["P11"]
            xs = [chk.resid(reg, r["k_plain"], r["M_plain"], r["family"]) for r in rows]
            ys = [chk.resid(reg, r["k_kappa"], r["M_kappa"], r["family"]) for r in rows]
            self.assertAlmostEqual(chk.corr(xs, ys), j["rho_hat"], places=5)
            lo, hi = chk.fisher(reg["rho"], len(rows), reg["z975"])
            self.assertAlmostEqual(lo, j["interval"][0], places=6)
            self.assertAlmostEqual(hi, j["interval"][1], places=6)
            self.assertEqual(j["verdict"], t5.SUPPORTED if lo <= j["rho_hat"] <= hi else t5.NOT_SUPPORTED)
        self.assertAlmostEqual(chk.binom_upper(3, 8, 0.05), t5.binom_sf(3, 8, 0.05), places=12)


if __name__ == "__main__":
    unittest.main()
