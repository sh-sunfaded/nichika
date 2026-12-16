# (T4) 凍結記録(第4段階の追加実測、解剖と残差増点) 2026-12-16

本書は (THEORY-TRUST.md) 第8.8節で事前登録した予測 (P7)(P8) を判定し、(TASK-T4.md) 第6節の残差表を作る実測の凍結記録である。下のブロックは実測の前にコミットして(push)し、そのあとで実測する。(FREEZE.md) のブロック1〜10、(FREEZE-T1.md)・(FREEZE-T2.md)・(FREEZE-T3.md)、第8.2節・第8.4節・第8.6節・第8.8節の登録ブロックは変更しない。

## 凍結した事項

1. 登録: 第8.8節の封印コミットは (628e3fc)。登録ブロック本文の (SHA-256) は (f839099f…)、封印時点の (THEORY-TRUST.md) 全体の (SHA-256) は (75ff8e5b…) である(全桁は下のブロック)。
2. 選定表: 増点20点((W1)〜(W20))。母集団は既存の探索部品・下見部品のうち (κ) なしの受理数が未測定で、恒等段の位置曲線の値が0.05〜0.95の52個。新規学習はしていない。(P7) の対象は (κ) ペアのある (W1)〜(W8) の8点で、ペアは全部判定 (NON_CLOSURE) の段である(判定 (A) の段に限ると該当する被験体がない。第8.9節)。
3. 解剖: (V2)(both3x_k74) と (V4)(both3x_k83) を学習し直し、(κ) なしの腕を各3帯で測る。
4. 提案乱数種の基点: (V2) は75000・75500・76000、(V4) は76500・77000・77500、増点は選定表の順に78000から500ずつ87500まで。対照は陽性88000、陰性88500。対応ブートストラップの乱数種は89000。既存の帯(12000〜23770、(T1) の50000〜52500、(T2) の53000〜59500、(T3) の60000〜74500)と重ならない。
5. 恒等段の照合: 学習し直した被験体の恒等段の一貫性(検定標本の掃引角最大、小数6桁)が選定表と一致しない点((P7) の点は (κ) 段も)があれば、判定を出さない。封印の前に22被験体全部で学習し直しの再現を確かめ、全部一致した(受理数は測っていない)。
6. 対照: (M2) と同じ陽性・陰性の対照を同じ受理器で測り、完全分離しなければ判定を出さない。
7. 残差表と積率: 逆算余剰 (u_g) = Phi^-1(k/500) − (tau − beta − M)/s を全点で計算し、全点・族別・批次別に平均と積率 (sd) を出す。(sigma) = 0.276 との比較は (n−1)sd²/sigma² の自由度 n−1 のカイ二乗分布の上側検定(片側0.05)で、報告専用である。(sigma) の再推定値は採用しない。
8. 予測が不支持だった場合の扱いは (TASK-T4.md) に定めがないので、本書では決めない(本人の採決に戻す)。

## 凍結ブロック((T4))

