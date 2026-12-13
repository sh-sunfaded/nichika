"""M2再照合の2点目(FREEZE.mdブロック10の対象、TASK-M2R.md第8節の判断ゲートで本人が追加を選んだ件)。

ブロック9(m2r-runner-2026-12-06)と nichika/m2r.py は封印のまま変更しない。本モジュールは m2r を呼ぶだけで、
- 探索の追加候補(第4波以降、乱数種は m2r.candidate_seeds の続きの候補番号12以降)、
- 2点目の被験体の本測定(提案乱数種の基点19000、ブロック9で予約済み)、
- 1点目(ブロック9の部品をそのまま使う)と2点目を合わせた主判定の組立
を足す。受理器・提案の単位・標本規模・対照・区間の形式・主判定の規則はブロック9と同一。
"""
from . import m2, m2r

VERSION = "m2r2-2026-12-14"
RESULTS = m2r.RESULTS
TASK = m2r.TASK


def _cand(k: int, key: str, label: str, sizes, steps: int) -> dict:
    s, t = m2r.candidate_seeds(k)
    return {"key": key, "label": label, "sizes": list(sizes), "steps": steps, "seed_subject": s, "seed_train": t}


_B4 = [8, 48, 48, 48, 48, 4]
_W2 = [8, 48, 48, 4]
_W3 = [8, 72, 72, 4]
_W25 = [8, 60, 60, 4]

# 第4波(候補番号12〜19)。第1〜3波では、恒等段が閾値0.15の直上(0.15〜0.157)の構成だけが回復点を持った。
# 恒等段がその帯に入る学習長を両x2・幅x3・幅x2.5で狙い、1点目と同じ構成を別の乱数種で学習した構成も足す。
EXTRA_CANDIDATES = (
    _cand(12, "both2x_s10200", "両x2(隠れ4層・幅48)・10200ステップ", _B4, 10200),
    _cand(13, "both2x_s11400", "両x2(隠れ4層・幅48)・11400ステップ", _B4, 11400),
    _cand(14, "width3x_s9000", "幅x3(隠れ2層・幅72)・9000ステップ", _W3, 9000),
    _cand(15, "width2x_s21600", "幅x2(隠れ2層・幅48)・21600ステップ", _W2, 21600),
    _cand(16, "both2x_s10800b", "両x2(隠れ4層・幅48)・10800ステップ(別の乱数種)", _B4, 10800),
    _cand(17, "width2p5x_s16800", "幅x2.5(隠れ2層・幅60)・16800ステップ", _W25, 16800),
    _cand(18, "width2x_s19200", "幅x2(隠れ2層・幅48)・19200ステップ(別の乱数種)", _W2, 19200),
    _cand(19, "both2x_s10500", "両x2(隠れ4層・幅48)・10500ステップ", _B4, 10500),
)
EXTRA_KEYS = tuple(c["key"] for c in EXTRA_CANDIDATES)
ALL_CANDIDATES = tuple(m2r.SEARCH_CANDIDATES) + EXTRA_CANDIDATES

# 本測定の被験体。1点目はブロック9の封印どおり、2点目は追加探索の結果で凍結(ブロック10)。
FIRST_POINTS = tuple(m2r.MAIN_POINTS)
SECOND_POINTS = ("both2x_s11400",)
MAIN_POINTS = FIRST_POINTS + SECOND_POINTS
CONTROLS = m2r.CONTROLS


def candidate(key: str) -> dict:
    return next(c for c in ALL_CANDIDATES if c["key"] == key)


def run_screen_part(key: str, *, steps=None) -> dict:
    """探索(a)(m2r.run_screen_part と同一の手順を追加候補へ)。"""
    from .m1f import _stage_block
    from .m1g import identity_profile_of
    from .m1h import subject_scale
    from .verdict import classify

    c = candidate(key)
    subject = m2r.train_candidate(c, steps=steps)
    prof = identity_profile_of(subject, TASK)
    blk = _stage_block(prof)
    cm = m2r.consistency_max(blk)
    return {
        "version": VERSION, "kind": "screen", "candidate": dict(c), "steps": c["steps"] if steps is None else steps,
        "scale": subject_scale(m2r.grid_point(c)), "identity_per_theta": blk, "identity_verdict": classify(prof),
        "identity_cons_max": cm, "identity_nonclosed": m2r.identity_nonclosed(cm),
    }


