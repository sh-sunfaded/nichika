"""CLIのスモーク検査(学習は最小規模)。"""
import io
import contextlib
import json
import unittest
from unittest import mock

from nichika.cli import main, run_demo


class TestCli(unittest.TestCase):
    def test_demo_runs_and_prints_table(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run_demo(steps=40, batch=8, seed=61)
        out = buf.getvalue()
        self.assertIn("陽性対照", out)
        self.assertIn("本被験体", out)
        self.assertIn("A", out)

    def test_m1g_requires_point(self):
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                main(["m1g", "--task", "product"])

    def test_m1g_point_wiring(self):
        """m1gコマンドの結線検査(runnerはモックで受けて凍結呼出だけを検査する)。"""
        buf = io.StringIO()
        with mock.patch("nichika.cli.run_m1g_point", return_value={"point_key": "current", "classification": "C"}) as patched:
            with contextlib.redirect_stdout(buf):
                rc = main(["m1g", "--point", "current", "--task", "action", "--n-x", "5", "--n-g", "4"])
        self.assertEqual(rc, 0)
        point, task = patched.call_args[0]
        kwargs = patched.call_args.kwargs
        self.assertEqual(point["key"], "current")
        self.assertEqual(point["sizes"], [8, 24, 24, 4])
        self.assertEqual(task, "action")
        self.assertEqual(kwargs["steps"], 19200)
        self.assertEqual(kwargs["n_x"], 5)
        self.assertEqual(kwargs["n_g"], 4)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["point_key"], "current")

    def test_m1g_invalid_point_rejected(self):
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                main(["m1g", "--point", "nope", "--task", "product"])


if __name__ == "__main__":
    unittest.main()