```json
{
 "version": "t4-2026-12-16",
 "registration": {
  "document": "THEORY-TRUST.md",
  "section": "8.8",
  "commit": "628e3fccbd3260c87b398b6653a3818adc25bcfe",
  "block_sha256": "f839099f72800984d975a077d525ceb1af88308e58a535e9523507f7e5e94f3c",
  "file_sha256_at_seal": "75ff8e5b017f4496e7b52de2f1fabc510395095817ac790f26b82387617a893f"
 },
 "selection": [
  {
   "point": "W1",
   "subject": "width2x_k20",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k20.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22400,
    "seed_train": 22500,
    "steps": 19200
   },
   "M_plain": 0.151517,
   "loc_plain": 0.4327,
   "seed_base": 78000,
   "p7": {
    "rung": "hidden192x2",
    "lam": 0.0,
    "stage_verdict": "NON_CLOSURE",
    "M_kappa": 0.174438,
    "D": 3.2822,
    "loc_kappa": 0.0669,
    "sign_pred": -1
   }
  },
  {
   "point": "W2",
   "subject": "both2x_s9600",
   "family": "both2x",
   "source": "m2r-results/search",
   "file": "m2r-results/search/ladder_both2x_s9600.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     48,
     48,
     4
    ],
    "seed_subject": 22020,
    "seed_train": 22120,
    "steps": 9600
   },
   "M_plain": 0.174059,
   "loc_plain": 0.0698,
   "seed_base": 78500,
   "p7": {
    "rung": "affine18",
    "lam": 0.0,
    "stage_verdict": "NON_CLOSURE",
    "M_kappa": 0.151516,
    "D": 3.228,
    "loc_kappa": 0.4327,
    "sign_pred": 1
   }
  },
  {
   "point": "W3",
   "subject": "both3x_k63",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k63.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     72,
     72,
     72,
     72,
     72,
     72,
     4
    ],
    "seed_subject": 23230,
    "seed_train": 23330,
    "steps": 7200
   },
   "M_plain": 0.14253,
   "loc_plain": 0.6375,
   "seed_base": 79000,
   "p7": {
    "rung": "hidden192",
    "lam": 0.0,
    "stage_verdict": "NON_CLOSURE",
    "M_kappa": 0.164,
    "D": 3.0744,
    "loc_kappa": 0.1857,
    "sign_pred": -1
   }
  },
  {
   "point": "W4",
   "subject": "both3x_k79",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k79.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     72,
     72,
     72,
     72,
     72,
     72,
     4
    ],
    "seed_subject": 23490,
    "seed_train": 23590,
    "steps": 7200
   },
   "M_plain": 0.130644,
   "loc_plain": 0.8511,
   "seed_base": 79500,
   "p7": {
    "rung": "hidden192",
    "lam": 0.0,
    "stage_verdict": "NON_CLOSURE",
    "M_kappa": 0.150382,
    "D": 2.8264,
    "loc_kappa": 0.4587,
    "sign_pred": -1
   }
  },
  {
   "point": "W5",
   "subject": "both3x_k59",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k59.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     72,
     72,
     72,
     72,
     72,
     72,
     4
    ],
    "seed_subject": 23090,
    "seed_train": 23190,
    "steps": 7200
   },
   "M_plain": 0.141109,
   "loc_plain": 0.6679,
   "seed_base": 80000,
   "p7": {
    "rung": "hidden96x2",
    "lam": 0.01,
    "stage_verdict": "NON_CLOSURE",
    "M_kappa": 0.160086,
    "D": 2.7174,
    "loc_kappa": 0.2525,
    "sign_pred": -1
   }
  },
  {
   "point": "W6",
   "subject": "both3x_k72",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k72.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     72,
     72,
     72,
     72,
     72,
     72,
     4
    ],
    "seed_subject": 23420,
    "seed_train": 23520,
    "steps": 7200
   },
   "M_plain": 0.155664,
   "loc_plain": 0.3408,
   "seed_base": 80500,
   "p7": {
    "rung": "hidden24",
    "lam": 0.0,
    "stage_verdict": "NON_CLOSURE",
    "M_kappa": 0.171529,
    "D": 2.2718,
    "loc_kappa": 0.0917,
    "sign_pred": -1
   }
  },
  {
   "point": "W7",
   "subject": "depth3x",
   "family": "depth3x",
   "source": "m1h-results/parts",
   "file": "m1h-results/parts/depth3x_product.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     24,
     24,
     24,
     24,
     24,
     24,
     4
    ],
    "seed_subject": 9060,
    "seed_train": 9160,
    "steps": 19200
   },
   "M_plain": 0.156716,
   "loc_plain": 0.3188,
   "seed_base": 81000,
   "p7": {
    "rung": "linear14",
    "lam": 0.01,
    "stage_verdict": "NON_CLOSURE",
    "M_kappa": 0.171914,
    "D": 2.1763,
    "loc_kappa": 0.088,
    "sign_pred": -1
   }
  },
  {
   "point": "W8",
   "subject": "width2x_k26",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k26.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22460,
    "seed_train": 22560,
    "steps": 19200
   },
   "M_plain": 0.149056,
   "loc_plain": 0.4893,
   "seed_base": 81500,
   "p7": {
    "rung": "hidden192x2",
    "lam": 0.0,
    "stage_verdict": "NON_CLOSURE",
    "M_kappa": 0.164156,
    "D": 2.1622,
    "loc_kappa": 0.1833,
    "sign_pred": -1
   }
  },
  {
   "point": "W9",
   "subject": "both2x_s10200",
   "family": "both2x",
   "source": "m2r-results/search",
   "file": "m2r-results/search/screen_both2x_s10200.json",
   "kind": "screen",
   "train": {
    "sizes": [
     8,
     48,
     48,
     48,
     48,
     4
    ],
    "seed_subject": 22220,
    "seed_train": 22320,
    "steps": 10200
   },
   "M_plain": 0.144086,
   "loc_plain": 0.6032,
   "seed_base": 82000,
   "p7": null
  },
  {
   "point": "W10",
   "subject": "both2x_s12000",
   "family": "both2x",
   "source": "m2r-results/search",
   "file": "m2r-results/search/screen_both2x_s12000.json",
   "kind": "screen",
   "train": {
    "sizes": [
     8,
     48,
     48,
     48,
     48,
     4
    ],
    "seed_subject": 22040,
    "seed_train": 22140,
    "steps": 12000
   },
   "M_plain": 0.141058,
   "loc_plain": 0.669,
   "seed_base": 82500,
   "p7": null
  },
  {
   "point": "W11",
   "subject": "width2p5x_s14400",
   "family": "width2p5x",
   "source": "m2r-results/search",
   "file": "m2r-results/search/ladder_width2p5x_s14400.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     60,
     60,
     4
    ],
    "seed_subject": 22210,
    "seed_train": 22310,
    "steps": 14400
   },
   "M_plain": 0.165277,
   "loc_plain": 0.1666,
   "seed_base": 83000,
   "p7": null
  },
  {
   "point": "W12",
   "subject": "width2p5x_s16800",
   "family": "width2p5x",
   "source": "m2r-results/search",
   "file": "m2r-results/search/screen_width2p5x_s16800.json",
   "kind": "screen",
   "train": {
    "sizes": [
     8,
     60,
     60,
     4
    ],
    "seed_subject": 22270,
    "seed_train": 22370,
    "steps": 16800
   },
   "M_plain": 0.146432,
   "loc_plain": 0.5499,
   "seed_base": 83500,
   "p7": null
  },
  {
   "point": "W13",
   "subject": "width2x_s14400",
   "family": "width2x",
   "source": "m2r-results/search",
   "file": "m2r-results/search/ladder_width2x_s14400.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22060,
    "seed_train": 22160,
    "steps": 14400
   },
   "M_plain": 0.173265,
   "loc_plain": 0.0762,
   "seed_base": 84000,
   "p7": null
  },
  {
   "point": "W14",
   "subject": "width2x_s16800",
   "family": "width2x",
   "source": "m2r-results/search",
   "file": "m2r-results/search/ladder_width2x_s16800.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22200,
    "seed_train": 22300,
    "steps": 16800
   },
   "M_plain": 0.163906,
   "loc_plain": 0.1872,
   "seed_base": 84500,
   "p7": null
  },
  {
   "point": "W15",
   "subject": "width3x_s8400",
   "family": "width3x",
   "source": "m2r-results/search",
   "file": "m2r-results/search/ladder_width3x_s8400.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     72,
     72,
     4
    ],
    "seed_subject": 22090,
    "seed_train": 22190,
    "steps": 8400
   },
   "M_plain": 0.162554,
   "loc_plain": 0.209,
   "seed_base": 85000,
   "p7": null
  },
  {
   "point": "W16",
   "subject": "width3x_s9600",
   "family": "width3x",
   "source": "m2r-results/search",
   "file": "m2r-results/search/screen_width3x_s9600.json",
   "kind": "screen",
   "train": {
    "sizes": [
     8,
     72,
     72,
     4
    ],
    "seed_subject": 22000,
    "seed_train": 22100,
    "steps": 9600
   },
   "M_plain": 0.149204,
   "loc_plain": 0.4859,
   "seed_base": 85500,
   "p7": null
  },
  {
   "point": "W17",
   "subject": "both3x_s7200_k36",
   "family": "both3x",
   "source": "t2-results/search",
   "file": "t2-results/search/screen_both3x_s7200_k36.json",
   "kind": "screen",
   "train": {
    "sizes": [
     8,
     72,
     72,
     72,
     72,
     72,
     72,
     4
    ],
    "seed_subject": 22660,
    "seed_train": 22760,
    "steps": 7200
   },
   "M_plain": 0.127042,
   "loc_plain": 0.8944,
   "seed_base": 86000,
   "p7": null
  },
  {
   "point": "W18",
   "subject": "both3x_s9600_k37",
   "family": "both3x",
   "source": "t2-results/search",
   "file": "t2-results/search/screen_both3x_s9600_k37.json",
   "kind": "screen",
   "train": {
    "sizes": [
     8,
     72,
     72,
     72,
     72,
     72,
     72,
     4
    ],
    "seed_subject": 22670,
    "seed_train": 22770,
    "steps": 9600
   },
   "M_plain": 0.147188,
   "loc_plain": 0.5325,
   "seed_base": 86500,
   "p7": null
  },
  {
   "point": "W19",
   "subject": "width2x_k21",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k21.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22410,
    "seed_train": 22510,
    "steps": 19200
   },
   "M_plain": 0.164943,
   "loc_plain": 0.1714,
   "seed_base": 87000,
   "p7": null
  },
  {
   "point": "W20",
   "subject": "both3x_k40",
   "family": "both3x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_both3x_k40.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     72,
     72,
     72,
     72,
     72,
     72,
     4
    ],
    "seed_subject": 22800,
    "seed_train": 22900,
    "steps": 7200
   },
   "M_plain": 0.144352,
   "loc_plain": 0.5972,
   "seed_base": 87500,
   "p7": null
  }
 ],
 "selection_rule": "母集団=既存の探索部品・下見部品の被験体のうち、(kappa)なしの受理数が未測定で、恒等段の位置曲線の値が0.05〜0.95のもの。(1)(kappa)ペア((D)>=2 かつ両腕の位置曲線の値が0.05〜0.95、全段から被験体ごとに(D)最大の1組、同値なら(lambda)の小さい組)のある被験体を全て、(D)の大きい順に採る。(2)乱数種違いの系列(width2x_k20〜35、both3x_k40〜87)以外の被験体を全て、出所・被験体名の順に採る。(3)20点に満たない分を、系列 width2x_k と both3x_k から交互に(width2x_k から)、候補番号の小さい順に補う。点の名前は W1, W2, ...(選定の順)。",
 "remeasure": [
  {
   "point": "V2",
   "subject": "both3x_k74",
   "M_plain": 0.170848,
   "bands": [
    75000,
    75500,
    76000
   ],
   "interval": [
    11,
    139
   ]
  },
  {
   "point": "V4",
   "subject": "both3x_k83",
   "M_plain": 0.155001,
   "bands": [
    76500,
    77000,
    77500
   ],
   "interval": [
    84,
    295
   ]
  }
 ],
 "seed_numbering": "増点の提案乱数種は 78000+500*i(i は選定表の順 0〜19)に提案番号 0〜499 を足す。V2 は基点 75000・75500・76000、V4 は 76500・77000・77500 の3帯に提案番号 0〜499 を足す。対照は陽性 88000、陰性 88500 に提案番号を足す。対応ブートストラップの乱数種は 89000。",
 "control_seed_base": {
  "control_pos": 88000,
  "control_neg": 88500
 },
 "boot_seed": 89000,
 "protocol": {
  "r": 500,
  "n_x": 6,
  "n_g": 4,
  "thetas": [
   0.05,
   0.1,
   0.2,
   0.4
  ],
  "boot_b": 2000,
  "acceptor": "nichika.verdict.classify (block 1)",
  "bench": "blocks 8 and 9"
 },
 "p7_expected": 7.9505,
 "p8_rule": "V2・V4 の各3帯のうち2帯以上で受理数が区間内ならその点は「復帰」、両点が「復帰」なら「支持」、それ以外は「不支持」",
 "identity_rule": "学習し直した被験体の恒等段の一貫性(検定標本の掃引角最大、小数6桁)が選定表の値と一致しない点((P7)の点は(kappa)段も)があれば判定を出さない",
 "controls_rule": "対照(陽性 500/500 受理、陰性 0/500 受理)が完全分離しなければ判定を出さない(TASK-T4.md 第9節(d))",
 "sigma_test": "積率(sd、n-1で割る)の(sigma)当てはめ値との比較: (n-1)sd^2/sigma^2 を自由度n-1のカイ二乗分布の上側で検定(片側、有意水準0.05、TASK-T4.md 第3.1節の p=0.002 と同じ計算)。報告専用で、(sigma)の再推定値は採用しない",
 "analysis_files": {
  "nichika/t4.py": "9122a3a03c5d2c6ebac7edd50ecc610d7d8fbfc69d3cc006f632f001d525b120",
  "scripts/drive_t4.py": "df74e97eb11256227a3c8100f173fa418d3997e54a4dadcba843e29809f4e983",
  "tests/test_t4.py": "babe42f507eba34c0cab67fcfcdef74d445b86c977bfc81c1ac1a5f492d19786"
 }
}
```

## 検査

```
python3 -m unittest tests.test_t4 -v
```

(tests/test_t4.py) は、上のブロックの (analysis_files) のハッシュ、(nichika/t4.py) の定数、第8.8節の登録ブロックの (SHA-256)、第8.2節・第8.4節・第8.6節の登録ブロックが変わっていないこと、選定表が規則から再現できることを確かめる。
