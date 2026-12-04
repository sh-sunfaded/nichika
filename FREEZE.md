# FREEZE.md: 凍結記録(2026-12-03)

M1-c時点の測定・判定定数の封印。設計書1.9(封印)に基づく。
JSONブロックは tests/test_freeze.py が読み、SHA-256の再計算と定数の突合を行う。

## 凍結の根拠(要約)

3対照の経験較正(20乱数種x4掃引=80点/対照)で分離帯を確定した。
陽性対照は一貫性・準同型性とも最大0.0000、較正比1.0000。陰性対照(乱数NN)
は一貫性の最小0.9425、準同型性の最大0.1514、較正比の最小0.1225。
消極対照は較正比0.0000。これらの分離帯から閾値を採決した。

## 未凍結の部品

2026-12-03時点で未実装の部品はない。分布測定(エネルギー距離)と
ブートストラップ区間は同日実装のうえ別凍結ブロック(m1c-stats-2026-12-03)
で封印した。

## 封印ブロック

```json
{
  "version": "m1c-2026-12-03",
  "thresholds": {
    "consistency_ceiling": 0.15,
    "hom_ceiling": 0.10,
    "nontrivial_ratio_floor": 0.05
  },
  "sweep": {
    "thetas": [0.05, 0.1, 0.2, 0.4],
    "n_x": 40,
    "n_g": 30
  },
  "acceptance": "all-theta",
  "cross_null": {
    "rule": "(i+7)%n_g",
    "role": "report-only"
  },
  "controls": {
    "positive": "ExactProductSubject",
    "negative": "MLPSubject [8,12,12,4]",
    "passive": "ConstantSubject (0.3,0.4,-0.5,0.2)"
  },
  "calibration": "2*sin(theta/4)",
  "task1_shift_layers": "tercile by |q1-E|+|q2-E|",
  "task2": {
    "mode": "action",
    "injection": "left-multiplication on vector argument",
    "q": "fixed (conditioning)",
    "angles_rad": [0.4, 1.4, 2.8],
    "axis": [0.2, 0.5, 0.8]
  },
  "subject_training": {
    "hidden": [8, 24, 24, 4],
    "steps": [1200, 6000],
    "batch": 16,
    "lr": 0.05
  },
  "capacity_probe": {
    "theta": 0.2,
    "n_g": 10,
    "n_x": 10,
    "iters": 60
  },
  "analysis_files": {
    "nichika/__init__.py": "3fdd69cec394581802fb2127b1c0ee4de5be1ef63409efad5b9b3950b2e7caf3",
    "nichika/__main__.py": "13a1a5b340cdcfc1902b62be90e508c7c71886000d5bf087e7854aadf09fb35e",
    "nichika/capacity.py": "dedf3889301d7e028cfa51eaaa0ba3e84d367854b54970e38091ea31bdae6268",
    "nichika/cli.py": "851932566ed1837b614ec4b634f9697fe437d88126e48a966a6c80cebad2333b",
    "nichika/m1c.py": "50cb4995c6c9936498098606ad02427a6516376ae24af5964caf8fa00eb27bbd",
    "nichika/m1d.py": "36c5d815b63ddc88a847fe2618667aceb1eb95f6979f4fcc29b5d827ff4a024e",
    "nichika/m1e.py": "483b1c470b7f0981f9f2445b8ed1bf11406e357cf64c2b95c4144da86f4a650e",
    "nichika/m1f.py": "cd926dc8912be3eec7df7150d6c28225575b090c64e80c215ef47b56d84b772d",
    "nichika/measure.py": "e517314bacf7a4431a798fbc5b12eefe1544495d1ca23fea5868ce58d4fb4048",
    "nichika/quat.py": "68998807afb5254ada3f7388d24f40cde66bbe720c6b343ab826bfee2823706a",
    "nichika/rungs.py": "e00f930577743e448e293c7deb588f360b5dd2ee44cc668dee61bd7cbfa25b96",
    "nichika/stats.py": "5acc0b9a19f982a124276e7ae3c4dd9d1c4e351ecc34aa4a3c357b22c6fd10ee",
    "nichika/subjects.py": "2b8a2ebe3eb2784bb5dc5f358925d32e7fa204dcf7a95e6058e61bb1d5113099",
    "nichika/verdict.py": "9e5a22202b6b55e5e07694ee12487a06e0eef59211262e87a50b9aaeb9f15317"
  }
}
```


