# (T5) 凍結記録(次の実測ラウンド) 2026-12-18

本書は (THEORY-TRUST.md) 第8.12節で事前登録した予測 (P11)(P12)(P13) を判定する実測の凍結記録である。下のブロックは実測の前にコミットして(push)し、そのあとで実測する。(FREEZE.md) のブロック1〜10、(FREEZE-T1.md)〜(FREEZE-T4.md)、(FREEZE-REV1.md)、第8.2節・第8.4節・第8.6節・第8.8節・第8.10節・第8.12節の登録ブロック、第4.1節の凍結値は変更しない。

## 凍結した事項

1. 登録: 第8.12節の封印コミットは (b1b7811)。登録ブロック本文の (SHA-256) は (559b9d06…)、封印時点の (THEORY-TRUST.md) 全体の (SHA-256) は (b224ae9b…) である(全桁は下のブロック)。第10.8節の追記は (6e523d3)。
2. 当てはめ値: 第8.10節(rev1)の値をそのまま使う。封印の直前に (theory/rev_calc.py) を1回だけ実行し、出力が (rev-results/rev-calc.json) とバイト単位で同じ(SHA-256 e86b8c0d…)であることを確かめた。a0 = -0.2522227、c = 0.4375633、b = 39.915474、sigma = 0.32、rho = 0.6、q = 0.8050119。
3. 対象の決め方と、(TASK-T5.md) からの逸脱: (TASK-T5.md) 第3節が想定した「(κ) なしの受理数を測っていない新規被験体」は、(t4-results/candidates.json) の母集団52被験体がすべて測定済みのため空だった。2026-12-18 の本人の採決(「推奨案でよい」)により、(κ) ペア20組は rev1 で (κ) なしの腕だけを測った32被験体から選び、両腕を新しい提案乱数種で測る。したがってペアの被験体は新規被験体ではなく、(κ) なしの腕は rev1 と別の乱数種で測り直すことになる。選び方(両腕が非飽和の (κ) 段で (D) 最大、(D) の大きい順に20)と、遠方増点8点の選び方は第8.12節の規則による。新規学習はしていない。
4. 提案乱数種: (κ) ペアは120000から500ずつ129500まで(両腕で同じ乱数種)。対照は陽性130000、陰性130500。報告用ブートストラップは131000。(V4) は131500・132000・132500。遠方増点は133000から500ずつ136500まで。(TASK-T5.md) の採番案は対照・ブートストラップの帯と重なるため、(V4) と遠方増点を131500以降に移した(本人の採決に含む)。既存の帯とは重ならない。
5. 恒等段の照合: 学習し直した被験体の恒等段の一貫性(小数6桁)が登録表の M((κ) ペアは M_kappa も)と一致しない被験体は判定に入れず、報告だけにする。凍結の前に29被験体((κ) ペア20、(V4)、遠方増点8)全部で学習し直しの再現を確かめ、M と M_kappa が全部一致した(受理数は測っていない。記録は (t5-results/preflight.log))。この環境には (nichika-scorer) を入れておらず、(rev1) と同じ置き換えの部品で走らせた(受理数は (T4) の再照合で同一だったもの)。
6. 対照: (M2) と同じ陽性・陰性の対照を同じ受理器で測り、完全分離しなければ判定を出さない。
7. 判定は全点がそろった時点で1回だけ行う。文言は「支持」「不支持」だけを使う。(P11) の区間は丸めない値で比べる(登録ブロックの 0.2144〜0.8238 は小数4桁の表示)。
8. 予測が不支持だった場合の扱いは本書では決めない(本人の採決に戻す)。

## 凍結ブロック((T5))

