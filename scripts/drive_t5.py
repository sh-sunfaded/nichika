"""次の実測ラウンド(T5)の部品分割ドライバ(TASK-T5.md 第9節)。

使い方(repo根から):
    python3 scripts/drive_t5.py targets                       # 対象((kappa)ペア20、V4、遠方8)と区間・採番の表示
    python3 scripts/drive_t5.py preflight --all --jobs 4      # 恒等段の照合だけ(受理数は測らない)
    python3 scripts/drive_t5.py run --all --jobs 4          # 本測定の部品(t5-results/parts/)。既にある部品は飛ばす
    python3 scripts/drive_t5.py run --point control_pos --smoke
    python3 scripts/drive_t5.py assemble                    # t5-results/t5-report.json
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika import t5

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(ROOT, t5.RESULTS)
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
    p = t5.plan(ROOT)
    for r in p["pairs"]:
        k = r["kappa"]
        print(f"{r['point']:>3} {r['subject']:<13} M={r['M_plain']:.6f} 段 {k['rung']}/{k['lam']} M_kappa={k['M_kappa']:.6f} "
              f"D={k['D']:.4f} 基点 {r['seed_base']}")
    v = p["v4"]
    print(f" V4 {v['subject']} M={v['M_plain']:.6f} 区間 {v['interval'][0]}〜{v['interval'][1]} 帯 {v['bands']}")
    for r in p["far"]:
        print(f"{r['point']:>3} {r['subject']:<18} M={r['M_plain']:.6f} 区間 {r['interval'][0]}〜{r['interval'][1]} 基点 {r['seed_base']}")
    print("対照", t5.CONTROL_SEED_BASE, "ブートストラップ", t5.BOOT_SEED)
    return 0


def preflight(key: str) -> str:
    """恒等段の照合だけ(学習し直して M を比べる。受理数は測らない)。"""
    from nichika import m2

    row = t5._row(key, ROOT)
    subject = t5.t4.train_subject(row["train"])
    mi = t5.t4.cons_of(subject)
    ok = round(mi, 6) == round(row["M_plain"], 6)
    msg = f"{key} {row['subject']} M {mi:.6f} 登録 {row['M_plain']:.6f}"
    if "kappa" in row:
        ks = m2.kappa_subject(subject, row["kappa"]["rung"], t5._stage_params(row, ROOT))
        mk = t5.t4.cons_of(ks)
        ok = ok and round(mk, 6) == round(row["kappa"]["M_kappa"], 6)
        msg += f" M_kappa {mk:.6f} 登録 {row['kappa']['M_kappa']:.6f}"
    return msg + (" 一致" if ok else " 不一致")


def part_path(key: str) -> str:
    return os.path.join(PARTS_DIR, f"{key}.json")


def run_main(key: str, *, smoke: bool, force: bool) -> str:
    path = part_path(key)
    if os.path.exists(path) and not (force or smoke):
        return f"既にある: {path}"
    started = time.time()
    if smoke:
        rep = t5.run_part(key, r=2, n_x=5, n_g=4, thetas=(0.1, 0.2), steps=200, check=False)
        return f"通し確認 {key} {round(time.time() - started, 1)}秒 {rep.get('plain_summary') or rep.get('summary') or [b['summary'] for b in rep['bands']]}"
    rep = t5.run_part(key)
    rep["elapsed_seconds"] = round(time.time() - started, 1)
    os.makedirs(PARTS_DIR, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    if rep["kind"] == "control":
        return f"{key} 完了 {rep['elapsed_seconds']}秒 受理 {rep['summary']['accepted']}/{rep['summary']['n']}"
    if rep["kind"] == "v4":
        return f"{key} 完了 {rep['elapsed_seconds']}秒 照合 {rep['m_check']['match']} 受理 {[b['summary']['accepted'] for b in rep['bands']]}"
    extra = f" 付き {rep['kappa_summary']['accepted']}" if rep["kind"] == "pair" else ""
    return f"{key} 完了 {rep['elapsed_seconds']}秒 照合 {rep['m_check']['match']} 受理 {rep['plain_summary']['accepted']}{extra}"


def assemble() -> int:
    import datetime
    import hashlib

    parts, shas = {}, {}
    for k in t5.part_keys(ROOT):
        with open(part_path(k), "rb") as fh:
            raw = fh.read()
        shas[f"{t5.RESULTS}/parts/{k}.json"] = hashlib.sha256(raw).hexdigest()
        parts[k] = json.loads(raw)
    rep = t5.assemble(parts, generated=datetime.date.today().isoformat(), root=ROOT)
    rep["part_sha256"] = shas
    with open(os.path.join(RESULTS_DIR, "t5-report.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    j = rep["judgement"] or {}
    print(json.dumps({"P11": j.get("P11") and {k: j["P11"][k] for k in ("n", "rho_hat", "interval", "verdict")},
                      "P12": j.get("P12") and {k: j["P12"][k] for k in ("accepted", "interval", "n_inside", "verdict")},
                      "P13": j.get("P13") and {k: j["P13"][k] for k in ("n", "n_misses", "misses", "p_one_sided", "verdict")},
                      "excluded": rep["excluded_m_mismatch"], "controls_separate": rep["controls_separate"]},
                     ensure_ascii=False, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["targets", "preflight", "run", "assemble"])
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
    if a.cmd == "preflight":
        if not a.all:
            print(preflight(a.point), flush=True)
            return 0
        keys = [k for k in t5.part_keys(ROOT) if k not in t5.CONTROL_SEED_BASE]
        return run_parallel("preflight", keys, jobs=a.jobs, extra=[])
    if not a.all:
        print(run_main(a.point, smoke=a.smoke, force=a.force), flush=True)
        return 0
    keys = [k for k in t5.part_keys(ROOT) if a.force or not os.path.exists(part_path(k))]
    return run_parallel("run", keys, jobs=a.jobs, extra=(["--force"] if a.force else []))


if __name__ == "__main__":
    sys.exit(main())
