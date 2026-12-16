# (REV1) 凍結記録(理論の修正 rev1 の実測) 2026-12-17

本書は (THEORY-TRUST.md) 第8.10節で事前登録した予測 (P9)(P10) を判定する実測の凍結記録である。下のブロックは実測の前にコミットして(push)し、そのあとで実測する。(FREEZE.md) のブロック1〜10、(FREEZE-T1.md)〜(FREEZE-T4.md)、第8.2節・第8.4節・第8.6節・第8.8節・第8.10節の登録ブロック、第4.1節の凍結値は変更しない。

## 凍結した事項

1. 登録: 第8.10節の封印コミットは (916ae82)。登録ブロック本文の (SHA-256) は (b82fb1da…)、封印時点の (THEORY-TRUST.md) 全体の (SHA-256) は (36fa7da7…) である(全桁は下のブロック)。
2. 当てはめ値: 模型 Phi^-1(k/n) = a0 + c*[both3x] + b*(tau − M) + u + e(tau = 0.15)を既存85腕に当てはめた値を固定する。a0 = -0.2522227、c = 0.4375633、b = 39.915474(s = 1/b)。区間は (CV+) の分位点 q による。
3. 被験体: 32点((X1)〜(X32))。(T4) の母集団52個から (T4) で選定した20点を除いた残り全部で、(both3x) 19、(width2x) 13。新規学習はしていない。各被験体は部品と同じ乱数種・学習長で学習し直し、(κ) なしの腕だけを測る。
4. 提案乱数種: 被験体は選定表の順に90000から500ずつ105500まで。対照は陽性106000、陰性106500。報告用ブートストラップの乱数種は107000。既存の帯と重ならない。
5. 恒等段の照合: 学習し直した被験体の恒等段の一貫性(小数6桁)が登録表の M と一致しない被験体は判定に入れず、報告だけにする。封印の前に32被験体全部で学習し直しの再現を確かめ、全部一致した(受理数は測っていない)。
6. 対照: (M2) と同じ陽性・陰性の対照を同じ受理器で測り、完全分離しなければ判定を出さない。
7. 判定は32点がそろった時点で1回だけ行う。文言は「支持」「不支持」だけを使う。
8. (P11) は置かない。予測が不支持だった場合の扱いは本書では決めない(本人の採決に戻す)。

## 凍結ブロック((REV1))

