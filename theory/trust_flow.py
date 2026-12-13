"""信頼の運搬の最小接続(学習済み演算1個+受理器1個)の照合スクリプト(THEORY-TRUST.md 第6〜8節)。

標準ライブラリのみ。新規測定はしない。読むのは既存の正本(JSON)の集計値だけ:
- m2-results/m2-report.json の subjects.*.plain.accepted / with_kappa.accepted / kappa.identity_cons / kappa.recovered_cons
- m2r-results/m2r2-report.json の同じ欄(2点)
- m2r-results/search/ladder_*.json の identity_per_theta と stages(未測定構成の位置の読み取り)
提案ごとの記録(arm)と cons_max_median は読まない(予測の封印の作法、THEORY-TRUST.md 第9節)。

使い方: python3 theory/trust_flow.py [--json]
"""
import json
import math
import os
import random
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TAU = 0.15  # 凍結ブロック1 consistency_ceiling
N_PROPOSALS = 500  # 凍結ブロック8・9・10 の R
SIM_SEED = 41400  # 予測区間のシミュレーション乱数種(本文書で固定)
SIM_DRAWS = 4000
CI = 0.95


# ---- 正規分布 ----
def phi(z):
    return math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)


def Phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def Phi_inv(p):
    if not 0.0 < p < 1.0:
        raise ValueError("p は (0,1) の内側")
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if Phi(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ---- 正本の読み取り ----
def _load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def existing_arms(root=None):
    """既存6点x2腕=12腕。各腕: (被験体, 腕, 受理数, 位置M=検定標本の一貫性の掃引角最大)。"""
    global ROOT
    if root is not None:
        ROOT = root
    arms = []
    m2 = _load("m2-results/m2-report.json")
    for key in ("width2x", "both2x", "width3x", "both3x"):
        s = m2["subjects"][key]
        arms.append({"point": key, "arm": "plain", "k": s["plain"]["accepted"], "n": s["plain"]["n"], "M": s["kappa"]["identity_cons"], "source": "m2-results/m2-report.json"})
        arms.append({"point": key, "arm": "kappa", "k": s["with_kappa"]["accepted"], "n": s["with_kappa"]["n"], "M": s["kappa"]["recovered_cons"], "source": "m2-results/m2-report.json"})
    m2r = _load("m2r-results/m2r2-report.json")
    for key in ("both2x_s10800", "both2x_s11400"):
        s = m2r["subjects"][key]
        arms.append({"point": key, "arm": "plain", "k": s["plain"]["accepted"], "n": s["plain"]["n"], "M": s["identity_cons"], "source": "m2r-results/m2r2-report.json"})
        arms.append({"point": key, "arm": "kappa", "k": s["with_kappa"]["accepted"], "n": s["with_kappa"]["n"], "M": s["recovered_cons"], "source": "m2r-results/m2r2-report.json"})
    return arms


def ladder_position(key):
    """未測定構成の位置: 恒等段の一貫性の掃引角最大と、修正定義の最小回復段(最適化スコア最良の(lambda))のそれ。"""
    d = _load(f"m2r-results/search/ladder_{key}.json")
    ident = max(v["consistency_med"] for v in d["identity_per_theta"].values())
    mr = d["modified_min_recovery"]
    out = {"point": key, "M_identity": ident, "status": mr["status"], "modified_classification": d.get("modified_classification")}
    if mr["status"] == "recovered":
        cands = [s for s in d["stages"] if s["rung"] == mr["rung"] and s["verdict"] == "A"]
        best = min(cands, key=lambda s: s["opt_score"])
        out.update(rung=mr["rung"], lam=best["lam"], M_recovered=max(v["consistency_med"] for v in best["per_theta"].values()))
    return out


def _best_stage(src, rung, lam=None):
    cands = [st for st in src["stages"] if st["rung"] == rung and st["verdict"] == "A" and (lam is None or st["lam"] == lam)]
    return min(cands, key=lambda st: st["opt_score"]) if cands else None


def _ordered(per_theta, key="consistency_med"):
    return [per_theta[t][key] for t in sorted(per_theta, key=float)]


def profiles():
    """既存6点の掃引角ごとの一貫性(検定標本)。恒等段と(kappa)の段。(M2)の4点は (m2.load_kappa) と同じ読み方。"""
    out = {}
    m1h = _load("m1h-results/m1h-report.json")
    m1g = _load("m1g-results/m1g-report.json")
    m2 = _load("m2-results/m2-report.json")
    for key in ("width2x", "both2x", "width3x", "both3x"):
        rung = m2["subjects"][key]["kappa"]["rung"]
        lam = m2["subjects"][key]["kappa"]["lam"]
        srcs = [_load(f"m1h-results/parts/{key}_product.json")]
        srcs += [pt for t in m1g["tasks"] if t["task"] == "product" for pt in t["points"] if pt["point_key"] == key]
        for src in srcs:
            st = _best_stage(src, rung)
            if st is not None:
                assert st["lam"] == lam
                out[key] = {"plain": _ordered(src["identity_per_theta"]), "kappa": _ordered(st["per_theta"]),
                            "hom_max": max(_ordered(src["identity_per_theta"], "hom_med") + _ordered(st["per_theta"], "hom_med"))}
                break
    m2r = _load("m2r-results/m2r2-report.json")
    for key in ("both2x_s10800", "both2x_s11400"):
        k = m2r["subjects"][key]["kappa"]
        src = _load(f"m2r-results/search/ladder_{key}.json")
        st = _best_stage(src, k["rung"], k["lam"])
        out[key] = {"plain": _ordered(src["identity_per_theta"]), "kappa": _ordered(st["per_theta"]),
                    "hom_max": max(_ordered(src["identity_per_theta"], "hom_med") + _ordered(st["per_theta"], "hom_med"))}
    return out


def loglik(arms, alpha_fn):
    L = 0.0
    for r in arms:
        p = min(max(alpha_fn(r), 1e-12), 1 - 1e-12)
        L += r["k"] * math.log(p) + (r["n"] - r["k"]) * math.log(1 - p)
    return L


def compare_links(arms):
    """最大の位置モデル(Phi((TAU-beta-M)/s))と、掃引角ごとに独立な積モデル(prod Phi((TAU-beta-c_theta)/s))の最尤の比較。"""
    prof = profiles()

    def grid(fn):
        best = None
        for bi in range(-150, 51):
            beta = bi * 2e-4
            for si in range(20, 400, 2):
                sc = si * 1e-4
                v = loglik(arms, lambda r: fn(r, beta, sc))
                if best is None or v > best[0]:
                    best = (v, beta, sc)
        return best

    def max_fn(r, beta, sc):
        return Phi((TAU - beta - max(prof[r["point"]][r["arm"]])) / sc)

    def prod_fn(r, beta, sc):
        out = 1.0
        for c in prof[r["point"]][r["arm"]]:
            out *= Phi((TAU - beta - c) / sc)
        return out

    return {"max": grid(max_fn), "prod": grid(prod_fn)}


# ---- 位置曲線(プロビット)の当てはめ ----
def fit_probit(xs, ks, ns, iters=100):
    """alpha = Phi(a + b*x) を最尤で当てる(ニュートン法、x=TAU-M)。"""
    a, b = 0.0, 50.0
    for _ in range(iters):
        g0 = g1 = h00 = h01 = h11 = 0.0
        for x, k, n in zip(xs, ks, ns):
            z = a + b * x
            p = min(max(Phi(z), 1e-12), 1 - 1e-12)
            d = phi(z)
            w = (k / p - (n - k) / (1 - p)) * d
            g0 += w
            g1 += w * x
            # 期待情報量(フィッシャー)
            info = n * d * d / (p * (1 - p))
            h00 += info
            h01 += info * x
            h11 += info * x * x
        det = h00 * h11 - h01 * h01
        da = (h11 * g0 - h01 * g1) / det
        db = (-h01 * g0 + h00 * g1) / det
        a += da
        b += db
        if abs(da) < 1e-12 and abs(db) < 1e-10:
            break
    return a, b


def residuals(arms, a, b):
    """z尺度の残差 e = Phi_inv(k/n) - (a+b*x)。天井・床(k=0,n)の腕は除く。二項の分散も返す。"""
    out = []
    for r in arms:
        if r["k"] in (0, r["n"]):
            continue
        p = r["k"] / r["n"]
        z = Phi_inv(p)
        zp = a + b * (TAU - r["M"])
        binom_var = p * (1 - p) / (r["n"] * phi(z) ** 2)
        out.append({**r, "z_obs": z, "z_pred": zp, "e": z - zp, "binom_var": binom_var})
    return out


def random_effect_sd(res, n_params=2):
    """被験体ごとの余剰ばらつき(z尺度)。積率法: 平均二乗残差(自由度補正)-二項分散の平均。"""
    m = len(res)
    ms = sum(r["e"] ** 2 for r in res) / (m - n_params)
    bv = sum(r["binom_var"] for r in res) / m
    return math.sqrt(max(ms - bv, 0.0))


def paired_residual_corr(res):
    by = {}
    for r in res:
        by.setdefault(r["point"], {})[r["arm"]] = r["e"]
    pairs = [(v["plain"], v["kappa"]) for v in by.values() if "plain" in v and "kappa" in v]
    n = len(pairs)
    mx = sum(p[0] for p in pairs) / n
    my = sum(p[1] for p in pairs) / n
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pairs)
    sxx = sum((p[0] - mx) ** 2 for p in pairs)
    syy = sum((p[1] - my) ** 2 for p in pairs)
    return sxy / math.sqrt(sxx * syy), n


