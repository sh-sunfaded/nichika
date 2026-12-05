"""M1-h漸近命題評価の部品分割ドライバ(実機実行用)。FREEZE.mdブロック7のプロトコルで走る。

本測定は重い(1格子点x1タスクで数十分、18部品)ので、
部品(格子点xタスク)ごとに1ファイルの結果JSONを書き出し、
全部品が揃ったら(assemble)で m1h-results/m1h-report.json を組立てる。
(M1-g)の既存4点は既存9段の値を m1g-results/m1g-report.json から再利用し、補間3段だけを走査する。
各部品は凍結乱数列で完全決定論なので、部品単位で切れ目から再開できる
(結果ファイルが既にある部品は --force なしでは再実行しない)。

使い方(repo根から。nichika-scorerが前提):
    python3 scripts/drive_m1h.py status
    python3 scripts/drive_m1h.py run --point current --task product
    python3 scripts/drive_m1h.py run --all            # 未完了部品を順に実行
    python3 scripts/drive_m1h.py run --all --jobs 8   # 未完了部品を8並列で実行
    python3 scripts/drive_m1h.py assemble
    python3 scripts/drive_m1h.py run --point current --task product --smoke   # 縮小プロトコルの配管確認

出力:
    m1h-results/parts/{point}_{task}.json   # 部品ごとの点レポート
    m1h-results/m1h-report.json             # assemble後の正本
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import m1g, m1h

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT, "m1h-results")
M1G_REPORT = os.path.join(ROOT, "m1g-results", "m1g-report.json")
PARTS_DIR = os.path.join(RESULTS_DIR, "parts")
TASKS = ("product", "action")


def _part_min(report: dict):
    """部品の表示用: 補間段だけで回復した最小の段(全体の最小回復容量は組立が読む)。"""
    hits = [(s["params_count"], s["rung"]) for s in report["stages"] if s["verdict"] == "A"]
    return min(hits)[1] if hits else "なし"


def part_path(point_key: str, task: str) -> str:
    return os.path.join(PARTS_DIR, f"{point_key}_{task}.json")


def pending_parts() -> list:
    out = []
    for task in TASKS:
        for point in m1h.GRID:
            if not os.path.exists(part_path(point["key"], task)):
                out.append((point, task))
    # 重い部品(規模の大きい点)を先に流して並列の尻切れを減らす。
    out.sort(key=lambda pt: -m1h.weight_count(pt[0]["sizes"]) if pt[0]["mode"] == "full" else 0)
    return [(p["key"], t) for p, t in out]


def run_part(point_key: str, task: str, *, smoke: bool = False, force: bool = False, use_scorer: bool = False) -> str:
    point = next(p for p in m1h.GRID if p["key"] == point_key)
    path = part_path(point_key, task)
    if os.path.exists(path) and not force:
        return f"部品 {point_key}/{task} は既にあるためスキップ(--force で再実行): {path}"
    if smoke:
        kwargs = dict(
            steps=200, thetas=(0.1, 0.2), n_x=5, n_g=4, opt_n_x=5, opt_n_g=4,
            iters_by_rung={r: 3 for r in m1h.ITERS_BY_RUNG}, lambdas=(0.0,), linear_iters=3,
        )
    else:
        kwargs = {}
    started = time.time()
    report = m1h.run_m1h_point(point, task, use_scorer=use_scorer, **kwargs)
    report["scoring_path"] = "scorer" if use_scorer else "python"
    report["smoke"] = smoke
    report["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(PARTS_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    return f"部品 {point_key}/{task} 完了 ({report['elapsed_seconds']}秒): {path} 最小回復容量(部品内)={_part_min(report)} 経路={report['scoring_path']}"


def _part_command(point_key: str, task: str, *, smoke: bool, force: bool, use_scorer: bool = False) -> list:
    """部品1つを走らせる独立プロセスのコマンド(このスクリプト自身の単独実行)。"""
    cmd = [sys.executable, os.path.abspath(__file__), "run", "--point", point_key, "--task", task]
    if smoke:
        cmd.append("--smoke")
    if force:
        cmd.append("--force")
    if use_scorer:
        cmd.append("--scorer")
    return cmd


def run_pending(parts, *, jobs: int = 1, smoke: bool = False, force: bool = False, use_scorer: bool = False) -> int:
    """未完了部品を全て実行する。戻り値は失敗した部品の数。

    (jobs)が1なら現状どおり順に実行する。(jobs)が2以上なら部品ごとに独立
    プロセスを立てて並列に走らせる(各部品は凍結乱数列で完全決定論なので
    並列で順序依存は無い)。部品の失敗は他部品に波及させず、最後に(status)で
    報告する。組立は(assemble)が行う(失敗した部品があれば組立は止まる)。
    """
    if jobs <= 1:
        for point_key, task in parts:
            print(run_part(point_key, task, smoke=smoke, force=force, use_scorer=use_scorer), flush=True)
        return 0
    queue = list(parts)
    running = []
    failed = []
    while queue or running:
        while queue and len(running) < jobs:
            point_key, task = queue.pop(0)
            proc = subprocess.Popen(
                _part_command(point_key, task, smoke=smoke, force=force, use_scorer=use_scorer),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=ROOT,
            )
            running.append((proc, point_key, task))
            print(f"部品 {point_key}/{task} 開始(並列 {len(running)}/{jobs})", flush=True)
        finished = False
        for entry in list(running):
            proc, point_key, task = entry
            if proc.poll() is None:
                continue
            out, err = proc.communicate()
            running.remove(entry)
            finished = True
            sys.stdout.write(out)
            sys.stdout.flush()
            if proc.returncode != 0:
                failed.append((point_key, task))
                print(
                    f"部品 {point_key}/{task} 失敗(終了コード {proc.returncode}): {(err or '').strip()}",
                    flush=True,
                )
        if not finished:
            time.sleep(0.5)
    print_status()
    if failed:
        print("失敗した部品: " + ", ".join(f"{p}/{t}" for p, t in failed), flush=True)
    return len(failed)


def assemble() -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    if not os.path.exists(M1G_REPORT):
        return f"組立中止: (M1-g)の正本 {M1G_REPORT} が無い。"
    with open(M1G_REPORT, encoding="utf-8") as fh:
        m1g_report = json.load(fh)
    m1g_by_task = {t["task"]: t for t in m1g_report["tasks"]}
    parts_by_task = {task: {} for task in TASKS}
    for task in TASKS:
        for point in m1h.GRID:
            path = part_path(point["key"], task)
            if not os.path.exists(path):
                return f"部品が揃っていないため組立中止: {path} が無い。status で確認してください。"
            with open(path, encoding="utf-8") as fh:
                part = json.load(fh)
            if part.get("smoke"):
                return f"組立中止: {path} はスモーク(縮小プロトコル)です。--force 付きで本測定を再実行してください。"
            parts_by_task[task][point["key"]] = part
    tasks = [m1h.assemble_task_report(task, parts_by_task[task], m1g_by_task[task]) for task in TASKS]
    mismatched = [
        f"{t['task']}/{r['point_key']}" for t in tasks for r in t["points"] if r.get("identity_matches_m1g") is False
    ]
    payload = {
        "version": m1h.VERSION,
        "generated": time.strftime("%Y-%m-%d"),
        "primary_task": "product",
        "note": "合成回帰(product)が本命。作用回帰(action)は(C)の範囲画定の追伸。",
        "identity_matches_m1g_all": not mismatched,
        "tasks": tasks,
    }
    out = os.path.join(RESULTS_DIR, "m1h-report.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    msg = f"組立完了: {out} / " + " / ".join(f"{t['task']}: 回復点{t['scaling']['n']}点 指数={t['scaling']['exponent']} 判定={t['scaling']['judgment']}" for t in tasks)
    if mismatched:
        msg += f" / 警告: 恒等段が(M1-g)と不一致: {', '.join(mismatched)}"
    return msg


def print_status() -> None:
    """部品と組立の状態を表示する((status)コマンドと並列実行の末尾が使う)。"""
    print("部品の状態(凍結プロトコルは FREEZE.md ブロック7):")
    for task in TASKS:
        for point in m1h.GRID:
            done = os.path.exists(part_path(point["key"], task))
            print(f"  {point['key']:>8} / {task:<7} : {'完了' if done else '未'}")
    print("  assemble:", "済み" if os.path.exists(os.path.join(RESULTS_DIR, "m1h-report.json")) else "未")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="M1-h漸近命題評価ドライバ(凍結プロトコル)")
    parser.add_argument("command", choices=["status", "run", "assemble"])
    parser.add_argument("--all", action="store_true", help="run: 未完了部品を全て順に実行")
    parser.add_argument("--point", choices=[p["key"] for p in m1h.GRID], help="run: 格子点")
    parser.add_argument("--task", choices=TASKS, help="run: 標準タスク")
    parser.add_argument("--smoke", action="store_true", help="run: 縮小プロトコルで配管確認(組立には使えない)")
    parser.add_argument("--force", action="store_true", help="run: 結果ファイルがあっても再実行")
    parser.add_argument("--scorer", action="store_true", help="run: 高段の評価を(nichika-scorer)(C++)へ委ねる((bit)同一、既定は(python)正本)")
    parser.add_argument("--jobs", type=int, default=1, help="run --all: 部品を並列に走らせるプロセス数(既定1)")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs は1以上を指定してください")

    if args.command == "status":
        print_status()
        return 0
    if args.command == "run":
        if args.all:
            return 1 if run_pending(pending_parts(), jobs=args.jobs, smoke=args.smoke, force=args.force, use_scorer=args.scorer) else 0
        if not args.point or not args.task:
            parser.error("run には --point と --task が要ります(または --all)")
        print(run_part(args.point, args.task, smoke=args.smoke, force=args.force, use_scorer=args.scorer))
        return 0
    print(assemble())
    return 0


if __name__ == "__main__":
    sys.exit(main())
