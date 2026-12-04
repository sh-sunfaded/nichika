"""コマンドライン入口。demo で両タスクの実演、m1c〜m1g で各本測定を走らせる。"""
import argparse
import json
import sys

from .capacity import capacity_probe
from .m1c import run_m1c
from .m1d import run_m1d
from .m1e import run_m1e
from .m1f import ITERS as M1F_ITERS
from .m1f import run_m1f
from .m1g import GRID as M1G_GRID
from .m1g import run_m1g_point
from .measure import DEFAULT_THETAS, TASK2_ANGLES_RAD, TASK2_AXIS, measure
from .quat import rotation_q
from .stats import B_DEFAULT
from .subjects import ConstantSubject, ExactActionSubject, ExactProductSubject, MLPSubject
from .verdict import classify

_VERDICT_TEXT = {
    "A": "A(H1受理)",
    "NON_CLOSURE": "非閉包",
    "D": "D(収縮型)",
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
            "note": "判定文言は凍結版(2026-12-03)",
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
    print("Nichika 実演(判定文言は凍結版・2026-12-03)")
    for theta in thetas:
        print(f"\ntheta={theta}")
        print("被験体 | 非自明性 | 一貫性 | 準同型性 | クロス帰無 | 判定")
        for name, profile, verdict in rows:
            m = profile[float(theta)]
            print(f"{name} | {m.nontriv_med:.3f} | {m.consistency_med:.2f} | {m.hom_med:.2f} | {m.cross_null_med:.2f} | {_VERDICT_TEXT[verdict]}")
    print("\n本被験体の容量探針(恒等/両側ラッパー/固定線形写像):")
    cap = capacity_probe(main_subject, theta=0.2, seed=seed + 5)
    print(f"  一貫性: {cap.identity_consistency:.3f} / {cap.two_sided_consistency:.3f} / {cap.linear_consistency:.3f}")
    print(f"  非自明性(較正比): {cap.identity_nontriv_ratio:.3f} / {cap.linear_nontriv_ratio:.3f}")

    # 第2標準タスク(回転の作用回帰・案alpha): 注入=ベクトル引数への左掛け・q固定
    q_mid = rotation_q(TASK2_ANGLES_RAD[1], TASK2_AXIS)
    action_main = MLPSubject([8, 24, 24, 4], seed=seed)
    action_main.train(steps=steps, batch=batch, lr=lr, seed=seed + 1, task="action")
    action_mse = action_main.mean_squared_error(seed=seed + 2, task="action")
    subjects2 = [
        ("陽性対照(厳密な共役作用)", ExactActionSubject()),
        ("陰性対照(乱数NN)", MLPSubject([8, 12, 12, 4], seed=seed + 3)),
        ("消極対照(定数NN)", ConstantSubject()),
        (f"本被験体(学習済みMLP・作用回帰、MSE {action_mse:.3f})", action_main),
    ]
    rows2 = []
    for name, f in subjects2:
        profile = measure(f, thetas=thetas, seed=seed + 6, mode="action", q=q_mid)
        rows2.append((name, profile, classify(profile)))
    if json_output:
        payload["task2"] = {
            "mode": "action",
            "injection": "left-multiplication on vector argument (fixed q)",
            "q_rotation_angle_rad": TASK2_ANGLES_RAD[1],
            "subjects": [
                {"name": name, "verdict": verdict, "per_theta": {str(k): vars(v) for k, v in profile.items()}}                for name, profile, verdict in rows2
            ],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return 0
    print(f"\n第2標準タスク(回転の作用回帰): q固定(回転角{TASK2_ANGLES_RAD[1]} rad)・ベクトル引数への左掛け")
    for name, profile, verdict in rows2:
        m = profile[float(thetas[-1])]
        print(f"{name} | 一貫性 {m.consistency_med:.2f} | {_VERDICT_TEXT[verdict]}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="nichika", description="学習済みネットの閉包測定器")
    parser.add_argument("command", choices=["demo", "m1c", "m1d", "m1e", "m1f", "m1g"], help="demo: 実演 / m1c: 本測定(1条件) / m1d: ドリフト曲線 / m1e: 容量曲線 / m1f: 高段容量曲線 / m1g: 漸近容量曲線(格子点指定)")
    parser.add_argument("--steps", type=int, default=1200, help="本被験体の学習ステップ数(m1c)")
    parser.add_argument("--seed", type=int, default=42, help="乱数種(demo)")
    parser.add_argument("--json", action="store_true", help="JSON出力(demo)")
    parser.add_argument("--task", choices=["product", "action"], default="product", help="m1c/m1d/m1e/m1f/m1g: 標準タスク")
    parser.add_argument("--point", choices=[p["key"] for p in M1G_GRID], default=None, help="m1g: 格子点(凍結4点格子)")
    parser.add_argument("--n-x", type=int, default=40, help="m1c/m1d/m1e/m1f: 入力サンプル数")
    parser.add_argument("--n-g", type=int, default=30, help="m1c/m1d/m1e/m1f: 攪動数")
    parser.add_argument("--B", type=int, default=B_DEFAULT, help="m1c/m1d: ブートストラップ反復数")
    parser.add_argument("--thetas", type=str, default=None, help="m1c/m1d/m1e/m1f: 掃引角のカンマ区切り(既定は凍結値)")
    parser.add_argument("--schedule", type=str, default=None, help="m1d: チェックポイントのカンマ区切り(既定は凍結値)")
    parser.add_argument("--opt-iters", type=int, default=None, help="m1e/m1f: ゲージ山登りの反復数(既定は各ランナーの凍結値)")
    args = parser.parse_args(argv)
    thetas = tuple(float(t) for t in args.thetas.split(",")) if args.thetas else DEFAULT_THETAS
    if args.command == "m1c":
        report = run_m1c(args.task, args.steps, thetas=thetas, n_x=args.n_x, n_g=args.n_g, B=args.B)
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return 0
    if args.command == "m1d":
        schedule = tuple(int(s) for s in args.schedule.split(",")) if args.schedule else None
        kwargs = {"thetas": thetas, "n_x": args.n_x, "n_g": args.n_g, "B": args.B}
        if schedule is not None:
            kwargs["schedule"] = schedule
        report = run_m1d(args.task, **kwargs)
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return 0
    if args.command == "m1e":
        report = run_m1e(
            args.task,
            steps=19200,
            thetas=thetas,
            n_x=args.n_x,
            n_g=args.n_g,
            iters=args.opt_iters if args.opt_iters is not None else 1200,
        )
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return 0
    if args.command == "m1f":
        report = run_m1f(
            args.task,
            steps=19200,
            thetas=thetas,
            n_x=args.n_x,
            n_g=args.n_g,
            iters=args.opt_iters if args.opt_iters is not None else M1F_ITERS,
        )
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return 0
    if args.command == "m1g":
        if args.point is None:
            parser.error("m1g には --point が要ります(格子点は FREEZE.md ブロック6)")
        point = next(p for p in M1G_GRID if p["key"] == args.point)
        report = run_m1g_point(point, args.task, steps=19200, thetas=thetas, n_x=args.n_x, n_g=args.n_g)
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return 0
    return run_demo(steps=args.steps, seed=args.seed, json_output=args.json)


if __name__ == "__main__":
    sys.exit(main())
