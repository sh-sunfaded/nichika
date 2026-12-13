"""第4段階の実測1回目(T1): THEORY-TRUST.md 第8.2節で事前登録した予測P1・P2の判定ランナー。

封印済みの登録(コミット 345a986、登録ブロックのSHA-256 5548e6cc...)と、FREEZE.md のブロック1〜10、
nichika/m2.py・m2r.py・m2r2.py は変更しない。本モジュールはそれらを呼ぶだけで、
- 未測定3構成(探索部品に記録済みの乱数種と学習長)の学習し直しと、恒等段の一貫性の照合、
- (M2)受理率ベンチ((kappa)なし、R=500)の実測、
- 回復点のある2構成については(kappa)付きの腕も同じ提案乱数種で測る(報告専用、予言していない)、
- P1・P2の判定(登録ブロックの規則そのまま)
を足す。受理器・提案の単位・標本規模・区間の形式は凍結ブロック8・9と同一。
凍結の記録は FREEZE-T1.md。
"""
from . import m2, m2r, m2r2

VERSION = "t1-runner-2026-12-14"
RESULTS = "t1-results"
REGISTRATION = {
    "document": "THEORY-TRUST.md",
    "section": "8.2",
    "commit": "345a98642f0048c7700bd60c058497719214a0bb",
    "block_sha256": "5548e6cc2bec3c4d919887495d9ce0f96e8a98ca86bb4d66ec9f860a993afb41",
}

TARGETS = ("width2x_s21600", "width2x_s19200", "both2x_s10800b")
TARGET_LABELS = {"width2x_s21600": "T1", "width2x_s19200": "T2", "both2x_s10800b": "T3"}
REGISTERED_M = {"width2x_s21600": 0.150779, "width2x_s19200": 0.151492, "both2x_s10800b": 0.157827}
KAPPA_ARMS = ("width2x_s21600", "width2x_s19200")

# 提案乱数種の基点。既存の基点(M2 12000〜17200、M2R 18000〜21500、探索 22000番台)と重ならない。
SEED_BASE = {"width2x_s21600": 50000, "width2x_s19200": 51000, "both2x_s10800b": 52000}
BOOT_SEED = 52500

R = m2r.R
N_X = m2r.N_X
N_G = m2r.N_G
THETAS = m2r.THETAS

# 登録ブロックの区間(端を含む)。
P1_INTERVALS = {"width2x_s21600": (120, 337), "width2x_s19200": (112, 333), "both2x_s10800b": (66, 264)}
P2_INTERVAL = (401, 818)
SUPPORTED = "支持"
NOT_SUPPORTED = "不支持"

# 未決F5の採用案(本人の委任「未決事項を推奨案で進めてよい」2026-12-14 による。実測の前に凍結)。
F5_RULE = (
    "P1・P2のいずれかが「不支持」なら、第4段階の設計は保ったまま理論を修正する(段階の再設計はしない)。"
    "修正は新しい理論文書と新しい事前登録で行い、外れた予測文言と判定は履歴として残す。"
    "両方「支持」なら理論は修正しない。"
)
IDENTITY_MISMATCH_RULE = "学習し直した恒等段の一貫性(検定標本の掃引角最大、小数6桁)が探索の記録と一致しない構成があれば判定を出さない"


def screen_record(key: str) -> dict:
    import json
    import os

    with open(os.path.join(m2r.ROOT, m2r.RESULTS, "search", f"screen_{key}.json"), encoding="utf-8") as fh:
        return json.load(fh)


def identity_check(subject, key: str) -> dict:
    from .m1f import _stage_block
    from .m1g import identity_profile_of

    blk = _stage_block(identity_profile_of(subject, m2r.TASK))
    got = m2r.consistency_max(blk)
    rec = screen_record(key)["identity_cons_max"]
    return {"identity_cons_max": got, "recorded": rec, "registered_M": REGISTERED_M[key],
            "match": round(got, 6) == round(rec, 6) == round(REGISTERED_M[key], 6)}


def run_part(key: str, *, r: int = R, n_x: int = N_X, n_g: int = N_G, thetas=THETAS, steps=None, check_identity: bool = True) -> dict:
    """1構成の部品: 学習し直し、恒等段の照合、(kappa)なしの腕、(回復点のある構成は)(kappa)付きの腕。"""
    if key not in TARGETS:
        raise ValueError(f"{key}は登録の対象ではない")
    c = m2r2.candidate(key)
    subject = m2r.train_candidate(c, steps=steps)
    ident = identity_check(subject, key) if check_identity else None
    base = SEED_BASE[key]
    plain = m2r.run_arm(subject, base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    out = {"version": VERSION, "part_key": key, "label": TARGET_LABELS[key], "candidate": dict(c), "r": r, "n_x": n_x, "n_g": n_g,
           "thetas": list(thetas), "seed_base": base, "identity": ident, "plain": plain, "plain_summary": m2.arm_summary(plain)}
    if key in KAPPA_ARMS:
        k = m2r.load_kappa(key)
        kap = m2r.run_arm(m2.kappa_subject(subject, k["rung"], k["params"]), base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
        out["kappa"] = {kk: vv for kk, vv in k.items() if kk != "params"}
        out["kappa_params_sha"] = m2r.params_sha(k["params"])
        out["with_kappa"] = kap
        out["kappa_summary"] = m2.arm_summary(kap)
        out["difference"] = m2.paired_difference(plain, kap, b=m2r.BOOT_B, seed=BOOT_SEED)
        out["kappa_role"] = "報告専用(符号は予言していない)"
    return out


def judge(counts: dict) -> dict:
    """登録ブロックの判定規則。counts は構成ごとの(kappa)なしの受理数。"""
    inside = {k: P1_INTERVALS[k][0] <= counts[k] <= P1_INTERVALS[k][1] for k in TARGETS}
    total = sum(counts[k] for k in TARGETS)
    p1 = SUPPORTED if all(inside.values()) else NOT_SUPPORTED
    p2 = SUPPORTED if P2_INTERVAL[0] <= total <= P2_INTERVAL[1] else NOT_SUPPORTED
    return {"P1": {"inside": inside, "verdict": p1}, "P2": {"total": total, "verdict": p2}}


def assemble(parts: dict, *, generated=None) -> dict:
    idents = {k: parts[k]["identity"] for k in TARGETS}
    blocked = [k for k in TARGETS if not (idents[k] and idents[k]["match"])]
    subjects = {}
    for k in TARGETS:
        p = parts[k]
        s = {"label": p["label"], "seed_base": p["seed_base"], "identity": p["identity"], "plain": p["plain_summary"],
             "p1_interval": list(P1_INTERVALS[k])}
        if "kappa_summary" in p:
            s.update({"kappa": p["kappa"], "kappa_params_sha": p["kappa_params_sha"], "with_kappa": p["kappa_summary"],
                      "difference": p["difference"], "kappa_role": p["kappa_role"]})
        subjects[k] = s
    rep = {"version": VERSION, "generated": generated, "registration": REGISTRATION,
           "protocol": {"r": R, "n_x": N_X, "n_g": N_G, "thetas": list(THETAS), "task": m2r.TASK},
           "subjects": subjects, "identity_rule": IDENTITY_MISMATCH_RULE, "f5_rule": F5_RULE}
    if blocked:
        rep["judgement"] = None
        rep["judgement_blocked_by"] = blocked
    else:
        rep["judgement"] = judge({k: parts[k]["plain_summary"]["accepted"] for k in TARGETS})
    return rep
