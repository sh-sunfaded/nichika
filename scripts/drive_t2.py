"""第4段階の追加実測(T2)の部品分割ドライバ。

使い方(repo根から):
    python3 scripts/drive_t2.py status
    python3 scripts/drive_t2.py ladder --all --jobs 4      # 新規被験体の容量階梯(t2-results/search/)
    python3 scripts/drive_t2.py ladder --point width2x_k20 --smoke
    python3 scripts/drive_t2.py candidates                 # 第4節の候補表(t2-results/candidates.json)
    python3 scripts/drive_t2.py screen --all --jobs 4      # 拡大: 両x3の学習長の下見(t2-results/search/screen_*.json)
    python3 scripts/drive_t2.py choose                     # 拡大: 下見から学習長を選ぶ(expand_steps.json)
    python3 scripts/drive_t2.py ladder --all --group expand --jobs 4 --scorer
    python3 scripts/drive_t2.py run --all --jobs 4             # 本測定の部品(t2-results/parts/)
    python3 scripts/drive_t2.py run --point control_pos --smoke
    python3 scripts/drive_t2.py assemble                       # t2-results/t2-report.json
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import t2

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT, t2.RESULTS)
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
        rep = t2.run_ladder_part(key, use_scorer=use_scorer, **kw)
        return f"通し確認 {key} {round(time.time() - started, 1)}秒 恒等段={t2.cons_max(rep['identity_per_theta']):.6f}"
    rep = t2.run_ladder_part(key, use_scorer=use_scorer)
    rep["scoring_path"] = "scorer" if use_scorer else "python"
    rep["smoke"] = False
    rep["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(SEARCH_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    mr = rep["modified_min_recovery"]
    return f"{key} 完了 {rep['elapsed_seconds']}秒 恒等段={t2.cons_max(rep['identity_per_theta']):.6f} 回復={mr['status']} 段={mr['rung']}"


def screen_path(key: str) -> str:
    return os.path.join(SEARCH_DIR, f"screen_{key}.json")


def run_screen(key: str, *, force: bool) -> str:
    path = screen_path(key)
    if os.path.exists(path) and not force:
        return f"既にある: {path}"
    started = time.time()
    rep = t2.run_screen_part(key)
    rep["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(SEARCH_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    return f"{key} 下見完了 {rep['elapsed_seconds']}秒 恒等段={rep['identity_cons_max']:.6f} 判定={rep['identity_verdict']}"


def group_keys(group: str) -> list:
    if group == "width2x":
        return list(t2.NEW_KEYS)
    if group == "screen":
        return list(t2.SCREEN_KEYS)
    st = t2.expand_steps(ROOT)
    if st is None:
        raise SystemExit("学習長が未選択(choose を先に実行)")
    return [c["key"] for c in t2.expand_candidates(st)]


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


PARTS_DIR = os.path.join(RESULTS_DIR, "parts")


def part_path(key: str) -> str:
    return os.path.join(PARTS_DIR, f"{key}.json")


def part_keys() -> list:
    return [r["subject"] for r in t2.SELECTION] + list(t2.CONTROL_SEED_BASE)


def run_main(key: str, *, smoke: bool, force: bool) -> str:
    path = part_path(key)
    if os.path.exists(path) and not (force or smoke):
        return f"既にある: {path}"
    started = time.time()
    if smoke:
        rep = t2.run_part(key, r=2, n_x=5, n_g=4, thetas=(0.1, 0.2), steps=200, check=False)
        summ = rep.get("plain_summary") or rep.get("summary")
        return f"通し確認 {key} {round(time.time() - started, 1)}秒 {summ}"
    rep = t2.run_part(key)
    rep["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(PARTS_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    if rep["kind"] == "control":
        return f"{key} 完了 {rep['elapsed_seconds']}秒 受理 {rep['summary']['accepted']}/{rep['summary']['n']}"
    return (f"{key} 完了 {rep['elapsed_seconds']}秒 照合 {rep['m_check']} 受理 なし{rep['plain_summary']['accepted']} "
            f"付き{rep['kappa_summary']['accepted']} 差{rep['difference']['diff']:+.3f}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=("status", "ladder", "candidates", "screen", "choose", "run", "assemble"))
    ap.add_argument("--group", choices=("width2x", "screen", "expand"), default="width2x")
    ap.add_argument("--point")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--scorer", action="store_true")
    a = ap.parse_args(argv)
    if a.command == "status":
        for k in t2.NEW_KEYS:
            print(k, "あり" if os.path.exists(ladder_path(k)) else "なし")
        for k in t2.SCREEN_KEYS:
            print(k, "下見あり" if os.path.exists(screen_path(k)) else "下見なし")
        st = t2.expand_steps(ROOT)
        print("拡大の学習長", st)
        if st:
            for c in t2.expand_candidates(st):
                print(c["key"], "あり" if os.path.exists(ladder_path(c["key"])) else "なし")
        return 0
    if a.command == "screen":
        if not a.all:
            print(run_screen(a.point, force=a.force), flush=True)
            return 0
        keys = [k for k in t2.SCREEN_KEYS if a.force or not os.path.exists(screen_path(k))]
        return run_parallel("screen", keys, jobs=a.jobs, extra=(["--force"] if a.force else []))
    if a.command == "run":
        if not a.all:
            print(run_main(a.point, smoke=a.smoke, force=a.force), flush=True)
            return 0
        keys = [k for k in part_keys() if a.force or not os.path.exists(part_path(k))]
        return run_parallel("run", keys, jobs=a.jobs, extra=(["--force"] if a.force else []))
    if a.command == "assemble":
        import datetime
        import hashlib

        parts, shas = {}, {}
        for k in part_keys():
            with open(part_path(k), "rb") as fh:
                raw = fh.read()
            shas[f"{t2.RESULTS}/parts/{k}.json"] = hashlib.sha256(raw).hexdigest()
            parts[k] = json.loads(raw)
        rep = t2.assemble(parts, generated=datetime.date.today().isoformat())
        rep["part_sha256"] = shas
        with open(os.path.join(RESULTS_DIR, "t2-report.json"), "w", encoding="utf-8") as fh:
            json.dump(rep, fh, ensure_ascii=False, indent=1)
        print(json.dumps({"judgement": rep["judgement"], "blocked": rep.get("judgement_blocked_by"), "controls_separate": rep["controls_separate"]}, ensure_ascii=False))
        return 0
    if a.command == "choose":
        ms = {}
        for k in t2.SCREEN_KEYS:
            if os.path.exists(screen_path(k)):
                with open(screen_path(k), encoding="utf-8") as fh:
                    ms[k] = json.load(fh)["identity_cons_max"]
        st = t2.choose_expand_steps(ms)
        print("下見", ms)
        print("選んだ学習長", st)
        if st is None:
            return 1
        with open(os.path.join(SEARCH_DIR, t2.EXPAND_STEPS_FILE), "w", encoding="utf-8") as fh:
            json.dump({"steps": st, "screens": ms, "target": t2.SCREEN_TARGET_M, "range": list(t2.SCREEN_RANGE_M)}, fh, ensure_ascii=False, indent=1)
        return 0
    if a.command == "ladder":
        if not a.all:
            print(run_ladder(a.point, smoke=a.smoke, force=a.force, use_scorer=a.scorer), flush=True)
            return 0
        keys = [k for k in group_keys(a.group) if a.force or not os.path.exists(ladder_path(k))]
        return run_parallel("ladder", keys, jobs=a.jobs, extra=(["--scorer"] if a.scorer else []) + (["--force"] if a.force else []))
    fit = t2.theory_fit(ROOT)
    rows = t2.candidate_rows(t2.existing_sources(ROOT) + t2.new_sources(ROOT), fit)
    out = {"version": t2.VERSION, "fit": {k: fit[k] for k in ("beta", "s", "sigma", "rho")}, "rule": "D>=2 かつ両腕の位置曲線の値が0.05〜0.95",
           "rows": rows, "qualifying": [r for r in rows if r["qualifies"]]}
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "candidates.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    for r in sorted(out["qualifying"], key=lambda r: -r["D"]):
        print(f"{r['subject']} {r['rung']} lam={r['lam']} dM={r['delta_M']:+.6f} D={r['D']:.2f} loc={r['loc_plain']:.3f}->{r['loc_kappa']:.3f}")
    print("該当", len(out["qualifying"]), "/", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