def determinacy(a, b, m_plain, m_kappa, sd_re, rho):
    """決定指数 D = |b*(M_plain-M_kappa)| / sd(u_kappa-u_plain)。D>=2 で符号を予言する。"""
    sd_diff = sd_re * math.sqrt(max(2.0 - 2.0 * rho, 0.0))
    return abs(b * (m_plain - m_kappa)) / sd_diff if sd_diff > 0 else float("inf")


def _quantiles(vals, ci=CI):
    s = sorted(vals)
    n = len(s)
    return s[int((1 - ci) / 2 * n)], s[int((1 + ci) / 2 * n) - 1]


def predict(arms, targets, *, sims=SIM_DRAWS, seed=SIM_SEED):
    """予測区間。パラメータの不確かさ(被験体の余剰ばらつき込みの生成→再当てはめ)、
    新構成の余剰ばらつき、R=500 の二項ばらつきを全部含める。"""
    xs = [TAU - r["M"] for r in arms]
    ks = [r["k"] for r in arms]
    ns = [r["n"] for r in arms]
    a, b = fit_probit(xs, ks, ns)
    res = residuals(arms, a, b)
    sd = random_effect_sd(res)
    rho, _ = paired_residual_corr(res)
    rho = max(min(rho, 0.99), -0.99)
    rng = random.Random(seed)
    draws = {t["name"]: [] for t in targets}
    for _ in range(sims):
        # 既存データの再生成(被験体ごとに相関rhoの余剰ばらつき)→再当てはめ
        u_by_point = {}
        ks_sim = []
        for r, x in zip(arms, xs):
            up = u_by_point.get(r["point"])
            if up is None:
                z1, z2 = rng.gauss(0, 1), rng.gauss(0, 1)
                up = (sd * z1, sd * (rho * z1 + math.sqrt(1 - rho * rho) * z2))
                u_by_point[r["point"]] = up
            u = up[0] if r["arm"] == "plain" else up[1]
            p = Phi(a + b * x + u)
            ks_sim.append(sum(1 for _ in range(r["n"]) if rng.random() < p))
        a2, b2 = fit_probit(xs, ks_sim, ns, iters=30)
        for t in targets:
            z1, z2 = rng.gauss(0, 1), rng.gauss(0, 1)
            u_p = sd * z1
            u_k = sd * (rho * z1 + math.sqrt(1 - rho * rho) * z2)
            p_plain = Phi(a2 + b2 * (TAU - t["M_plain"]) + u_p)
            k_plain = sum(1 for _ in range(N_PROPOSALS) if rng.random() < p_plain)
            rec = {"plain": k_plain / N_PROPOSALS}
            if t.get("M_kappa") is not None:
                p_k = Phi(a2 + b2 * (TAU - t["M_kappa"]) + u_k)
                k_k = sum(1 for _ in range(N_PROPOSALS) if rng.random() < p_k)
                rec["diff"] = (k_k - k_plain) / N_PROPOSALS
            draws[t["name"]].append(rec)
    out = {"a": a, "b": b, "beta": -a / b, "s": 1.0 / b, "sd_re": sd, "rho": rho, "residuals": res, "targets": {}}
    names = [t["name"] for t in targets]
    pooled = [sum(draws[nm][i]["plain"] for nm in names) / len(names) for i in range(sims)]
    out["pooled_plain"] = {
        "names": names,
        "center": sum(Phi(a + b * (TAU - t["M_plain"])) for t in targets) / len(targets),
        "pi": _quantiles(pooled),
    }
    for t in targets:
        dd = draws[t["name"]]
        row = {"M_plain": t["M_plain"], "alpha_plain_center": Phi(a + b * (TAU - t["M_plain"])), "plain_pi": _quantiles([d["plain"] for d in dd])}
        if t.get("M_kappa") is not None:
            row["M_kappa"] = t["M_kappa"]
            row["diff_center"] = Phi(a + b * (TAU - t["M_kappa"])) - Phi(a + b * (TAU - t["M_plain"]))
            row["diff_pi"] = _quantiles([d["diff"] for d in dd])
            row["D"] = determinacy(a, b, t["M_plain"], t["M_kappa"], sd, rho)
        out["targets"][t["name"]] = row
    return out


