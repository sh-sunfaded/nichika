"""コマンドライン入口。python -m nichika demo で4被験体の実演を走らせる。"""
import argparse
import json
import sys

from .capacity import capacity_probe
from .measure import DEFAULT_THETAS, measure
from .subjects import ConstantSubject, ExactProductSubject, MLPSubject
from .verdict import classify

_VERDICT_TEXT = {
    "A": "A(H1受理・仮)",
    "NON_CLOSURE": "非閉包(仮)",
    "D": "D(収縮型・仮)",
}


def run_demo(steps=1200, batch=16, lr=0.05, seed=42, thetas=DEFAULT_THETAS, json_output=False):
    main_subject = MLPSubject([8, 24, 24, 4], seed=seed)
    main_subject.train(steps=steps, batch=batch, lr=lr, seed=seed + 1)
    mse = main_subject.mean_squared_error(seed=seed + 2)
    subjects = [
        ("陽性対照(ハミルトン積)", ExactProductSubject()),
        ("陰性対照(乱数NN)", MLPSubject([8, 12, 12, 4], seed=seed + 3)),
        ("消極対照(定数NN)", ConstantSubject()),
        (f"本被験体(学習済みMLP、MSE {mse:.3f})", main_subject),
    ]
    rows = []
    for name, f in subjects:
        profile = measure(f, thetas=thetas, seed=seed + 4)
        rows.append((name, profile, classify(profile)))
    if json_output:
        payload = {
            "note": "判定文言は凍結前・仮",
            "subjects": [
                {
                    "name": name,
                    "verdict": verdict,
                    "per_theta": {str(k): vars(v) for k, v in profile.items()},
                }
                for name, profile, verdict in rows
            ],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return 0
    print("Nichika 実演(判定文言は凍結前・仮)")
    for theta in thetas:
        print(f"\ntheta={theta}")
        print("被験体 | 非自明性 | 一貫性 | 準同型性 | クロス帰無 | 判定(仮)")
        for name, profile, verdict in rows:
            m = profile[float(theta)]
            print(f"{name} | {m.nontriv_med:.3f} | {m.consistency_med:.2f} | {m.hom_med:.2f} | {m.cross_null_med:.2f} | {_VERDICT_TEXT[verdict]}")
    print("\n本被験体の容量探針(恒等/両側ラッパー/固定線形写像):")
    cap = capacity_probe(main_subject, theta=0.2, seed=seed + 5)
    print(f"  一貫性: {cap.identity_consistency:.3f} / {cap.two_sided_consistency:.3f} / {cap.linear_consistency:.3f}")
    print(f"  非自明性(較正比): {cap.identity_nontriv_ratio:.3f} / {cap.linear_nontriv_ratio:.3f}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="nichika", description="学習済みネットの閉包測定器(判定は凍結前・仮)")
    parser.add_argument("command", choices=["demo"], help="demo: 4被験体の実演")
    parser.add_argument("--steps", type=int, default=1200, help="本被験体の学習ステップ数")
    parser.add_argument("--seed", type=int, default=42, help="乱数種")
    parser.add_argument("--json", action="store_true", help="JSON出力")
    args = parser.parse_args(argv)
    return run_demo(steps=args.steps, seed=args.seed, json_output=args.json)


if __name__ == "__main__":
    sys.exit(main())
