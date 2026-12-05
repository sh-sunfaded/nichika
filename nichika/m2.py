"""M2受理率ベンチ(FREEZE.mdブロック8の対象、仕様会議第4回・決定23〜26、設計書1.11)。

課題(決定23、案1=(M1)連続型): 被験体(+kappa)が提案器、凍結判定器が受理器。
1提案=攪拌(掃引角の全格子x攪動標本)と入力標本の束からなる輸送プロファイルで、
受理器はそのプロファイルに凍結判定(classify、4値4閾値)を適用し、(A)なら受理。
R回の独立提案(乱数種は提案ごとに独立に採番)での受理率=受理数/R。判定器の再較正はしない。

対応測定: (kappa)なし/(kappa)付きは同一の提案乱数種(同一の入力標本・同一の攪動列)で測る
(measureは標本と攪動を被験体の出力と無関係に引くので、乱数種が同じなら標本束が一致する)。

吸収率(決定25): (恒等段の一貫性-回復段の一貫性)/恒等段の一貫性。一貫性は(M1-h)(既存点で
(M1-g)の既存段)の検定標本の値をそのまま使い、掃引角にわたる最大(最適化スコアと同じ読み)を取る。
再計算しない。

判定文言は2種に限る(決定26): 主判定=「上昇した」「上昇しなかった」、単調対応=「成立」「不成立」。
"""
import json
import math
import os
import random
import statistics

from .measure import DEFAULT_THETAS, measure
from .rungs import make_kappa
from .subjects import ExactProductSubject, MLPSubject
from .verdict import VERDICT_A, classify

VERSION = "m2-2026-12-05"
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))

# 主判定の2点と追試の2点(決定24)。(kappa)の段は(M1-h)の最小回復容量の段。
MAIN_POINTS = ("width2x", "both2x")
FOLLOWUP_POINTS = ("width3x", "both3x")
SUBJECT_POINTS = MAIN_POINTS + FOLLOWUP_POINTS
CONTROLS = ("control_pos", "control_neg")
PART_KEYS = SUBJECT_POINTS + CONTROLS

# 提案の既定(予備実測後に凍結、FREEZEブロック8)。
R = 500
N_X = 6
N_G = 4
THETAS = tuple(DEFAULT_THETAS)

# 提案の乱数種は部品ごとの基点+提案番号(基点は(M1-g)(M1-h)の採番と衝突しない帯)。
SEED_BASE = {"width2x": 12000, "both2x": 13000, "width3x": 14000, "both3x": 15000, "control_pos": 16000, "control_neg": 17000}
# 陰性対照: 学習なしの乱数NN((M1-c)の作法)。
NEG_SIZES = [8, 24, 24, 4]
NEG_SEED = 17100

BOOT_B = 2000
BOOT_SEED = 17200
CI_LEVEL = 0.95

VERDICT_RISE = "上昇した"
VERDICT_NO_RISE = "上昇しなかった"
VERDICT_MONOTONE = "成立"
VERDICT_NOT_MONOTONE = "不成立"


def proposal_seed(part_key: str, index: int) -> int:
    return SEED_BASE[part_key] + index


def propose(subject, seed: int, *, n_x: int = N_X, n_g: int = N_G, thetas=THETAS) -> dict:
    """1提案: 受理器(凍結判定)を輸送プロファイルに適用する。"""
    profile = measure(subject, thetas=thetas, n_x=n_x, n_g=n_g, seed=seed, mode="product")
    verdict = classify(profile)
    return {
        "seed": seed,
        "verdict": verdict,
        "accepted": verdict == VERDICT_A,
        "cons_max": max(m.consistency_med for m in profile.values()),
        "hom_max": max(m.hom_med for m in profile.values()),
    }


def run_arm(subject, part_key: str, *, r: int = R, n_x: int = N_X, n_g: int = N_G, thetas=THETAS) -> list:
    return [propose(subject, proposal_seed(part_key, i), n_x=n_x, n_g=n_g, thetas=thetas) for i in range(r)]


def acceptance_rate(arm: list) -> float:
    return sum(1 for p in arm if p["accepted"]) / len(arm)


def wilson_interval(k: int, n: int, level: float = CI_LEVEL) -> list:
    z = 1.959964 if level == 0.95 else None
    if z is None:
        raise ValueError("95%のみ")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]


