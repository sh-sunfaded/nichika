"""第8.10節の (P9)(P10) の判定を、nichika を読まずに部品から独立に再現する(標準ライブラリのみ)。

使い方(repo根から):
    python3 theory/rev1_check.py            # rev1-results/parts/ の部品と THEORY-TRUST.md 第8.10節の登録ブロックから判定
    python3 theory/rev1_check.py --json

登録の区間・当てはめ値は THEORY-TRUST.md 第8.10節の登録ブロックの本文から読み、受理数と恒等段の照合は部品から読む。
nichika/rev1.py とは別の実装(逆正規はニュートン法、t 分布の上側確率は密度のシンプソン積分)で計算する。
"""
import json
import math
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
N = 500
TAU = 0.15


def registration(root=ROOT):
    text = open(os.path.join(root, "THEORY-TRUST.md"), encoding="utf-8").read()
    h = text.index("### 8.10 登録ブロック")
    s = text.index("```text\n", h) + len("```text\n")
    body = text[s:text.index("\n```", s) + 1]
    a0 = float(re.search(r"a0=([-+0-9.]+)", body).group(1))
    b = float(re.search(r" b=([0-9.]+)", body).group(1))
    rows = [{"subject": m.group(1), "family": m.group(2), "M": float(m.group(3)), "lo": int(m.group(4)), "hi": int(m.group(5))}
            for m in re.finditer(r"^  (\S+_k\d+)\s+(\S+)\s+([0-9.]+)\s+[0-9.]+\s+(\d+)〜(\d+)$", body, re.M)]
    crit = int(re.search(r"区間の外に出た被験体の数が(\d+)以下", body).group(1))
    return {"a0": a0, "b": b, "rows": rows, "max_misses": crit, "body": body}


def norm_cdf(z):
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def norm_inv(p):
    z = 0.0
    for _ in range(100):
        f = norm_cdf(z) - p
        d = math.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)
        step = f / d
        z -= max(-2.0, min(2.0, step))
        if abs(step) < 1e-14:
            break
    return z


def t_upper(t, df, steps=20000):
    """P(T > t)。密度を [|t|, |t|+L] で積分(L は十分大、裾は解析的な近似で足す)。"""
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    dens = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)  # noqa: E731
    a, upper = abs(t), abs(t) + 200.0
    h = (upper - a) / steps
    s = dens(a) + dens(upper) + sum((4 if i % 2 else 2) * dens(a + i * h) for i in range(1, steps))
    p = s * h / 3
    # upper より外の裾: 密度 ~ c' x^-(df+1) の積分
    p += c * df ** ((df + 1) / 2) * upper ** (-df) / df
    return p if t >= 0 else 1 - p


def main(argv):
    reg = registration()
    parts_dir = os.path.join(ROOT, "rev1-results", "parts")
    used, excluded, out_rows = [], [], []
    for r in reg["rows"]:
        p = json.load(open(os.path.join(parts_dir, r["subject"] + ".json"), encoding="utf-8"))
        k = p["plain_summary"]["accepted"]
        mi = p["m_check"]["identity_cons_max"]
        match = mi is not None and round(mi, 6) == round(r["M"], 6)
        kk = 0.5 if k == 0 else (N - 0.5 if k == N else k)
        res = norm_inv(kk / N) - (reg["a0"] + reg["b"] * (TAU - r["M"]))
        row = {**r, "k": k, "inside": r["lo"] <= k <= r["hi"], "r": res, "m_match": match}
        out_rows.append(row)
        (used if match else excluded).append(row)
    misses = [r["subject"] for r in used if not r["inside"]]
    p9 = "支持" if len(misses) <= reg["max_misses"] else "不支持"
    x = [r["r"] for r in used if r["family"] == "both3x"]
    y = [r["r"] for r in used if r["family"] != "both3x"]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    vx = sum((v - mx) ** 2 for v in x) / (len(x) - 1)
    vy = sum((v - my) ** 2 for v in y) / (len(y) - 1)
    sx, sy = vx / len(x), vy / len(y)
    t = (mx - my) / math.sqrt(sx + sy)
    df = (sx + sy) ** 2 / (sx ** 2 / (len(x) - 1) + sy ** 2 / (len(y) - 1))
    p = t_upper(t, df)
    p10 = "支持" if p < 0.05 else "不支持"
    ctrl = {k: json.load(open(os.path.join(parts_dir, k + ".json"), encoding="utf-8"))["summary"] for k in ("control_pos", "control_neg")}
    sep = ctrl["control_pos"]["accepted"] == ctrl["control_pos"]["n"] and ctrl["control_neg"]["accepted"] == 0
    out = {"n_rows": len(reg["rows"]), "excluded": [r["subject"] for r in excluded], "controls_separate": sep,
           "P9": {"n": len(used), "misses": misses, "n_misses": len(misses), "verdict": p9 if sep else None},
           "P10": {"n_both3x": len(x), "n_other": len(y), "mean_both3x": mx, "mean_other": my, "diff": mx - my,
                   "t": t, "df": df, "p_one_sided": p, "verdict": p10 if sep else None},
           "rows": out_rows}
    if "--json" in argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        for r in out_rows:
            print(f"  {r['subject']:<13} {r['family']:<8} M={r['M']:.6f} k={r['k']:3d} 区間 {r['lo']}〜{r['hi']} {'内' if r['inside'] else '外'} r={r['r']:+.3f} 照合 {r['m_match']}")
        print("除外", out["excluded"], "対照の完全分離", sep)
        print("P9", {k: v for k, v in out["P9"].items()})
        print("P10", {k: (round(v, 6) if isinstance(v, float) else v) for k, v in out["P10"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
