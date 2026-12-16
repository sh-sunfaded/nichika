"""修正設計骨子(REV-DESIGN.md)の数値を再現する解析スクリプト。

標準ライブラリのみ。新規測定・学習・ランナーの実行はしない。読むのは既存の正本(JSON)だけ:
- trust_flow.existing_arms() の12腕(m2-results/m2-report.json, m2r-results/m2r2-report.json)
- t4-results/t4-report.json の residuals.rows(残差表の正本、41点+再測定6帯)
- t1/t2/t3/t4 の報告 JSON の with_kappa.accepted と M_kappa((kappa) 付きの腕、28腕)
位置曲線の式と当てはめ値は theory/trust_flow.py のものを使う(当てはめ値は書き換えない)。

使い方: python3 theory/rev_calc.py [--json] [--quick]
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trust_flow as tf  # noqa: E402

ROOT = tf.ROOT
TAU = tf.TAU
R = tf.N_PROPOSALS
FROZEN = {"beta": 0.0014061540946419923, "s": 0.01723761732799208, "sigma": 0.27626201378584914, "rho": -0.07527067056546427}
FAM_OF_ORIG = {"width2x": "width2x", "both2x": "both2x", "width3x": "width3x", "both3x": "both3x",
               "both2x_s10800": "both2x", "both2x_s11400": "both2x"}


def _load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------- データ
def plain_rows():
    """残差表の正本41点(再測定の6帯は除く)。"""
    rows = _load("t4-results/t4-report.json")["residuals"]["rows"]
    return [r for r in rows if r["batch"] != "V2V4再測定"]


def remeasure_rows():
    rows = _load("t4-results/t4-report.json")["residuals"]["rows"]
    return [r for r in rows if r["batch"] == "V2V4再測定"]


def kappa_arms():
    """(kappa) 付きの腕(T1 2腕、T2 5腕、T3 13腕、T4 8腕)。"""
    out = []
    t1 = _load("t1-results/t1-report.json")["subjects"]
    for key in ("width2x_s21600", "width2x_s19200"):
        s = t1[key]
        out.append({"subject": key, "family": "width2x", "batch": "T1", "M": s["kappa"]["recovered_cons"],
                    "M_plain": s["identity"]["identity_cons_max"], "k": s["with_kappa"]["accepted"], "n": s["with_kappa"]["n"],
                    "k_plain": s["plain"]["accepted"], "diff": s["difference"]})
    for rep, batch in (("t2-results/t2-report.json", "T2"), ("t3-results/t3-report.json", "T3")):
        for key, s in _load(rep)["subjects"].items():
            sel = s["selection"]
            fam = "width2x" if key == "width2x" else "both3x"
            out.append({"subject": key, "family": fam, "batch": batch, "M": sel["M_kappa"], "M_plain": sel["M_plain"],
                        "k": s["with_kappa"]["accepted"], "n": s["with_kappa"]["n"], "k_plain": s["plain"]["accepted"],
                        "D_reg": sel["D"], "sign_pred": sel["sign_pred"], "diff": s["difference"]})
    t4 = _load("t4-results/t4-report.json")["increments"]
    for w in ("W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8"):
        s = t4[w]
        sel = s["selection"]
        out.append({"subject": sel["subject"], "family": sel["family"], "batch": "T4", "M": sel["p7"]["M_kappa"],
                    "M_plain": sel["M_plain"], "k": s["with_kappa"]["accepted"], "n": s["with_kappa"]["n"],
                    "k_plain": s["plain"]["accepted"], "D_reg": sel["p7"]["D"], "sign_pred": sel["p7"]["sign_pred"], "diff": s["difference"]})
    return out


def all_arms(include_remeasure=True):
    """全ての腕を被験体単位で束ねる。arm in {plain, kappa}。同じ被験体の同じ腕(学習し直しの再測定)は同じ余剰を共有する。"""
    arms = []
    for r in tf.existing_arms():
        arms.append({"subject": r["point"], "family": FAM_OF_ORIG[r["point"]], "arm": r["arm"], "M": r["M"], "k": r["k"], "n": r["n"], "batch": "fit12"})
    for r in plain_rows():
        arms.append({"subject": r["subject"], "family": r["family"], "arm": "plain", "M": r["M_plain"], "k": r["accepted"], "n": r["n"], "batch": r["task"]})
    if include_remeasure:
        for r in remeasure_rows():
            arms.append({"subject": r["subject"], "family": r["family"], "arm": "plain", "M": r["M_plain"], "k": r["accepted"], "n": r["n"], "batch": "T4re"})
    for r in kappa_arms():
        arms.append({"subject": r["subject"], "family": r["family"], "arm": "kappa", "M": r["M"], "k": r["k"], "n": r["n"], "batch": r["batch"]})
    return arms


# ---------------------------------------------------------------- 基本量
def z_obs(k, n):
    p = k / n
    return tf.Phi_inv(p)


def binom_var_z(k, n):
    p = k / n
    z = tf.Phi_inv(p)
    return p * (1 - p) / (n * tf.phi(z) ** 2)


def u_frozen(k, n, M):
    return z_obs(k, n) - (TAU - FROZEN["beta"] - M) / FROZEN["s"]


def mean_sd(xs):
    n = len(xs)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else float("nan")
    return m, sd


def chi2_sf(x, k):
    """カイ二乗の上側確率(自由度 k)。正則化不完全ガンマ(級数と連分数)。"""
    a = k / 2.0
    xx = x / 2.0
    if xx <= 0:
        return 1.0
    if xx < a + 1:
        s = term = 1.0 / a
        ap = a
        for _ in range(1000):
            ap += 1
            term *= xx / ap
            s += term
            if abs(term) < abs(s) * 1e-15:
                break
        return 1.0 - s * math.exp(-xx + a * math.log(xx) - math.lgamma(a))
    b = xx + 1 - a
    c = 1e300
    d = 1 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        de = d * c
        h *= de
        if abs(de - 1) < 1e-15:
            break
    return math.exp(-xx + a * math.log(xx) - math.lgamma(a)) * h


def binom_cdf(x, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, x + 1))


def check_section3():
    """指示書第3節の数値を正本から再計算する。"""
    rows = plain_rows()
    us = [r["u_g"] for r in rows]
    fam = lambda r: r["family"] == "both3x"  # noqa: E731
    out = {}

    def agg(name, sel):
        xs = [r["u_g"] for r in rows if sel(r)]
        m, sd = mean_sd(xs)
        p = chi2_sf((len(xs) - 1) * sd * sd / FROZEN["sigma"] ** 2, len(xs) - 1)
        out[name] = {"n": len(xs), "mean": m, "sd": sd, "p": p}

    agg("all41", lambda r: True)
    agg("both3x24", fam)
    agg("other17", lambda r: not fam(r))
    agg("inc20", lambda r: r["task"] == "T4")
    agg("inc20_both3x", lambda r: r["task"] == "T4" and fam(r))
    agg("inc20_other", lambda r: r["task"] == "T4" and not fam(r))
    agg("existing21", lambda r: r["task"] != "T4")
    agg("T2_both3x", lambda r: r["task"] == "T2" and fam(r))
    agg("T3", lambda r: r["task"] == "T3")
    v = {r["point"]: r for r in rows}
    out["V2"] = {"u": v["V2"]["u_g"], "ratio_sigma": v["V2"]["u_g"] / FROZEN["sigma"]}
    out["V4"] = {"u": v["V4"]["u_g"], "ratio_sigma": v["V4"]["u_g"] / FROZEN["sigma"]}
    out["coverage21_p"] = binom_cdf(19, 21, 0.95)
    out["band_0441"] = 1.959964 * out["all41"]["sd"]
    out["V2_in_sd0441"] = v["V2"]["u_g"] / out["all41"]["sd"]
    out["V4_in_sd0441"] = v["V4"]["u_g"] / out["all41"]["sd"]
    b, o = out["both3x24"], out["other17"]
    out["family_gap"] = {"diff": b["mean"] - o["mean"], "se": math.sqrt(b["sd"] ** 2 / b["n"] + o["sd"] ** 2 / o["n"])}
    # 位置との相関: u を x = tau - M に回帰
    xs = [TAU - r["M_plain"] for r in rows]
    mx = sum(xs) / len(xs)
    mu = sum(us) / len(us)
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (u - mu) for x, u in zip(xs, us))
    slope = sxy / sxx
    resid = [u - mu - slope * (x - mx) for x, u in zip(xs, us)]
    se = math.sqrt(sum(e * e for e in resid) / (len(xs) - 2) / sxx)
    out["u_vs_x"] = {"slope": slope, "se": se, "t": slope / se}
    # 再現性の確認(正本の u_g と本スクリプトの再計算)
    out["u_recompute_maxdiff"] = max(abs(u_frozen(r["accepted"], r["n"], r["M_plain"]) - r["u_g"]) for r in rows)
    return out


# ---------------------------------------------------------------- (kappa) の差の大きさ
def kappa_effect_table():
    """登録済み26点(+T1 の報告専用2点)の符号と大きさ。z 尺度の観測差と位置の項。"""
    out = []
    for r in kappa_arms():
        zp, zk = z_obs(r["k_plain"], R), z_obs(r["k"], R)
        loc = (r["M_plain"] - r["M"]) / FROZEN["s"]  # z 尺度の位置の項
        out.append({"subject": r["subject"], "batch": r["batch"], "family": r["family"], "dz_obs": zk - zp, "dz_loc": loc,
                    "ratio": (zk - zp) / loc if loc != 0 else float("nan"), "dM": r["M"] - r["M_plain"],
                    "diff": r["diff"]["diff"], "u_diff": (zk - zp) - loc,
                    "bv": binom_var_z(r["k"], R) + binom_var_z(r["k_plain"], R)})
    return out


# ---------------------------------------------------------------- 線形混合模型(z 尺度、既知の二項分散)
def _gls_fit(groups, sigma, rho, design, sigma_by_group=None):
    """被験体ごとの共分散 V_j = sigma^2 * C_j + diag(bv)。(C_j: 同じ腕は1、腕違いは rho)。
    固定効果 beta を GLS で解き、プロファイル対数尤度を返す。design(arm) -> 説明変数のリスト。"""
    p = len(design(groups[0]["arms"][0]))
    XtVX = [[0.0] * p for _ in range(p)]
    XtVy = [0.0] * p
    logdet = 0.0
    cache = []
    for g in groups:
        sg = sigma if sigma_by_group is None else sigma_by_group(g)
        arms = g["arms"]
        m = len(arms)
        V = [[0.0] * m for _ in range(m)]
        for i in range(m):
            for j in range(m):
                same = arms[i]["arm"] == arms[j]["arm"]
                V[i][j] = sg * sg * (1.0 if same else rho)
            V[i][i] += arms[i]["bv"]
        Vi, ld = _inv_logdet(V)
        logdet += ld
        X = [design(a) for a in arms]
        y = [a["z"] for a in arms]
        cache.append((Vi, X, y))
        for i in range(m):
            for j in range(m):
                w = Vi[i][j]
                for r in range(p):
                    XtVy[r] += X[i][r] * w * y[j]
                    for c in range(p):
                        XtVX[r][c] += X[i][r] * w * X[j][c]
    XtVXi, _ = _inv_logdet(XtVX)
    beta = [sum(XtVXi[r][c] * XtVy[c] for c in range(p)) for r in range(p)]
    q = 0.0
    n = 0
    for Vi, X, y in cache:
        e = [y[i] - sum(X[i][r] * beta[r] for r in range(p)) for i in range(len(y))]
        n += len(y)
        q += sum(e[i] * Vi[i][j] * e[j] for i in range(len(y)) for j in range(len(y)))
    ll = -0.5 * (logdet + q + n * math.log(2 * math.pi))
    return ll, beta, XtVXi


def _inv_logdet(A):
    n = len(A)
    M = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(A)]
    ld = 0.0
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        if piv != c:
            M[c], M[piv] = M[piv], M[c]
        d = M[c][c]
        ld += math.log(abs(d))
        inv = 1.0 / d
        M[c] = [v * inv for v in M[c]]
        for r in range(n):
            if r != c and M[r][c] != 0.0:
                f = M[r][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [row[n:] for row in M], ld


def build_groups(arms):
    by = {}
    for a in arms:
        if a["k"] in (0, a["n"]):
            continue  # 天井・床は z 尺度で扱えないので除く(trust_flow と同じ)
        a = dict(a)
        a["z"] = z_obs(a["k"], a["n"])
        a["bv"] = binom_var_z(a["k"], a["n"])
        a["x"] = TAU - a["M"]
        by.setdefault(a["subject"], {"subject": a["subject"], "family": a["family"], "arms": []})["arms"].append(a)
    return list(by.values())


def fit_lmm(groups, model="global", grid=None):
    """model: global = a + b x + u、family = a + c*[both3x] + b x + u、
    famsig = family に加えて (sigma) を both3x とそれ以外で別に持つ。(sigma, rho) は格子で最尤。"""
    if model == "global":
        design = lambda a: [1.0, a["x"]]  # noqa: E731
    else:
        design = lambda a: [1.0, 1.0 if a["family"] == "both3x" else 0.0, a["x"]]  # noqa: E731
    best = None
    sig_grid = grid or [0.20 + 0.01 * i for i in range(51)]
    rho_grid = [-0.6 + 0.1 * i for i in range(16)]
    if model == "famsig":
        for s1 in sig_grid[::2]:
            for s2 in sig_grid[::2]:
                for rho in rho_grid:
                    ll, beta, cov = _gls_fit(groups, None, rho, design, lambda g, s1=s1, s2=s2: s1 if g["family"] == "both3x" else s2)
                    if best is None or ll > best["ll"]:
                        best = {"ll": ll, "beta": beta, "cov": cov, "sigma_b3": s1, "sigma_oth": s2, "rho": rho}
    else:
        for sg in sig_grid:
            for rho in rho_grid:
                ll, beta, cov = _gls_fit(groups, sg, rho, design)
                if best is None or ll > best["ll"]:
                    best = {"ll": ll, "beta": beta, "cov": cov, "sigma": sg, "rho": rho}
    b = best["beta"][-1]
    a = best["beta"][0]
    best["s"] = 1.0 / b
    best["beta_loc"] = -a / b
    if model != "global":
        best["c_both3x"] = best["beta"][1]
        best["c_both3x_se"] = math.sqrt(best["cov"][1][1])
    best["b_se"] = math.sqrt(best["cov"][-1][-1])
    best["s_ci"] = (1.0 / (b + 1.96 * best["b_se"]), 1.0 / (b - 1.96 * best["b_se"]))
    best["model"] = model
    best["n_groups"] = len(groups)
    best["n_arms"] = sum(len(g["arms"]) for g in groups)
    return best


# ---------------------------------------------------------------- 予測分布(受理数)
def _norm_pdf(u, sd):
    return math.exp(-0.5 * (u / sd) ** 2) / (sd * math.sqrt(2 * math.pi))


def _t_pdf(u, scale, df):
    z = u / scale
    return math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / (scale * math.sqrt(df * math.pi)) * (1 + z * z / df) ** (-(df + 1) / 2)


def _binom_logpmf_table(n):
    return [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) for i in range(n + 1)]


_LC = _binom_logpmf_table(R)


def k_interval(zc, dens, half_width, ci=0.95, steps=401):
    """受理数 k の予測区間。zc: z 尺度の中心。dens(u): 余剰(+パラメータの不確かさ)の密度。"""
    pk = [0.0] * (R + 1)
    du = 2 * half_width / (steps - 1)
    for i in range(steps):
        u = -half_width + i * du
        w = dens(u) * du
        if w < 1e-14:
            continue
        p = min(max(tf.Phi(zc + u), 1e-15), 1 - 1e-15)
        lp, lq = math.log(p), math.log(1 - p)
        for k in range(R + 1):
            pk[k] += w * math.exp(_LC[k] + k * lp + (R - k) * lq)
    tot = sum(pk)
    c = 0.0
    lo = hi = None
    for k in range(R + 1):
        c += pk[k] / tot
        if lo is None and c >= (1 - ci) / 2:
            lo = k
        if hi is None and c >= 1 - (1 - ci) / 2:
            hi = k
            break
    return lo, hi


# ---------------------------------------------------------------- 裾の重い連結(t 分布)
def fit_t_resid(us, bvs, df_grid=(2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 50, 1000)):
    """u = 位置 + t(df)*scale + 二項誤差 の最尤(位置は平均で固定せず格子)。"""
    best = None
    for df in df_grid:
        for sc_i in range(5, 40):
            sc = sc_i * 0.02
            for mu_i in range(-5, 6):
                mu = mu_i * 0.04
                ll = 0.0
                for u, bv in zip(us, bvs):
                    # 畳み込み(数値積分)
                    sb = math.sqrt(bv)
                    acc = 0.0
                    for j in range(-60, 61):
                        v = j * 0.05
                        acc += _t_pdf(v, sc, df) * _norm_pdf(u - mu - v, sb) * 0.05
                    ll += math.log(max(acc, 1e-300))
                if best is None or ll > best["ll"]:
                    best = {"ll": ll, "df": df, "scale": sc, "mu": mu}
    return best


def t_quantile(df, q, scale=1.0):
    lo, hi = -50.0, 50.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        # 数値積分で CDF
        if _t_cdf(mid, df) < q:
            lo = mid
        else:
            hi = mid
    return scale * 0.5 * (lo + hi)


def _t_cdf(x, df):
    # 正則化不完全ベータで
    t = df / (df + x * x)
    ib = _betainc(df / 2, 0.5, t)
    return 1 - 0.5 * ib if x > 0 else 0.5 * ib


def _betainc(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbeta) * _betacf(a, b, x) / a
    return 1 - math.exp(lbeta) * _betacf(b, a, 1 - x) / b


def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1 + aa / c
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1 + aa / c
        de = d * c
        h *= de
        if abs(de - 1) < 1e-12:
            break
    return h


# ---------------------------------------------------------------- 適合予測
def conformal_quantile(scores, alpha=0.05):
    """分割型: ceil((n+1)(1-alpha)) 番目に小さい値。n/(n+1) < 1-alpha なら無限大。"""
    n = len(scores)
    k = math.ceil((n + 1) * (1 - alpha))
    if k > n:
        return float("inf"), k, n
    return sorted(scores)[k - 1], k, n


def min_n_for(alpha):
    n = 1
    while math.ceil((n + 1) * (1 - alpha)) > n:
        n += 1
    return n


# ---------------------------------------------------------------- 1点抜きの照合(被験体単位)
def loso_coverage(groups, model, sigma_fixed=None, dist="normal", tparams=None):
    """41点の (kappa) なしの腕について、その被験体を抜いて当て直し、95%予測区間に入るかを数える。
    model=frozen は当てはめ値を固定(現行)。"""
    rows = plain_rows()
    res = []
    for r in rows:
        subj = r["subject"]
        if model == "frozen":
            a, b = -FROZEN["beta"] / FROZEN["s"], 1 / FROZEN["s"]
            c = 0.0
            sg = FROZEN["sigma"] if sigma_fixed is None else sigma_fixed
            pv = 0.0
        else:
            rest = [g for g in groups if g["subject"] != subj]
            fit = fit_lmm(rest, model, grid=[0.20 + 0.02 * i for i in range(21)])
            beta = fit["beta"]
            x = TAU - r["M_plain"]
            is_b3 = 1.0 if r["family"] == "both3x" else 0.0
            xv = [1.0, x] if model == "global" else [1.0, is_b3, x]
            pv = sum(xv[i] * fit["cov"][i][j] * xv[j] for i in range(len(xv)) for j in range(len(xv)))
            a, b = beta[0], beta[-1]
            c = beta[1] * is_b3 if model != "global" else 0.0
            if model == "famsig":
                sg = fit["sigma_b3"] if is_b3 else fit["sigma_oth"]
            else:
                sg = fit["sigma"]
        zc = a + c + b * (TAU - r["M_plain"])
        if dist == "normal":
            tot = math.sqrt(sg * sg + pv)
            lo, hi = k_interval(zc, lambda u, t=tot: _norm_pdf(u, t), 6 * tot)
        else:
            df, sc = tparams
            lo, hi = k_interval(zc, lambda u: _t_pdf(u, sc, df), 8.0)
        res.append({"point": r["point"], "subject": subj, "k": r["accepted"], "lo": lo, "hi": hi, "inside": lo <= r["accepted"] <= hi,
                    "zc": zc, "resid": z_obs(r["accepted"], R) - zc})
    return res


def conformal_loso(groups):
    """適合予測(分割型の1点抜き)。点数 s_i = |z_obs - z_pred|、z_pred は当てはめ値を固定した位置曲線
    (案3-1)、または族の項つきで当て直した曲線(案3-2、当てはめと較正を同じ点で行う jackknife+ の近似)。"""
    rows = plain_rows()
    a0, b0 = -FROZEN["beta"] / FROZEN["s"], 1 / FROZEN["s"]
    sc_frozen = {r["point"]: abs(z_obs(r["accepted"], R) - (a0 + b0 * (TAU - r["M_plain"]))) for r in rows}
    out = {"frozen": [], "frozen_fam": []}
    for r in rows:
        others = [sc_frozen[q["point"]] for q in rows if q["subject"] != r["subject"]]
        q, k, n = conformal_quantile(others)
        zc = a0 + b0 * (TAU - r["M_plain"])
        lo = math.ceil(R * tf.Phi(zc - q))
        hi = math.floor(R * tf.Phi(zc + q))
        out["frozen"].append({"point": r["point"], "q": q, "lo": lo, "hi": hi, "inside": lo <= r["accepted"] <= hi})
    # 族別の中心(族の平均ずれを較正点から推定して差し引く)
    for r in rows:
        oth = [q for q in rows if q["subject"] != r["subject"]]
        fam_mean = {}
        for f in (True, False):
            us = [q["u_g"] for q in oth if (q["family"] == "both3x") == f]
            fam_mean[f] = sum(us) / len(us)
        sc = [abs(q["u_g"] - fam_mean[q["family"] == "both3x"]) for q in oth]
        qv, k, n = conformal_quantile(sc)
        zc = a0 + b0 * (TAU - r["M_plain"]) + fam_mean[r["family"] == "both3x"]
        lo = math.ceil(R * tf.Phi(zc - qv))
        hi = math.floor(R * tf.Phi(zc + qv))
        out["frozen_fam"].append({"point": r["point"], "q": qv, "lo": lo, "hi": hi, "inside": lo <= r["accepted"] <= hi})
    return out


def cvplus_from_loso(loso_rows, alpha=0.05):
    """1点抜きで当て直した模型の残差 |z - zc_{-i}| を較正点とする適合予測(CV+ の対称近似)。
    点 i の区間は、i を除く40点の残差の ceil(41*0.95) 番目を半幅にし、zc_{-i} のまわりに取る。"""
    out = []
    for r in loso_rows:
        sc = [abs(q["resid"]) for q in loso_rows if q["subject"] != r["subject"]]
        qv, k, n = conformal_quantile(sc, alpha)
        lo = math.ceil(R * tf.Phi(r["zc"] - qv))
        hi = math.floor(R * tf.Phi(r["zc"] + qv))
        out.append({"point": r["point"], "q": qv, "lo": lo, "hi": hi, "inside": lo <= r["k"] <= hi})
    return out


# ---------------------------------------------------------------- 決定指数の再計算
def D_under(s, sigma, rho, dM):
    return abs(dM) / (s * sigma * math.sqrt(2 - 2 * rho))


def sign_rule_recheck(params):
    out = []
    for r in kappa_arms():
        if r["batch"] == "T1":
            continue
        dM = r["M"] - r["M_plain"]
        row = {"subject": r["subject"], "batch": r["batch"], "D_reg": r["D_reg"]}
        for name, p in params.items():
            row[name] = D_under(p["s"], p["sigma"], p["rho"], dM)
        out.append(row)
    return out


def paired_diff_sd():
    """26組((P3)(P5)(P7))+T1 2組の z 尺度の幾何の項 (u_kappa - u_plain) の積率。"""
    t = kappa_effect_table()
    sel = [r for r in t if r["batch"] != "T1"]
    ud = [r["u_diff"] for r in sel]
    m, sd = mean_sd(ud)
    bv = sum(r["bv"] for r in sel) / len(sel)
    return {"n": len(ud), "mean": m, "sd": sd, "sd_minus_binom": math.sqrt(max(sd * sd - bv, 0)), "mean_binom_var": bv,
            "ratio_mean": sum(r["ratio"] for r in sel) / len(sel), "ratio_all": [round(r["ratio"], 3) for r in sel]}


def pool_predictions(fit, loso_rows, alpha=0.05):
    """t4-results/candidates.json の母集団のうち未測定の被験体について、推奨案(族の位置項つきの当て直し+CV+)の
    仮の95%区間を出す。採決後に当てはめ値を固定してから再計算する前提の仮の数値。"""
    c = _load("t4-results/candidates.json")
    done = {s["subject"] for s in c["selection"]} | {r["subject"] for r in plain_rows()}
    sc = [abs(q["resid"]) for q in loso_rows]
    qv, k, n = conformal_quantile(sc, alpha)
    a, cb, b = fit["beta"]
    out = []
    for pnt in c["pool"]:
        if pnt["subject"] in done:
            continue
        fam = "both3x" if pnt["subject"].startswith("both3x") else ("width2x" if pnt["subject"].startswith("width2x") else "other")
        zc = a + (cb if fam == "both3x" else 0.0) + b * (TAU - pnt["M_plain"])
        loc = tf.Phi(zc)
        out.append({"subject": pnt["subject"], "family": fam, "M_plain": pnt["M_plain"], "loc_rev": loc,
                    "lo": math.ceil(R * tf.Phi(zc - qv)), "hi": math.floor(R * tf.Phi(zc + qv)), "saturated": not (0.05 <= loc <= 0.95)})
    return {"q": qv, "k": k, "n": n, "rows": out}


def binom_crit(N, p0=0.05, level=0.05):
    """外れ数 X ~ Bin(N, p0) の片側検定で棄却されない最大の外れ数。"""
    for x in range(N + 1):
        if 1 - binom_cdf(x, N, p0) <= level:
            return x
    return N


# ---------------------------------------------------------------- 主処理
def main(argv):
    quick = "--quick" in argv
    out = {"section3": check_section3()}
    out["kappa_paired"] = paired_diff_sd()
    groups = build_groups(all_arms())
    groups_plain_only = build_groups([a for a in all_arms() if a["arm"] == "plain" or a["batch"] == "fit12"])
    fits = {}
    fits["refit12_global"] = fit_lmm(build_groups([a for a in all_arms() if a["batch"] == "fit12"]), "global")
    fits["all_global"] = fit_lmm(groups, "global")
    fits["all_family"] = fit_lmm(groups, "family")
    fits["all_famsig"] = fit_lmm(groups, "famsig", grid=[0.20 + 0.02 * i for i in range(21)])
    fits["plain_global"] = fit_lmm(groups_plain_only, "global")
    fits["plain_family"] = fit_lmm(groups_plain_only, "family")
    out["fits"] = {k: {kk: vv for kk, vv in v.items() if kk not in ("cov", "beta")} | {"beta": v["beta"]} for k, v in fits.items()}
    # 裾の重い連結: 41点の u_g(当てはめ値固定)に t を当てる
    rows = plain_rows()
    us = [r["u_g"] for r in rows]
    bvs = [binom_var_z(r["accepted"], R) for r in rows]
    tfit = fit_t_resid(us, bvs) if not quick else {"df": 4, "scale": 0.3, "mu": 0.04, "ll": float("nan")}
    out["t_fit"] = tfit
    nfit = None
    for sc_i in range(20, 70):
        sc = sc_i * 0.01
        for mu_i in range(-20, 21, 2):
            mu = mu_i * 0.01
            ll = sum(math.log(_norm_pdf(u - mu, math.sqrt(sc * sc + bv))) for u, bv in zip(us, bvs))
            if nfit is None or ll > nfit["ll"]:
                nfit = {"ll": ll, "sigma": sc, "mu": mu}
    out["normal_fit_u"] = nfit
    out["t_q975"] = t_quantile(tfit["df"], 0.975, tfit["scale"])
    # 帯の幅と V2・V4 の位置(z 尺度、二項とパラメータの不確かさ抜き)
    v = {r["point"]: r for r in rows}
    bands = {}
    bands["frozen"] = {"half": 1.959964 * FROZEN["sigma"], "center_shift": 0.0}
    bands["A_sd0441"] = {"half": 1.959964 * out["section3"]["all41"]["sd"], "center_shift": 0.0}
    f = fits["all_famsig"]
    bands["B_family"] = {"half_b3": 1.959964 * f["sigma_b3"], "half_oth": 1.959964 * f["sigma_oth"]}
    bands["C_t"] = {"half": out["t_q975"], "center_shift": tfit["mu"]}
    out["bands"] = bands
    # 受理数の区間(V2・V4、当てはめ値は固定、余剰の分布だけ差し替え。パラメータの不確かさは入れない)
    a0, b0 = -FROZEN["beta"] / FROZEN["s"], 1 / FROZEN["s"]
    kint = {}
    for pt in ("V2", "V4"):
        zc = a0 + b0 * (TAU - v[pt]["M_plain"])
        row = {"k_T3": v[pt]["accepted"]}
        row["frozen_sigma"] = k_interval(zc, lambda u: _norm_pdf(u, FROZEN["sigma"]), 2.0)
        row["A_sigma0441"] = k_interval(zc, lambda u: _norm_pdf(u, 0.441), 3.0)
        row["C_t"] = k_interval(zc + tfit["mu"], lambda u: _t_pdf(u, tfit["scale"], tfit["df"]), 8.0)
        row["B_famsig_frozenloc"] = k_interval(zc + out["section3"]["both3x24"]["mean"], lambda u: _norm_pdf(u, out["section3"]["both3x24"]["sd"]), 3.0)
        # 全データで当て直した族つきの曲線
        fb = fits["all_famsig"]
        zc2 = fb["beta"][0] + fb["beta"][1] + fb["beta"][2] * (TAU - v[pt]["M_plain"])
        row["B_refit_famsig"] = k_interval(zc2, lambda u: _norm_pdf(u, fb["sigma_b3"]), 3.0)
        fg = fits["all_global"]
        zc3 = fg["beta"][0] + fg["beta"][1] * (TAU - v[pt]["M_plain"])
        row["A_refit_global"] = k_interval(zc3, lambda u: _norm_pdf(u, fg["sigma"]), 3.0)
        kint[pt] = row
    out["k_intervals_V2V4"] = kint
    # 1点抜きの照合
    if not quick:
        cov = {}
        cov["frozen"] = loso_coverage(groups, "frozen")
        cov["frozen_sigma0441"] = loso_coverage(groups, "frozen", sigma_fixed=0.441)
        cov["frozen_t"] = loso_coverage(groups, "frozen", dist="t", tparams=(tfit["df"], tfit["scale"]))
        cov["refit_global"] = loso_coverage(groups, "global")
        cov["refit_family"] = loso_coverage(groups, "family")
        cov["refit_famsig"] = loso_coverage(groups, "famsig")
        conf = conformal_loso(groups)
        cov["cvplus_family"] = cvplus_from_loso(cov["refit_family"])
        cov["cvplus_global"] = cvplus_from_loso(cov["refit_global"])
        cov["conformal_frozen"] = conf["frozen"]
        cov["conformal_frozen_fam"] = conf["frozen_fam"]
        out["loso"] = {k: {"inside": sum(r["inside"] for r in v_), "n": len(v_), "outside": [r["point"] for r in v_ if not r["inside"]],
                           "V2": next(r for r in v_ if r["point"] == "V2"), "V4": next(r for r in v_ if r["point"] == "V4")}
                       for k, v_ in cov.items()}
    # 適合予測の上限
    out["conformal_limits"] = {"min_n_95": min_n_for(0.05), "min_n_90": min_n_for(0.10), "n41_k": math.ceil(42 * 0.95),
                               "n24_max": 24 / 25, "n17_max": 17 / 18, "n6_max": 6 / 7, "n41_max": 41 / 42}
    sc_all = [abs(r["u_g"]) for r in rows]
    out["conformal_q41"] = conformal_quantile(sc_all)
    # 決定指数の再計算
    params = {"frozen": FROZEN,
              "A_sigma0441": {"s": FROZEN["s"], "sigma": 0.441, "rho": FROZEN["rho"]},
              "refit_global": {"s": fits["all_global"]["s"], "sigma": fits["all_global"]["sigma"], "rho": fits["all_global"]["rho"]},
              "refit_family": {"s": fits["all_family"]["s"], "sigma": fits["all_family"]["sigma"], "rho": fits["all_family"]["rho"]}}
    rr = sign_rule_recheck(params)
    out["sign_recheck"] = {name: {"n_D_ge_2": sum(1 for r in rr if r[name] >= 2), "min": min(r[name] for r in rr), "max": max(r[name] for r in rr)} for name in params}
    out["sign_recheck_rows"] = rr
    out["kappa_table"] = kappa_effect_table()
    for name in ("refit_global", "refit_family"):
        sr = params[name]["s"]
        rat = []
        for r in kappa_arms():
            if r["batch"] == "T1":
                continue
            dz = z_obs(r["k"], R) - z_obs(r["k_plain"], R)
            loc = (r["M_plain"] - r["M"]) / sr
            rat.append(dz / loc)
        out.setdefault("kappa_ratio", {})[name] = sum(rat) / len(rat)
    out["kappa_ratio"]["frozen"] = out["kappa_paired"]["ratio_mean"]
    out["D_below2"] = {name: [(r["subject"], round(r[name], 3), round(r["D_reg"], 3)) for r in rr if r[name] < 2] for name in params}
    if "loso" in out:
        out["pool_pred"] = pool_predictions(fits["all_family"], cov["refit_family"])
        out["binom_crit"] = {N: binom_crit(N) for N in (12, 20, 32, 41, 73)}
        out["loso_resid_family"] = {r["point"]: round(r["resid"], 3) for r in cov["refit_family"]}
    if "--json" in argv:
        print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    else:
        _print(out)
    return 0


def _print(out):
    s3 = out["section3"]
    print("== 第3節の再計算 ==")
    for k in ("all41", "both3x24", "other17", "inc20", "inc20_both3x", "inc20_other", "existing21", "T2_both3x", "T3"):
        r = s3[k]
        print(f"  {k:>14} n={r['n']:2d} 平均={r['mean']:+.4f} sd={r['sd']:.3f} p={r['p']:.2g}")
    print(f"  V2 u={s3['V2']['u']:+.3f} (sigma の {s3['V2']['ratio_sigma']:.2f} 倍)  V4 u={s3['V4']['u']:+.3f} ({s3['V4']['ratio_sigma']:.2f} 倍)")
    print(f"  累積被覆 P(X<=19 | Bin(21,0.95)) = {s3['coverage21_p']:.4f}")
    print(f"  sd 0.441 の帯 ±{s3['band_0441']:.3f}、V2 {s3['V2_in_sd0441']:.2f} sd、V4 {s3['V4_in_sd0441']:.2f} sd")
    print(f"  族の差 {s3['family_gap']['diff']:+.3f} ± {s3['family_gap']['se']:.3f}")
    print(f"  u と x=tau-M の回帰の傾き {s3['u_vs_x']['slope']:+.2f} (se {s3['u_vs_x']['se']:.2f}, t {s3['u_vs_x']['t']:+.2f})")
    print(f"  u_g 再計算の最大差 {s3['u_recompute_maxdiff']:.2e}")
    kp = out["kappa_paired"]
    print(f"== (kappa) の幾何の項(26組) 平均 {kp['mean']:+.3f} sd {kp['sd']:.3f} 二項差引 {kp['sd_minus_binom']:.3f}  観測/位置の比の平均 {kp['ratio_mean']:.3f}")
    print("== 当て直し ==")
    for k, f in out["fits"].items():
        extra = f" c_both3x={f['c_both3x']:+.3f}±{f['c_both3x_se']:.3f}" if "c_both3x" in f else ""
        sg = f"sigma={f['sigma']:.2f}" if "sigma" in f else f"sigma_b3={f['sigma_b3']:.2f} sigma_oth={f['sigma_oth']:.2f}"
        print(f"  {k:>15} 群={f['n_groups']} 腕={f['n_arms']} beta={f['beta_loc']:+.5f} s={f['s']:.5f} [{f['s_ci'][0]:.5f},{f['s_ci'][1]:.5f}] {sg} rho={f['rho']:+.1f} ll={f['ll']:.1f}{extra}")
    print(f"== t 当てはめ {out['t_fit']} 正規 {out['normal_fit_u']}  t の97.5%点 {out['t_q975']:.3f}")
    print(f"== 帯 {out['bands']}")
    print("== V2・V4 の受理数区間")
    for pt, row in out["k_intervals_V2V4"].items():
        print(f"  {pt} {row}")
    if "loso" in out:
        print("== 1点抜きの被覆(41点)")
        for k, r in out["loso"].items():
            print(f"  {k:>22} {r['inside']}/{r['n']} 外={r['outside']}  V2={r['V2']['lo']}-{r['V2']['hi']} V4={r['V4']['lo']}-{r['V4']['hi']}")
    print(f"== 適合予測の上限 {out['conformal_limits']}  q41={out['conformal_q41']}")
    print(f"== 決定指数の再計算 {out['sign_recheck']}")
    if "pool_pred" in out:
        pp = out["pool_pred"]
        print(f"== 母集団の未測定 {len(pp['rows'])} 被験体 q={pp['q']:.3f} ({pp['k']}/{pp['n']})")
        for r in pp["rows"]:
            print(f"  {r['subject']:>13} {r['family']:>7} M={r['M_plain']:.6f} loc={r['loc_rev']:.3f} [{r['lo']},{r['hi']}]{' 飽和' if r['saturated'] else ''}")
        print(f"== 外れ数の許容上限(Bin(N,0.05) 片側5%) {out['binom_crit']}")
    print(f"== D<2 になる点 {out['D_below2']}")
    print(f"== (kappa) の観測/位置の比 {out['kappa_ratio']}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