## 別凍結ブロック(分布測定・ブートストラップ・M1-cランナー)

設計書1.5・1.7に事前規定されていた統計器の実装確定分(2026-12-03)。
tests/test_freeze.py が定数のコード突合を行う。

```json
{
  "version": "m1c-stats-2026-12-03",
  "bootstrap": {
    "B": 2000,
    "method": "percentile",
    "ci": 0.95,
    "levels": {
      "x": "resampled once per iteration, shared across units",
      "unit": {"consistency": "gamma", "hom": "pair"}
    }
  },
  "distribution_measurement": {
    "statistic": "energy_distance",
    "space": "quaternion R4 with qdist",
    "composite": "transport of gamma*h at x_j",
    "group_product": "delta^gamma(x_j) * delta^eta(x_j), same x, elementwise",
    "aggregation": "median over pairs per theta"
  },
  "m1c_runner": {
    "tasks": ["product", "action"],
    "steps": [1200, 6000],
    "sizes": [8, 24, 24, 4],
    "batch": 16,
    "lr": 0.05,
    "task2_q": {"angles_rad": [0.4, 1.4, 2.8], "axis": [0.2, 0.5, 0.8]},
    "task1_layers": "tercile by radius, medians only, no bootstrap",
    "seeds": {
      "subject": "100+steps",
      "train": "200+steps",
      "mse": "300+steps",
      "measure_task1": "400+steps",
      "measure_task2": "500+10*angle_index+steps",
      "bootstrap_task1": "600+steps",
      "bootstrap_task2": "700+10*angle_index+steps"
    }
  }
}
```

## 別凍結ブロック3(M1-dドリフト観測ランナー)

チェックポイント一括モード(2026-12-03実装)。1本の連続学習の各到達点を
同一の測定乱数列で測る(対応のある曲線)。tests/test_freeze.py が突合する。

```json
{
  "version": "m1d-runner-2026-12-03",
  "schedule": [300, 600, 1200, 2400, 4800, 9600, 19200],
  "training": {"batch": 16, "lr": 0.05, "continuous": true},
  "paired_measurement": "same measurement seed across checkpoints",
  "task2": {"angle_index": 1, "angle_rad": 1.4, "note": "drift curve at middle angle only"},
  "seeds": {
    "subject": 9000,
    "train": 9100,
    "mse": 9200,
    "measure_task1": 9300,
    "measure_task2": 9400,
    "bootstrap_task1": 9500,
    "bootstrap_task2": 9600
  }
}
```

## 別凍結ブロック4(M1-e容量曲線ランナー)

(B)(C)分離の容量曲線(2026-12-04実装)。被験体はM1-dドリフト曲線の
最終チェックポイント(19200ステップ)と同一重み(同じ乱数種で再構築した
連続学習)。判定は凍結判定器(classify)を線形段のプロファイルに直接適用し、
判定式は1つも追加しない。tests/test_freeze.py が突合する。

```json
{
  "version": "m1e-runner-2026-12-04",
  "subject": {
    "steps": 19200,
    "sizes": [8, 24, 24, 4],
    "note": "m1d最終チェックポイントと同一重み(subject=9000/train=9100の連続学習)"
  },
  "training": {"batch": 16, "lr": 0.05},
  "optimization": {
    "iters": 1200,
    "sigma": {"initial": 0.15, "anneal": "half per 100 iters", "floor": 0.01},
    "opt_n_x": 10,
    "opt_n_g": 10,
    "score": "max consistency over thetas",
    "ratio_guard": "NONTRIVIAL_RATIO_FLOOR (0.05)",
    "seed": 9700
  },
  "measurement": {"seed": 9701, "paired": "identity and linear stages share one seed"},
  "stages": ["identity", "linear16"],
  "classification": {"B": "linear profile classified A", "else": "UNSEPARATED_LINEAR"}
}
```

