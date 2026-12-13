"""M2再照合ランナー(FREEZE.mdブロック9の対象、仕様会議第5回・決定27〜30)。

決定27(修正文言): 修正定義の分類(B)(恒等段が非閉包で回復点を持つ被験体)に(kappa)を付けた提案器は、
(M2)の受理率ベンチで受理率が上昇する。回復点の成立には「恒等段が非閉包(検定標本の一貫性の
掃引角最大が閾値0.15超)」を前提に課し、恒等段が閾値以下の被験体は回復点なしとする(床効果の除去)。
決定28: 吸収率の定義(決定25)は不変。適用対象は恒等段が非閉包の被験体に限る。
決定29: 範囲は修正文言の事前登録と、恒等段が非閉包の新規被験体での(M2)再照合まで。
決定30: 決定17は不成立の履歴として残置する(本件は新文言の検証)。

本モジュールは既存の(m1g)(m1h)(m2)を呼ぶだけで、それらを変更しない。
- 探索(第3節): 候補構成の恒等段の測定(screen部品)と、決めた構成での(M1-h)と同一の容量階梯
  (全12段、(lambda)掃引、焼きなまし、較正比ガード)の走査(ladder部品)。
- 本測定(第6節): 新規被験体の(kappa)なし/(kappa)付きの対応測定と対照2種((M2)と同一の作法)。
"""
import hashlib
import json
import os

from . import m2
from .m1h import curve_for_point, min_recovery, run_m1h_point, subject_scale
from .verdict import CONSISTENCY_CEILING, VERDICT_A

VERSION = "m2r-2026-12-06"
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS = "m2r-results"

# 回復点の前提(決定27): 恒等段の検定標本の一貫性の掃引角最大がこの閾値を超えること。
IDENTITY_THRESHOLD = CONSISTENCY_CEILING

TASK = "product"

# 探索の候補構成(第3節、候補軸1=学習ステップの短縮を幅系の構成に適用)。乱数種は(M2)の帯(12000〜17200)と
# 本件の提案の帯(18000〜21999)の外に独立に採番: 候補番号k=10b+j(j=0..9)に対し
# subject=22000+200b+10j、train=22100+200b+10j(k<10ではsubject=22000+10k、train=22100+10k)。
SEARCH_CANDIDATES = (
    {"key": "width3x_s9600", "label": "幅x3(隠れ2層・幅72)・9600ステップ", "sizes": [8, 72, 72, 4], "steps": 9600, "seed_subject": 22000, "seed_train": 22100},
    {"key": "width3x_s4800", "label": "幅x3(隠れ2層・幅72)・4800ステップ", "sizes": [8, 72, 72, 4], "steps": 4800, "seed_subject": 22010, "seed_train": 22110},
    {"key": "both2x_s9600", "label": "両x2(隠れ4層・幅48)・9600ステップ", "sizes": [8, 48, 48, 48, 48, 4], "steps": 9600, "seed_subject": 22020, "seed_train": 22120},
    {"key": "both2x_s4800", "label": "両x2(隠れ4層・幅48)・4800ステップ", "sizes": [8, 48, 48, 48, 48, 4], "steps": 4800, "seed_subject": 22030, "seed_train": 22130},
    # 第2波(第1波の4構成で回復点なし。恒等段が閾値の直上に来る学習長を狙う)。
    {"key": "both2x_s12000", "label": "両x2(隠れ4層・幅48)・12000ステップ", "sizes": [8, 48, 48, 48, 48, 4], "steps": 12000, "seed_subject": 22040, "seed_train": 22140},
    {"key": "width3x_s7200", "label": "幅x3(隠れ2層・幅72)・7200ステップ", "sizes": [8, 72, 72, 4], "steps": 7200, "seed_subject": 22050, "seed_train": 22150},
    {"key": "width2x_s14400", "label": "幅x2(隠れ2層・幅48)・14400ステップ", "sizes": [8, 48, 48, 4], "steps": 14400, "seed_subject": 22060, "seed_train": 22160},
    {"key": "width2x_s9600", "label": "幅x2(隠れ2層・幅48)・9600ステップ", "sizes": [8, 48, 48, 4], "steps": 9600, "seed_subject": 22070, "seed_train": 22170},
    # 第3波(第2波も回復点なし。第1・2波で回復段の検定一貫性が閾値に最も近づいたのは恒等段0.174の構成。
    # 恒等段が閾値の直上(0.15〜0.17)に来る学習長と、候補軸2(幅の変更)を足す)。
    {"key": "both2x_s10800", "label": "両x2(隠れ4層・幅48)・10800ステップ", "sizes": [8, 48, 48, 48, 48, 4], "steps": 10800, "seed_subject": 22080, "seed_train": 22180},
    {"key": "width3x_s8400", "label": "幅x3(隠れ2層・幅72)・8400ステップ", "sizes": [8, 72, 72, 4], "steps": 8400, "seed_subject": 22090, "seed_train": 22190},
    {"key": "width2x_s16800", "label": "幅x2(隠れ2層・幅48)・16800ステップ", "sizes": [8, 48, 48, 4], "steps": 16800, "seed_subject": 22200, "seed_train": 22300},
    {"key": "width2p5x_s14400", "label": "幅x2.5(隠れ2層・幅60)・14400ステップ", "sizes": [8, 60, 60, 4], "steps": 14400, "seed_subject": 22210, "seed_train": 22310},
)
CANDIDATE_KEYS = tuple(c["key"] for c in SEARCH_CANDIDATES)

