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
    "nichika/cli.py": "80424c9b9fa9f046807d3c7b70a2588c853642c84469694d5e48be2f892a2075",
    "nichika/m1c.py": "50cb4995c6c9936498098606ad02427a6516376ae24af5964caf8fa00eb27bbd",
    "nichika/m1d.py": "36c5d815b63ddc88a847fe2618667aceb1eb95f6979f4fcc29b5d827ff4a024e",
    "nichika/m1e.py": "483b1c470b7f0981f9f2445b8ed1bf11406e357cf64c2b95c4144da86f4a650e",
    "nichika/m1f.py": "ed1109aa23c34944266816442824cd7e0e08564761c8363c0c64f994932a4acb",
    "nichika/m1g.py": "1491b46296a9ca76f938612bf1d031e9b95c2fdb27ead5bc2e08c3bc5a323ae9",
    "nichika/m1h.py": "a4d0e27ae5bcb4a9e743a675e433cd39e2879380102a2166942248ba46aae50e",
    "nichika/m2.py": "821ee911bf61976d4733ec59211c5eb0ec2a9e66408f9ae57dff550d5a35592f",
    "nichika/measure.py": "e517314bacf7a4431a798fbc5b12eefe1544495d1ca23fea5868ce58d4fb4048",
    "nichika/quat.py": "68998807afb5254ada3f7388d24f40cde66bbe720c6b343ab826bfee2823706a",
    "nichika/rungs.py": "8fc53ee89cbb23ddb6858ac69e8d53dfcdf3e69e24cfa930474093889698fa2c",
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
恒等減衰(スコアに(lambda)倍の恒等距離を加算)。16点はM1-e凍結プロトコル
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


## 別凍結ブロック6(M1-g漸近容量曲線ランナー)

容量の漸近形(2026-12-04実装・設計書1.24採決・仕様会議第2回)。被験体は
4点格子(現行・深さx2・幅x2・両x2)、仮説族は漸近段4段(幅延長2段・
2層隠れ2段)を加えた容量曲線9点。学習は決定6(訂正採決)どおり全格子点
19200ステップで統一。測定方式は(M1-f)の方法を踏襲(凍結判定器の直接適用・
較正比ガード・(λ)掃引・恒等減衰・最適化標本40x30・全段共通の測定乱数列)。
本測定は部品分割(scripts/drive_m1g.py)で走らせ、tests/test_freeze.py が突合する。

```json
{
  "version": "m1g-runner-2026-12-04",
  "grid": [
    {"key": "current", "label": "現行(隠れ2層・幅24)", "sizes": [8, 24, 24, 4], "seeds": {"subject": 9000, "train": 9100}, "note": "(M1-f)実績と同一の被験体を再測定で再現"},
    {"key": "depth2x", "label": "深さx2(隠れ4層・幅24)", "sizes": [8, 24, 24, 24, 24, 4], "seeds": {"subject": 9010, "train": 9110}},
    {"key": "width2x", "label": "幅x2(隠れ2層・幅48)", "sizes": [8, 48, 48, 4], "seeds": {"subject": 9020, "train": 9120}},
    {"key": "both2x", "label": "両x2(隠れ4層・幅48)", "sizes": [8, 48, 48, 48, 48, 4], "seeds": {"subject": 9030, "train": 9130}}
  ],
  "training": {"steps": 19200, "batch": 16, "lr": 0.05, "note": "決定6(訂正採決): 全格子点で19200ステップに統一"},
  "task2": {"angle_index": 1, "angle_rad": 1.4},
  "curve_points": ["linear16", "affine20", "hidden24", "hidden48", "hidden96", "hidden192", "hidden384", "hidden96x2", "hidden192x2"],
  "rungs": {
    "hidden192": {"params": 192, "hidden_width": 16, "layers": 1},
    "hidden384": {"params": 384, "hidden_width": 32, "layers": 1},
    "hidden96x2": {"params": 96, "hidden_width": 4, "layers": 2, "note": "1層48パラメータx2層、各層が(ReLU)対で正確に恒等"},
    "hidden192x2": {"params": 192, "hidden_width": 8, "layers": 2, "note": "1層96パラメータx2層、各層が(ReLU)対で正確に恒等"},
    "form": "normalize(apply layers right-to-left: each layer = normalize(sum_j v_j * phi(w_j * u + c_j)))",
    "activation": "componentwise ReLU on all 4 components including the real part"
  },
  "iters_by_rung": {
    "affine20": 400, "hidden24": 400, "hidden48": 400, "hidden96": 400,
    "hidden192": 800, "hidden384": 800, "hidden96x2": 800, "hidden192x2": 800
  },
  "iters_note": "旧段は(M1-f)と同一の400を厳守。漸近段は予備実測(800反復で受理を確認)で凍結",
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
    "paired": "identity, linear16-remeasure and all stages share one seed"
  },
  "classification": {
    "per_point_B": "some curve point classified A at any lambda",
    "per_point_C": "no recovery at any curve point",
    "scope_extended": "全格子点で回復なし=(C)の範囲画定を漸近域まで完了",
    "scope_proposition": "回復点が出た場合は漸近命題(劣線形か)の評価へ切替"
  },
  "preregistration": "全掃引点で検定標本の回復なし=その格子点では(C)の範囲が漸近域まで拡大したことを登録。全格子点で回復なし=(C)の範囲画定を漸近域まで完了として登録。回復点が出た場合はその格子点は(B)扱いとし、漸近命題(回復容量の被験体規模対スケーリング、劣線形か)の評価へ切り替える。1.11の定量供給予測の登録への接続は(M1-g)の結果を見てから。",
  "preliminary_check": {
    "detection_power": {
      "subject": "same-family distortion of ExactProductSubject (seed=123, scale=0.1)",
      "identity_cons_max": 0.125046,
      "per_rung": {
        "hidden192": {"opt_cons_max": 0.06775, "accepts": 23, "recovered": true},
        "hidden384": {"opt_cons_max": 0.066451, "accepts": 24, "recovered": true},
        "hidden96x2": {"opt_cons_max": 0.083079, "accepts": 9, "recovered": true},
        "hidden192x2": {"opt_cons_max": 0.086685, "accepts": 12, "recovered": true}
      },
      "iters": 800,
      "note": "全漸近段で恒等0.125046から回復=true、受理も陽性(2026-12-04再実測で同一値を確認)"
    },
    "lambda_constraint": {
      "1.0": "fully pinned to identity (penalty 0.000, accepts 0, hidden192で確認)"
    }
  }
}
```


