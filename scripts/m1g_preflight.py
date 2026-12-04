"""M1-g予備実測(検出力・(λ)拘束)の切り出し実行。FREEZE.mdブロック6のpreliminary_checkの正本。

使い方(実機・サンドボックスともにrepo根から):
    python3 scripts/m1g_preflight.py <rung> [iters]

<rung>は漸近段(hidden192/hidden384/hidden96x2/hidden192x2)または旧段。
検体は(M1-f)と同じ同族歪み(ExactProductSubjectへ実アフィン、乱数種123・倍率0.1)。
出力はJSON1行: 恒等段の一貫性と最適化後の一貫性・受理数・罰項。
"""
import json
import random
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from nichika.measure import DEFAULT_THETAS
from nichika.quat import normalize
from nichika.rungs import (
    PARAMS_BY_RUNG,
    build_opt_cache,
    high_optimize,
    identity_params,
    make_kappa,
)
from nichika.subjects import ExactProductSubject


def distorted_subject(seed: int = 123, scale: float = 0.1):
    """既知の同族歪み(実アフィン)を施した被験体(検出力の陽性対照)。"""
    rng = random.Random(seed)
    params = tuple(p + rng.gauss(0.0, scale) for p in identity_params("affine20"))
    kappa = make_kappa("affine20", params)

    def subject(x):
        return kappa(tuple(ExactProductSubject()(x)))

    return subject


def main() -> int:
    rung = sys.argv[1]
    iters = int(sys.argv[2]) if len(sys.argv) > 2 else 800
    lam = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    if rung not in PARAMS_BY_RUNG:
        print(json.dumps({"error": f"未知の段: {rung}"}))
        return 1
    subject = distorted_subject()
    cache = build_opt_cache(subject, thetas=DEFAULT_THETAS, opt_n_x=40, opt_n_g=30, seed=9800, mode="product")
    base = high_optimize(subject, rung=rung, lam=lam, thetas=DEFAULT_THETAS, iters=0, seed=9800, mode="product", cache=cache)
    opt = high_optimize(subject, rung=rung, lam=lam, thetas=DEFAULT_THETAS, iters=iters, seed=9800, mode="product", cache=cache)
    print(
        json.dumps(
            {
                "rung": rung,
                "params": PARAMS_BY_RUNG[rung],
                "iters": iters,
                "lam": lam,
                "identity_cons_max": base.opt_cons_max,
                "opt_cons_max": opt.opt_cons_max,
                "accepts": opt.accepts,
                "penalty": opt.penalty,
                "recovered": opt.opt_cons_max < 0.8 * base.opt_cons_max,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