# 本測定の被験体(探索の結果で凍結、FREEZEブロック9)。主判定は測った新規点の全て。
MAIN_POINTS = ("both2x_s10800",)
CONTROLS = m2.CONTROLS
BATCH = 16
LR = 0.05

# 提案(予備実測後に凍結、FREEZEブロック9)。標本規模とRは(M2)と同一から始める。
R = m2.R
N_X = m2.N_X
N_G = m2.N_G
THETAS = m2.THETAS

# 提案の乱数種の基点(既存17000の続き)。新規点は18000、19000、対照は20000、21000。各帯はR<=1000で重ならない。
SEED_BASE_SUBJECTS = (18000, 19000)
SEED_BASE_CONTROLS = {"control_pos": 20000, "control_neg": 21000}
BOOT_B = m2.BOOT_B
BOOT_SEED = 21500

VERDICT_RISE = m2.VERDICT_RISE
VERDICT_NO_RISE = m2.VERDICT_NO_RISE
MAIN_RULE = "測った新規点の全てで受理率差の区間の下端が0超なら「上昇した」、1点でも0超でなければ「上昇しなかった」"


def candidate_seeds(k: int) -> tuple:
    b, j = divmod(k, 10)
    return 22000 + 200 * b + 10 * j, 22100 + 200 * b + 10 * j


def candidate(key: str) -> dict:
    return next(c for c in SEARCH_CANDIDATES if c["key"] == key)


def grid_point(c: dict) -> dict:
    """候補構成を(M1-h)の格子点の形に直す(全12段を走査する(full)扱い)。"""
    return {"key": c["key"], "label": c["label"], "sizes": list(c["sizes"]), "seed_subject": c["seed_subject"], "seed_train": c["seed_train"], "mode": "full"}


def train_candidate(c: dict, *, steps=None):
    from .m1g import train_grid_subject

    return train_grid_subject(grid_point(c), TASK, steps=c["steps"] if steps is None else steps)


def consistency_max(per_theta: dict) -> float:
    return m2.consistency_max(per_theta)


def identity_nonclosed(identity_cons_max: float) -> bool:
    """恒等段が非閉包か(決定27): 検定標本の一貫性の掃引角最大が閾値0.15超。"""
    return identity_cons_max > IDENTITY_THRESHOLD