## 別凍結ブロック7(M1-h漸近命題評価ランナー)

漸近命題の評価(2026-12-05実装・仕様会議第3回・決定14〜17)。被験体は(M1-g)の4点格子に
深さ・幅の両軸の追加5点を足した9点、仮説族は補間3段(線形12・線形14・アフィン18)を足した
容量曲線12点。学習は全点19200ステップ、測定方式・判定は(M1-g)のまま(凍結判定器の直接適用・
較正比ガード・(λ)掃引0/0.01/0.1・恒等減衰・最適化標本40x30・全段共通の測定乱数列)。
(M1-g)の既存4点は既存9段の値を(m1g-results)から再利用し補間3段だけを再走査する(被験体は
凍結乱数列で再学習し、恒等段の測定値が(M1-g)と完全一致することを組立の検収に入れる)。
追加5点は全12段を走査する。部品は1格子点x1タスク(9点x2タスク=18部品)。
本測定は部品分割(scripts/drive_m1h.py)で走らせ、tests/test_freeze.py が突合する。

```json
{
  "version": "m1h-runner-2026-12-05",
  "grid_reused": ["current", "depth2x", "width2x", "both2x"],
  "grid_reused_note": "(M1-g)の4点(乱数種も同一)。既存9段の値はm1g-resultsから再利用、補間3段のみ再走査",
  "grid_added": [
    {"key": "depth1p5x", "label": "深さx1.5(隠れ3層・幅24)", "sizes": [8, 24, 24, 24, 4], "seeds": {"subject": 9040, "train": 9140}},
    {"key": "width1p5x", "label": "幅x1.5(隠れ2層・幅36)", "sizes": [8, 36, 36, 4], "seeds": {"subject": 9050, "train": 9150}},
    {"key": "depth3x", "label": "深さx3(隠れ6層・幅24)", "sizes": [8, 24, 24, 24, 24, 24, 24, 4], "seeds": {"subject": 9060, "train": 9160}},
    {"key": "width3x", "label": "幅x3(隠れ2層・幅72)", "sizes": [8, 72, 72, 4], "seeds": {"subject": 9070, "train": 9170}},
    {"key": "both3x", "label": "両x3(隠れ6層・幅72)", "sizes": [8, 72, 72, 72, 72, 72, 72, 4], "seeds": {"subject": 9080, "train": 9180}}
  ],
  "seed_rule": "追加点k(k=0..4): subject=9040+10k, train=9140+10k((M1-g)の採番の続き)",
  "training": {"steps": 19200, "batch": 16, "lr": 0.05},
  "task2": {"angle_index": 1, "angle_rad": 1.4},
  "tasks": {"primary": "product", "addendum": "action"},
  "curve_points": ["linear12", "linear14", "linear16", "affine18", "affine20", "hidden24", "hidden48", "hidden96", "hidden96x2", "hidden192", "hidden192x2", "hidden384"],
  "interpolation_rungs": {
    "linear12": {"params": 12, "free": "affine20ベクトル(A行優先16+b4)の先頭12成分", "fixed": "残りは恒等の値(Aは単位行列の該当成分、bは零)"},
    "linear14": {"params": 14, "free": "先頭14成分", "fixed": "同上"},
    "affine18": {"params": 18, "free": "先頭18成分(Aの全16とb0,b1)", "fixed": "同上"},
    "form": "normalize(A*u + b)、固定成分は恒等の値",
    "identity_init": "全自由成分を恒等の値で初期化(正確に恒等)。入れ子: linear12 < linear14 < linear16 < affine18 < affine20",
    "scorer_note": "(nichika-scorer)は旧8段のみ対応。補間段は(--scorer)指定でも(python)正本で評価する(部品JSONの段別scoring_pathに記録)"
  },
  "iters_by_rung": {
    "linear12": 400, "linear14": 400, "affine18": 400,
    "affine20": 400, "hidden24": 400, "hidden48": 400, "hidden96": 400,
    "hidden192": 800, "hidden384": 800, "hidden96x2": 800, "hidden192x2": 800
  },
  "iters_note": "補間段は予備実測で400反復(全(lambda)で回復・受理陽性)に凍結。旧段・漸近段は(M1-g)と同一",
  "linear16": {"iters": 1200, "sigma": 0.15, "opt_n_x": 10, "opt_n_g": 10, "seed": 9700, "measure_seed": 9701, "note": "追加5点のみ再現((M1-e)凍結プロトコル)。既存4点は(M1-g)の値を再利用"},
  "optimization": {
    "sigma": {"initial": 0.15, "anneal": "half per 100 iters", "floor": 0.01},
    "opt_n_x": 40,
    "opt_n_g": 30,
    "lambdas": [0.0, 0.01, 0.1],
    "regularization": "identity decay: score = max consistency over thetas + lambda * identity_distance",
    "ratio_guard": "NONTRIVIAL_RATIO_FLOOR (0.05)",
    "seeds": {"opt_sample": 9800, "proposal": "opt_sample+1 (shared across all (rung, lambda))"}
  },
  "measurement": {"seed": 9802, "paired": "identity, linear16-remeasure and all stages share one seed"},
  "evaluation": {
    "min_recovery_capacity": "容量曲線(昇順)で検定標本の回復(A)を与える最小のパラメータ数の段。(lambda)掃引は全(lambda)を通して最小を取り、回復に寄与した(lambda)を記録。回復なしは欠測",
    "subject_scale": "重みパラメータ数(重み+バイアス)を主軸、隠れ層数と隠れ幅を併記",
    "scaling_fit": "回復点(規模, 最小回復容量)に対数対数の最小二乗でべき乗則を当てはめ、指数の点推定と95%のt区間を報告",
    "judgments": {"sublinear": "指数の区間の上端が1未満(劣線形)", "linear": "区間が1を跨ぐ(線形)", "superlinear": "区間の下端が1超(優線形)", "undecidable": "回復点が2点未満、またはちょうど2点で区間が定義できない(判定不能)"},
    "judgment_role": "報告専用。(M2)設計時の採決材料であり、この測定だけで研究計画は書き換えない。判定不能でも決定14の順は変わらない"
  },
  "acceptance": {
    "identity_reproduction": "既存4点の再学習で恒等段の検定標本プロファイルが(M1-g)と完全一致",
    "health_band_product": [0.118, 0.221],
    "health_note": "追加点の恒等段一貫性が(M1-g)の合成回帰の帯から大きく外れる点は外して報告する。最初に学習した1点(depth1p5x)のproductは0.196(theta=0.05)で帯内"
  },
  "preliminary_check": {
    "detection_power": {
      "subject": "same-family distortion of ExactProductSubject (seed=123, scale=0.1)",
      "identity_cons_max": 0.125046,
      "iters": 400,
      "per_rung": {
        "linear12": {"opt_cons_max": 0.083819, "accepts": 19, "recovered": true},
        "linear14": {"opt_cons_max": 0.087374, "accepts": 16, "recovered": true},
        "affine18": {"opt_cons_max": 0.080616, "accepts": 11, "recovered": true}
      },
      "lambda_0.01": {"linear12": [0.084876, 19], "linear14": [0.086144, 11], "affine18": [0.080616, 11]},
      "lambda_0.1": {"linear12": [0.090933, 15], "linear14": [0.087048, 18], "affine18": [0.080481, 13]},
      "note": "全補間段・全(lambda)で恒等0.125046から回復=true、受理も陽性(lambda 0は(opt_cons_max)と受理数)"
    }
  },
  "preregistration": "(M1-g)の登録文言を継承する。回復点のある被験体は(B)扱い、回復点の被験体規模対最小回復容量のべき乗則を報告専用に当てはめる。判定文言は(M2)設計時の採決材料とし、この測定だけで研究計画は書き換えない。"
}
```