```json
{
 "version": "t5-2026-12-18",
 "registration": {
  "document": "THEORY-TRUST.md",
  "section": "8.12",
  "version": "theory-trust-t5-2026-12-17",
  "commit": "b1b781167607b1f10056ae10e16c2753dcbc61e2",
  "block_sha256": "559b9d06735e7fed3275d0e91f28d1be15cab808ada4356d4a70f0c23153a0e3",
  "file_sha256_at_seal": "b224ae9b321f287f875d87fe33cec3f0dc770fbbf225951303f7bdc3e54a4edf"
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
 "plan": {
  "pairs": [
   {
    "point": "K1",
    "subject": "width2x_k23",
    "family": "width2x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k23.json",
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
    "kappa": {
     "rung": "hidden192",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.183108,
     "D": 2.705224260099355,
     "loc_plain": 0.21201076135576444,
     "loc_kappa": 0.05777330242238273
    },
    "seed_base": 120000,
    "interval_plain": [
     28,
     251
    ],
    "interval_kappa": [
     5,
     110
    ]
   },
   {
    "point": "K2",
    "subject": "width2x_k29",
    "family": "width2x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k29.json",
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
    "kappa": {
     "rung": "hidden48",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.181269,
     "D": 2.7011799512250994,
     "loc_plain": 0.23354657718321348,
     "loc_kappa": 0.06676322598948381
    },
    "seed_base": 120500,
    "interval_plain": [
     32,
     265
    ],
    "interval_kappa": [
     6,
     121
    ]
   },
   {
    "point": "K3",
    "subject": "width2x_k34",
    "family": "width2x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k34.json",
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
    "kappa": {
     "rung": "hidden48",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.179627,
     "D": 2.402458930236707,
     "loc_plain": 0.2274791051639751,
     "loc_kappa": 0.07567227562881429
    },
    "seed_base": 121000,
    "interval_plain": [
     31,
     261
    ],
    "interval_kappa": [
     7,
     132
    ]
   },
   {
    "point": "K4",
    "subject": "width2x_k31",
    "family": "width2x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k31.json",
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
    "kappa": {
     "rung": "affine20",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.184386,
     "D": 2.181416531419429,
     "loc_plain": 0.1585588945661403,
     "loc_kappa": 0.05210726391041583
    },
    "seed_base": 121500,
    "interval_plain": [
     18,
     211
    ],
    "interval_kappa": [
     4,
     103
    ]
   },
   {
    "point": "K5",
    "subject": "width2x_k25",
    "family": "width2x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k25.json",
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
    "kappa": {
     "rung": "hidden384",
     "lam": 0.01,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.178216,
     "D": 2.144878292624399,
     "loc_plain": 0.22226153013983127,
     "loc_kappa": 0.08402792786069122
    },
    "seed_base": 122000,
    "interval_plain": [
     30,
     258
    ],
    "interval_kappa": [
     8,
     141
    ]
   },
   {
    "point": "K6",
    "subject": "both3x_k76",
    "family": "both3x",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k76.json",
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
    "kappa": {
     "rung": "hidden192x2",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.155038,
     "D": 1.9057062333363086,
     "loc_plain": 0.7018370702794288,
     "loc_kappa": 0.49371553222419123
    },
    "seed_base": 122500,
    "interval_plain": [
     196,
     454
    ],
    "interval_kappa": [
     103,
     392
    ]
   },
   {
    "point": "K7",
    "subject": "width2x_k30",
    "family": "width2x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k30.json",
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
    "kappa": {
     "rung": "affine20",
     "lam": 0.01,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.172544,
     "D": 1.863729096400032,
     "loc_plain": 0.26807456034467325,
     "loc_kappa": 0.1246446946137652
    },
    "seed_base": 123000,
    "interval_plain": [
     39,
     286
    ],
    "interval_kappa": [
     13,
     182
    ]
   },
   {
    "point": "K8",
    "subject": "width2x_k24",
    "family": "width2x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k24.json",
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
    "kappa": {
     "rung": "affine20",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.164745,
     "D": 1.8062720186002075,
     "loc_plain": 0.37304809435459096,
     "loc_kappa": 0.2002366259271886
    },
    "seed_base": 123500,
    "interval_plain": [
     65,
     342
    ],
    "interval_kappa": [
     25,
     242
    ]
   },
   {
    "point": "K9",
    "subject": "both3x_k43",
    "family": "both3x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_both3x_k43.json",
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
    "kappa": {
     "rung": "hidden192",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.143759,
     "D": 1.7542538389416333,
     "loc_plain": 0.8255049337116932,
     "loc_kappa": 0.6680202971464274
    },
    "seed_base": 124000,
    "interval_plain": [
     277,
     479
    ],
    "interval_kappa": [
     178,
     446
    ]
   },
   {
    "point": "K10",
    "subject": "both3x_k61",
    "family": "both3x",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k61.json",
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
    "kappa": {
     "rung": "hidden24",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.143102,
     "D": 1.668765516875394,
     "loc_plain": 0.8259564581441683,
     "loc_kappa": 0.6774850433503081
    },
    "seed_base": 124500,
    "interval_plain": [
     277,
     479
    ],
    "interval_kappa": [
     183,
     448
    ]
   },
   {
    "point": "K11",
    "subject": "both3x_k51",
    "family": "both3x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_both3x_k51.json",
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
    "kappa": {
     "rung": "affine18",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.149029,
     "D": 1.6085192605415986,
     "loc_plain": 0.7531651053257397,
     "loc_kappa": 0.5886597117065097
    },
    "seed_base": 125000,
    "interval_plain": [
     227,
     465
    ],
    "interval_kappa": [
     141,
     424
    ]
   },
   {
    "point": "K12",
    "subject": "both3x_k60",
    "family": "both3x",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k60.json",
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
    "kappa": {
     "rung": "hidden48",
     "lam": 0.01,
     "stage_verdict": "A",
     "M_kappa": 0.144452,
     "D": 1.6000122660129836,
     "loc_plain": 0.8064097841745503,
     "loc_kappa": 0.6579195197225373
    },
    "seed_base": 125500,
    "interval_plain": [
     262,
     476
    ],
    "interval_kappa": [
     173,
     443
    ]
   },
   {
    "point": "K13",
    "subject": "both3x_k54",
    "family": "both3x",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k54.json",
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
    "kappa": {
     "rung": "affine20",
     "lam": 0.1,
     "stage_verdict": "A",
     "M_kappa": 0.126594,
     "D": 1.5704469735528828,
     "loc_plain": 0.7486074754206844,
     "loc_kappa": 0.868558354939024
    },
    "seed_base": 126000,
    "interval_plain": [
     224,
     464
    ],
    "interval_kappa": [
     312,
     486
    ]
   },
   {
    "point": "K14",
    "subject": "both3x_k65",
    "family": "both3x",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k65.json",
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
    "kappa": {
     "rung": "hidden384",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.137797,
     "D": 1.5669605003854181,
     "loc_plain": 0.8688389298930799,
     "loc_kappa": 0.7493447538437856
    },
    "seed_base": 126500,
    "interval_plain": [
     312,
     486
    ],
    "interval_kappa": [
     224,
     465
    ]
   },
   {
    "point": "K15",
    "subject": "width2x_k28",
    "family": "width2x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k28.json",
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
    "kappa": {
     "rung": "hidden192",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.158624,
     "D": 1.487329453240518,
     "loc_plain": 0.4322081359549668,
     "loc_kappa": 0.2754360843093759
    },
    "seed_base": 127000,
    "interval_plain": [
     83,
     368
    ],
    "interval_kappa": [
     41,
     291
    ]
   },
   {
    "point": "K16",
    "subject": "both3x_k49",
    "family": "both3x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_both3x_k49.json",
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
    "kappa": {
     "rung": "affine18",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.136647,
     "D": 1.401143836540789,
     "loc_plain": 0.8685072968263019,
     "loc_kappa": 0.7637236996510121
    },
    "seed_base": 127500,
    "interval_plain": [
     312,
     486
    ],
    "interval_kappa": [
     233,
     468
    ]
   },
   {
    "point": "K17",
    "subject": "both3x_k71",
    "family": "both3x",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k71.json",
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
    "kappa": {
     "rung": "linear14",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.133601,
     "D": 1.3880346974311213,
     "loc_plain": 0.8919923267183585,
     "loc_kappa": 0.7995218473311054
    },
    "seed_base": 128000,
    "interval_plain": [
     334,
     489
    ],
    "interval_kappa": [
     257,
     475
    ]
   },
   {
    "point": "K18",
    "subject": "both3x_k53",
    "family": "both3x",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k53.json",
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
    "kappa": {
     "rung": "hidden192",
     "lam": 0.01,
     "stage_verdict": "A",
     "M_kappa": 0.144085,
     "D": 1.2941788397629637,
     "loc_plain": 0.7857777672383987,
     "loc_kappa": 0.6632833513345772
    },
    "seed_base": 128500,
    "interval_plain": [
     248,
     472
    ],
    "interval_kappa": [
     176,
     444
    ]
   },
   {
    "point": "K19",
    "subject": "both3x_k77",
    "family": "both3x",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k77.json",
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
    "kappa": {
     "rung": "affine18",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.143476,
     "D": 1.2865085987945408,
     "loc_plain": 0.7921687825313992,
     "loc_kappa": 0.6721108017396116
    },
    "seed_base": 129000,
    "interval_plain": [
     252,
     473
    ],
    "interval_kappa": [
     180,
     447
    ]
   },
   {
    "point": "K20",
    "subject": "width2x_k35",
    "family": "width2x",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k35.json",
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
    "kappa": {
     "rung": "linear12",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.159908,
     "D": 1.2496914421461136,
     "loc_plain": 0.3858994675130386,
     "loc_kappa": 0.2585878269721118
    },
    "seed_base": 129500,
    "interval_plain": [
     69,
     348
    ],
    "interval_kappa": [
     37,
     281
    ]
   }
  ],
  "v4": {
   "point": "V4",
   "subject": "both3x_k83",
   "family": "both3x",
   "source": "t3-results/search",
   "file": "t3-results/search/ladder_both3x_k83.json",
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
    "seed_subject": 23630,
    "seed_train": 23730,
    "steps": 7200
   },
   "M_plain": 0.155001,
   "bands": [
    131500,
    132000,
    132500
   ],
   "interval": [
    104,
    392
   ]
  },
  "far": [
   {
    "point": "F1",
    "subject": "width3x_s4800",
    "family": "width3x",
    "source": "m2r-results/search",
    "file": "m2r-results/search/ladder_width3x_s4800.json",
    "kind": "ladder",
    "train": {
     "sizes": [
      8,
      72,
      72,
      4
     ],
     "seed_subject": 22010,
     "seed_train": 22110,
     "steps": 4800
    },
    "M_plain": 0.231249,
    "distance": 0.08124900000000002,
    "z_center": -3.495315005401883,
    "seed_base": 133000,
    "interval": [
     1,
     1
    ]
   },
   {
    "point": "F2",
    "subject": "current",
    "family": "current",
    "source": "m1h-results/parts",
    "file": "m1h-results/parts/current_product.json",
    "kind": "ladder",
    "train": {
     "sizes": [
      8,
      24,
      24,
      4
     ],
     "seed_subject": 9000,
     "seed_train": 9100,
     "steps": 19200
    },
    "M_plain": 0.220595,
    "distance": 0.07059500000000002,
    "z_center": -3.0700555460301633,
    "seed_base": 133500,
    "interval": [
     1,
     5
    ]
   },
   {
    "point": "F3",
    "subject": "depth2x",
    "family": "depth2x",
    "source": "m1h-results/parts",
    "file": "m1h-results/parts/depth2x_product.json",
    "kind": "ladder",
    "train": {
     "sizes": [
      8,
      24,
      24,
      24,
      24,
      4
     ],
     "seed_subject": 9010,
     "seed_train": 9110,
     "steps": 19200
    },
    "M_plain": 0.209147,
    "distance": 0.059147000000000005,
    "z_center": -2.6131032003489683,
    "seed_base": 134000,
    "interval": [
     1,
     17
    ]
   },
   {
    "point": "F4",
    "subject": "width2x_s9600",
    "family": "width2x",
    "source": "m2r-results/search",
    "file": "m2r-results/search/ladder_width2x_s9600.json",
    "kind": "ladder",
    "train": {
     "sizes": [
      8,
      48,
      48,
      4
     ],
     "seed_subject": 22070,
     "seed_train": 22170,
     "steps": 9600
    },
    "M_plain": 0.207887,
    "distance": 0.057886999999999994,
    "z_center": -2.5628097031827988,
    "seed_base": 134500,
    "interval": [
     1,
     19
    ]
   },
   {
    "point": "F5",
    "subject": "both3x_s12000_k38",
    "family": "both3x",
    "source": "t2-results/search",
    "file": "t2-results/search/screen_both3x_s12000_k38.json",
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
     "seed_subject": 22680,
     "seed_train": 22780,
     "steps": 12000
    },
    "M_plain": 0.101598,
    "distance": 0.048402,
    "z_center": 2.1173294512397294,
    "seed_base": 135000,
    "interval": [
     453,
     499
    ]
   },
   {
    "point": "F6",
    "subject": "depth1p5x",
    "family": "depth1p5x",
    "source": "m1h-results/parts",
    "file": "m1h-results/parts/depth1p5x_product.json",
    "kind": "ladder",
    "train": {
     "sizes": [
      8,
      24,
      24,
      24,
      4
     ],
     "seed_subject": 9040,
     "seed_train": 9140,
     "steps": 19200
    },
    "M_plain": 0.198023,
    "distance": 0.04802300000000001,
    "z_center": -2.169083468224789,
    "seed_base": 135500,
    "interval": [
     1,
     43
    ]
   },
   {
    "point": "F7",
    "subject": "both3x_s14400_k39",
    "family": "both3x",
    "source": "t2-results/search",
    "file": "t2-results/search/screen_both3x_s14400_k39.json",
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
     "seed_subject": 22690,
     "seed_train": 22790,
     "steps": 14400
    },
    "M_plain": 0.107968,
    "distance": 0.042032,
    "z_center": 1.863067882232985,
    "seed_base": 136000,
    "interval": [
     428,
     498
    ]
   },
   {
    "point": "F8",
    "subject": "both2x_s4800",
    "family": "both2x",
    "source": "m2r-results/search",
    "file": "m2r-results/search/ladder_both2x_s4800.json",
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
     "seed_subject": 22030,
     "seed_train": 22130,
     "steps": 4800
    },
    "M_plain": 0.188772,
    "distance": 0.038772,
    "z_center": -1.7998254187928588,
    "seed_base": 136500,
    "interval": [
     3,
     79
    ]
   }
  ],
  "controls": {
   "control_pos": 130000,
   "control_neg": 130500
  },
  "boot_seed": 131000
 },
 "seed_numbering": "(kappa) ペアの提案乱数種は 120000+500*i(i は登録表の順 0〜19、K1〜K20)に提案番号 0〜499 を足し、(kappa) なしと (kappa) 付きの両腕で同じ乱数種を使う。対照は陽性 130000、陰性 130500。(P11) の推定値の報告用ブートストラップは 131000。(V4) の3帯は 131500、132000、132500。遠方増点は 133000+500*j(j は登録表の順 0〜7、F1〜F8)。",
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
  ],
  [
   90000,
   105999
  ],
  [
   106000,
   106999
  ],
  [
   107000,
   107000
  ]
 ],
 "control_seed_base": {
  "control_pos": 130000,
  "control_neg": 130500
 },
 "boot_seed": 131000,
 "v4_bands": [
  131500,
  132000,
  132500
 ],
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
  "arm": "(kappa) ペアは kappa なしと kappa 付きの両腕(同一の提案乱数種)。(V4) と遠方増点は kappa なしの腕だけ",
  "training": "登録表の被験体を部品と同じ乱数種・学習長で学習し直す。新規学習はしない"
 },
 "rules": {
  "p11_rho": 0.6,
  "p12_min_inside": 2,
  "p13_null": 0.05,
  "p13_alpha": 0.05,
  "p11": "r = Phi^-1(k/500) - (a0 + c*[both3x] + b*(0.15 - M_腕))(k が 0 なら 0.5、500 なら 499.5 として計算)。判定に入れた組の (kappa) なしの腕の r と (kappa) 付きの腕の r のピアソン相関 rho^ が tanh(atanh(0.6) -/+ 1.959964/sqrt(n-3))(端を含む、丸めない値で比べる)に入れば「支持」、外れれば「不支持」。ブートストラップ区間は報告専用",
  "p12": "(V4) の新しい3帯の受理数のうち2帯以上が 104〜392(端を含む)に入れば「支持」、2帯以上が外れれば「不支持」",
  "p13": "遠方増点(照合で外れた点を除く n 点)のうち区間の外に出た点の数 X について、X ~ Bin(n, 0.05) の片側 P(X >= 観測値) < 0.05 なら「不支持」、それ以外は「支持」。累積の被覆には合算しない"
 },
 "identity_rule": "学習し直した被験体の恒等段の一貫性(検定標本の掃引角最大、小数6桁)が登録表の M((kappa) ペアは (kappa) 段の M も)と一致しない被験体は、判定に入れず報告だけにする(TASK-T5.md 第7節)",
 "controls_rule": "対照(陽性 500/500 受理、陰性 0/500 受理)が完全分離しなければ判定を出さない",
 "judgement_once": "判定は全点((kappa) ペア20組、(V4) 3帯、遠方増点8点)の実測がそろった時点で1回だけ行う。途中の集計で判定しない",
 "analysis_files": {
  "nichika/t5.py": "57b04d29937f3ed59ca7ac1579275eb9b998789ff76f4126b9c509e0ed00a0e3",
  "scripts/drive_t5.py": "02a100a56117f008a32af46ffe74c161f1b2ce49f7a9430dc27b2faa94067548",
  "tests/test_t5.py": "002d3374f3989fc32f06bf5eb3644fdb554fd1b5e0bb81ecdb469c06c8af903d",
  "theory/t5_check.py": "10271503f958621ad14f3bb73d9220a4cee5ce71eb4988e0d05b06e599c91d1e"
 }
}
```

