"""第4段階の実測1回目(T1)の部品分割ドライバ。FREEZE-T1.md のプロトコルで走る。

使い方(repo根から):
    python3 scripts/drive_t1.py status
    python3 scripts/drive_t1.py run --point width2x_s21600
    python3 scripts/drive_t1.py run --point width2x_s21600 --smoke   # 小さな通し確認(結果は書かない)
    python3 scripts/drive_t1.py assemble
"""
import argparse
import datetime
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import t1

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT, t1.RESULTS)
PARTS_DIR = os.path.join(RESULTS_DIR, "parts")


def part_path(key: str) -> str:
    return os.path.join(PARTS_DIR, f"{key}.json")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=("status", "run", "assemble"))
    ap.add_argument("--point")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    if a.command == "status":
        for k in t1.TARGETS:
            print(k, "あり" if os.path.exists(part_path(k)) else "なし")
        return 0
    if a.command == "run":
        if a.point not in t1.TARGETS:
            print("--point は", ", ".join(t1.TARGETS), "のいずれか")
            return 2
        path = part_path(a.point)
        if os.path.exists(path) and not (a.force or a.smoke):
            print("既にある(--force で再実行):", path)
            return 0
        started = time.time()
        if a.smoke:
            rep = t1.run_part(a.point, r=2, n_x=5, n_g=4, thetas=(0.1, 0.2), steps=200, check_identity=False)
            print("通し確認 完了", round(time.time() - started, 1), "秒", rep["plain_summary"])
            return 0
        rep = t1.run_part(a.point)
        rep["elapsed_seconds"] = round(time.time() - started, 1)
        os.makedirs(PARTS_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(rep, fh, ensure_ascii=False, indent=1)
        print(a.point, "完了", rep["elapsed_seconds"], "秒", "恒等段", rep["identity"], "受理", rep["plain_summary"]["accepted"])
        return 0
    parts = {}
    for k in t1.TARGETS:
        with open(part_path(k), encoding="utf-8") as fh:
            parts[k] = json.load(fh)
    rep = t1.assemble(parts, generated=datetime.date.today().isoformat())
    with open(os.path.join(RESULTS_DIR, "t1-report.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"judgement": rep["judgement"], "blocked": rep.get("judgement_blocked_by")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