## 別凍結ブロック8(M2受理率ベンチ)

受理率ベンチ(2026-12-05実装・仕様会議第4回・決定23〜26)。提案器=被験体((kappa)なし/付き)、
受理器=凍結判定器(classify、4値4閾値、再較正なし)。1提案=掃引角の全格子x攪動標本x入力標本の束の輸送
プロファイルで、(A)なら受理。R回の独立提案の受理率。(kappa)なし/付きは同一の提案乱数種(同一の入力標本と
攪動列)で測る対応測定。主判定は幅x2・両x2、幅x3・両x3は追試(判断ゲートの後)。合成回帰(product)のみ
(作用回帰は(M1-h)で回復点なし)。部品は被験体4点と対照2種の計6部品(追試2部品は主判定の後)。
(M2)は焼きなましを走らせない(評価器の経路は結果に関与しない)。tests/test_freeze.py が突合する。

```json
{
  "version": "m2-runner-2026-12-05",
  "task": "product",
  "proposal": {
    "r": 500,
    "n_x": 6,
    "n_g": 4,
    "thetas": [0.05, 0.1, 0.2, 0.4],
    "acceptor": "classify (frozen, M1-c): accept iff verdict A on the whole sweep",
    "unit": "1提案 = 掃引角4点x攪動4個x入力標本6個の輸送プロファイル(独立な乱数種)",
    "note": "標本規模は予備実測で凍結: 40x30と20x12では両x2の(kappa)なしが天井(1.0/0.99)、10x6で0.96、6x4で0.86。幅x2は大きい標本で床に近い(0.075/0.13/0.26/0.28)"
  },
  "seeds": {
    "proposal": "基点+提案番号(0..R-1)",
    "base": {"width2x": 12000, "both2x": 13000, "width3x": 14000, "both3x": 15000, "control_pos": 16000, "control_neg": 17000},
    "negative_control_subject": 17100,
    "bootstrap": 17200
  },
  "pairing": "(kappa)なし/付きは同一の乱数種。measureは標本と攪動を被験体の出力と無関係に引くので標本束が一致する(試験で機械保証)",
  "subjects": {
    "main": [
      {"key": "width2x", "kappa_rung": "affine20", "lam": 0.1, "source": "m1g-results/m1g-report.json", "note": "affine20は(M1-g)の既存段のため(M1-h)部品に段が無く(M1-g)の正本から読む"},
      {"key": "both2x", "kappa_rung": "linear12", "lam": 0.0, "source": "m1h-results/parts"}
    ],
    "followup": [
      {"key": "width3x", "kappa_rung": "linear12", "lam": 0.0, "source": "m1h-results/parts"},
      {"key": "both3x", "kappa_rung": "linear12", "lam": 0.0, "source": "m1h-results/parts"}
    ],
    "kappa_rung_rule": "(M1-h)の報告の最小回復容量の段",
    "lambda_rule": "回復した(lambda)のうち最適化スコアが最良(最小)のもの",
    "training": "(M1-g)(M1-h)と同一(19200ステップ、同一乱数種で再学習)"
  },
  "controls": {
    "positive": "ExactProductSubject(閉包した正解の輸送、学習なし)",
    "negative": "学習なしの乱数NN([8,24,24,4]、seed 17100、(M1-c)の作法)"
  },
  "interval": {
    "rate": "Wilson 95%",
    "difference": "提案番号で対応づけた対応ブートストラップ(percentile、B=2000、seed 17200)95%",
    "rise_rule": "差の区間の下端が0超=上昇"
  },
  "absorption": {
    "formula": "(恒等段の一貫性-回復段の一貫性)/恒等段の一貫性",
    "reading": "(M1-h)(既存点は(M1-g)の既存段)の検定標本の一貫性を掃引角にわたる最大で読み、再計算しない"
  },
  "judgments": {
    "main": ["上昇した", "上昇しなかった"],
    "main_rule": "主判定の2点の両方で「上昇した」なら主判定は「上昇した」、それ以外は「上昇しなかった」",
    "monotone": ["成立", "不成立"],
    "monotone_rule": "追試を含む4点で、吸収率の差の符号と受理率改善の差の符号が全対で一致(同順位は一致に数えない)なら成立",
    "note": "判定文言はこの2種に限る(決定26)。上昇しなかった場合は(M1)の容量曲線の解釈の再審を(Vibe Work)側で行う(1.11)"
  },
  "preliminary_check": {
    "detection_power": {
      "size": "n_x=6, n_g=4, R=100",
      "control_pos_rate": 1.0,
      "control_neg_rate": 0.0,
      "note": "全標本規模(40x30/20x12/10x6/6x4)で陽性1.0・陰性0.0と完全に分離"
    },
    "ceiling_floor": {
      "size": "n_x=6, n_g=4, R=100",
      "width2x": {"plain": 0.28, "with_kappa": 0.44, "diff": 0.16, "ci": [0.06, 0.27]},
      "both2x": {"plain": 0.86, "with_kappa": 0.8, "diff": -0.06, "ci": [-0.14, 0.01]},
      "note": "(kappa)なしは両主判定点とも天井(1.0)・床(0.0)に張り付かない。予備実測の値で本測定の結果ではない"
    },
    "absorption_known": {"width2x": 0.116806, "both2x": -0.08463, "width3x": -0.030579, "both3x": -0.169944}
  },
  "preregistration": "(M2)の定性文言(決定17)=(B)の被験体(幅x2・両x2)に(kappa)付き提案器の受理率は上昇する。照合して外れた場合は(M1)の容量曲線の解釈を再審する(1.11)。"
}
```


