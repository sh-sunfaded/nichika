"""理論の修正(rev1)の実測の部品分割ドライバ(TASK-REV2.md 第9節)。

使い方(repo根から):
    python3 scripts/drive_rev1.py targets                     # 対象32被験体と登録区間・採番の表示(書き出さない)
    python3 scripts/drive_rev1.py run --all --jobs 4          # 本測定の部品(rev1-results/parts/)。既にある部品は飛ばす
    python3 scripts/drive_rev1.py run --point control_pos --smoke
    python3 scripts/drive_rev1.py assemble                    # rev1-results/rev1-report.json
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import rev1

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT, rev1.RESULTS)
PARTS_DIR = os.path.join(RESULTS_DIR, "parts")


def run_parallel(sub: str, keys: list, *, jobs: int, extra: list) -> int:
    running, failed = [], []
    queue = list(keys)
    while queue or running:
        while queue and len(running) < jobs:
            k = queue.pop(0)
            cmd = [sys.executable, os.path.abspath(__file__), sub, "--point", k] + extra
            running.append((subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT), k))
            print(k, "開始", flush=True)
        for entry in list(running):
            proc, k = entry
            if proc.poll() is None:
                continue
            out, err = proc.communicate()
            running.remove(entry)
            sys.stdout.write(out)
            sys.stdout.flush()
            if proc.returncode != 0:
                failed.append(k)
                print(k, "失敗", err.strip()[-2000:], flush=True)
        time.sleep(0.5)
    return len(failed)


def targets() -> int:
    for r in rev1.selection(ROOT):
        print(f"{r['point']:>3} {r['subject']:<13} {r['family']:<8} M={r['M_plain']:.6f} 区間 {r['interval'][0]}〜{r['interval'][1]} 基点 {r['seed_base']}")
    print("対照", rev1.CONTROL_SEED_BASE, "ブートストラップ", rev1.BOOT_SEED)
    return 0


def part_path(key: str) -> str:
    return os.path.join(PARTS_DIR, f"{key}.json")


def run_main(key: str, *, smoke: bool, force: bool) -> str:
    path = part_path(key)
    if os.path.exists(path) and not (force or smoke):
        return f"既にある: {path}"
    started = time.time()
    if smoke:
        rep = rev1.run_part(key, r=2, n_x=5, n_g=4, thetas=(0.1, 0.2), steps=200, check=False)
        return f"通し確認 {key} {round(time.time() - started, 1)}秒 {rep.get('plain_summary') or rep.get('summary')}"
    rep = rev1.run_part(key)
    rep["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(PARTS_DIR, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    if rep["kind"] == "control":
        return f"{key} 完了 {rep['elapsed_seconds']}秒 受理 {rep['summary']['accepted']}/{rep['summary']['n']}"
    return f"{key} 完了 {rep['elapsed_seconds']}秒 照合 {rep['m_check']['match']} 受理 {rep['plain_summary']['accepted']}"


def assemble() -> int:
    import datetime
    import hashlib

    parts, shas = {}, {}
    for k in rev1.part_keys(ROOT):
        with open(part_path(k), "rb") as fh:
            raw = fh.read()
        shas[f"{rev1.RESULTS}/parts/{k}.json"] = hashlib.sha256(raw).hexdigest()
        parts[k] = json.loads(raw)
    rep = rev1.assemble(parts, generated=datetime.date.today().isoformat(), root=ROOT)
    rep["part_sha256"] = shas
    with open(os.path.join(RESULTS_DIR, "rev1-report.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    j = rep["judgement"]
    print(json.dumps({"P9": j and {k: j["P9"][k] for k in ("n", "n_misses", "misses", "verdict")},
                      "P10": j and {k: j["P10"][k] for k in ("diff", "t", "df", "p_one_sided", "verdict")},
                      "excluded": rep["excluded_m_mismatch"], "controls_separate": rep["controls_separate"]},
                     ensure_ascii=False, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["targets", "run", "assemble"])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--point")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    if a.cmd == "targets":
        return targets()
    if a.cmd == "assemble":
        return assemble()
    if not a.all:
        print(run_main(a.point, smoke=a.smoke, force=a.force), flush=True)
        return 0
    keys = [k for k in rev1.part_keys(ROOT) if a.force or not os.path.exists(part_path(k))]
    return run_parallel("run", keys, jobs=a.jobs, extra=(["--force"] if a.force else []))


if __name__ == "__main__":
    sys.exit(main())