def modified_min_recovery(identity_cons_max: float, curve: dict) -> dict:
    """修正定義の回復点(決定27)。恒等段が閾値以下なら回復点なし、超なら(M1-h)と同じ最小回復容量。"""
    if not identity_nonclosed(identity_cons_max):
        return {"min_capacity": None, "rung": None, "recovered_lambdas": [], "status": "identity_closed", "identity_cons_max": identity_cons_max}
    out = dict(min_recovery(curve))
    out["identity_cons_max"] = identity_cons_max
    return out


def modified_classification(mr: dict) -> str:
    """修正定義の分類。回復点ありが(B)、恒等段が非閉包で回復なしが(C)、恒等段が閉包なら対象外。"""
    if mr["status"] == "recovered":
        return "B"
    if mr["status"] == "identity_closed":
        return "identity_closed"
    return "C"


def run_screen_part(key: str, *, steps=None) -> dict:
    """探索(a): 候補構成を学習して恒等段の検定標本プロファイルを測る。"""
    from .m1f import _stage_block
    from .m1g import identity_profile_of
    from .verdict import classify

    c = candidate(key)
    subject = train_candidate(c, steps=steps)
    prof = identity_profile_of(subject, TASK)
    blk = _stage_block(prof)
    cm = consistency_max(blk)
    return {
        "version": VERSION, "kind": "screen", "candidate": dict(c), "steps": c["steps"] if steps is None else steps,
        "scale": subject_scale(grid_point(c)), "identity_per_theta": blk, "identity_verdict": classify(prof),
        "identity_cons_max": cm, "identity_nonclosed": identity_nonclosed(cm),
    }


def run_ladder_part(key: str, *, use_scorer: bool = False, **kwargs) -> dict:
    """探索(b): (M1-h)と同一の容量階梯(全12段)を走らせ、修正定義の回復点を特定する。"""
    c = candidate(key)
    steps = kwargs.pop("steps", c["steps"])
    part = run_m1h_point(grid_point(c), TASK, steps=steps, use_scorer=use_scorer, **kwargs)
    return summarize_ladder({**part, "kind": "ladder", "m2r_version": VERSION})


def summarize_ladder(part: dict) -> dict:
    curve = curve_for_point(part, None)
    idc = consistency_max(part["identity_per_theta"])
    mr = modified_min_recovery(idc, curve)
    part["curve"] = curve
    part["modified_min_recovery"] = mr
    part["modified_classification"] = modified_classification(mr)
    return part


def kappa_from_ladder(part: dict) -> dict:
    """回復段の(kappa)。段は修正定義の最小回復容量の段、(lambda)は回復した(lambda)のうち最適化スコア最良。"""
    mr = part["modified_min_recovery"]
    if mr["status"] != "recovered":
        raise ValueError(f"{part['point_key']}は修正定義の回復点なし({mr['status']})")
    rung = mr["rung"]
    if rung == "linear16":
        raise ValueError("linear16の回復は(kappa)の(params)を部品に持たない(本件の想定外)")
    cands = [s for s in part["stages"] if s["rung"] == rung and s["verdict"] == VERDICT_A]
    best = min(cands, key=lambda s: s["opt_score"])
    idc = consistency_max(part["identity_per_theta"])
    rc = consistency_max(best["per_theta"])
    return {
        "point_key": part["point_key"], "rung": rung, "lam": best["lam"], "params": list(best["params"]),
        "identity_cons": idc, "recovered_cons": rc, "absorption": m2.absorption(idc, rc),
        "recovered_lambdas": mr["recovered_lambdas"],
    }


def params_sha(params) -> str:
    """(kappa)の(params)の(SHA-256)の先頭16桁((M2)と同一の計算)。"""
    return hashlib.sha256(json.dumps(list(params)).encode()).hexdigest()[:16]


def ladder_path(key: str, *, root: str = ROOT) -> str:
    return os.path.join(root, RESULTS, "search", f"ladder_{key}.json")


def load_kappa(key: str, *, root: str = ROOT) -> dict:
    with open(ladder_path(key, root=root), encoding="utf-8") as fh:
        part = json.load(fh)
    k = kappa_from_ladder(part)
    k["source"] = f"{RESULTS}/search/ladder_{key}.json"
    return k