## 別凍結ブロック9(M2R再照合ランナー)

(M2)再照合(2026-12-06起票・仕様会議第5回・決定27〜30、実装と封印は2026-12-14)。修正定義(恒等段が非閉包の被験体
のみ回復点を持つ)で新規被験体を探索し、回復点を持った被験体に(M2)と同一の受理率ベンチを当てる。受理器・
提案の単位・標本規模・対照は(M2)と同一。被験体と(kappa)の段・(lambda)・提案の乱数種の基点・予備実測の値を
本測定の前に封印する。nichika/m2r.py は本ブロックに新規採録(ブロック1は変更しない)。tests/test_freeze.py が突合する。

```json
{
  "version": "m2r-runner-2026-12-06",
  "task": "product",
  "analysis_files": {
    "nichika/m2r.py": "211bbde2e58ad0dff3ac83b3c7be15088ebd744f4ee9245e65b7b517cdc21361"
  },
  "modified_definition": {
    "rule": "回復点の成立条件に恒等段が非閉包(検定標本の一貫性の掃引角最大が閾値0.15超)を追加。閾値以下は回復点なし(決定27)",
    "identity_threshold": 0.15,
    "identity_reading": "恒等段=(kappa)なしの被験体、検定標本40x30(SEED_MEASURE 9802)の一貫性の掃引角最大"
  },
  "search": {
    "axes": [
      "学習ステップの短縮(候補軸1)",
      "幅の変更(候補軸2、幅60)"
    ],
    "candidates": [
      {
        "key": "width3x_s9600",
        "label": "幅x3(隠れ2層・幅72)・9600ステップ",
        "sizes": [
          8,
          72,
          72,
          4
        ],
        "steps": 9600,
        "seed_subject": 22000,
        "seed_train": 22100
      },
      {
        "key": "width3x_s4800",
        "label": "幅x3(隠れ2層・幅72)・4800ステップ",
        "sizes": [
          8,
          72,
          72,
          4
        ],
        "steps": 4800,
        "seed_subject": 22010,
        "seed_train": 22110
      },
      {
        "key": "both2x_s9600",
        "label": "両x2(隠れ4層・幅48)・9600ステップ",
        "sizes": [
          8,
          48,
          48,
          48,
          48,
          4
        ],
        "steps": 9600,
        "seed_subject": 22020,
        "seed_train": 22120
      },
      {
        "key": "both2x_s4800",
        "label": "両x2(隠れ4層・幅48)・4800ステップ",
        "sizes": [
          8,
          48,
          48,
          48,
          48,
          4
        ],
        "steps": 4800,
        "seed_subject": 22030,
        "seed_train": 22130
      },
      {
        "key": "both2x_s12000",
        "label": "両x2(隠れ4層・幅48)・12000ステップ",
        "sizes": [
          8,
          48,
          48,
          48,
          48,
          4
        ],
        "steps": 12000,
        "seed_subject": 22040,
        "seed_train": 22140
      },
      {
        "key": "width3x_s7200",
        "label": "幅x3(隠れ2層・幅72)・7200ステップ",
        "sizes": [
          8,
          72,
          72,
          4
        ],
        "steps": 7200,
        "seed_subject": 22050,
        "seed_train": 22150
      },
      {
        "key": "width2x_s14400",
        "label": "幅x2(隠れ2層・幅48)・14400ステップ",
        "sizes": [
          8,
          48,
          48,
          4
        ],
        "steps": 14400,
        "seed_subject": 22060,
        "seed_train": 22160
      },
      {
        "key": "width2x_s9600",
        "label": "幅x2(隠れ2層・幅48)・9600ステップ",
        "sizes": [
          8,
          48,
          48,
          4
        ],
        "steps": 9600,
        "seed_subject": 22070,
        "seed_train": 22170
      },
      {
        "key": "both2x_s10800",
        "label": "両x2(隠れ4層・幅48)・10800ステップ",
        "sizes": [
          8,
          48,
          48,
          48,
          48,
          4
        ],
        "steps": 10800,
        "seed_subject": 22080,
        "seed_train": 22180
      },
      {
        "key": "width3x_s8400",
        "label": "幅x3(隠れ2層・幅72)・8400ステップ",
        "sizes": [
          8,
          72,
          72,
          4
        ],
        "steps": 8400,
        "seed_subject": 22090,
        "seed_train": 22190
      },
      {
        "key": "width2x_s16800",
        "label": "幅x2(隠れ2層・幅48)・16800ステップ",
        "sizes": [
          8,
          48,
          48,
          4
        ],
        "steps": 16800,
        "seed_subject": 22200,
        "seed_train": 22300
      },
      {
        "key": "width2p5x_s14400",
        "label": "幅x2.5(隠れ2層・幅60)・14400ステップ",
        "sizes": [
          8,
          60,
          60,
          4
        ],
        "steps": 14400,
        "seed_subject": 22210,
        "seed_train": 22310
      }
    ],
    "seed_rule": "候補番号k=10b+j(j=0..9)に対しsubject=22000+200b+10j、train=22100+200b+10j。既存の採番(M2の帯12000〜17200)の続きで独立",
    "ladder": "(M1-h)と同一の全格子(12段、(lambda)掃引0/0.01/0.1、焼きなまし、較正比ガード)。評価器の経路は(scorer)、補間段はpython",
    "identity_cons_max": {
      "width3x_s9600": 0.149204,
      "width3x_s4800": 0.231249,
      "both2x_s9600": 0.174059,
      "both2x_s4800": 0.188772,
      "both2x_s12000": 0.141058,
      "width3x_s7200": 0.181232,
      "width2x_s14400": 0.173265,
      "width2x_s9600": 0.207887,
      "both2x_s10800": 0.153846,
      "width3x_s8400": 0.162554,
      "width2x_s16800": 0.163906,
      "width2p5x_s14400": 0.165277
    },
    "ladder_result": {
      "width3x_s9600": {
        "status": "identity_closed",
        "rung": null,
        "recovered_lambdas": []
      },
      "width3x_s4800": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      },
      "both2x_s9600": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      },
      "both2x_s4800": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      },
      "both2x_s12000": {
        "status": "identity_closed",
        "rung": null,
        "recovered_lambdas": []
      },
      "width3x_s7200": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      },
      "width2x_s14400": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      },
      "width2x_s9600": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      },
      "both2x_s10800": {
        "status": "recovered",
        "rung": "affine20",
        "recovered_lambdas": [
          0.0,
          0.1
        ]
      },
      "width3x_s8400": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      },
      "width2x_s16800": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      },
      "width2p5x_s14400": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      }
    }
  },
  "subjects": {
    "main": [
      {
        "key": "both2x_s10800",
        "sizes": [
          8,
          48,
          48,
          48,
          48,
          4
        ],
        "steps": 10800,
        "seed_subject": 22080,
        "seed_train": 22180,
        "kappa_rung": "affine20",
        "lam": 0.0,
        "kappa_params_sha": "9dab6f1dd20b47e9",
        "identity_cons": 0.153846,
        "recovered_cons": 0.149597,
        "absorption": 0.027619,
        "source": "m2r-results/search/ladder_both2x_s10800.json"
      }
    ],
    "kappa_rung_rule": "修正定義の最小回復容量の段",
    "lambda_rule": "回復した(lambda)のうち最適化スコアが最良(最小)のもの",
    "second_subject": "1点目の結果を見て本人に確認(判断ゲート)。追加時の提案基点は19000"
  },
  "proposal": {
    "r": 500,
    "n_x": 6,
    "n_g": 4,
    "thetas": [
      0.05,
      0.1,
      0.2,
      0.4
    ],
    "acceptor": "classify (frozen, M1-c): accept iff verdict A on the whole sweep",
    "unit": "(M2)と同一(1提案=掃引角4点x攪動4個x入力標本6個、独立な乱数種)"
  },
  "seeds": {
    "proposal": "基点+提案番号(0..R-1)",
    "base_subjects": [
      18000,
      19000
    ],
    "base_controls": {
      "control_pos": 20000,
      "control_neg": 21000
    },
    "negative_control_subject": 17100,
    "bootstrap": 21500
  },
  "pairing": "(kappa)なし/付きは同一の乱数種(試験で機械保証)",
  "controls": {
    "positive": "ExactProductSubject((M2)と同一)",
    "negative": "学習なしの乱数NN([8,24,24,4]、seed 17100、(M2)と同一)"
  },
  "interval": {
    "rate": "Wilson 95%",
    "difference": "提案番号で対応づけた対応ブートストラップ(percentile、B=2000、seed 21500)95%",
    "rise_rule": "差の区間の下端が0超=上昇"
  },
  "absorption": {
    "formula": "(恒等段の一貫性-回復段の一貫性)/恒等段の一貫性(決定25)",
    "reading": "探索の容量階梯部品の検定標本の一貫性を掃引角最大で読み、再計算しない"
  },
  "judgments": {
    "main": [
      "上昇した",
      "上昇しなかった"
    ],
    "main_rule": "測った新規点の全てで受理率差の区間の下端が0超なら「上昇した」、1点でも0超でなければ「上昇しなかった」"
  },
  "parts": {
    "search": "m2r-results/search/screen_<key>.json, ladder_<key>.json",
    "main": "m2r-results/parts/<key>.json(被験体1点と対照2種の計3部品)",
    "report": "m2r-results/m2r-report.json"
  },
  "preliminary_check": {
    "detection_power": {
      "size": "n_x=6, n_g=4, R=100",
      "control_pos_rate": 1.0,
      "control_neg_rate": 0.0
    },
    "ceiling_floor": {
      "size": "n_x=6, n_g=4, R=100, base 18000",
      "both2x_s10800": {
        "plain": 0.34,
        "with_kappa": 0.4,
        "diff": 0.06,
        "ci": [
          -0.06,
          0.17
        ]
      },
      "note": "(kappa)なしは天井・床に張り付かないので標本規模と(R)は(M2)のまま。予備実測の値で本測定の結果ではない"
    }
  },
  "preregistration": "決定27=修正定義の分類(B)(恒等段が非閉包で回復点を持つ被験体)にラッパー(kappa)を付けた提案器は、(M2)の受理率ベンチで受理率が上昇する。決定17は不成立の履歴として残置。"
}
```