def paired_difference(plain: list, with_kappa: list, *, b: int = BOOT_B, seed: int = BOOT_SEED) -> dict:
    """(kappa)付き-(kappa)なしの受理率差。提案番号で対応づけた対応ブートストラップの95%区間。"""
    if len(plain) != len(with_kappa):
        raise ValueError("対応測定は提案数が揃っていること")
    if any(a["seed"] != k["seed"] for a, k in zip(plain, with_kappa)):
        raise ValueError("対応測定は同一の乱数種であること")
    d = [int(k["accepted"]) - int(a["accepted"]) for a, k in zip(plain, with_kappa)]
    n = len(d)
    rng = random.Random(seed)
    means = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(b))
    lo = means[int((1 - CI_LEVEL) / 2 * b)]
    hi = means[int((1 + CI_LEVEL) / 2 * b) - 1]
    gained = sum(1 for x in d if x == 1)
    lost = sum(1 for x in d if x == -1)
    return {"diff": sum(d) / n, "ci_low": lo, "ci_high": hi, "gained": gained, "lost": lost, "n": n, "ci_level": CI_LEVEL, "method": "paired percentile bootstrap"}


def rise_verdict(diff: dict) -> str:
    """主判定: 受理率差の区間の下端が0超なら上昇した、でなければ上昇しなかった。"""
    return VERDICT_RISE if diff["ci_low"] > 0.0 else VERDICT_NO_RISE


def absorption(identity_cons: float, recovered_cons: float) -> float:
    """吸収率(決定25): (恒等段の一貫性-回復段の一貫性)/恒等段の一貫性。"""
    return (identity_cons - recovered_cons) / identity_cons


def consistency_max(per_theta: dict) -> float:
    """(M1-h)部品のper_thetaの検定標本の一貫性の、掃引角にわたる最大。"""
    return max(v["consistency_med"] for v in per_theta.values())


def load_kappa(point_key: str, *, root: str = ROOT) -> dict:
    """点の回復段の(kappa)パラメータを読む。回復段は(M1-h)の報告の最小回復容量の段。

    (lambda)選択は、回復した(lambda)のうち最適化スコアが最良(最小)のもの。段の値は
    (m1h-results/parts)の部品の段にあればそこから、無ければ((M1-g)の既存9段、幅x2のaffine20など)
    (m1g-results/m1g-report.json)から読む。
    """
    with open(os.path.join(root, "m1h-results", "m1h-report.json"), encoding="utf-8") as fh:
        rep = json.load(fh)
    prod = next(t for t in rep["tasks"] if t["task"] == "product")
    row = next(p for p in prod["points"] if p["point_key"] == point_key)
    mr = row["min_recovery"]
    if mr["status"] != "recovered":
        raise ValueError(f"{point_key}は(M1-h)で回復なし")
    rung = mr["rung"]
    sources = []
    with open(os.path.join(root, "m1h-results", "parts", f"{point_key}_product.json"), encoding="utf-8") as fh:
        part = json.load(fh)
    sources.append(("m1h-results/parts", part))
    with open(os.path.join(root, "m1g-results", "m1g-report.json"), encoding="utf-8") as fh:
        g = json.load(fh)
    gp = [p for t in g["tasks"] if t["task"] == "product" for p in t["points"] if p["point_key"] == point_key]
    if gp:
        sources.append(("m1g-results/m1g-report.json", gp[0]))
    for name, src in sources:
        cands = [s for s in src["stages"] if s["rung"] == rung and s["verdict"] == VERDICT_A]
        if cands:
            best = min(cands, key=lambda s: s["opt_score"])
            identity = src["identity_per_theta"]
            return {
                "point_key": point_key,
                "rung": rung,
                "lam": best["lam"],
                "params": list(best["params"]),
                "source": name,
                "identity_cons": consistency_max(identity),
                "recovered_cons": consistency_max(best["per_theta"]),
                "absorption": absorption(consistency_max(identity), consistency_max(best["per_theta"])),
                "recovered_lambdas": mr["recovered_lambdas"],
            }
    raise ValueError(f"{point_key}の回復段{rung}の(params)が見つからない")


def kappa_subject(base, rung: str, params):
    kappa = make_kappa(rung, tuple(params))

    def subject(x):
        return kappa(tuple(base(x)))

    return subject


def control_subject(part_key: str):
    if part_key == "control_pos":
        return ExactProductSubject()
    if part_key == "control_neg":
        return MLPSubject(NEG_SIZES, seed=NEG_SEED)
    raise ValueError(part_key)


def arm_summary(arm: list) -> dict:
    k = sum(1 for p in arm if p["accepted"])
    return {
        "n": len(arm),
        "accepted": k,
        "rate": k / len(arm),
        "wilson": wilson_interval(k, len(arm)),
        "cons_max_median": statistics.median(p["cons_max"] for p in arm),
    }


