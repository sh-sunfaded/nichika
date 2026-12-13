"""M2再照合の2点目の部品分割ドライバ。FREEZE.mdブロック10のプロトコルで走る(ブロック9の駆動 drive_m2r.py は変更しない)。

- screen / ladder: 追加候補(第4波)の恒等段と容量階梯。m2r-results/search/ 以下に1点目と同じ形式で置く。
- run: 2点目の被験体の本測定。m2r-results/parts/<key>.json(1点目と対照はブロック9の部品をそのまま使う)。
- assemble: 1点目と2点目を合わせて m2r-results/m2r2-report.json を組立てる(1点目の m2r-report.json は残す)。

使い方(repo根から):
    python3 scripts/drive_m2r2.py status
    python3 scripts/drive_m2r2.py screen --all --jobs 4
    python3 scripts/drive_m2r2.py ladder --point both2x_s10500 --scorer
    python3 scripts/drive_m2r2.py run --all --jobs 4 --scorer
    python3 scripts/drive_m2r2.py assemble
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import m2r, m2r2

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT, m2r.RESULTS)
SEARCH_DIR = os.path.join(RESULTS_DIR, "search")
PARTS_DIR = os.path.join(RESULTS_DIR, "parts")
MAIN_PARTS = tuple(m2r2.MAIN_POINTS) + tuple(m2r2.CONTROLS)


def part_path(command: str, key: str) -> str:
    if command == "screen":
        return os.path.join(SEARCH_DIR, f"screen_{key}.json")
    if command == "ladder":
        return os.path.join(SEARCH_DIR, f"ladder_{key}.json")
    return os.path.join(PARTS_DIR, f"{key}.json")


def keys_for(command: str):
    return m2r2.EXTRA_KEYS if command in ("screen", "ladder") else m2r2.SECOND_POINTS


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
        rep = m2r2.run_screen_part(key, **({"steps": 200} if smoke else {}))
        rep["scoring_path"] = "python"
    elif command == "ladder":
        kw = dict(steps=200, n_x=5, n_g=4, opt_n_x=5, opt_n_g=4, iters_by_rung={r: 5 for r in m2r_ladder_rungs()}, linear_iters=5, lambdas=(0.0,)) if smoke else {}
        rep = m2r2.run_ladder_part(key, use_scorer=use_scorer, **kw)
        rep["scoring_path"] = "scorer" if use_scorer else "python"
    else:
        kw = dict(r=3, n_x=5, n_g=4, thetas=(0.1, 0.2), steps=200) if smoke else {}
        rep = m2r2.run_main_part(key, **kw)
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
    for c in m2r2.ALL_CANDIDATES:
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
    return {"candidates": rows, "selected": list(m2r2.MAIN_POINTS), "first": list(m2r2.FIRST_POINTS), "second": list(m2r2.SECOND_POINTS)}


def assemble() -> str:
    if not m2r2.SECOND_POINTS:
        return "組立中止: 2点目の被験体が凍結されていない(追加探索の結果で凍結ブロック10に封印してから)。"
    parts = {}
    for key in MAIN_PARTS:
        path = part_path("run", key)
        if not os.path.exists(path):
            return f"部品が揃っていないため組立中止: {path} が無い。status で確認してください。"
        part = _load(path)
        if part.get("smoke"):
            return f"組立中止: {path} はスモーク(縮小プロトコル)です。--force 付きで本測定を再実行してください。"
        parts[key] = part
    for key in m2r2.MAIN_POINTS:
        if _load(part_path("ladder", key)).get("smoke"):
            return f"組立中止: 探索の階梯部品 {key} がスモークです。"
    payload = m2r2.assemble_report(parts, search=search_summary(), generated=time.strftime("%Y-%m-%d"))
    payload["elapsed_seconds"] = {k: parts[k]["elapsed_seconds"] for k in parts}
    out = os.path.join(RESULTS_DIR, "m2r2-report.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return f"組立完了: {out} 主判定={payload['main_verdict']} ({payload['main_verdicts']})"


def print_status() -> None:
    print("部品の状態(凍結プロトコルは FREEZE.md ブロック10):")
    for command in ("screen", "ladder"):
        for key in m2r2.EXTRA_KEYS:
            print(f"  {command:>6}:{key:<16} : {'完了' if os.path.exists(part_path(command, key)) else '未'}")
    for key in MAIN_PARTS:
        print(f"  {'run':>6}:{key:<16} : {'完了' if os.path.exists(part_path('run', key)) else '未'}")
    print("  assemble:", "済み" if os.path.exists(os.path.join(RESULTS_DIR, "m2r2-report.json")) else "未")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="M2再照合の2点目のドライバ(凍結プロトコル)")
    parser.add_argument("command", choices=["status", "screen", "ladder", "run", "assemble"])
    parser.add_argument("--all", action="store_true", help="未完了部品を全て実行")
    parser.add_argument("--point", help="部品のキー(screen/ladderは追加候補、runは2点目の被験体)")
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
