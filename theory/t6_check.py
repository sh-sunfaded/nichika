"""第8.14節の (P14) の判定を、nichika を読まずに部品から独立に再現する(標準ライブラリのみ)。

使い方(repo根から):
    python3 theory/t6_check.py            # t6-results/parts/ の部品と THEORY-TRUST.md 第8.14節の登録ブロックから判定
    python3 theory/t6_check.py --json

当てはめ値・表・区間・判定規則の定数は THEORY-TRUST.md 第8.14節の登録ブロックの本文から読み、受理数と恒等段の照合は部品から読む。
nichika/t6.py とは別の実装(逆正規はニュートン法、Fisher の区間は対数の式)で計算する。刻み別の残差相関(報告用)も出す。
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_check as base  # noqa: E402  (逆正規・相関・Fisher の区間は t5_check と同じ独立実装)

ROOT = base.ROOT
N = base.N


def registration(root=ROOT):
    with open(os.path.join(root, "THEORY-TRUST.md"), encoding="utf-8") as fh:
        text = fh.read()
    h = text.index("### 8.14 登録ブロック")
    s = text.index("```text\n", h) + len("```text\n")
    body = text[s:text.index("\n```", s) + 1]
    num = lambda pat: float(re.search(pat, body).group(1))  # noqa: E731
    reg = {"a0": num(r"a0=([-+0-9.]+)"), "c": num(r"c_both3x=([-+0-9.]+)"), "b": num(r" b=([0-9.]+)"),
           "rho": num(r"rho=([-+0-9.]+)\。"), "z975": num(r"([0-9.]+)/sqrt\(n - 3\)"), "body": body}
    reg["pairs"] = []
    for m in re.finditer(r"^  (J\d+)\s+(\S+)\s+(\S+)\s+([0-9.]+)\s+(\S+)\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s+(\d+)\s+(\d+)〜(\d+)\s+(\d+)〜(\d+)$",
                         body, re.M):
        reg["pairs"].append({"point": m.group(1), "subject": m.group(2), "family": m.group(3), "M": float(m.group(4)),
                             "rung": m.group(5), "lam": float(m.group(6)), "M_kappa": float(m.group(7)), "D": float(m.group(8)),
                             "seed": int(m.group(9))})
    return reg


def resid(reg, k, M, family):
    return base.resid(reg, k, M, family)


def halves(rows):
    """|M_kappa - M| の小さい順(同点は点の順)に前から ceil(n/2) 組と残り。"""
    idx = sorted(range(len(rows)), key=lambda i: (abs(rows[i]["M_kappa"] - rows[i]["M"]), i))
    k = -(-len(rows) // 2)
    return [rows[i] for i in idx[:k]], [rows[i] for i in idx[k:]]


def corr_rows(rows):
    if len(rows) < 3:
        return None
    return base.corr([r["r_plain"] for r in rows], [r["r_kappa"] for r in rows])


def main(argv):
    reg = registration()
    parts_dir = os.path.join(ROOT, "t6-results", "parts")
    excluded, rows = [], []
    for r in reg["pairs"]:
        p = base.load(parts_dir, r["point"])
        mc = p["m_check"]
        ok = (mc["identity_cons_max"] is not None and round(mc["identity_cons_max"], 6) == round(r["M"], 6)
              and mc.get("kappa_cons_max") is not None and round(mc["kappa_cons_max"], 6) == round(r["M_kappa"], 6))
        kp, kk = p["plain_summary"]["accepted"], p["kappa_summary"]["accepted"]
        rows.append({**r, "k_plain": kp, "k_kappa": kk, "r_plain": resid(reg, kp, r["M"], r["family"]),
                     "r_kappa": resid(reg, kk, r["M_kappa"], r["family"]), "m_match": ok})
        if not ok:
            excluded.append(r["point"])
    used = [r for r in rows if r["m_match"]]
    n = len(used)
    rho_hat = corr_rows(used) if n >= 4 else None
    lo, hi = base.fisher(reg["rho"], n, reg["z975"]) if n >= 4 else (None, None)
    ctrl = {k: base.load(parts_dir, k)["summary"] for k in ("control_pos", "control_neg")}
    sep = ctrl["control_pos"]["accepted"] == ctrl["control_pos"]["n"] and ctrl["control_neg"]["accepted"] == 0
    verdict = None if rho_hat is None or not sep else ("支持" if lo <= rho_hat <= hi else "不支持")
    small, large = halves(used)
    fams = {}
    for r in used:
        fams.setdefault(r["family"], []).append(r)
    out = {"excluded": excluded, "controls_separate": sep,
           "P14": {"n": n, "rho_hat": rho_hat, "interval": [lo, hi], "verdict": verdict},
           "report_only": {"small": {"n": len(small), "rho_hat": corr_rows(small)},
                           "large": {"n": len(large), "rho_hat": corr_rows(large)},
                           "by_family": {f: {"n": len(g), "rho_hat": corr_rows(g) if len(g) >= 4 else None}
                                         for f, g in sorted(fams.items())}},
           "pairs": rows}
    if "--json" in argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(f"  {r['point']:<4}{r['subject']:<14} k {r['k_plain']:3d}/{r['k_kappa']:3d} "
                  f"r {r['r_plain']:+.3f}/{r['r_kappa']:+.3f} 照合 {r['m_match']}")
        print("除外", excluded, "対照の完全分離", sep)
        print("P14", out["P14"])
        print("報告用", out["report_only"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
