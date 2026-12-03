"""CLIのスモーク検査(学習は最小規模)。"""
import io
import contextlib
import unittest

from nichika.cli import run_demo


class TestCli(unittest.TestCase):
    def test_demo_runs_and_prints_table(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run_demo(steps=40, batch=8, seed=61)
        out = buf.getvalue()
        self.assertIn("陽性対照", out)
        self.assertIn("本被験体", out)
        self.assertIn("A", out)


if __name__ == "__main__":
    unittest.main()
