"""M1-g本測定の部品分割ドライバ(実機実行用)。FREEZE.mdブロック6のプロトコルで走る。

本測定は重い(1格子点x1タスクで数十分、8部品で数時間)ので、
部品(格子点xタスク)ごとに1ファイルの結果JSONを書き出し、
全部品が揃ったら assemble で m1g-results/m1g-report.json を組立てる。
各部品は凍結乱数列で完全決定論なので、部品単位で切れ目から再開できる
(結果ファイルが既にある部品は --force なしでは再実行しない)。

使い方(repo根から、依存なし純標準ライブラリ):
    python3 scripts/drive_m1g.py status
    python3 scripts/drive_m1g.py run --point current --task product
    python3 scripts/drive_m1g.py run --all            # 未完了部品を順に実行
    python3 scripts/drive_m1g.py assemble
    python3 scripts/drive_m1g.py run --point current --task product --smoke   # 縮小プロトコルの配管確認

出力:
    m1g-results/parts/{point}_{task}.json   # 部品ごとの点レポート
    m1g-results/m1g-report.json             # assemble後の正本
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import m1g

RESULTS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "m1g-results"))
PARTS_DIR = os.path.join(RESULTS_DIR, "parts")
TASKS = ("product", "action")


def part_path(point_key: str, task: str) -> str:
    return os.path.join(PARTS_DIR, f"{point_key}_{task}.json")


def pending_parts() -> list:
    out = []
    for task in TASKS:
        for point in m1g.GRID:
            if not os.path.exists(part_path(point["key"], task)):
                out.append((point["key"], task))
    return out


def run_part(point_key: str, task: str, *, smoke: bool = False, force: bool = False) -> str:
    point = next(p for p in m1g.GRID if p["key"] == point_key)
    path = part_path(point_key, task)
    if os.path.exists(path) and not force:
        return f"部品 {point_key}/{task} は既にあるためスキップ(--force で再実行): {path}"
    if smoke:
        kwargs = dict(
            steps=200, thetas=(0.1, 0.2), n_x=5, n_g=4, opt_n_x=5, opt_n_g=4,
            iters_by_rung={r: 3 for r in m1g.ITERS_BY_RUNG}, lambdas=(0.0,), linear_iters=3,
        )
    else:
        kwargs = {}
    started = time.time()
    report = m1g.run_m1g_point(point, task, **kwargs)
    report["smoke"] = smoke
    report["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(PARTS_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    return f"部品 {point_key}/{task} 完了 ({report['elapsed_seconds']}秒): {path} classification={report['classification']}"


def assemble() -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    reports_by_task = {task: [] for task in TASKS}
    for task in TASKS:
        for point in m1g.GRID:
            path = part_path(point["key"], task)
            if not os.path.exists(path):
                return f"部品が揃っていないため組立中止: {path} が無い。status で確認してください。"
            with open(path, encoding="utf-8") as fh:
                part = json.load(fh)
            if part.get("smoke"):
                return f"組立中止: {path} はスモーク(縮小プロトコル)です。--force 付きで本測定を再実行してください。"
            reports_by_task[task].append(part)
    tasks = [m1g.assemble_task_report(task, reports_by_task[task]) for task in TASKS]
    payload = {
        "version": "m1g-2026-12-04",
        "generated": time.strftime("%Y-%m-%d"),
        "preregistration": m1g.PREREGISTRATION,
        "tasks": tasks,
    }
    out = os.path.join(RESULTS_DIR, "m1g-report.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return f"組立完了: {out} (scope={tasks[0]['scope']} / {tasks[1]['scope']})"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="M1-g本測定ドライバ(凍結プロトコル)")
    parser.add_argument("command", choices=["status", "run", "assemble"])
    parser.add_argument("--all", action="store_true", help="run: 未完了部品を全て順に実行")
    parser.add_argument("--point", choices=[p["key"] for p in m1g.GRID], help="run: 格子点")
    parser.add_argument("--task", choices=TASKS, help="run: 標準タスク")
    parser.add_argument("--smoke", action="store_true", help="run: 縮小プロトコルで配管確認(組立には使えない)")
    parser.add_argument("--force", action="store_true", help="run: 結果ファイルがあっても再実行")
    args = parser.parse_args(argv)

    if args.command == "status":
        print("部品の状態(凍結プロトコルは FREEZE.md ブロック6):")
        for task in TASKS:
            for point in m1g.GRID:
                done = os.path.exists(part_path(point["key"], task))
                print(f"  {point['key']:>8} / {task:<7} : {'完了' if done else '未'}")
        print("  assemble:", "済み" if os.path.exists(os.path.join(RESULTS_DIR, "m1g-report.json")) else "未")
        return 0
    if args.command == "run":
        if args.all:
            for point_key, task in pending_parts():
                print(run_part(point_key, task, smoke=args.smoke, force=args.force), flush=True)
            return 0
        if not args.point or not args.task:
            parser.error("run には --point と --task が要ります(または --all)")
        print(run_part(args.point, args.task, smoke=args.smoke, force=args.force))
        return 0
    print(assemble())
    return 0


if __name__ == "__main__":
    sys.exit(main())
