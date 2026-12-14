"""第4段階の追加実測(T3)の部品分割ドライバ。

使い方(repo根から):
    python3 scripts/drive_t3.py status
    python3 scripts/drive_t3.py ladder --point both3x_k52 --smoke
    python3 scripts/drive_t3.py search --jobs 4 --scorer     # 打ち切り規則つきの探索(t3-results/search/)
    python3 scripts/drive_t3.py candidates                    # 第4節の候補表(t3-results/candidates.json)
    python3 scripts/drive_t3.py run --all --jobs 4            # 本測定の部品(t3-results/parts/)
    python3 scripts/drive_t3.py run --point control_pos --smoke
    python3 scripts/drive_t3.py assemble                      # t3-results/t3-report.json
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import t2, t3

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT, t3.RESULTS)
SEARCH_DIR = os.path.join(RESULTS_DIR, "search")


def ladder_path(key: str) -> str:
    return os.path.join(SEARCH_DIR, f"ladder_{key}.json")


def run_ladder(key: str, *, smoke: bool, force: bool, use_scorer: bool) -> str:
    path = ladder_path(key)
    if os.path.exists(path) and not force and not smoke:
        return f"既にある: {path}"
    started = time.time()
    if smoke:
        from nichika.m1h import FULL_RUNGS

        kw = dict(steps=200, n_x=5, n_g=4, opt_n_x=5, opt_n_g=4, iters_by_rung={r: 5 for r in FULL_RUNGS}, linear_iters=5, lambdas=(0.0,))
        rep = t3.run_ladder_part(key, use_scorer=use_scorer, **kw)
        return f"通し確認 {key} {round(time.time() - started, 1)}秒 恒等段={t2.cons_max(rep['identity_per_theta']):.6f}"
    rep = t3.run_ladder_part(key, use_scorer=use_scorer)
    rep["scoring_path"] = "scorer" if use_scorer else "python"
    rep["smoke"] = False
    rep["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(SEARCH_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    mr = rep["modified_min_recovery"]
    return f"{key} 完了 {rep['elapsed_seconds']}秒 恒等段={t2.cons_max(rep['identity_per_theta']):.6f} 回復={mr['status']} 段={mr['rung']}"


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


def search(jobs: int, use_scorer: bool) -> int:
    """打ち切り規則(t3.py の冒頭): 4点ずつ候補番号順、該当被験体が12以上になった4点で止める。"""
    keys = list(t3.SEARCH_KEYS)
    fit = t2.theory_fit(ROOT)
    for i in range(0, len(keys), t3.BATCH):
        batch = keys[i:i + t3.BATCH]
        todo = [k for k in batch if not os.path.exists(ladder_path(k))]
        if todo:
            nf = run_parallel("ladder", todo, jobs=jobs, extra=["--scorer"] if use_scorer else [])
            if nf:
                print("失敗あり、停止", flush=True)
                return 2
        q = t3.qualifying_subjects(ROOT, fit)
        print(f"4点組 {batch[0]}〜{batch[-1]} 後: 該当被験体 {len(q)} {q}", flush=True)
        if len(q) >= t3.TARGET_SUBJECTS:
            print("目標に到達、打ち切り", flush=True)
            return 0
    print("36点で目標に届かず: 判断ゲート(a)", flush=True)
    return 1


def candidates() -> int:
    fit = t2.theory_fit(ROOT)
    rows = t2.candidate_rows(t2.existing_sources(ROOT) + t2.new_sources(ROOT) + t3.new_sources(ROOT), fit)
    out = {"version": t3.VERSION, "fit": {k: fit[k] for k in ("beta", "s", "sigma", "rho")}, "rule": "D>=2 かつ両腕の位置曲線の値が0.05〜0.95",
           "rows": rows, "qualifying": [r for r in rows if r["qualifies"]], "selection": t3.select_rows(rows)}
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "candidates.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    for r in out["selection"]:
        print(f"{r['point']} {r['subject']} {r['rung']} lam={r['lam']} dM={r['delta_M']:+.6f} D={r['D_candidates']:.2f} base={r['seed_base']}")
    print("該当", len(out["qualifying"]), "/", len(rows), "選定", len(out["selection"]))
    return 0


PARTS_DIR = os.path.join(RESULTS_DIR, "parts")


def part_path(key: str) -> str:
    return os.path.join(PARTS_DIR, f"{key}.json")


def part_keys() -> list:
    return [r["subject"] for r in t3.SELECTION] + list(t3.CONTROL_SEED_BASE)


def run_main(key: str, *, smoke: bool, force: bool) -> str:
    path = part_path(key)
    if os.path.exists(path) and not (force or smoke):
        return f"既にある: {path}"
    started = time.time()
    if smoke:
        rep = t3.run_part(key, r=2, n_x=5, n_g=4, thetas=(0.1, 0.2), steps=200, check=False)
        summ = rep.get("plain_summary") or rep.get("summary")
        return f"通し確認 {key} {round(time.time() - started, 1)}秒 {summ}"
    rep = t3.run_part(key)
    rep["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(PARTS_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    if rep["kind"] == "control":
        return f"{key} 完了 {rep['elapsed_seconds']}秒 受理 {rep['summary']['accepted']}/{rep['summary']['n']}"
    return (f"{key} 完了 {rep['elapsed_seconds']}秒 照合 {rep['m_check']} 受理 なし{rep['plain_summary']['accepted']} "
            f"付き{rep['kappa_summary']['accepted']} 差{rep['difference']['diff']:+.3f}")


def assemble() -> int:
    import datetime
    import hashlib

    parts, shas = {}, {}
    for k in part_keys():
        with open(part_path(k), "rb") as fh:
            raw = fh.read()
        shas[f"{t3.RESULTS}/parts/{k}.json"] = hashlib.sha256(raw).hexdigest()
        parts[k] = json.loads(raw)
    rep = t3.assemble(parts, generated=datetime.date.today().isoformat(), root=ROOT)
    rep["part_sha256"] = shas
    with open(os.path.join(RESULTS_DIR, "t3-report.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    j = rep["judgement"]
    print(json.dumps({"P5": j and {k: j["P5"][k] for k in ("matches", "expected", "verdict")},
                      "P6": j and {"inside": j["P6"]["inside"], "cum": {k: j["P6"]["cumulative"][k] for k in ("n", "hits", "p_value", "rejected")}, "verdict": j["P6"]["verdict"]},
                      "blocked": rep.get("judgement_blocked_by"), "controls_separate": rep["controls_separate"]}, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["status", "ladder", "search", "candidates", "run", "assemble"])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--point")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--scorer", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    if a.cmd == "status":
        done = [k for k in t3.SEARCH_KEYS if os.path.exists(ladder_path(k))]
        print("階梯", len(done), "/", len(t3.SEARCH_KEYS))
        print("該当被験体", t3.qualifying_subjects(ROOT))
        return 0
    if a.cmd == "candidates":
        return candidates()
    if a.cmd == "assemble":
        return assemble()
    if a.cmd == "run":
        if not a.all:
            print(run_main(a.point, smoke=a.smoke, force=a.force), flush=True)
            return 0
        keys = [k for k in part_keys() if a.force or not os.path.exists(part_path(k))]
        return run_parallel("run", keys, jobs=a.jobs, extra=(["--force"] if a.force else []))
    if a.cmd == "ladder":
        print(run_ladder(a.point, smoke=a.smoke, force=a.force, use_scorer=a.scorer), flush=True)
        return 0
    return search(a.jobs, a.scorer)


if __name__ == "__main__":
    sys.exit(main())