def loso(arms, *, sims=1000, seed=SIM_SEED + 1):
    """被験体1点を抜いて当て直し、その点の恒等段の受理率が予測区間に入るかを見る(後ろ向きの照合)。"""
    out = {}
    points = []
    for r in arms:
        if r["point"] not in points:
            points.append(r["point"])
    for p in points:
        rest = [r for r in arms if r["point"] != p]
        held = [r for r in arms if r["point"] == p and r["arm"] == "plain"][0]
        res = predict(rest, [{"name": p, "M_plain": held["M"], "M_kappa": None}], sims=sims, seed=seed)
        row = res["targets"][p]
        obs = held["k"] / held["n"]
        out[p] = {"obs": obs, "center": row["alpha_plain_center"], "pi": row["plain_pi"], "inside": row["plain_pi"][0] <= obs <= row["plain_pi"][1]}
    return out


def band_table():
    """探索20構成: 恒等段の位置M、修正定義の回復の有無、容量階梯で達した一貫性の最大の引き下げ幅(検定標本)。"""
    import glob

    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, "m2r-results", "search", "screen_*.json"))):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        key = d["candidate"]["key"]
        row = {"point": key, "M_identity": d["identity_cons_max"], "nonclosed": d["identity_nonclosed"], "status": None, "max_reduction": None}
        lad = f.replace("screen_", "ladder_")
        if os.path.exists(lad):
            with open(lad, encoding="utf-8") as fh:
                L = json.load(fh)
            row["status"] = L["modified_min_recovery"]["status"]
            best = min(max(v["consistency_med"] for v in st["per_theta"].values()) for st in L["stages"])
            row["max_reduction"] = d["identity_cons_max"] - best
        rows.append(row)
    return sorted(rows, key=lambda r: r["M_identity"])