## 検査

```
python3 -m unittest tests.test_t5 -v
python3 theory/t5_check.py
```

(tests/test_t5.py) は、上のブロックの (analysis_files) のハッシュ、(nichika/t5.py) の定数と登録表、`plan()` の出力が上のブロックと同じであること、第8.12節の登録ブロックの (SHA-256)、第8.2節・第8.4節・第8.6節・第8.8節・第8.10節の登録ブロックが変わっていないこと、乱数種の帯が重ならないこと、判定規則を確かめる。(theory/t5_check.py) は (nichika) の部品を使わずに、第8.12節の登録ブロックと実測の部品だけから (P11)(P12)(P13) を再計算する。

## 追記(2026-12-18、検査の修正)

実測と判定のあと、凍結した検査 (tests/test_t5.py) を1か所だけ直した。依頼者が「直す」を選んだ(2026-12-18)。凍結ブロック、第8.12節の登録ブロック、(nichika/t5.py)、(scripts/drive_t5.py)、(theory/t5_check.py)、実測の部品と判定は変えていない。

- 理由: CI の (Python) 3.12 でだけ `test_plan_matches_freeze_and_tables` が失敗した。`plan()` の出力の浮動小数(例: (loc_kappa) が 0.05210726391041581 と 0.05210726391041583)の最後の桁が、CI の計算機と凍結時の環境とで違ったため。手元の 3.11、3.12、3.13 では一致する。
- 直し方: `plan()` の出力と凍結ブロックの (plan) の比較で、浮動小数だけ相対 1e-12 の幅を許すようにした。浮動小数以外(被験体名、段、乱数種、区間の端など)は今までどおり完全一致を求める。登録表(小数6桁に丸めた (M) など)と (V4) の区間の比較は変えていない。
- (analysis_files) の扱い: 凍結ブロックのハッシュは書き換えない。検査は、下のブロックに記録した置き換えを読み、凍結時のハッシュが凍結ブロックと一致することと、現在のファイルが「現在」のハッシュと一致することを確かめる。置き換えてよいのは (tests/test_t5.py) だけとする。

```json
{
 "date": "2026-12-18",
 "decision": "依頼者が CI の検査の失敗を「直す」を選んだ",
 "replaced_files": {
  "tests/test_t5.py": {
   "frozen": "002d3374f3989fc32f06bf5eb3644fdb554fd1b5e0bb81ecdb469c06c8af903d",
   "current": "1b0e47c5eeba233fc78b77dc5261177aad87f8744e79fd3acdb9de88838b265c"
  }
 },
 "change": "plan() と凍結ブロックの比較で浮動小数に相対 1e-12 の幅を許す。ほかは完全一致"
}
```
