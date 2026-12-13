"""M2再照合の単体試験(修正定義の回復点条件・(kappa)の読み込み・集計・対応測定の乱数の対応)。"""
import json
import os
import unittest

from nichika import m1h, m2, m2r
from nichika.measure import measure_full
from nichika.subjects import ExactProductSubject

ROOT = os.path.join(os.path.dirname(__file__), "..")


def _arm(seeds, flags):
    return [{"seed": s, "accepted": f, "verdict": "A" if f else "NON_CLOSURE", "cons_max": 0.1, "hom_max": 0.0} for s, f in zip(seeds, flags)]


def _freeze_block9():
    with open(os.path.join(ROOT, "FREEZE.md"), encoding="utf-8") as fh:
        text = fh.read()
    pos = 0
    while True:
        start = text.find("```json\n", pos)
        if start < 0:
            raise KeyError("m2r-runner-2026-12-06")
        start += len("```json\n")
        end = text.index("\n```", start)
        block = json.loads(text[start:end])
        if block["version"] == "m2r-runner-2026-12-06":
            return block
        pos = end


def _curve(verdicts):
    """容量曲線12点の要約(昇順)。verdictsは段名→判定(無い段は非閉包)。"""
    return {name: {"params": m1h.PARAMS_BY_POINT[name], "verdict": verdicts.get(name, "NON_CLOSURE"), "recovered_lambdas": [0.0] if verdicts.get(name) == "A" else []} for name in m1h.CURVE_POINTS}


class TestModifiedRecovery(unittest.TestCase):
    def test_identity_at_or_below_threshold_has_no_recovery(self):
        curve = _curve({"linear12": "A", "affine20": "A"})
        for idc in (0.085899, 0.140228, 0.149204, 0.15):
            mr = m2r.modified_min_recovery(idc, curve)
            self.assertEqual(mr["status"], "identity_closed")
            self.assertIsNone(mr["rung"])
            self.assertEqual(m2r.modified_classification(mr), "identity_closed")

    def test_nonclosed_identity_uses_min_recovery(self):
        mr = m2r.modified_min_recovery(0.166747, _curve({"affine20": "A", "hidden48": "A"}))
        self.assertEqual((mr["status"], mr["rung"], mr["min_capacity"]), ("recovered", "affine20", 20))
        self.assertEqual(m2r.modified_classification(mr), "B")

    def test_nonclosed_identity_without_recovery_is_c(self):
        mr = m2r.modified_min_recovery(0.220595, _curve({}))
        self.assertEqual(mr["status"], "no_recovery")
        self.assertEqual(m2r.modified_classification(mr), "C")

    def test_threshold_is_frozen_consistency_ceiling(self):
        self.assertEqual(m2r.IDENTITY_THRESHOLD, 0.15)
        self.assertFalse(m2r.identity_nonclosed(0.15))
        self.assertTrue(m2r.identity_nonclosed(0.150001))


class TestSearchCandidates(unittest.TestCase):
    def test_seeds_are_new_and_unique(self):
        used = {g["seed_subject"] for g in m1h.GRID} | {g["seed_train"] for g in m1h.GRID}
        seeds = [c["seed_subject"] for c in m2r.SEARCH_CANDIDATES] + [c["seed_train"] for c in m2r.SEARCH_CANDIDATES]
        self.assertEqual(len(seeds), len(set(seeds)))
        self.assertFalse(used & set(seeds))
        for i, c in enumerate(m2r.SEARCH_CANDIDATES):
            self.assertEqual((c["seed_subject"], c["seed_train"]), m2r.candidate_seeds(i))

    def test_no_reuse_of_existing_subjects(self):
        old = {(tuple(g["sizes"]), g["seed_subject"]) for g in m1h.GRID}
        for c in m2r.SEARCH_CANDIDATES:
            self.assertNotIn((tuple(c["sizes"]), c["seed_subject"]), old)

    def test_grid_point_is_full_ladder(self):
        p = m2r.grid_point(m2r.SEARCH_CANDIDATES[0])
        self.assertEqual(p["mode"], "full")
        self.assertEqual(m1h.rungs_for(p), m1h.FULL_RUNGS)

    def test_screen_parts_match_frozen_identity(self):
        """探索(a)の部品の恒等段の一貫性が凍結ブロック9の予備値と一致する。"""
        frozen = _freeze_block9()["search"]["identity_cons_max"]
        for key, val in frozen.items():
            with open(os.path.join(ROOT, "m2r-results", "search", f"screen_{key}.json"), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["identity_cons_max"], val)