def run_ladder_part(key: str, *, use_scorer: bool = False, **kwargs) -> dict:
    """探索(b)(m2r.run_ladder_part と同一の手順を追加候補へ)。"""
    from .m1h import run_m1h_point

    c = candidate(key)
    steps = kwargs.pop("steps", c["steps"])
    part = run_m1h_point(m2r.grid_point(c), TASK, steps=steps, use_scorer=use_scorer, **kwargs)
    return m2r.summarize_ladder({**part, "kind": "ladder", "m2r_version": VERSION})


def load_kappa(key: str) -> dict:
    return m2r.load_kappa(key)


def proposal_seed_base(part_key: str) -> int:
    if part_key in m2r.SEED_BASE_CONTROLS:
        return m2r.SEED_BASE_CONTROLS[part_key]
    return m2r.SEED_BASE_SUBJECTS[MAIN_POINTS.index(part_key)]


def run_main_part(part_key: str, *, r: int = m2r.R, n_x: int = m2r.N_X, n_g: int = m2r.N_G, thetas=m2r.THETAS, steps=None, base=None) -> dict:
    """2点目の本測定の部品(m2r.run_main_part と同一の手順、被験体は追加候補から)。"""
    if part_key not in SECOND_POINTS:
        raise ValueError(f"{part_key}は2点目の被験体ではない(1点目と対照はブロック9の部品を使う)")
    base_seed = proposal_seed_base(part_key) if base is None else base
    c = candidate(part_key)
    k = load_kappa(part_key)
    subject = m2r.train_candidate(c, steps=steps)
    plain = m2r.run_arm(subject, base_seed, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    kap = m2r.run_arm(m2.kappa_subject(subject, k["rung"], k["params"]), base_seed, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    diff = m2.paired_difference(plain, kap, b=m2r.BOOT_B, seed=m2r.BOOT_SEED)
    return {
        "version": VERSION, "part_key": part_key, "r": r, "n_x": n_x, "n_g": n_g, "thetas": list(thetas), "seed_base": base_seed,
        "kind": "subject", "candidate": dict(c),
        "kappa": {kk: vv for kk, vv in k.items() if kk != "params"}, "kappa_params_sha": m2r.params_sha(k["params"]),
        "plain": plain, "with_kappa": kap,
        "plain_summary": m2.arm_summary(plain), "kappa_summary": m2.arm_summary(kap),
        "difference": diff, "verdict": m2.rise_verdict(diff),
    }


def assemble_report(parts: dict, *, search: dict, generated=None) -> dict:
    """1点目と2点目を合わせた組立。主判定は測った新規点の全て(ブロック9の規則のまま)。"""
    controls = {k: parts[k]["summary"] for k in CONTROLS}
    subj = {}
    for key in MAIN_POINTS:
        p = parts[key]
        k = load_kappa(key)
        subj[key] = {
            "point_key": key, "order": 1 if key in FIRST_POINTS else 2, "seed_base": p["seed_base"],
            "candidate": p["candidate"], "kappa": p["kappa"], "kappa_params_sha": p["kappa_params_sha"],
            "identity_cons": k["identity_cons"], "recovered_cons": k["recovered_cons"], "absorption": k["absorption"],
            "plain": p["plain_summary"], "with_kappa": p["kappa_summary"], "difference": p["difference"], "verdict": p["verdict"],
        }
    verdicts = {k: subj[k]["verdict"] for k in MAIN_POINTS}
    return {
        "version": VERSION,
        "generated": generated,
        "protocol": {"r": m2r.R, "n_x": m2r.N_X, "n_g": m2r.N_G, "thetas": list(m2r.THETAS), "task": TASK, "identity_threshold": m2r.IDENTITY_THRESHOLD},
        "first_report": f"{RESULTS}/m2r-report.json",
        "search": search,
        "controls": controls,
        "subjects": subj,
        "absorption_table": [
            {"point_key": k, "rung": subj[k]["kappa"]["rung"], "lam": subj[k]["kappa"]["lam"], "identity_cons": subj[k]["identity_cons"], "recovered_cons": subj[k]["recovered_cons"], "absorption": subj[k]["absorption"]}
            for k in MAIN_POINTS
        ],
        "main_verdicts": verdicts,
        "main_verdict": m2r.main_verdict(verdicts),
        "main_verdict_rule": m2r.MAIN_RULE,
    }
