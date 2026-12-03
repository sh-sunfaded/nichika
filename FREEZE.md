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
    "nichika/__init__.py": "172ae339faefc718980f6edd757641649a7ad15e6587c3cda38ca34721526584",
    "nichika/__main__.py": "13a1a5b340cdcfc1902b62be90e508c7c71886000d5bf087e7854aadf09fb35e",
    "nichika/capacity.py": "d4b86a5940b1bd5c0b5b546f388d27bd418125a89cb771dfa06c81aed7df21c0",
    "nichika/cli.py": "a778a9f8b6752d9f4e6d2d02685430ab7d26c7426fb0e54905a5aca236cce827",
    "nichika/m1c.py": "50cb4995c6c9936498098606ad02427a6516376ae24af5964caf8fa00eb27bbd",
    "nichika/m1d.py": "36c5d815b63ddc88a847fe2618667aceb1eb95f6979f4fcc29b5d827ff4a024e",
    "nichika/measure.py": "e517314bacf7a4431a798fbc5b12eefe1544495d1ca23fea5868ce58d4fb4048",
    "nichika/quat.py": "68998807afb5254ada3f7388d24f40cde66bbe720c6b343ab826bfee2823706a",
    "nichika/stats.py": "5acc0b9a19f982a124276e7ae3c4dd9d1c4e351ecc34aa4a3c357b22c6fd10ee",
    "nichika/subjects.py": "c94c00f08f78d64867e60ae18defc5834e70e415f328ec111705520deab56bb3",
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
