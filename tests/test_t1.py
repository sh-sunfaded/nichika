"""FREEZE-T1.md の凍結ブロックと、THEORY-TRUST.md の登録ブロックの封印の検査。"""
import hashlib
import json
import os
import unittest

from nichika import t1

_ROOT = os.path.join(os.path.dirname(__file__), "..")


def _read(name):
    with open(os.path.join(_ROOT, name), encoding="utf-8") as fh:
        return fh.read()


def _t1_block():
    text = _read("FREEZE-T1.md")
    start = text.index("```json\n") + len("```json\n")
    end = text.index("\n```", start)
    return json.loads(text[start:end])


class TestT1Freeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.block = _t1_block()

    def test_version(self):
        self.assertEqual(self.block["version"], t1.VERSION)

    def test_analysis_files(self):
        for path, want in self.block["analysis_files"].items():
            with open(os.path.join(_ROOT, path), "rb") as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), want, path)

    def test_constants(self):
        b = self.block
        self.assertEqual(b["targets"], list(t1.TARGETS))
        self.assertEqual(b["seed_base"], t1.SEED_BASE)
        self.assertEqual(b["boot_seed"], t1.BOOT_SEED)
        self.assertEqual(b["p1_intervals"], {k: list(v) for k, v in t1.P1_INTERVALS.items()})
        self.assertEqual(b["p2_interval"], list(t1.P2_INTERVAL))
        self.assertEqual(b["f5_rule"], t1.F5_RULE)
        self.assertEqual(b["protocol"]["r"], 500)

    def test_registration_block_sealed(self):
        text = _read("THEORY-TRUST.md")
        h = text.index("### 8.2 登録ブロック")
        s = text.index("```text\n", h) + len("```text\n")
        e = text.index("\n```", s)
        body = text[s:e + 1]
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), t1.REGISTRATION["block_sha256"])
        for k, (lo, hi) in t1.P1_INTERVALS.items():
            self.assertIn(f"{lo} 以上 {hi} 以下", body.replace("  ", " "))
        self.assertIn(f"{t1.P2_INTERVAL[0]} 以上 {t1.P2_INTERVAL[1]} 以下", body)

    def test_seed_bases_disjoint(self):
        spans = [(b, b + t1.R) for b in t1.SEED_BASE.values()]
        spans.sort()
        for (a0, a1), (b0, _) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0)
        self.assertGreaterEqual(min(t1.SEED_BASE.values()), 22400)

    def test_judge_rule(self):
        lo = {k: v[0] for k, v in t1.P1_INTERVALS.items()}
        self.assertEqual(t1.judge(lo)["P1"]["verdict"], t1.SUPPORTED)
        out = dict(lo)
        out["both2x_s10800b"] = t1.P1_INTERVALS["both2x_s10800b"][1] + 1
        self.assertEqual(t1.judge(out)["P1"]["verdict"], t1.NOT_SUPPORTED)
        self.assertEqual(t1.judge({k: 0 for k in t1.TARGETS})["P2"]["verdict"], t1.NOT_SUPPORTED)


if __name__ == "__main__":
    unittest.main()