def proposal_seed_base(part_key: str) -> int:
    if part_key in SEED_BASE_CONTROLS:
        return SEED_BASE_CONTROLS[part_key]
    return SEED_BASE_SUBJECTS[MAIN_POINTS.index(part_key)]


def run_arm(subject, base: int, *, r: int = R, n_x: int = N_X, n_g: int = N_G, thetas=THETAS) -> list:
    return [m2.propose(subject, base + i, n_x=n_x, n_g=n_g, thetas=thetas) for i in range(r)]


def run_main_part(part_key: str, *, r: int = R, n_x: int = N_X, n_g: int = N_G, thetas=THETAS, steps=None, root: str = ROOT, base=None) -> dict:
    """本測定の部品1つ。新規被験体は(kappa)なし/付きを同一乱数種で測る。対照は(M2)と同一の被験体。"""
    base_seed = proposal_seed_base(part_key) if base is None else base
    head = {"version": VERSION, "part_key": part_key, "r": r, "n_x": n_x, "n_g": n_g, "thetas": list(thetas), "seed_base": base_seed}
    if part_key in CONTROLS:
        arm = run_arm(m2.control_subject(part_key), base_seed, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
        return {**head, "kind": "control", "arm": arm, "summary": m2.arm_summary(arm)}
    c = candidate(part_key)
    k = load_kappa(part_key, root=root)
    subject = train_candidate(c, steps=steps)
    plain = run_arm(subject, base_seed, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    kap = run_arm(m2.kappa_subject(subject, k["rung"], k["params"]), base_seed, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    diff = m2.paired_difference(plain, kap, b=BOOT_B, seed=BOOT_SEED)
    return {
        **head, "kind": "subject", "candidate": dict(c),
        "kappa": {kk: vv for kk, vv in k.items() if kk != "params"}, "kappa_params_sha": params_sha(k["params"]),
        "plain": plain, "with_kappa": kap,
        "plain_summary": m2.arm_summary(plain), "kappa_summary": m2.arm_summary(kap),
        "difference": diff, "verdict": m2.rise_verdict(diff),
    }


def main_verdict(verdicts: dict) -> str:
    """主判定(決定26の形式の引き継ぎ): 測った新規点の全てで上昇なら「上昇した」。"""
    if not verdicts:
        raise ValueError("測った新規点が無い")
    return VERDICT_RISE if all(v == VERDICT_RISE for v in verdicts.values()) else VERDICT_NO_RISE


def assemble_report(parts: dict, *, search: dict, root: str = ROOT, generated=None) -> dict:
    controls = {k: parts[k]["summary"] for k in CONTROLS}
    subj = {}
    for key in MAIN_POINTS:
        p = parts[key]
        k = load_kappa(key, root=root)
        subj[key] = {
            "point_key": key, "candidate": p["candidate"], "kappa": p["kappa"], "kappa_params_sha": p["kappa_params_sha"],
            "identity_cons": k["identity_cons"], "recovered_cons": k["recovered_cons"], "absorption": k["absorption"],
            "plain": p["plain_summary"], "with_kappa": p["kappa_summary"], "difference": p["difference"], "verdict": p["verdict"],
        }
    verdicts = {k: subj[k]["verdict"] for k in MAIN_POINTS}
    return {
        "version": VERSION,
        "generated": generated,
        "protocol": {"r": R, "n_x": N_X, "n_g": N_G, "thetas": list(THETAS), "task": TASK, "identity_threshold": IDENTITY_THRESHOLD},
        "search": search,
        "controls": controls,
        "subjects": subj,
        "absorption_table": [
            {"point_key": k, "rung": subj[k]["kappa"]["rung"], "lam": subj[k]["kappa"]["lam"], "identity_cons": subj[k]["identity_cons"], "recovered_cons": subj[k]["recovered_cons"], "absorption": subj[k]["absorption"]}
            for k in MAIN_POINTS
        ],
        "main_verdicts": verdicts,
        "main_verdict": main_verdict(verdicts),
        "main_verdict_rule": MAIN_RULE,
    }
