"""M2再照合の2点目の単体試験(追加候補の採番・2点目の選定規則・(kappa)の読み込み・乱数種の基点・組立)。"""
import json
import os
import unittest

from nichika import m1h, m2, m2r, m2r2

ROOT = os.path.join(os.path.dirname(__file__), "..")


def _freeze_block(version):
    with open(os.path.join(ROOT, "FREEZE.md"), encoding="utf-8") as fh:
        text = fh.read()
    pos = 0
    while True:
        start = text.find("```json\n", pos)
        if start < 0:
            raise KeyError(version)
        start += len("```json\n")
        end = text.index("\n```", start)
        block = json.loads(text[start:end])
        if block["version"] == version:
            return block
        pos = end


def _load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _search(kind, key):
    return os.path.join(ROOT, m2r.RESULTS, "search", f"{kind}_{key}.json")


class TestExtraCandidates(unittest.TestCase):
    def test_seeds_continue_the_numbering(self):
        n0 = len(m2r.SEARCH_CANDIDATES)
        for i, c in enumerate(m2r2.EXTRA_CANDIDATES):
            self.assertEqual((c["seed_subject"], c["seed_train"]), m2r.candidate_seeds(n0 + i))

    def test_seeds_are_unique_and_new(self):
        seeds = [c["seed_subject"] for c in m2r2.ALL_CANDIDATES] + [c["seed_train"] for c in m2r2.ALL_CANDIDATES]
        self.assertEqual(len(seeds), len(set(seeds)))
        used = {g["seed_subject"] for g in m1h.GRID} | {g["seed_train"] for g in m1h.GRID}
        self.assertFalse(used & set(seeds))
        bands = {b + i for b in list(m2r.SEED_BASE_SUBJECTS) + list(m2r.SEED_BASE_CONTROLS.values()) for i in range(m2r.R)}
        self.assertFalse(bands & set(seeds))

    def test_keys_are_unique(self):
        keys = [c["key"] for c in m2r2.ALL_CANDIDATES]
        self.assertEqual(len(keys), len(set(keys)))

    def test_block9_candidates_untouched(self):
        self.assertEqual(m2r2.ALL_CANDIDATES[: len(m2r.SEARCH_CANDIDATES)], tuple(m2r.SEARCH_CANDIDATES))
        self.assertEqual(m2r2.FIRST_POINTS, tuple(m2r.MAIN_POINTS))

    def test_screen_parts_match_frozen_identity(self):
        frozen = _freeze_block("m2r2-runner-2026-12-14")["search"]["identity_cons_max"]
        self.assertEqual(set(frozen), set(m2r2.EXTRA_KEYS))
        for key, val in frozen.items():
            self.assertEqual(_load(_search("screen", key))["identity_cons_max"], val)


class TestSecondSelection(unittest.TestCase):
    def test_every_nonclosed_extra_candidate_has_a_ladder(self):
        for key in m2r2.EXTRA_KEYS:
            if _load(_search("screen", key))["identity_nonclosed"]:
                self.assertTrue(os.path.exists(_search("ladder", key)), key)

    def test_second_point_is_first_recovered_candidate(self):
        """選定規則: 修正定義の回復点を持つ追加候補のうち候補番号が最小のもの。"""
        recovered = [k for k in m2r2.EXTRA_KEYS if os.path.exists(_search("ladder", k)) and _load(_search("ladder", k))["modified_min_recovery"]["status"] == "recovered"]
        self.assertTrue(recovered)
        self.assertEqual(m2r2.SECOND_POINTS, (recovered[0],))

    def test_second_kappa_matches_ladder_params(self):
        for key in m2r2.SECOND_POINTS:
            part = _load(_search("ladder", key))
            k = m2r2.load_kappa(key)
            stored = next(s for s in part["stages"] if s["rung"] == k["rung"] and s["lam"] == k["lam"])
            self.assertEqual(k["params"], stored["params"])
            self.assertEqual(stored["verdict"], "A")
            self.assertTrue(m2r.identity_nonclosed(k["identity_cons"]))
            best = min((s for s in part["stages"] if s["rung"] == k["rung"] and s["verdict"] == "A"), key=lambda s: s["opt_score"])
            self.assertEqual(best["lam"], k["lam"])


class TestSeedsAndParts(unittest.TestCase):
    def test_bases(self):
        self.assertEqual(m2r2.MAIN_POINTS, m2r2.FIRST_POINTS + m2r2.SECOND_POINTS)
        self.assertEqual(m2r2.proposal_seed_base(m2r2.FIRST_POINTS[0]), 18000)
        self.assertEqual(m2r2.proposal_seed_base(m2r2.SECOND_POINTS[0]), 19000)
        self.assertEqual(m2r2.proposal_seed_base("control_pos"), 20000)
        self.assertEqual(m2r2.proposal_seed_base("control_neg"), 21000)

    def test_run_main_part_only_for_second_points(self):
        with self.assertRaises(ValueError):
            m2r2.run_main_part(m2r2.FIRST_POINTS[0], r=1)
        with self.assertRaises(ValueError):
            m2r2.run_main_part("control_pos", r=1)


class TestAssemble(unittest.TestCase):
    def _parts(self, verdicts):
        parts = {k: {"summary": {"rate": 1.0 if k == "control_pos" else 0.0}} for k in m2r2.CONTROLS}
        for key, v in zip(m2r2.MAIN_POINTS, verdicts):
            k = m2r2.load_kappa(key)
            parts[key] = {
                "seed_base": m2r2.proposal_seed_base(key), "candidate": m2r2.candidate(key),
                "kappa": {kk: vv for kk, vv in k.items() if kk != "params"}, "kappa_params_sha": m2r.params_sha(k["params"]),
                "plain_summary": {}, "kappa_summary": {}, "difference": {}, "verdict": v,
            }
        return parts

    def test_main_verdict_over_both_points(self):
        rise, no = m2r.VERDICT_RISE, m2r.VERDICT_NO_RISE
        self.assertEqual(m2r2.assemble_report(self._parts([rise, rise]), search={})["main_verdict"], rise)
        self.assertEqual(m2r2.assemble_report(self._parts([rise, no]), search={})["main_verdict"], no)
        rep = m2r2.assemble_report(self._parts([rise, rise]), search={})
        self.assertEqual([rep["subjects"][k]["order"] for k in m2r2.MAIN_POINTS], [1, 2])
        self.assertEqual(rep["main_verdict_rule"], m2r.MAIN_RULE)


if __name__ == "__main__":
    unittest.main()