def targets_from_search():
    ts = []
    for key in ("width2x_s21600", "width2x_s19200", "both2x_s10800b"):
        pos = ladder_position(key)
        ts.append({"name": key, "M_plain": pos["M_identity"], "M_kappa": pos.get("M_recovered"), "position": pos})
    return ts


def main(argv):
    arms = existing_arms()
    targets = targets_from_search()
    out = predict(arms, targets)
    a, b = out["a"], out["b"]
    if "--json" in argv:
        slim = {k: v for k, v in out.items() if k != "residuals"}
        print(json.dumps(slim, ensure_ascii=False, indent=1))
        return 0
    print(f"位置曲線: alpha = Phi(a + b*(TAU-M))  a={a:.4f} b={b:.2f}  (beta={out['beta']:+.5f}, s={out['s']:.5f})")
    print(f"余剰ばらつき sd_re={out['sd_re']:.4f}(z尺度)、被験体内の腕間相関 rho={out['rho']:+.3f}")
    print("既存12腕:")
    for r in arms:
        x = TAU - r["M"]
        pred = Phi(a + b * x)
        print(f"  {r['point']:>14} {r['arm']:>5} M={r['M']:.6f} 観測={r['k']/r['n']:.3f} 位置予測={pred:.3f}")
    print("既存6点の対応差(位置項のみ)と決定指数D:")
    by = {}
    for r in arms:
        by.setdefault(r["point"], {})[r["arm"]] = r
    for p, v in by.items():
        dobs = (v["kappa"]["k"] - v["plain"]["k"]) / N_PROPOSALS
        dloc = Phi(a + b * (TAU - v["kappa"]["M"])) - Phi(a + b * (TAU - v["plain"]["M"]))
        D = determinacy(a, b, v["plain"]["M"], v["kappa"]["M"], out["sd_re"], out["rho"])
        print(f"  {p:>14} dM={v['kappa']['M']-v['plain']['M']:+.6f} 観測差={dobs:+.3f} 位置項={dloc:+.3f} D={D:.2f}")
    cl = compare_links(arms)
    print(f"連結の比較(12腕の対数尤度): 最大モデル {cl['max'][0]:.1f} (beta={cl['max'][1]:+.4f}, s={cl['max'][2]:.4f}) / 独立積モデル {cl['prod'][0]:.1f} (beta={cl['prod'][1]:+.4f}, s={cl['prod'][2]:.4f})")
    print("準同型性の最大(検定標本、全腕):", {k: round(v["hom_max"], 5) for k, v in profiles().items()})
    print("被験体1点抜きの照合(恒等段の腕):")
    for p, row in loso(arms).items():
        print(f"  {p:>14} 観測={row['obs']:.3f} 中心={row['center']:.3f} 区間=[{row['pi'][0]:.3f}, {row['pi'][1]:.3f}] {'内' if row['inside'] else '外'}")
    print("標準化残差(z尺度、sqrt(sd_re^2+二項分散)で割る):")
    for r in out["residuals"]:
        print(f"  {r['point']:>14} {r['arm']:>5} {r['e']/math.sqrt(out['sd_re']**2+r['binom_var']):+.2f}")
    print("探索20構成(位置順): M、回復、最大引き下げ幅、M-TAU")
    for r in band_table():
        red = "-" if r["max_reduction"] is None else f"{r['max_reduction']:.6f}"
        print(f"  {r['point']:>18} M={r['M_identity']:.6f} 非閉包={r['nonclosed']} 回復={r['status']} 引き下げ={red} M-TAU={r['M_identity']-TAU:+.6f}")
    print("未測定構成の予測:")
    for name, row in out["targets"].items():
        line = f"  {name:>14} M={row['M_plain']:.6f} 恒等段の受理率 中心={row['alpha_plain_center']:.3f} 95%予測区間=[{row['plain_pi'][0]:.3f}, {row['plain_pi'][1]:.3f}]"
        if "diff_pi" in row:
            line += f" | (kappa)の差 中心={row['diff_center']:+.3f} 区間=[{row['diff_pi'][0]:+.3f}, {row['diff_pi'][1]:+.3f}] D={row['D']:.2f}"
        print(line)
    pp = out["pooled_plain"]
    print(f"  3構成の恒等段の受理率の平均: 中心={pp['center']:.3f} 95%予測区間=[{pp['pi'][0]:.3f}, {pp['pi'][1]:.3f}]")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
