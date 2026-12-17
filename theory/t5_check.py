"""第8.12節の (P11)(P12)(P13) の判定を、nichika を読まずに部品から独立に再現する(標準ライブラリのみ)。

使い方(repo根から):
    python3 theory/t5_check.py            # t5-results/parts/ の部品と THEORY-TRUST.md 第8.12節の登録ブロックから判定
    python3 theory/t5_check.py --json

当てはめ値・表・区間・判定規則の定数は THEORY-TRUST.md 第8.12節の登録ブロックの本文から読み、受理数と恒等段の照合は部品から読む。
nichika/t5.py とは別の実装(逆正規はニュートン法、Fisher の区間は対数の式、二項の上側確率は和の補数)で計算する。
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
    h = text.index("### 8.12 登録ブロック")
    s = text.index("```text\n", h) + len("```text\n")
    body = text[s:text.index("\n```", s) + 1]
    num = lambda pat: float(re.search(pat, body).group(1))  # noqa: E731
    reg = {"a0": num(r"a0=([-+0-9.]+)"), "c": num(r"c_both3x=([-+0-9.]+)"), "b": num(r" b=([0-9.]+)"),
           "rho": num(r"rho=([-+0-9.]+)"), "z975": num(r"([0-9.]+)/sqrt\(n - 3\)"),
           "p12_min": int(re.search(r"3帯のうち(\d+)帯以上が区間内", body).group(1)),
           "p13_null": num(r"帰無率([0-9.]+)"), "p13_alpha": num(r"P\(X >= 観測値\) < ([0-9.]+)"), "body": body}
    reg["pairs"] = []
    for m in re.finditer(r"^  (K\d+)\s+(\S+)\s+(\S+)\s+([0-9.]+)\s+(\S+)\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s+(\d+)\s+(\d+)〜(\d+)\s+(\d+)〜(\d+)$", body, re.M):
        reg["pairs"].append({"point": m.group(1), "subject": m.group(2), "family": m.group(3), "M": float(m.group(4)),
                             "rung": m.group(5), "lam": float(m.group(6)), "M_kappa": float(m.group(7))})
    v = re.search(r"対象2\(\(V4\)\): (\S+)\(族 (\S+)、M = ([0-9.]+)\)", body)
    vi = re.search(r"下限 (\d+)、上限 (\d+)", body)
    reg["v4"] = {"subject": v.group(1), "family": v.group(2), "M": float(v.group(3)), "lo": int(vi.group(1)), "hi": int(vi.group(2))}
    reg["far"] = [{"point": m.group(1), "subject": m.group(2), "family": m.group(3), "M": float(m.group(4)),
                   "lo": int(m.group(5)), "hi": int(m.group(6))}
                  for m in re.finditer(r"^  (F\d+)\s+(\S+)\s+(\S+)\s+([0-9.]+)\s+[0-9.]+\s+[-+0-9.]+\s+\d+\s+(\d+)〜(\d+)$", body, re.M)]
    return reg


def norm_cdf(z):
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def norm_inv(p):
    z = 0.0
    for _ in range(100):
        step = (norm_cdf(z) - p) / (math.exp(-0.5 * z * z) / math.sqrt(2 * math.pi))
        z -= max(-2.0, min(2.0, step))
        if abs(step) < 1e-14:
            break
    return z


def zhat(reg, M, family):
    return reg["a0"] + (reg["c"] if family == "both3x" else 0.0) + reg["b"] * (TAU - M)


def resid(reg, k, M, family):
    kk = 0.5 if k == 0 else (N - 0.5 if k == N else k)
    return norm_inv(kk / N) - zhat(reg, M, family)


def corr(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sxx * syy)


def fisher(rho, n, z):
    at = 0.5 * math.log((1 + rho) / (1 - rho))
    h = z / math.sqrt(n - 3)
    f = lambda u: (math.exp(2 * u) - 1) / (math.exp(2 * u) + 1)  # noqa: E731
    return f(at - h), f(at + h)


def binom_upper(x, n, p):
    below = sum(math.factorial(n) // (math.factorial(i) * math.factorial(n - i)) * p ** i * (1 - p) ** (n - i) for i in range(x))
    return 1.0 - below


def load(parts_dir, key):
    return json.load(open(os.path.join(parts_dir, key + ".json"), encoding="utf-8"))


def main(argv):
    reg = registration()
    parts_dir = os.path.join(ROOT, "t5-results", "parts")
    excluded = []
    # P11
    xs, ys, pair_rows = [], [], []
    for r in reg["pairs"]:
        p = load(parts_dir, r["point"])
        mc = p["m_check"]
        ok = (mc["identity_cons_max"] is not None and round(mc["identity_cons_max"], 6) == round(r["M"], 6)
              and mc.get("kappa_cons_max") is not None and round(mc["kappa_cons_max"], 6) == round(r["M_kappa"], 6))
        kp, kk = p["plain_summary"]["accepted"], p["kappa_summary"]["accepted"]
        rp, rk = resid(reg, kp, r["M"], r["family"]), resid(reg, kk, r["M_kappa"], r["family"])
        pair_rows.append({**r, "k_plain": kp, "k_kappa": kk, "r_plain": rp, "r_kappa": rk, "m_match": ok})
        if ok:
            xs.append(rp)
            ys.append(rk)
        else:
            excluded.append(r["point"])
    n11 = len(xs)
    rho_hat = corr(xs, ys) if n11 >= 4 else None
    lo, hi = fisher(reg["rho"], n11, reg["z975"]) if n11 >= 4 else (None, None)
    p11 = None if rho_hat is None else ("支持" if lo <= rho_hat <= hi else "不支持")
    # P12
    v = load(parts_dir, "V4")
    vm = v["m_check"]["identity_cons_max"]
    v_ok = vm is not None and round(vm, 6) == round(reg["v4"]["M"], 6)
    acc = [b["summary"]["accepted"] for b in v["bands"]]
    inside = sum(reg["v4"]["lo"] <= a <= reg["v4"]["hi"] for a in acc)
    p12 = ("支持" if inside >= reg["p12_min"] else "不支持") if v_ok else None
    if not v_ok:
        excluded.append("V4")
    # P13
    far_rows, misses = [], []
    for r in reg["far"]:
        p = load(parts_dir, r["point"])
        mi = p["m_check"]["identity_cons_max"]
        ok = mi is not None and round(mi, 6) == round(r["M"], 6)
        k = p["plain_summary"]["accepted"]
        ins = r["lo"] <= k <= r["hi"]
        far_rows.append({**r, "k": k, "inside": ins, "m_match": ok})
        if not ok:
            excluded.append(r["point"])
        elif not ins:
            misses.append(r["point"])
    n13 = sum(1 for r in far_rows if r["m_match"])
    pv = binom_upper(len(misses), n13, reg["p13_null"]) if n13 else None
    p13 = None if pv is None else ("不支持" if pv < reg["p13_alpha"] else "支持")
    ctrl = {k: load(parts_dir, k)["summary"] for k in ("control_pos", "control_neg")}
    sep = ctrl["control_pos"]["accepted"] == ctrl["control_pos"]["n"] and ctrl["control_neg"]["accepted"] == 0
    out = {"excluded": excluded, "controls_separate": sep,
           "P11": {"n": n11, "rho_hat": rho_hat, "interval": [lo, hi], "verdict": p11 if sep else None},
           "P12": {"accepted": acc, "interval": [reg["v4"]["lo"], reg["v4"]["hi"]], "n_inside": inside, "verdict": p12 if sep else None},
           "P13": {"n": n13, "misses": misses, "n_misses": len(misses), "p_one_sided": pv, "verdict": p13 if sep else None},
           "pairs": pair_rows, "far": far_rows}
    if "--json" in argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        for r in pair_rows:
            print(f"  {r['point']:<4}{r['subject']:<13} k {r['k_plain']:3d}/{r['k_kappa']:3d} r {r['r_plain']:+.3f}/{r['r_kappa']:+.3f} 照合 {r['m_match']}")
        for r in far_rows:
            print(f"  {r['point']:<4}{r['subject']:<18} k {r['k']:3d} 区間 {r['lo']}〜{r['hi']} {'内' if r['inside'] else '外'} 照合 {r['m_match']}")
        print("除外", excluded, "対照の完全分離", sep)
        for key in ("P11", "P12", "P13"):
            print(key, out[key])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