## 別凍結ブロック10(M2R再照合の2点目)

(M2)再照合の判断ゲート(c)で本人が2点目の追加を選んだ件(2026-12-14)。ブロック9と nichika/m2r.py は変更せず、
追加探索(第4波、候補番号12〜19)と2点目の被験体・(kappa)の段・(lambda)・提案の乱数種の基点(ブロック9で予約した19000)・
予備実測の値を本測定の前に封印する。受理器・提案の単位・標本規模・対照・区間の形式・主判定の規則はブロック9と同一で、
主判定は1点目と2点目の両方に当てる。nichika/m2r2.py は本ブロックに新規採録。tests/test_freeze.py が突合する。

```json
{
  "version": "m2r2-runner-2026-12-14",
  "task": "product",
  "analysis_files": {
    "nichika/m2r2.py": "98400b86fbfbea792c67c06bc3e29bb5c4dd3b6a471702a6b7210e2f318a248e"
  },
  "relation": "ブロック9(m2r-runner-2026-12-06)とnichika/m2r.pyは封印のまま変更しない。本ブロックは判断ゲート(c)で本人が2点目の追加を選んだ件の追加探索と2点目の凍結",
  "search": {
    "wave": "第4波(候補番号12〜19)",
    "candidates": [
      {
        "key": "both2x_s10200",
        "label": "両x2(隠れ4層・幅48)・10200ステップ",
        "sizes": [
          8,
          48,
          48,
          48,
          48,
          4
        ],
        "steps": 10200,
        "seed_subject": 22220,
        "seed_train": 22320
      },
      {
        "key": "both2x_s11400",
        "label": "両x2(隠れ4層・幅48)・11400ステップ",
        "sizes": [
          8,
          48,
          48,
          48,
          48,
          4
        ],
        "steps": 11400,
        "seed_subject": 22230,
        "seed_train": 22330
      },
      {
        "key": "width3x_s9000",
        "label": "幅x3(隠れ2層・幅72)・9000ステップ",
        "sizes": [
          8,
          72,
          72,
          4
        ],
        "steps": 9000,
        "seed_subject": 22240,
        "seed_train": 22340
      },
      {
        "key": "width2x_s21600",
        "label": "幅x2(隠れ2層・幅48)・21600ステップ",
        "sizes": [
          8,
          48,
          48,
          4
        ],
        "steps": 21600,
        "seed_subject": 22250,
        "seed_train": 22350
      },
      {
        "key": "both2x_s10800b",
        "label": "両x2(隠れ4層・幅48)・10800ステップ(別の乱数種)",
        "sizes": [
          8,
          48,
          48,
          48,
          48,
          4
        ],
        "steps": 10800,
        "seed_subject": 22260,
        "seed_train": 22360
      },
      {
        "key": "width2p5x_s16800",
        "label": "幅x2.5(隠れ2層・幅60)・16800ステップ",
        "sizes": [
          8,
          60,
          60,
          4
        ],
        "steps": 16800,
        "seed_subject": 22270,
        "seed_train": 22370
      },
      {
        "key": "width2x_s19200",
        "label": "幅x2(隠れ2層・幅48)・19200ステップ(別の乱数種)",
        "sizes": [
          8,
          48,
          48,
          4
        ],
        "steps": 19200,
        "seed_subject": 22280,
        "seed_train": 22380
      },
      {
        "key": "both2x_s10500",
        "label": "両x2(隠れ4層・幅48)・10500ステップ",
        "sizes": [
          8,
          48,
          48,
          48,
          48,
          4
        ],
        "steps": 10500,
        "seed_subject": 22290,
        "seed_train": 22390
      }
    ],
    "seed_rule": "ブロック9と同一の採番(候補番号k=10b+j、subject=22000+200b+10j、train=22100+200b+10j)の続き",
    "ladder": "ブロック9と同一(恒等段が非閉包の構成だけ全格子の容量階梯、評価器の経路は(scorer))",
    "identity_cons_max": {
      "both2x_s10200": 0.144086,
      "both2x_s11400": 0.150175,
      "width3x_s9000": 0.17967,
      "width2x_s21600": 0.150779,
      "both2x_s10800b": 0.157827,
      "width2p5x_s16800": 0.146432,
      "width2x_s19200": 0.151492,
      "both2x_s10500": 0.181053
    },
    "ladder_result": {
      "both2x_s10200": {
        "status": "identity_closed",
        "rung": null,
        "recovered_lambdas": []
      },
      "both2x_s11400": {
        "status": "recovered",
        "rung": "linear14",
        "recovered_lambdas": [
          0.01,
          0.1
        ]
      },
      "width3x_s9000": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      },
      "width2x_s21600": {
        "status": "recovered",
        "rung": "linear12",
        "recovered_lambdas": [
          0.1
        ]
      },
      "both2x_s10800b": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      },
      "width2p5x_s16800": {
        "status": "identity_closed",
        "rung": null,
        "recovered_lambdas": []
      },
      "width2x_s19200": {
        "status": "recovered",
        "rung": "hidden384",
        "recovered_lambdas": [
          0.0
        ]
      },
      "both2x_s10500": {
        "status": "no_recovery",
        "rung": null,
        "recovered_lambdas": []
      }
    }
  },
  "selection": {
    "rule": "第4波で修正定義の回復点を持った構成のうち候補番号が最小のもの(容量階梯の結果が出揃う前に決めた)",
    "selected": "both2x_s11400"
  },
  "subjects": {
    "first": "ブロック9のboth2x_s10800(部品m2r-results/parts/both2x_s10800.jsonをそのまま使う)",
    "second": [
      {
        "key": "both2x_s11400",
        "sizes": [
          8,
          48,
          48,
          48,
          48,
          4
        ],
        "steps": 11400,
        "seed_subject": 22230,
        "seed_train": 22330,
        "kappa_rung": "linear14",
        "lam": 0.01,
        "kappa_params_sha": "91baf06710c76f2e",
        "identity_cons": 0.150175,
        "recovered_cons": 0.149223,
        "absorption": 0.006339,
        "seed_base": 19000,
        "source": "m2r-results/search/ladder_both2x_s11400.json"
      }
    ],
    "kappa_rung_rule": "ブロック9と同一(修正定義の最小回復容量の段)",
    "lambda_rule": "ブロック9と同一(回復した(lambda)のうち最適化スコアが最良(最小)のもの)"
  },
  "unchanged_from_block9": [
    "提案の単位と標本規模(R=500, n_x=6, n_g=4, 掃引角4点)",
    "受理器(classify)",
    "対照2種と提案基点(20000, 21000)の部品",
    "Wilson区間と対応ブートストラップ(B=2000, seed 21500)",
    "主判定の文言と規則"
  ],
  "parts": {
    "main": "m2r-results/parts/both2x_s11400.json(2点目のみ新規、1点目と対照はブロック9の部品)",
    "report": "m2r-results/m2r2-report.json(1点目と2点目を合わせた組立)"
  },
  "judgments": {
    "main": [
      "上昇した",
      "上昇しなかった"
    ],
    "main_rule": "測った新規点の全てで受理率差の区間の下端が0超なら「上昇した」、1点でも0超でなければ「上昇しなかった」",
    "points": [
      "both2x_s10800",
      "both2x_s11400"
    ]
  },
  "preliminary_check": {
    "ceiling_floor": {
      "size": "n_x=6, n_g=4, R=100, base 19000",
      "both2x_s11400": {
        "plain": 0.4,
        "with_kappa": 0.29,
        "diff": -0.11,
        "ci": [
          -0.19,
          -0.03
        ]
      },
      "note": "(kappa)なしは天井・床に張り付かないので標本規模と(R)はブロック9のまま。予備実測の値で本測定の結果ではない"
    }
  },
  "preregistration": "ブロック9の主判定を2点に広げる。測った新規点(both2x_s10800とboth2x_s11400)の全てで差の区間の下端が0超なら「上昇した」、それ以外は「上昇しなかった」。2点目の予備実測の値を見たうえでも規則・文言・被験体は変えない。"
}
```