class TestKappaLoading(unittest.TestCase):
    def test_main_points_kappa_matches_ladder_params(self):
        self.assertTrue(m2r.MAIN_POINTS)
        for key in m2r.MAIN_POINTS:
            with open(m2r.ladder_path(key), encoding="utf-8") as fh:
                part = json.load(fh)
            k = m2r.load_kappa(key)
            stored = next(s for s in part["stages"] if s["rung"] == k["rung"] and s["lam"] == k["lam"])
            self.assertEqual(k["params"], stored["params"])
            self.assertEqual(stored["verdict"], "A")
            self.assertIn(k["lam"], k["recovered_lambdas"])
            self.assertTrue(m2r.identity_nonclosed(k["identity_cons"]))
            self.assertAlmostEqual(k["absorption"], (k["identity_cons"] - k["recovered_cons"]) / k["identity_cons"])
            best = min((s for s in part["stages"] if s["rung"] == k["rung"] and s["verdict"] == "A"), key=lambda s: s["opt_score"])
            self.assertEqual(best["lam"], k["lam"])

    def test_params_sha_is_m2_formula(self):
        k = m2.load_kappa("width2x")
        p = json.load(open(os.path.join(ROOT, "m2-results", "parts", "width2x.json"), encoding="utf-8"))
        self.assertEqual(m2r.params_sha(k["params"]), p["kappa_params_sha"])

    def test_kappa_from_ladder_rejects_no_recovery(self):
        part = {"point_key": "x", "modified_min_recovery": {"status": "identity_closed"}}
        with self.assertRaises(ValueError):
            m2r.kappa_from_ladder(part)


class TestPairing(unittest.TestCase):
    def test_same_seed_gives_same_samples_for_plain_and_kappa(self):
        k = m2.load_kappa("width2x")
        base = ExactProductSubject()
        sub = m2.kappa_subject(base, k["rung"], k["params"])
        seed = m2r.SEED_BASE_SUBJECTS[0]
        a = measure_full(base, thetas=m2r.THETAS, n_x=m2r.N_X, n_g=m2r.N_G, seed=seed, mode="product")
        b = measure_full(sub, thetas=m2r.THETAS, n_x=m2r.N_X, n_g=m2r.N_G, seed=seed, mode="product")
        for t in m2r.THETAS:
            self.assertEqual(a[t].xs, b[t].xs)
            self.assertEqual(a[t].gammas, b[t].gammas)

    def test_arms_share_seeds(self):
        base = ExactProductSubject()
        a = m2r.run_arm(base, 18000, r=3)
        self.assertEqual(a, m2r.run_arm(base, 18000, r=3))
        self.assertEqual([p["seed"] for p in a], [18000, 18001, 18002])

    def test_proposal_bands_are_disjoint_and_new(self):
        bases = list(m2r.SEED_BASE_SUBJECTS) + list(m2r.SEED_BASE_CONTROLS.values())
        seeds = [b + i for b in bases for i in range(m2r.R)]
        self.assertEqual(len(seeds), len(set(seeds)))
        old = {m2.proposal_seed(k, i) for k in m2.PART_KEYS for i in range(m2.R)}
        self.assertFalse(old & set(seeds))
        self.assertEqual(m2r.SEED_BASE_SUBJECTS[0], 18000)
        train = {c["seed_subject"] for c in m2r.SEARCH_CANDIDATES} | {c["seed_train"] for c in m2r.SEARCH_CANDIDATES}
        self.assertFalse(train & set(seeds))
        self.assertNotIn(m2r.BOOT_SEED, set(seeds))

    def test_main_point_bases(self):
        for i, key in enumerate(m2r.MAIN_POINTS):
            self.assertEqual(m2r.proposal_seed_base(key), m2r.SEED_BASE_SUBJECTS[i])
        self.assertEqual(m2r.proposal_seed_base("control_pos"), 20000)
        self.assertEqual(m2r.proposal_seed_base("control_neg"), 21000)


class TestAggregation(unittest.TestCase):
    def test_main_verdict_requires_all_points(self):
        self.assertEqual(m2r.main_verdict({"a": m2r.VERDICT_RISE}), m2r.VERDICT_RISE)
        self.assertEqual(m2r.main_verdict({"a": m2r.VERDICT_RISE, "b": m2r.VERDICT_NO_RISE}), m2r.VERDICT_NO_RISE)
        self.assertEqual(m2r.main_verdict({"a": m2r.VERDICT_NO_RISE}), m2r.VERDICT_NO_RISE)
        with self.assertRaises(ValueError):
            m2r.main_verdict({})

    def test_verdict_words_are_the_two_frozen_words(self):
        self.assertEqual((m2r.VERDICT_RISE, m2r.VERDICT_NO_RISE), ("上昇した", "上昇しなかった"))

    def test_difference_is_gain_minus_loss_over_r(self):
        seeds = list(range(200))
        plain = _arm(seeds, [i % 3 == 0 for i in seeds])
        kap = _arm(seeds, [i % 3 == 0 or i % 7 == 1 for i in seeds])
        d = m2.paired_difference(plain, kap, b=m2r.BOOT_B, seed=m2r.BOOT_SEED)
        self.assertAlmostEqual(d["diff"], (d["gained"] - d["lost"]) / d["n"])
        self.assertLessEqual(d["ci_low"], d["diff"])
        self.assertGreaterEqual(d["ci_high"], d["diff"])


class TestControls(unittest.TestCase):
    """予備実測の黄金値: 本件の乱数帯でも陽性対照は全受理、陰性対照は全棄却(R=100)。"""

    def test_controls_separate(self):
        pos = m2r.run_arm(m2.control_subject("control_pos"), m2r.proposal_seed_base("control_pos"), r=100)
        neg = m2r.run_arm(m2.control_subject("control_neg"), m2r.proposal_seed_base("control_neg"), r=100)
        self.assertEqual(m2.acceptance_rate(pos), 1.0)
        self.assertEqual(m2.acceptance_rate(neg), 0.0)


if __name__ == "__main__":
    unittest.main()