```json
{
 "version": "rev1-2026-12-17",
 "registration": {
  "document": "THEORY-TRUST.md",
  "section": "8.10",
  "version": "theory-trust-rev1-2026-12-17",
  "commit": "916ae82ed87c700fac48a62678863d10c816652b",
  "block_sha256": "b82fb1da12e61ce658f10fc2d500030f1770adaf9008455cd775fee0070eddde",
  "file_sha256_at_seal": "36fa7da7b9f178235d33871cd2e8b875a8017927a0ff9cb1a749fce6df67b4c5"
 },
 "fit": {
  "a0": -0.2522226631367379,
  "c_both3x": 0.43756334466462454,
  "b": 39.91547394140413,
  "sigma": 0.32,
  "rho": 0.6,
  "q": 0.8050119354175371,
  "q_rank": [
   40,
   41
  ]
 },
 "selection": [
  {
   "point": "X1",
   "subject": "both3x_k42",
   "family": "both3x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_both3x_k42.json",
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
    "seed_subject": 22820,
    "seed_train": 22920,
    "steps": 7200
   },
   "M_plain": 0.124576,
   "seed_base": 90000,
   "interval": [
    327,
    488
   ]
  },
  {
   "point": "X2",
   "subject": "both3x_k43",
   "family": "both3x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_both3x_k43.json",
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
    "seed_subject": 22830,
    "seed_train": 22930,
    "steps": 7200
   },
   "M_plain": 0.13118,
   "seed_base": 90500,
   "interval": [
    277,
    479
   ]
  },
  {
   "point": "X3",
   "subject": "both3x_k47",
   "family": "both3x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_both3x_k47.json",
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
    "seed_subject": 22870,
    "seed_train": 22970,
    "steps": 7200
   },
   "M_plain": 0.139858,
   "seed_base": 91000,
   "interval": [
    208,
    459
   ]
  },
  {
   "point": "X4",
   "subject": "both3x_k48",
   "family": "both3x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_both3x_k48.json",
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
    "seed_subject": 22880,
    "seed_train": 22980,
    "steps": 7200
   },
   "M_plain": 0.124726,
   "seed_base": 91500,
   "interval": [
    326,
    488
   ]
  },
  {
   "point": "X5",
   "subject": "both3x_k49",
   "family": "both3x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_both3x_k49.json",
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
    "seed_subject": 22890,
    "seed_train": 22990,
    "steps": 7200
   },
   "M_plain": 0.1266,
   "seed_base": 92000,
   "interval": [
    312,
    486
   ]
  },
  {
   "point": "X6",
   "subject": "both3x_k50",
   "family": "both3x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_both3x_k50.json",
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
    "seed_subject": 23000,
    "seed_train": 23100,
    "steps": 7200
   },
   "M_plain": 0.130618,
   "seed_base": 92500,
   "interval": [
    281,
    480
   ]
  },
  {
   "point": "X7",
   "subject": "both3x_k51",
   "family": "both3x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_both3x_k51.json",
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
    "seed_subject": 23010,
    "seed_train": 23110,
    "steps": 7200
   },
   "M_plain": 0.137495,
   "seed_base": 93000,
   "interval": [
    227,
    465
   ]
  },
  {
   "point": "X8",
   "subject": "width2x_k22",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k22.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22420,
    "seed_train": 22520,
    "steps": 19200
   },
   "M_plain": 0.149082,
   "seed_base": 93500,
   "interval": [
    77,
    361
   ]
  },
  {
   "point": "X9",
   "subject": "width2x_k23",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k23.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22430,
    "seed_train": 22530,
    "steps": 19200
   },
   "M_plain": 0.16371,
   "seed_base": 94000,
   "interval": [
    28,
    251
   ]
  },
  {
   "point": "X10",
   "subject": "width2x_k24",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k24.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22440,
    "seed_train": 22540,
    "steps": 19200
   },
   "M_plain": 0.151793,
   "seed_base": 94500,
   "interval": [
    65,
    342
   ]
  },
  {
   "point": "X11",
   "subject": "width2x_k25",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k25.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22450,
    "seed_train": 22550,
    "steps": 19200
   },
   "M_plain": 0.162836,
   "seed_base": 95000,
   "interval": [
    30,
    258
   ]
  },
  {
   "point": "X12",
   "subject": "width2x_k27",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k27.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22470,
    "seed_train": 22570,
    "steps": 19200
   },
   "M_plain": 0.158819,
   "seed_base": 95500,
   "interval": [
    40,
    289
   ]
  },
  {
   "point": "X13",
   "subject": "width2x_k28",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k28.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22480,
    "seed_train": 22580,
    "steps": 19200
   },
   "M_plain": 0.147959,
   "seed_base": 96000,
   "interval": [
    83,
    368
   ]
  },
  {
   "point": "X14",
   "subject": "width2x_k29",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k29.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22490,
    "seed_train": 22590,
    "steps": 19200
   },
   "M_plain": 0.1619,
   "seed_base": 96500,
   "interval": [
    32,
    265
   ]
  },
  {
   "point": "X15",
   "subject": "width2x_k30",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k30.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22600,
    "seed_train": 22700,
    "steps": 19200
   },
   "M_plain": 0.15918,
   "seed_base": 97000,
   "interval": [
    39,
    286
   ]
  },
  {
   "point": "X16",
   "subject": "width2x_k31",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k31.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22610,
    "seed_train": 22710,
    "steps": 19200
   },
   "M_plain": 0.168744,
   "seed_base": 97500,
   "interval": [
    18,
    211
   ]
  },
  {
   "point": "X17",
   "subject": "width2x_k32",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k32.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22620,
    "seed_train": 22720,
    "steps": 19200
   },
   "M_plain": 0.15983,
   "seed_base": 98000,
   "interval": [
    37,
    281
   ]
  },
  {
   "point": "X18",
   "subject": "width2x_k33",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k33.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22630,
    "seed_train": 22730,
    "steps": 19200
   },
   "M_plain": 0.174212,
   "seed_base": 98500,
   "interval": [
    11,
    169
   ]
  },
  {
   "point": "X19",
   "subject": "width2x_k34",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k34.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22640,
    "seed_train": 22740,
    "steps": 19200
   },
   "M_plain": 0.1624,
   "seed_base": 99000,
   "interval": [
    31,
    261
   ]
  },
  {
   "point": "X20",
   "subject": "width2x_k35",
   "family": "width2x",
   "source": "t2-results/search",
   "file": "t2-results/search/ladder_width2x_k35.json",
   "kind": "ladder",
   "train": {
    "sizes": [
     8,
     48,
     48,
     4
    ],
    "seed_subject": 22650,
    "seed_train": 22750,
    "steps": 19200
   },
   "M_plain": 0.150947,
   "seed_base": 99500,
   "interval": [
    69,
    348
   ]
  },
  {
   "point": "X21",
   "subject": "both3x_k53",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k53.json",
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
    "seed_subject": 23030,
    "seed_train": 23130,
    "steps": 7200
   },
   "M_plain": 0.134805,
   "seed_base": 100000,
   "interval": [
    248,
    472
   ]
  },
  {
   "point": "X22",
   "subject": "both3x_k54",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k54.json",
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
    "seed_subject": 23040,
    "seed_train": 23140,
    "steps": 7200
   },
   "M_plain": 0.137855,
   "seed_base": 100500,
   "interval": [
    224,
    464
   ]
  },
  {
   "point": "X23",
   "subject": "both3x_k60",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k60.json",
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
    "seed_subject": 23200,
    "seed_train": 23300,
    "steps": 7200
   },
   "M_plain": 0.132979,
   "seed_base": 101000,
   "interval": [
    262,
    476
   ]
  },
  {
   "point": "X24",
   "subject": "both3x_k61",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k61.json",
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
    "seed_subject": 23210,
    "seed_train": 23310,
    "steps": 7200
   },
   "M_plain": 0.131136,
   "seed_base": 101500,
   "interval": [
    277,
    479
   ]
  },
  {
   "point": "X25",
   "subject": "both3x_k64",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k64.json",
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
    "seed_subject": 23240,
    "seed_train": 23340,
    "steps": 7200
   },
   "M_plain": 0.132869,
   "seed_base": 102000,
   "interval": [
    263,
    476
   ]
  },
  {
   "point": "X26",
   "subject": "both3x_k65",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k65.json",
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
    "seed_subject": 23250,
    "seed_train": 23350,
    "steps": 7200
   },
   "M_plain": 0.126561,
   "seed_base": 102500,
   "interval": [
    312,
    486
   ]
  },
  {
   "point": "X27",
   "subject": "both3x_k70",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k70.json",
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
    "seed_subject": 23400,
    "seed_train": 23500,
    "steps": 7200
   },
   "M_plain": 0.128708,
   "seed_base": 103000,
   "interval": [
    296,
    483
   ]
  },
  {
   "point": "X28",
   "subject": "both3x_k71",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k71.json",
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
    "seed_subject": 23410,
    "seed_train": 23510,
    "steps": 7200
   },
   "M_plain": 0.123648,
   "seed_base": 103500,
   "interval": [
    334,
    489
   ]
  },
  {
   "point": "X29",
   "subject": "both3x_k76",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k76.json",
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
    "seed_subject": 23460,
    "seed_train": 23560,
    "steps": 7200
   },
   "M_plain": 0.141373,
   "seed_base": 104000,
   "interval": [
    196,
    454
   ]
  },
  {
   "point": "X30",
   "subject": "both3x_k77",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k77.json",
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
    "seed_subject": 23470,
    "seed_train": 23570,
    "steps": 7200
   },
   "M_plain": 0.134251,
   "seed_base": 104500,
   "interval": [
    252,
    473
   ]
  },
  {
   "point": "X31",
   "subject": "both3x_k80",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k80.json",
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
    "seed_subject": 23600,
    "seed_train": 23700,
    "steps": 7200
   },
   "M_plain": 0.123298,
   "seed_base": 105000,
   "interval": [
    337,
    490
   ]
  },
  {
   "point": "X32",
   "subject": "both3x_k82",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k82.json",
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
    "seed_subject": 23620,
    "seed_train": 23720,
    "steps": 7200
   },
   "M_plain": 0.133379,
   "seed_base": 105500,
   "interval": [
    259,
    475
   ]
  }
 ],
 "seed_numbering": "被験体の提案乱数種は 90000+500*i(i は登録表の順 0〜31、X1〜X32)に提案番号 0〜499 を足す。対照は陽性 106000、陰性 106500 に提案番号を足す。(P10) の平均の差の報告用ブートストラップの乱数種は 107000。",
 "existing_bands": [
  [
   12000,
   23770
  ],
  [
   50000,
   52500
  ],
  [
   53000,
   59500
  ],
  [
   60000,
   74500
  ],
  [
   75000,
   87999
  ],
  [
   88000,
   89000
  ]
 ],
 "control_seed_base": {
  "control_pos": 106000,
  "control_neg": 106500
 },
 "boot_seed": 107000,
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
  "bench": "blocks 8 and 9 (M2)",
  "arm": "kappa なし",
  "training": "選定表の train(部品と同じ乱数種・学習長)で学習し直す。新規学習はしない"
 },
 "rules": {
  "p9_max_misses": 4,
  "p10_alpha": 0.05,
  "p9": "32被験体(恒等段の照合で外れた被験体を除く)のうち、受理数 k が登録区間の外に出た被験体の数が4以下なら「支持」、5以上なら「不支持」",
  "p10": "r_g = Phi^-1(k/500) - (a0 + b*(0.15 - M))(k が 0 なら 0.5、500 なら 499.5 として計算)。both3x の r と他族の r の平均の差をウェルチの t(サタスウェイトの自由度)で片側検定し、p < 0.05 なら「支持」、それ以外は「不支持」。ブートストラップ区間は報告専用"
 },
 "identity_rule": "学習し直した被験体の恒等段の一貫性(検定標本の掃引角最大、小数6桁)が登録表の M と一致しない被験体は、判定に入れず報告だけにする(TASK-REV2.md 第10節(b))",
 "controls_rule": "対照(陽性 500/500 受理、陰性 0/500 受理)が完全分離しなければ判定を出さない(TASK-REV2.md 第9節)",
 "judgement_once": "判定は32点(照合で外れた被験体を除く)がそろった時点で1回だけ行う。途中の集計で判定しない",
 "analysis_files": {
  "nichika/rev1.py": "e8383ec5653f6c26861e6e99e83394d68edd2e62645f1ce37232af0974dd8294",
  "scripts/drive_rev1.py": "4e09353639fe9d16d46ca4d220ef738925254ccfe3cae49bb3406601131e2141",
  "tests/test_rev1.py": "56fc58581b42ad9ea8f0610835b96c007026a034deea315ac583c98c2c3c4699",
  "theory/rev1_check.py": "cad97e64def183e204a3ac53ecaeebfea64ee4ad7992f3952b75416b77f23a9e"
 }
}
```

## 検査

```
python3 -m unittest tests.test_rev1 -v
python3 theory/rev1_check.py
```

(tests/test_rev1.py) は、上のブロックの (analysis_files) のハッシュ、(nichika/rev1.py) の定数、第8.10節の登録ブロックの (SHA-256)、第8.2節・第8.4節・第8.6節・第8.8節の登録ブロックが変わっていないこと、選定表が規則から再現できることを確かめる。(theory/rev1_check.py) は (nichika) の部品を使わずに、第8.10節の登録ブロックと実測の部品だけから (P9)(P10) を再計算する。
