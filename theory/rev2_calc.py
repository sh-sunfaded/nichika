"""修正(rev2)設計骨子(REV2-DESIGN.md)の試算を再現する解析スクリプト。決定65((rho) を +0.8494 へ改訂)。

標準ライブラリのみ。新規測定・学習・ランナーの実行はしない。ファイルは書かない(標準出力だけ)。
読むのは既存の正本(JSON)だけ:
- theory/rev_calc.py が読む85腕(既存12腕・残差表の41点・V2/V4 の再測定6帯・(kappa) 付き28腕)
- rev1-results/rev1-report.json(rev1 の32被験体の (kappa) なしの受理数)
- t5-results/t5-report.json((kappa) ペア20組の両腕、(V4) の3帯、遠方増点8点)
rev1 の当てはめ値(THEORY-TRUST.md 第8.10節・第10.2節)と rev_calc.py の関数はそのまま使い、書き換えない。

使い方: python3 theory/rev2_calc.py [--json] [--quick]
  --quick は1点抜きの当て直し(CV+ の半幅)を省く。
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rev_calc as rc  # noqa: E402
import trust_flow as tf  # noqa: E402

ROOT = tf.ROOT
TAU = rc.TAU
R = rc.R
RHO_T5 = 0.8494182544320303  # t5-results/t5-report.json の judgement.P11.rho_hat
RHO_REV2 = 0.8494            # 決定65の登録値(小数4桁)
REV1 = {"a0": -0.2522226631367379, "c": 0.43756334466462454, "b": 39.91547394140413,
        "sigma": 0.32, "rho": 0.6, "q": 0.8050119354175371}
SIG_GRID = [0.20 + 0.005 * i for i in range(61)]          # 0.200〜0.500
SIG_GRID_LOSO = [0.20 + 0.01 * i for i in range(31)]      # 0.20〜0.50
RHO_PROFILE = [0.30 + 0.01 * i for i in range(66)]        # 0.30〜0.95
FAM = lambda a: [1.0, 1.0 if a["family"] == "both3x" else 0.0, a["x"]]  # noqa: E731


def _load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------- 当てはめ((rho) を固定して (sigma) を格子で最尤)
def fit_fixed_rho(groups, rho, sig_grid=SIG_GRID):
    best = None
    for sg in sig_grid:
        ll, beta, cov = rc._gls_fit(groups, sg, rho, FAM)
        if best is None or ll > best["ll"]:
            best = {"ll": ll, "beta": beta, "cov": cov, "sigma": sg, "rho": rho}
    a, c, b = best["beta"]
    best.update({"a0": a, "c": c, "b": b, "s": 1.0 / b, "beta_loc": -a / b,
                 "c_se": math.sqrt(best["cov"][1][1]), "b_se": math.sqrt(best["cov"][2][2])})
    best["s_ci"] = (1.0 / (b + 1.96 * best["b_se"]), 1.0 / (b - 1.96 * best["b_se"]))
    return best


def profile_rho(groups, rhos=RHO_PROFILE, sig_grid=SIG_GRID):
    rows = []
    for rho in rhos:
        f = fit_fixed_rho(groups, rho, sig_grid)
        rows.append({"rho": round(rho, 4), "ll": f["ll"], "sigma": f["sigma"]})
    top = max(rows, key=lambda r: r["ll"])
    ci = [r["rho"] for r in rows if 2 * (top["ll"] - r["ll"]) <= 3.841459]
    return {"rows": rows, "mle": top, "lr95": (min(ci), max(ci))}


def ll_at(groups, rho):
    return fit_fixed_rho(groups, rho)["ll"]


# ---------------------------------------------------------------- 1点抜き(被験体単位)と CV+ の半幅
def loso_fixed_rho(groups, rho):
    out = []
    for r in rc.plain_rows():
        rest = [g for g in groups if g["subject"] != r["subject"]]
        f = fit_fixed_rho(rest, rho, SIG_GRID_LOSO)
        zc = f["a0"] + (f["c"] if r["family"] == "both3x" else 0.0) + f["b"] * (TAU - r["M_plain"])
        out.append({"point": r["point"], "subject": r["subject"], "k": r["accepted"], "zc": zc,
                    "resid": rc.z_obs(r["accepted"], R) - zc})
    q, k, n = rc.conformal_quantile([abs(x["resid"]) for x in out])
    cov = rc.cvplus_from_loso(out)
    return {"q": q, "q_rank": [k, n], "inside": sum(1 for c in cov if c["inside"]),
            "outside": [c["point"] for c in cov if not c["inside"]]}


# ---------------------------------------------------------------- 位置曲線と区間
def zc_of(p, M, fam):
    return p["a0"] + (p["c"] if fam == "both3x" else 0.0) + p["b"] * (TAU - M)


def interval(p, M, fam):
    z = zc_of(p, M, fam)
    return math.ceil(R * tf.Phi(z - p["q"])), math.floor(R * tf.Phi(z + p["q"]))


def denom(p):
    return (1.0 / p["b"]) * p["sigma"] * math.sqrt(2.0 - 2.0 * p["rho"])


def fam_of(subject):
    return subject.split("_")[0]


# ---------------------------------------------------------------- 後ろ向きの照合(報告専用)
def rev1_points():
    rep = _load("rev1-results/rev1-report.json")["subjects"]
    return [{"subject": k, "family": v["family"], "M": v["M_plain"], "k": v["plain"]["accepted"]} for k, v in rep.items()]


def t5_pairs():
    rep = _load("t5-results/t5-report.json")["pairs"]
    out = []
    for pt, v in rep.items():
        out.append({"point": pt, "subject": v["subject"], "family": v["family"], "M": v["M_plain"],
                    "Mk": v["kappa"]["M_kappa"], "k": v["plain"]["accepted"], "kk": v["with_kappa"]["accepted"]})
    return out


def t5_v4_far():
    rep = _load("t5-results/t5-report.json")
    v4 = [{"subject": rep["v4"]["subject"], "family": "both3x", "M": rep["v4"]["M_plain"], "k": b["summary"]["accepted"]}
          for b in rep["v4"]["bands"]]
    far = [{"point": k, "subject": v["subject"], "family": v["family"], "M": v["M_plain"], "k": v["plain"]["accepted"]}
           for k, v in rep["far"].items()]
    return v4, far


def coverage(p, pts):
    res = []
    for x in pts:
        lo, hi = interval(p, x["M"], x["family"])
        res.append(lo <= x["k"] <= hi)
    return sum(res), len(res)


def sign_table(p, unsat=(0.05, 0.95)):
    """(kappa) の対について (D) と飽和を計算し、(D)>=2・両腕非飽和の組で、予言の符号(M が上がれば受理数が下がる)と
    観測の符号が合うかを数える。過去26組((T2)(T3)(T4))と (T5) の20組。後ろ向きで、判定ではない。"""
    rows = []
    for r in rc.kappa_arms():
        if r["batch"] == "T1":
            continue
        rows.append({"batch": r["batch"], "subject": r["subject"], "family": r["family"], "M": r["M_plain"], "Mk": r["M"],
                     "k": r["k_plain"], "kk": r["k"]})
    for r in t5_pairs():
        rows.append({"batch": "T5", "subject": r["subject"], "family": r["family"], "M": r["M"], "Mk": r["Mk"],
                     "k": r["k"], "kk": r["kk"]})
    den = denom(p)
    out = {}
    for x in rows:
        d = abs(x["Mk"] - x["M"]) / den
        l0, l1 = tf.Phi(zc_of(p, x["M"], x["family"])), tf.Phi(zc_of(p, x["Mk"], x["family"]))
        ok = unsat[0] <= l0 <= unsat[1] and unsat[0] <= l1 <= unsat[1]
        pred = -1 if x["Mk"] > x["M"] else 1
        obs = (x["kk"] > x["k"]) - (x["kk"] < x["k"])
        grp = "past26" if x["batch"] != "T5" else "T5"
        o = out.setdefault(grp, {"n": 0, "D2_unsat": 0, "match": 0, "D_min": None, "D_max": None})
        o["n"] += 1
        o["D_min"] = d if o["D_min"] is None else min(o["D_min"], d)
        o["D_max"] = d if o["D_max"] is None else max(o["D_max"], d)
        if d >= 2 and ok:
            o["D2_unsat"] += 1
            o["match"] += 1 if obs == pred else 0
    return out


# ---------------------------------------------------------------- 減衰の見積もり(残差の相関と模型の (rho))
def attenuation(sigma):
    """(T5) の20組で、残差の分散 = sigma^2 + 二項の分散 として、残差の相関 rho^ に対応する模型の (rho) を見積もる。"""
    pr = t5_pairs()
    bv0 = sum(rc.binom_var_z(x["k"], R) for x in pr) / len(pr)
    bv1 = sum(rc.binom_var_z(x["kk"], R) for x in pr) / len(pr)
    factor = math.sqrt((sigma ** 2 + bv0) * (sigma ** 2 + bv1)) / sigma ** 2
    return {"mean_binom_var_plain": bv0, "mean_binom_var_kappa": bv1, "factor": factor, "rho_latent": RHO_T5 * factor}


def expected_resid_corr(rho, sigma):
    pr = t5_pairs()
    bv0 = sum(rc.binom_var_z(x["k"], R) for x in pr) / len(pr)
    bv1 = sum(rc.binom_var_z(x["kk"], R) for x in pr) / len(pr)
    return rho * sigma ** 2 / math.sqrt((sigma ** 2 + bv0) * (sigma ** 2 + bv1))


# ---------------------------------------------------------------- (T5) と rev1 の実測を加えた拡張データ(参考の全再当てはめ)
def extended_arms():
    arms = rc.all_arms()
    for x in rev1_points():
        arms.append({"subject": x["subject"], "family": x["family"], "arm": "plain", "M": x["M"], "k": x["k"], "n": R, "batch": "rev1"})
    for x in t5_pairs():
        arms.append({"subject": x["subject"], "family": x["family"], "arm": "plain", "M": x["M"], "k": x["k"], "n": R, "batch": "T5"})
        arms.append({"subject": x["subject"], "family": x["family"], "arm": "kappa", "M": x["Mk"], "k": x["kk"], "n": R, "batch": "T5"})
    v4, far = t5_v4_far()
    for x in v4:
        arms.append({"subject": x["subject"], "family": "both3x", "arm": "plain", "M": x["M"], "k": x["k"], "n": R, "batch": "T5v4"})
    for x in far:
        arms.append({"subject": x["subject"], "family": x["family"], "arm": "plain", "M": x["M"], "k": x["k"], "n": R, "batch": "T5far"})
    return arms


def fisher(rho, n):
    h = 1.959963984540054 / math.sqrt(n - 3)
    return math.tanh(math.atanh(rho) - h), math.tanh(math.atanh(rho) + h)


def remaining_pairs():
    """rev1 の32被験体のうち (T5) で (kappa) ペアに使わなかった12被験体(段の選び方は t5.pair_stage と同じ規則)。
    nichika パッケージを読むので nichika-scorer(またはその置き換え)が要る。読めなければ None。"""
    try:
        sys.path.insert(0, ROOT)
        from nichika import t5  # noqa: E402
    except Exception as e:  # pragma: no cover
        return {"error": f"{type(e).__name__}: {e}"}
    used = {x["subject"] for x in t5_pairs()}
    out = []
    for c in t5.pair_candidates():
        if c["subject"] in used or not c["stage"]:
            continue
        out.append({"subject": c["subject"], "family": c["family"], "M": c["M_plain"], "Mk": c["stage"]["M_kappa"],
                    "rung": c["stage"]["rung"], "lam": c["stage"]["lam"], "D_rev1": c["stage"]["D"]})
    return out


# ---------------------------------------------------------------- 主処理
def main(argv):
    quick = "--quick" in argv
    out = {"rho_t5": RHO_T5, "rho_rev2": RHO_REV2, "rev1": REV1}
    groups = rc.build_groups(rc.all_arms())
    out["n_groups"], out["n_arms"] = len(groups), sum(len(g["arms"]) for g in groups)

    # 1. rev1 の85腕での (rho) のプロファイル尤度
    prof = profile_rho(groups)
    out["profile_85"] = {"mle": prof["mle"], "lr95": prof["lr95"],
                         "ll_rho06": ll_at(groups, 0.6), "ll_rho_rev2": ll_at(groups, RHO_REV2),
                         "rows": [r for r in prof["rows"] if abs((r["rho"] * 100) % 5) < 1e-6 or abs(r["rho"] - 0.85) < 1e-9]}

    # 2. 案: (rho) だけ差し替え(R1)、(rho) 固定で再当てはめ(R2)
    f2 = fit_fixed_rho(groups, RHO_REV2)
    out["R2_fit"] = {k: f2[k] for k in ("ll", "sigma", "rho", "a0", "c", "b", "s", "beta_loc", "c_se", "b_se", "s_ci")}
    f06 = fit_fixed_rho(groups, 0.6)
    out["R0_refit_check"] = {k: f06[k] for k in ("ll", "sigma", "a0", "c", "b", "s")}
    if not quick:
        out["R2_loso"] = loso_fixed_rho(groups, RHO_REV2)
        q2 = out["R2_loso"]["q"]
    else:
        q2 = REV1["q"]
    params = {
        "R0_rev1": dict(REV1),
        "R1_rho_only": dict(REV1, rho=RHO_REV2),
        "R2_refit_fixed_rho": {"a0": f2["a0"], "c": f2["c"], "b": f2["b"], "sigma": f2["sigma"], "rho": RHO_REV2, "q": q2},
    }

    # 3. 拡張データ(rev1 32点、(T5) 40腕・(V4) 3帯・遠方8点を加える)での参考の再当てはめ
    eg = rc.build_groups(extended_arms())
    out["ext_n_groups"], out["ext_n_arms"] = len(eg), sum(len(g["arms"]) for g in eg)
    eprof = profile_rho(eg, rhos=[0.50 + 0.01 * i for i in range(46)])
    out["profile_ext"] = {"mle": eprof["mle"], "lr95": eprof["lr95"]}
    f3 = fit_fixed_rho(eg, RHO_REV2)
    out["R3_fit_ext_fixed_rho"] = {k: f3[k] for k in ("ll", "sigma", "a0", "c", "b", "s", "beta_loc", "c_se", "s_ci")}
    params["R3_ext_fixed_rho_q_rev1"] = {"a0": f3["a0"], "c": f3["c"], "b": f3["b"], "sigma": f3["sigma"], "rho": RHO_REV2, "q": REV1["q"]}

    # 4. 各案の分母・符号の規則・区間の後ろ向き照合
    rv1 = rev1_points()
    v4, far = t5_v4_far()
    pr = t5_pairs()
    pr_plain = [{"family": x["family"], "M": x["M"], "k": x["k"]} for x in pr]
    pr_kap = [{"family": x["family"], "M": x["Mk"], "k": x["kk"]} for x in pr]
    tab = {}
    for name, p in params.items():
        tab[name] = {"denom": denom(p), "sign": sign_table(p), "cov_rev1_32": coverage(p, rv1), "cov_v4": coverage(p, v4),
                     "cov_far8": coverage(p, far), "cov_t5_plain20": coverage(p, pr_plain), "cov_t5_kappa20": coverage(p, pr_kap),
                     "v4_interval": interval(p, v4[0]["M"], "both3x")}
    out["by_params"] = tab

    # 5. 減衰と (P11) 形の区間
    out["attenuation_sigma032"] = attenuation(0.32)
    out["attenuation_sigma_R2"] = attenuation(f2["sigma"])
    out["expected_resid_corr"] = {"rho06_sig032": expected_resid_corr(0.6, 0.32),
                                  "rho_rev2_sigR2": expected_resid_corr(RHO_REV2, f2["sigma"])}
    out["fisher"] = {f"n{n}": fisher(RHO_REV2, n) for n in (12, 19, 20, 32)}
    out["t5_family_resid_corr"] = {"both3x_11": 0.623, "width2x_9": 0.911, "note": "REPORT-T5.md の報告値(判定外)"}

    # 6. (T6) 候補: rev1 の残り12被験体
    rem = remaining_pairs()
    if isinstance(rem, list):
        for x in rem:
            for name in ("R1_rho_only", "R2_refit_fixed_rho"):
                p = params[name]
                x["D_" + name] = abs(x["Mk"] - x["M"]) / denom(p)
                x["int_plain_" + name] = interval(p, x["M"], x["family"])
                x["int_kappa_" + name] = interval(p, x["Mk"], x["family"])
    out["remaining12"] = rem
    return out


def _print(o):
    print("rev2 試算(theory/rev2_calc.py)")
    print(f"  85腕・群={o['n_groups']} 腕={o['n_arms']}")
    p = o["profile_85"]
    print(f"  (rho) のプロファイル(85腕): 最尤 rho={p['mle']['rho']:+.2f} sigma={p['mle']['sigma']:.3f} ll={p['mle']['ll']:.3f}"
          f"  尤度比95% [{p['lr95'][0]:+.2f}, {p['lr95'][1]:+.2f}]  ll(0.6)={p['ll_rho06']:.3f} ll(0.8494)={p['ll_rho_rev2']:.3f}")
    for r in p["rows"]:
        print(f"    rho={r['rho']:+.2f} sigma={r['sigma']:.3f} ll={r['ll']:.3f}")
    f = o["R2_fit"]
    print(f"  R2 (rho=0.8494 固定、85腕): sigma={f['sigma']:.3f} a0={f['a0']:+.7f} c={f['c']:+.7f}±{f['c_se']:.3f} b={f['b']:.6f}"
          f" s={f['s']:.7f} [{f['s_ci'][0]:.5f},{f['s_ci'][1]:.5f}] beta={f['beta_loc']:+.7f} ll={f['ll']:.3f}")
    c = o["R0_refit_check"]
    print(f"  照合 (rho=0.6 固定、85腕): sigma={c['sigma']:.3f} a0={c['a0']:+.7f} c={c['c']:+.7f} b={c['b']:.6f} ll={c['ll']:.3f}")
    if "R2_loso" in o:
        lo = o["R2_loso"]
        print(f"  R2 の CV+: q={lo['q']:.7f} (順位 {lo['q_rank']}) 1点抜きの被覆 {lo['inside']}/41 外: {lo['outside']}")
    print(f"  拡張データ: 群={o['ext_n_groups']} 腕={o['ext_n_arms']}  (rho) 最尤 {o['profile_ext']['mle']['rho']:+.2f}"
          f" (sigma {o['profile_ext']['mle']['sigma']:.3f}) 尤度比95% [{o['profile_ext']['lr95'][0]:+.2f}, {o['profile_ext']['lr95'][1]:+.2f}]")
    f = o["R3_fit_ext_fixed_rho"]
    print(f"  R3 (拡張、rho=0.8494 固定): sigma={f['sigma']:.3f} a0={f['a0']:+.7f} c={f['c']:+.7f}±{f['c_se']:.3f} b={f['b']:.6f} s={f['s']:.7f} ll={f['ll']:.3f}")
    print("  案ごとの照合(後ろ向き、報告専用):")
    for name, t in o["by_params"].items():
        s = t["sign"]
        print(f"    {name:26s} 分母={t['denom']:.5f}  過去26組 D>=2非飽和 {s['past26']['D2_unsat']}(符号一致 {s['past26']['match']})"
              f" D {s['past26']['D_min']:.2f}〜{s['past26']['D_max']:.2f} | T5 20組 {s['T5']['D2_unsat']}(一致 {s['T5']['match']})"
              f" D {s['T5']['D_min']:.2f}〜{s['T5']['D_max']:.2f}")
        print(f"      区間の被覆: rev1 32点 {t['cov_rev1_32']}  T5なし20 {t['cov_t5_plain20']}  T5付き20 {t['cov_t5_kappa20']}"
              f"  V4 {t['cov_v4']} 区間{t['v4_interval']}  遠方8 {t['cov_far8']}")
    a = o["attenuation_sigma032"]
    print(f"  減衰(sigma 0.32): 二項分散 なし {a['mean_binom_var_plain']:.5f} 付き {a['mean_binom_var_kappa']:.5f} 係数 {a['factor']:.4f}"
          f" → 模型の rho の目安 {a['rho_latent']:+.4f}")
    a = o["attenuation_sigma_R2"]
    print(f"  減衰(sigma R2): 係数 {a['factor']:.4f} → {a['rho_latent']:+.4f}")
    e = o["expected_resid_corr"]
    print(f"  残差の相関の期待値: rho0.6/sigma0.32 → {e['rho06_sig032']:+.4f}; rho0.8494/sigmaR2 → {e['rho_rev2_sigR2']:+.4f}")
    for k, v in o["fisher"].items():
        print(f"  Fisher 95% (rho=0.8494, {k}): [{v[0]:+.4f}, {v[1]:+.4f}]")
    rem = o["remaining12"]
    if isinstance(rem, list):
        print("  (T6) 候補: rev1 の残り12被験体((T5) と同じ段の選び方)")
        for x in rem:
            print(f"    {x['subject']:12s} M={x['M']:.6f} 段={x['rung']}/{x['lam']:.2f} Mk={x['Mk']:.6f} D(rev1)={x['D_rev1']:.3f}"
                  f" D(R1)={x['D_R1_rho_only']:.3f} D(R2)={x['D_R2_refit_fixed_rho']:.3f}"
                  f" 区間R2 なし{x['int_plain_R2_refit_fixed_rho']} 付き{x['int_kappa_R2_refit_fixed_rho']}")
    else:
        print(f"  (T6) 候補: 読めず {rem}")


if __name__ == "__main__":
    res = main(sys.argv[1:])
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1, default=lambda x: list(x) if isinstance(x, tuple) else str(x)))
    else:
        _print(res)