## 別凍結ブロック5(M1-f高段容量曲線ランナー)

容量階梯の高段(2026-12-04実装・設計書1.22採決)。中間段=実アフィン写像
(20パラメータ)、最上段=単隠れ四元数層(24/48/96パラメータ)。正則化は
恒等減衰(スコアにlambda倍の恒等距離を加算)。16点はM1-e凍結プロトコル
(ブロック4)の再現で取り、判定は凍結判定器(classify)を各段の検定標本
プロファイルに直接適用する(判定式の追加なし)。tests/test_freeze.py が突合する。

```json
{
  "version": "m1f-runner-2026-12-04",
  "subject": {
    "steps": 19200,
    "sizes": [8, 24, 24, 4],
    "note": "m1d最終チェックポイントと同一重み(subject=9000/train=9100の連続学習)"
  },
  "training": {"batch": 16, "lr": 0.05},
  "task2": {"angle_index": 1, "angle_rad": 1.4},
  "curve_points": ["linear16", "affine20", "hidden24", "hidden48", "hidden96"],
  "rungs": {
    "affine20": {"params": 20, "form": "normalize(A*u + b)"},
    "hidden24": {"params": 24, "hidden_width": 2, "form": "normalize(sum_j v_j * phi(w_j * u + c_j))"},
    "hidden48": {"params": 48, "hidden_width": 4},
    "hidden96": {"params": 96, "hidden_width": 8},
    "activation": "componentwise ReLU on all 4 components including the real part",
    "identity_init": "ReLU pair: unit0=(w=E,c=0,v=E) and unit1=(w=-E,c=0,v=-E), other units zero"
  },
  "linear16": {
    "iters": 1200,
    "sigma": 0.15,
    "opt_n_x": 10,
    "opt_n_g": 10,
    "seed": 9700,
    "measure_seed": 9701,
    "note": "M1-e凍結プロトコルの再現(ブロック4と同一設定)"
  },
  "optimization": {
    "iters": 400,
    "sigma": {"initial": 0.15, "anneal": "half per 100 iters", "floor": 0.01},
    "opt_n_x": 40,
    "opt_n_g": 30,
    "lambdas": [0.0, 0.01, 0.1],
    "regularization": "identity decay: score = max consistency over thetas + lambda * identity_distance",
    "ratio_guard": "NONTRIVIAL_RATIO_FLOOR (0.05)",
    "seeds": {"opt_sample": 9800, "proposal": "opt_sample+1 (shared across all (rung, lambda))"}
  },
  "measurement": {
    "seed": 9802,
    "paired": "identity, linear16-remeasure and all high stages share one seed"
  },
  "classification": {
    "B": "some curve point classified A at any lambda",
    "C": "no recovery at any curve point"
  },
  "preregistration": "高段の全掃引点で検定標本の回復なし=その被験体は分類(C)確定。合成回帰の境界被験体が(C)なら打ち切り基準の条件1の成立(1/3)まで登録。判定(B)の場合は1.11の予測登録へ(追加の採決は不要)。",
  "preliminary_check": {
    "detection_power": {
      "subject": "same-family distortion of ExactProductSubject (seed=123, scale=0.1)",
      "values": [0.1177, 0.0305],
      "note": "affine20: [identity consistency, optimized consistency] at full frozen scale"
    },
    "lambda_constraint": {
      "0.01": "unconstrained (penalty 0.186)",
      "0.1": "constrained (penalty 0.041)",
      "1.0": "fully pinned to identity (penalty 0.000)"
    }
  }
}
```
