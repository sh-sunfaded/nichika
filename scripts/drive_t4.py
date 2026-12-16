"""第4段階の追加実測(T4)の部品分割ドライバ。

使い方(repo根から):
    python3 scripts/drive_t4.py candidates                    # 選定表(t4-results/candidates.json)
    python3 scripts/drive_t4.py run --all --jobs 4            # 本測定の部品(t4-results/parts/)
    python3 scripts/drive_t4.py run --point control_pos --smoke
    python3 scripts/drive_t4.py assemble                      # t4-results/t4-report.json
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import t2, t4

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT, t4.RESULTS)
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


def candidates() -> int:
    fit = t2.theory_fit(ROOT)
    pool = t4.pool(ROOT, fit)
    strip = lambda m: {k: v for k, v in m.items() if k != "stages"}  # noqa: E731
    out = {"version": t4.VERSION, "fit": {k: fit[k] for k in ("beta", "s", "sigma", "rho")}, "rule": t4.SELECTION_RULE,
           "measured": sorted(t4.MEASURED), "pool": [strip(m) for m in pool], "selection": t4.select(ROOT, fit),
           "registration_numbers": t4.registration_numbers(t4.select(ROOT, fit), ROOT)}
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "candidates.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    for r in out["selection"]:
        p7 = r["p7"]
        tail = f" P7 {p7['rung']} lam={p7['lam']} Mk={p7['M_kappa']:.6f} D={p7['D']:.2f}" if p7 else ""
        print(f"{r['point']} {r['subject']} {r['source']} M={r['M_plain']:.6f} loc={r['loc_plain']:.3f} base={r['seed_base']}{tail}")
    print("母集団", len(pool), "選定", len(out["selection"]), "P7期待個数", round(out["registration_numbers"]["expected_matches"], 4))
    return 0


def part_path(key: str) -> str:
    return os.path.join(PARTS_DIR, f"{key}.json")


def run_main(key: str, *, smoke: bool, force: bool) -> str:
    path = part_path(key)
    if os.path.exists(path) and not (force or smoke):
        return f"既にある: {path}"
    started = time.time()
    if smoke:
        rep = t4.run_part(key, r=2, n_x=5, n_g=4, thetas=(0.1, 0.2), steps=200, check=False)
        summ = rep.get("plain_summary") or rep.get("summary") or [b["summary"] for b in rep.get("bands", [])]
        return f"通し確認 {key} {round(time.time() - started, 1)}秒 {summ}"
    rep = t4.run_part(key)
    rep["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(PARTS_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    if rep["kind"] == "control":
        return f"{key} 完了 {rep['elapsed_seconds']}秒 受理 {rep['summary']['accepted']}/{rep['summary']['n']}"
    if rep["kind"] == "remeasure":
        return f"{key} 完了 {rep['elapsed_seconds']}秒 照合 {rep['m_check']['match']} 受理 {[b['summary']['accepted'] for b in rep['bands']]}"
    tail = f" 付き{rep['kappa_summary']['accepted']} 差{rep['difference']['diff']:+.3f}" if "difference" in rep else ""
    return f"{key} 完了 {rep['elapsed_seconds']}秒 照合 {rep['m_check']['match']} 受理 なし{rep['plain_summary']['accepted']}{tail}"


def assemble() -> int:
    import datetime
    import hashlib

    parts, shas = {}, {}
    for k in t4.part_keys():
        with open(part_path(k), "rb") as fh:
            raw = fh.read()
        shas[f"{t4.RESULTS}/parts/{k}.json"] = hashlib.sha256(raw).hexdigest()
        parts[k] = json.loads(raw)
    rep = t4.assemble(parts, generated=datetime.date.today().isoformat(), root=ROOT)
    rep["part_sha256"] = shas
    with open(os.path.join(RESULTS_DIR, "t4-report.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    j = rep["judgement"]
    agg = rep["residuals"]["aggregates"]
    print(json.dumps({"P7": j and {k: j["P7"][k] for k in ("per_point", "matches", "expected", "verdict")},
                      "P8": j and j["P8"], "blocked": rep.get("judgement_blocked_by"), "controls_separate": rep["controls_separate"],
                      "residuals": {k: {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items()} for k, v in agg.items()}},
                     ensure_ascii=False, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["candidates", "run", "assemble"])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--point")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    if a.cmd == "candidates":
        return candidates()
    if a.cmd == "assemble":
        return assemble()
    if not a.all:
        print(run_main(a.point, smoke=a.smoke, force=a.force), flush=True)
        return 0
    keys = [k for k in t4.part_keys() if a.force or not os.path.exists(part_path(k))]
    return run_parallel("run", keys, jobs=a.jobs, extra=(["--force"] if a.force else []))


if __name__ == "__main__":
    sys.exit(main())
