"""M2再照合の部品分割ドライバ(実機実行用)。FREEZE.mdブロック9のプロトコルで走る。

探索(第3節)と本測定(第6節)で部品を分ける。
- screen: 候補構成の恒等段の測定(1部品=1候補構成)。m2r-results/search/screen_<key>.json
- ladder: (M1-h)と同一の容量階梯(全12段)で修正定義の回復点を特定(1部品=1候補構成)。
  m2r-results/search/ladder_<key>.json((kappa)の(params)と(lambda)はこの部品から読む)
- run: 本測定(新規被験体の(kappa)なし/付きの対応測定、対照2種)。m2r-results/parts/<key>.json
- assemble: 本測定の全部品から m2r-results/m2r-report.json を組立てる。

各部品は凍結乱数列で完全決定論なので、切れ目から再開できる(結果ファイルがあれば --force なしでは再実行しない)。
スモーク部品(--smoke)は組立を拒否する。(--scorer)は焼きなまし(ladder)の評価を(nichika-scorer)へ委ねる
((bit)同一、補間段は(python)正本)。本測定は焼きなましを走らせないので経路は結果に関与しない(記録のみ)。

使い方(repo根から。nichika-scorerが前提):
    python3 scripts/drive_m2r.py status
    python3 scripts/drive_m2r.py screen --all --jobs 4
    python3 scripts/drive_m2r.py ladder --point both2x_s9600 --scorer
    python3 scripts/drive_m2r.py run --point control_pos --smoke
    python3 scripts/drive_m2r.py run --all --jobs 8 --scorer
    python3 scripts/drive_m2r.py assemble
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import m2r

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT, m2r.RESULTS)
SEARCH_DIR = os.path.join(RESULTS_DIR, "search")
PARTS_DIR = os.path.join(RESULTS_DIR, "parts")
MAIN_PARTS = tuple(m2r.MAIN_POINTS) + tuple(m2r.CONTROLS)


def part_path(command: str, key: str) -> str:
    if command == "screen":
        return os.path.join(SEARCH_DIR, f"screen_{key}.json")
    if command == "ladder":
        return os.path.join(SEARCH_DIR, f"ladder_{key}.json")
    return os.path.join(PARTS_DIR, f"{key}.json")


def keys_for(command: str):
    return m2r.CANDIDATE_KEYS if command in ("screen", "ladder") else MAIN_PARTS


def _brief(command: str, rep: dict) -> str:
    if command == "screen":
        return f"恒等段の一貫性={rep['identity_cons_max']:.6f} 非閉包={rep['identity_nonclosed']}"
    if command == "ladder":
        mr = rep["modified_min_recovery"]
        return f"修正定義の回復点={mr['status']} 段={mr['rung']} (lambda)={mr['recovered_lambdas']}"
    if rep["kind"] == "control":
        return f"受理率={rep['summary']['rate']:.3f}"
    return f"受理率 なし={rep['plain_summary']['rate']:.3f} 付き={rep['kappa_summary']['rate']:.3f} 差={rep['difference']['diff']:+.3f}"


def run_part(command: str, key: str, *, smoke: bool = False, force: bool = False, use_scorer: bool = False) -> str:
    path = part_path(command, key)
    if os.path.exists(path) and not force:
        return f"部品 {command}:{key} は既にあるためスキップ(--force で再実行): {path}"
    started = time.time()
    if command == "screen":
        rep = m2r.run_screen_part(key, **({"steps": 200} if smoke else {}))
        rep["scoring_path"] = "python"
    elif command == "ladder":
        kw = dict(steps=200, n_x=5, n_g=4, opt_n_x=5, opt_n_g=4, iters_by_rung={r: 5 for r in m2r_ladder_rungs()}, linear_iters=5, lambdas=(0.0,)) if smoke else {}
        rep = m2r.run_ladder_part(key, use_scorer=use_scorer, **kw)
        rep["scoring_path"] = "scorer" if use_scorer else "python"
    else:
        kw = dict(r=3, n_x=5, n_g=4, thetas=(0.1, 0.2), steps=200) if smoke else {}
        if smoke and key in m2r.CONTROLS:
            kw.pop("steps")
        rep = m2r.run_main_part(key, **kw)
        rep["scoring_path"] = "scorer" if use_scorer else "python"
        rep["scoring_path_note"] = "焼きなましを走らせないため評価器の経路は結果に関与しない"
    rep["smoke"] = smoke
    rep["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    return f"部品 {command}:{key} 完了 ({rep['elapsed_seconds']}秒): {path} {_brief(command, rep)}"


def m2r_ladder_rungs():
    from nichika.m1h import FULL_RUNGS

    return FULL_RUNGS


def _part_command(command: str, key: str, *, smoke: bool, force: bool, use_scorer: bool) -> list:
    cmd = [sys.executable, os.path.abspath(__file__), command, "--point", key]
    if smoke:
        cmd.append("--smoke")
    if force:
        cmd.append("--force")
    if use_scorer:
        cmd.append("--scorer")
    return cmd


def run_pending(command: str, keys, *, jobs: int = 1, smoke: bool = False, force: bool = False, use_scorer: bool = False) -> int:
    """未完了部品を全て実行する。戻り値は失敗した部品の数((m2)と同じ作法の独立プロセス並列)。"""
    keys = [k for k in keys if force or not os.path.exists(part_path(command, k))]
    if jobs <= 1:
        for key in keys:
            print(run_part(command, key, smoke=smoke, force=force, use_scorer=use_scorer), flush=True)
        return 0
    queue, running, failed = list(keys), [], []
    while queue or running:
        while queue and len(running) < jobs:
            key = queue.pop(0)
            proc = subprocess.Popen(
                _part_command(command, key, smoke=smoke, force=force, use_scorer=use_scorer),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT,
            )
            running.append((proc, key))
            print(f"部品 {command}:{key} 開始(並列 {len(running)}/{jobs})", flush=True)
        finished = False
        for entry in list(running):
            proc, key = entry
            if proc.poll() is None:
                continue
            out, err = proc.communicate()
            running.remove(entry)
            finished = True
            sys.stdout.write(out)
            sys.stdout.flush()
            if proc.returncode != 0:
                failed.append(key)
                print(f"部品 {command}:{key} 失敗(終了コード {proc.returncode}): {(err or '').strip()}", flush=True)
        if not finished:
            time.sleep(0.5)
    print_status()
    if failed:
        print("失敗した部品: " + ", ".join(failed), flush=True)
    return len(failed)


def _load(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def search_summary() -> dict:
    """探索の結果(候補構成・恒等段の一貫性・修正定義の回復点)の要約。"""
    rows = []
    for c in m2r.SEARCH_CANDIDATES:
        row = {"key": c["key"], "sizes": c["sizes"], "steps": c["steps"], "seeds": {"subject": c["seed_subject"], "train": c["seed_train"]}}
        sp = part_path("screen", c["key"])
        if os.path.exists(sp):
            s = _load(sp)
            row.update(identity_cons_max=s["identity_cons_max"], identity_nonclosed=s["identity_nonclosed"])
        lp = part_path("ladder", c["key"])
        if os.path.exists(lp):
            lad = _load(lp)
            row.update(modified_min_recovery=lad["modified_min_recovery"], modified_classification=lad["modified_classification"], ladder_elapsed_seconds=lad.get("elapsed_seconds"))
        rows.append(row)
    return {"candidates": rows, "selected": list(m2r.MAIN_POINTS)}


def assemble() -> str:
    if not m2r.MAIN_POINTS:
        return "組立中止: 本測定の被験体が凍結されていない(探索の結果で凍結ブロック9に封印してから)。"
    parts = {}
    for key in MAIN_PARTS:
        path = part_path("run", key)
        if not os.path.exists(path):
            return f"部品が揃っていないため組立中止: {path} が無い。status で確認してください。"
        part = _load(path)
        if part.get("smoke"):
            return f"組立中止: {path} はスモーク(縮小プロトコル)です。--force 付きで本測定を再実行してください。"
        parts[key] = part
    for key in m2r.MAIN_POINTS:
        if _load(part_path("ladder", key)).get("smoke"):
            return f"組立中止: 探索の階梯部品 {key} がスモークです。"
    payload = m2r.assemble_report(parts, search=search_summary(), generated=time.strftime("%Y-%m-%d"))
    payload["elapsed_seconds"] = {k: parts[k]["elapsed_seconds"] for k in parts}
    out = os.path.join(RESULTS_DIR, "m2r-report.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return f"組立完了: {out} 主判定={payload['main_verdict']} ({payload['main_verdicts']})"


def print_status() -> None:
    print("部品の状態(凍結プロトコルは FREEZE.md ブロック9):")
    for command in ("screen", "ladder"):
        for key in m2r.CANDIDATE_KEYS:
            print(f"  {command:>6}:{key:<16} : {'完了' if os.path.exists(part_path(command, key)) else '未'}")
    for key in MAIN_PARTS:
        print(f"  {'run':>6}:{key:<16} : {'完了' if os.path.exists(part_path('run', key)) else '未'}")
    print("  assemble:", "済み" if os.path.exists(os.path.join(RESULTS_DIR, "m2r-report.json")) else "未")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="M2再照合ドライバ(凍結プロトコル)")
    parser.add_argument("command", choices=["status", "screen", "ladder", "run", "assemble"])
    parser.add_argument("--all", action="store_true", help="未完了部品を全て実行")
    parser.add_argument("--point", help="部品のキー(screen/ladderは候補構成、runは本測定の被験体か対照)")
    parser.add_argument("--smoke", action="store_true", help="縮小プロトコルで配管確認(組立には使えない)")
    parser.add_argument("--force", action="store_true", help="結果ファイルがあっても再実行")
    parser.add_argument("--scorer", action="store_true", help="ladder: 焼きなましの評価を(nichika-scorer)へ委ねる。run: 受付のみ")
    parser.add_argument("--jobs", type=int, default=1, help="--all: 部品を並列に走らせるプロセス数(既定1)")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs は1以上を指定してください")
    if args.command == "status":
        print_status()
        return 0
    if args.command == "assemble":
        print(assemble())
        return 0
    keys = keys_for(args.command)
    if args.all:
        return 1 if run_pending(args.command, keys, jobs=args.jobs, smoke=args.smoke, force=args.force, use_scorer=args.scorer) else 0
    if not args.point:
        parser.error(f"{args.command} には --point が要ります(または --all)")
    if args.point not in keys:
        parser.error(f"未知の部品: {args.point}(候補: {', '.join(keys)})")
    print(run_part(args.command, args.point, smoke=args.smoke, force=args.force, use_scorer=args.scorer))
    return 0


if __name__ == "__main__":
    sys.exit(main())