def run_m2_part(part_key: str, *, r: int = R, n_x: int = N_X, n_g: int = N_G, thetas=THETAS, steps=None, root: str = ROOT) -> dict:
    """部品1つ。被験体の部品は学習して(kappa)なし/(kappa)付きの両方を同一乱数種で測る。"""
    base = {"version": VERSION, "part_key": part_key, "r": r, "n_x": n_x, "n_g": n_g, "thetas": list(thetas)}
    if part_key in CONTROLS:
        arm = run_arm(control_subject(part_key), part_key, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
        return {**base, "kind": "control", "arm": arm, "summary": arm_summary(arm)}
    from .m1g import train_grid_subject
    from .m1h import GRID

    point = next(g for g in GRID if g["key"] == part_key)
    k = load_kappa(part_key, root=root)
    subject = train_grid_subject(point, "product", **({} if steps is None else {"steps": steps}))
    plain = run_arm(subject, part_key, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    kap = run_arm(kappa_subject(subject, k["rung"], k["params"]), part_key, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    diff = paired_difference(plain, kap)
    return {
        **base,
        "kind": "subject",
        "kappa": {kk: vv for kk, vv in k.items() if kk != "params"},
        "kappa_params_sha": __import__("hashlib").sha256(json.dumps(k["params"]).encode()).hexdigest()[:16],
        "plain": plain,
        "with_kappa": kap,
        "plain_summary": arm_summary(plain),
        "kappa_summary": arm_summary(kap),
        "difference": diff,
        "verdict": rise_verdict(diff),
    }


def _ranks(vals):
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    return [order.index(i) for i in range(len(vals))]


def monotone_correspondence(rows: list) -> dict:
    """吸収率の順位と受理率改善の順位が全対で一致するか(同順位は一致に数えない)。"""
    pairs = []
    ok = True
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            da = rows[i]["absorption"] - rows[j]["absorption"]
            di = rows[i]["improvement"] - rows[j]["improvement"]
            same = (da > 0 and di > 0) or (da < 0 and di < 0)
            pairs.append({"a": rows[i]["point_key"], "b": rows[j]["point_key"], "agree": same})
            ok = ok and same
    concordant = sum(1 for p in pairs if p["agree"])
    return {"verdict": VERDICT_MONOTONE if ok else VERDICT_NOT_MONOTONE, "concordant_pairs": concordant, "pairs": len(pairs), "detail": pairs}


def assemble_report(parts: dict, *, root: str = ROOT, generated=None) -> dict:
    """全部品から報告を組立てる。追試の部品が無ければ主判定のみ。"""
    controls = {k: parts[k]["summary"] for k in CONTROLS}
    subj = {}
    for key in SUBJECT_POINTS:
        k = load_kappa(key, root=root)
        row = {"point_key": key, "kappa": {kk: vv for kk, vv in k.items() if kk != "params"}, "absorption": k["absorption"]}
        if key in parts:
            p = parts[key]
            row.update(
                plain=p["plain_summary"], with_kappa=p["kappa_summary"], difference=p["difference"], verdict=p["verdict"],
                improvement=p["difference"]["diff"],
            )
        subj[key] = row
    main_verdicts = {k: subj[k]["verdict"] for k in MAIN_POINTS}
    main = VERDICT_RISE if all(v == VERDICT_RISE for v in main_verdicts.values()) else VERDICT_NO_RISE
    out = {
        "version": VERSION,
        "generated": generated,
        "protocol": {"r": R, "n_x": N_X, "n_g": N_G, "thetas": list(THETAS), "task": "product"},
        "controls": controls,
        "subjects": subj,
        "absorption_table": [
            {"point_key": k, "rung": subj[k]["kappa"]["rung"], "lam": subj[k]["kappa"]["lam"], "identity_cons": subj[k]["kappa"]["identity_cons"], "recovered_cons": subj[k]["kappa"]["recovered_cons"], "absorption": subj[k]["absorption"]}
            for k in SUBJECT_POINTS
        ],
        "main_verdicts": main_verdicts,
        "main_verdict": main,
        "main_verdict_rule": "主判定の2点の両方で受理率差の区間の下端が0超なら「上昇した」、それ以外は「上昇しなかった」",
    }
    if all(k in parts for k in FOLLOWUP_POINTS):
        out["monotone_correspondence"] = monotone_correspondence([subj[k] for k in SUBJECT_POINTS])
    return out
