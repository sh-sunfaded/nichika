"""M2受理率ベンチの部品分割ドライバ(実機実行用)。FREEZE.mdブロック8のプロトコルで走る。

部品は被験体4点(幅x2・両x2が主判定、幅x3・両x3が追試)と対照2種(陽性・陰性)。
被験体の部品は学習して(kappa)なし/(kappa)付きを同一乱数種で測る。結果は部品ごとに1ファイルの
JSONへ書き、全部品(追試は走らせた分)が揃ったら(assemble)で m2-results/m2-report.json を組立てる。
各部品は凍結乱数列で完全決定論なので、切れ目から再開できる(結果ファイルがあれば --force なしでは再実行しない)。

(M2)は焼きなましを走らせないので(--scorer)は評価器の経路に影響しない(スイッチは(m1g)(m1h)と
同じ作法で受け付け、部品JSONの(scoring_path)に記録するだけ)。

使い方(repo根から。nichika-scorerが前提):
    python3 scripts/drive_m2.py status
    python3 scripts/drive_m2.py run --point width2x
    python3 scripts/drive_m2.py run --all --jobs 8      # 主判定と対照の未完了部品(追試は--followup)
    python3 scripts/drive_m2.py run --all --followup    # 追試の部品も含める
    python3 scripts/drive_m2.py assemble
    python3 scripts/drive_m2.py run --point width2x --smoke   # 縮小プロトコルの配管確認
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import m2

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT, "m2-results")
PARTS_DIR = os.path.join(RESULTS_DIR, "parts")
DEFAULT_PARTS = m2.MAIN_POINTS + m2.CONTROLS


def part_path(key: str) -> str:
    return os.path.join(PARTS_DIR, f"{key}.json")


def pending_parts(*, followup: bool = False) -> list:
    keys = DEFAULT_PARTS + (m2.FOLLOWUP_POINTS if followup else ())
    return [k for k in keys if not os.path.exists(part_path(k))]


def run_part(key: str, *, smoke: bool = False, force: bool = False, use_scorer: bool = False) -> str:
    path = part_path(key)
    if os.path.exists(path) and not force:
        return f"部品 {key} は既にあるためスキップ(--force で再実行): {path}"
    kwargs = dict(r=3, n_x=5, n_g=4, thetas=(0.1, 0.2), steps=200) if smoke else {}
    if smoke and key in m2.CONTROLS:
        kwargs.pop("steps")
    started = time.time()
    report = m2.run_m2_part(key, **kwargs)
    report["scoring_path"] = "scorer" if use_scorer else "python"
    report["scoring_path_note"] = "焼きなましを走らせないため評価器の経路は結果に関与しない"
    report["smoke"] = smoke
    report["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(PARTS_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    if report["kind"] == "control":
        brief = f"受理率={report['summary']['rate']:.3f}"
    else:
        brief = f"受理率 なし={report['plain_summary']['rate']:.3f} 付き={report['kappa_summary']['rate']:.3f} 差={report['difference']['diff']:+.3f}"
    return f"部品 {key} 完了 ({report['elapsed_seconds']}秒): {path} {brief}"


def _part_command(key: str, *, smoke: bool, force: bool, use_scorer: bool) -> list:
    cmd = [sys.executable, os.path.abspath(__file__), "run", "--point", key]
    if smoke:
        cmd.append("--smoke")
    if force:
        cmd.append("--force")
    if use_scorer:
        cmd.append("--scorer")
    return cmd


def run_pending(parts, *, jobs: int = 1, smoke: bool = False, force: bool = False, use_scorer: bool = False) -> int:
    """未完了部品を全て実行する。戻り値は失敗した部品の数((m1h)と同じ作法の独立プロセス並列)。"""
    if jobs <= 1:
        for key in parts:
            print(run_part(key, smoke=smoke, force=force, use_scorer=use_scorer), flush=True)
        return 0
    queue, running, failed = list(parts), [], []
    while queue or running:
        while queue and len(running) < jobs:
            key = queue.pop(0)
            proc = subprocess.Popen(
                _part_command(key, smoke=smoke, force=force, use_scorer=use_scorer),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT,
            )
            running.append((proc, key))
            print(f"部品 {key} 開始(並列 {len(running)}/{jobs})", flush=True)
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
                print(f"部品 {key} 失敗(終了コード {proc.returncode}): {(err or '').strip()}", flush=True)
        if not finished:
            time.sleep(0.5)
    print_status()
    if failed:
        print("失敗した部品: " + ", ".join(failed), flush=True)
    return len(failed)


def assemble() -> str:
    parts = {}
    for key in m2.PART_KEYS:
        path = part_path(key)
        if not os.path.exists(path):
            if key in m2.FOLLOWUP_POINTS:
                continue
            return f"部品が揃っていないため組立中止: {path} が無い。status で確認してください。"
        with open(path, encoding="utf-8") as fh:
            part = json.load(fh)
        if part.get("smoke"):
            return f"組立中止: {path} はスモーク(縮小プロトコル)です。--force 付きで本測定を再実行してください。"
        parts[key] = part
    followup_done = [k for k in m2.FOLLOWUP_POINTS if k in parts]
    if followup_done and len(followup_done) != len(m2.FOLLOWUP_POINTS):
        return "組立中止: 追試は幅x3・両x3の両方が揃うこと(片方だけでは単調対応を照合できない)。"
    payload = m2.assemble_report(parts, generated=time.strftime("%Y-%m-%d"))
    payload["followup_run"] = bool(followup_done)
    payload["elapsed_seconds"] = {k: parts[k]["elapsed_seconds"] for k in parts}
    os.makedirs(RESULTS_DIR, exist_ok=True)
    out = os.path.join(RESULTS_DIR, "m2-report.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return f"組立完了: {out} 主判定={payload['main_verdict']} ({payload['main_verdicts']})"


def print_status() -> None:
    print("部品の状態(凍結プロトコルは FREEZE.md ブロック8):")
    for key in m2.PART_KEYS:
        tag = "(追試)" if key in m2.FOLLOWUP_POINTS else ""
        print(f"  {key:>12}{tag} : {'完了' if os.path.exists(part_path(key)) else '未'}")
    print("  assemble:", "済み" if os.path.exists(os.path.join(RESULTS_DIR, "m2-report.json")) else "未")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="M2受理率ベンチドライバ(凍結プロトコル)")
    parser.add_argument("command", choices=["status", "run", "assemble"])
    parser.add_argument("--all", action="store_true", help="run: 未完了部品を全て実行(既定は主判定と対照)")
    parser.add_argument("--followup", action="store_true", help="run --all: 追試(幅x3・両x3)も含める(判断ゲートの後)")
    parser.add_argument("--point", choices=list(m2.PART_KEYS), help="run: 部品")
    parser.add_argument("--smoke", action="store_true", help="run: 縮小プロトコルで配管確認(組立には使えない)")
    parser.add_argument("--force", action="store_true", help="run: 結果ファイルがあっても再実行")
    parser.add_argument("--scorer", action="store_true", help="run: 受付のみ((M2)は焼きなましを走らせないため経路は結果に関与しない)")
    parser.add_argument("--jobs", type=int, default=1, help="run --all: 部品を並列に走らせるプロセス数(既定1)")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error("--jobs は1以上を指定してください")
    if args.command == "status":
        print_status()
        return 0
    if args.command == "run":
        if args.all:
            return 1 if run_pending(pending_parts(followup=args.followup), jobs=args.jobs, smoke=args.smoke, force=args.force, use_scorer=args.scorer) else 0
        if not args.point:
            parser.error("run には --point が要ります(または --all)")
        print(run_part(args.point, smoke=args.smoke, force=args.force, use_scorer=args.scorer))
        return 0
    print(assemble())
    return 0


if __name__ == "__main__":
    sys.exit(main())
