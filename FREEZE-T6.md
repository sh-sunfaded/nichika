# (T6) 凍結記録(rev2 の実測ラウンド) 2026-12-18

本書は (THEORY-TRUST.md) 第8.14節で事前登録した予測 (P14) を判定する実測の凍結記録である。下のブロックは実測の前にコミットして(push)し、そのあとで実測する。(FREEZE.md) のブロック1〜10、(FREEZE-T1.md)〜(FREEZE-T5.md)、(FREEZE-REV1.md)、第8.2〜8.15節の登録ブロックと注記、第4.1節の凍結値、既存の結果ディレクトリは変更しない。

## 凍結した事項

1. 登録: 第8.14節の封印コミットは (3e11b8f)。登録ブロック本文の (SHA-256) は (8cf8396b…)、封印時点の (THEORY-TRUST.md) 全体の (SHA-256) は (05213ebb…) である(全桁は下のブロック)。第10.9節の追記は (7316184)、封印値の記録(REV2-COMPLETION.md 第7節)は (fbcdf2e)。凍結の前に、現在の第8.14節の登録ブロック本文の (SHA-256) が封印値と一致することを確かめた。
2. 当てはめ値: 第8.14節のとおり、第8.10節(rev1)の値に rho だけを +0.8494 に置き換える。a0 = -0.2522227、c = 0.4375633、b = 39.915474、sigma = 0.32、q = 0.8050119、rho = 0.8494。符号の規則の分母は 0.0043998。
3. 対象: 第8.14節の表の19組(J1〜J19)をそのまま使う。rev1 の32被験体のうち (T5) で使っていない12被験体と、第8.13節の母集団の外の7被験体である。登録の規則(両腕の位置曲線の値が0.05〜0.95に入る (kappa) 段のうち D 最大)で選び直すと、19被験体とも登録表と同じ段・M・M_kappa・区間になることを `plan()` で確かめた。上限19組を超える候補はない。新規学習はしない。
4. 提案乱数種: (kappa) ペアは140000から500ずつ149000まで(両腕で同じ乱数種、最後は149499)。対照は陽性150000、陰性150500。報告用ブートストラップは151000。既存の帯(最後は (T5) の136999まで)とは重ならない。
5. 恒等段の照合: 学習し直した被験体の恒等段の一貫性(小数6桁)が登録表の M と M_kappa と一致しない被験体は判定に入れず、報告だけにする。凍結の前に19被験体全部で学習し直しの再現を確かめ、M と M_kappa が全部一致した(受理数は測っていない。記録は (t6-results/preflight.log))。この環境には (nichika-scorer) を入れておらず、(T4)(T5) と同じく置き換えの部品で走らせた(受理数は (T4) の再照合で (nichika-scorer) と同一だったもの)。(FREEZE-T5.md) 第5項の「(rev1) と同じ置き換えの部品」は「(T4) と同じ置き換えの部品」の書き誤りで、本書では直して書く。
6. 対照: (M2) と同じ陽性・陰性の対照を同じ受理器で測り、完全分離しなければ判定を出さない。
7. 判定は19組の両腕がそろった時点で1回だけ行う。文言は「支持」「不支持」だけを使う。(P14) の区間は丸めない値で比べる(登録ブロックの 0.6434〜0.9407 は小数4桁の表示)。符号の予測はしない。
8. 報告用の分け方(判定外): 依頼に従い、残差相関を |ΔM|(= |M_kappa - M|)の小さい半分と大きい半分、族別に分けて報告する。分け方は実測の前に次のとおり決める。判定に入れた組を |ΔM| の小さい順(同点は点の順)に並べ、前から ceil(n/2) 組を「小さい半分」、残りを「大きい半分」とする(19組なら10組と9組)。族別は4組以上の族だけ相関を出す。(T5) の20組と合わせた39組でも同じ分け方で出す。これらは rev3 の材料で、(P14) の判定には使わない。D ≥ 2 の3組(J1〜J3)の受理数の向きも報告だけにする。
9. 予測が不支持だった場合の扱いは本書では決めない(本人の採決に戻す)。

## 凍結ブロック((T6))

```json
{
 "version": "t6-2026-12-18",
 "registration": {
  "document": "THEORY-TRUST.md",
  "section": "8.14",
  "version": "theory-trust-rev2-2026-12-18",
  "commit": "3e11b8fbe63f0098591a8b7583949df0994644dd",
  "block_sha256": "8cf8396bf9ffeb8da36ba2395571fb4f3e98223a35cea68d26c44a2bd5fb51e8",
  "file_sha256_at_seal": "05213ebbff63f1cede6d8143638b524ce8ba382ffa77faf5ead8c4052e562c79"
 },
 "registration_related_commits": {
  "theory_10_9": "73161849518f6c705b5f2e78b62e14d1e070e673",
  "rev2_completion_7": "fbcdf2e90f4c298ad3bc361e274f225890b7c35e"
 },
 "fit": {
  "a0": -0.2522226631367379,
  "c_both3x": 0.43756334466462454,
  "b": 39.91547394140413,
  "sigma": 0.32,
  "rho": 0.8494,
  "q": 0.8050119354175371,
  "q_rank": [
   40,
   41
  ]
 },
 "d_denominator": 0.0043998,
 "plan": {
  "pairs": [
   {
    "point": "J1",
    "subject": "both3x_k56",
    "family": "both3x",
    "group": "outside",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k56.json",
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
     "seed_subject": 23060,
     "seed_train": 23160,
     "steps": 7200
    },
    "M_plain": 0.181518,
    "kappa": {
     "rung": "affine20",
     "lam": 0.01,
     "stage_verdict": "A",
     "M_kappa": 0.145853,
     "D": 8.105989867931406,
     "loc_plain": 0.14169945331832332,
     "loc_kappa": 0.637157117543133
    },
    "delta_M": 0.035665,
    "seed_base": 140000,
    "interval_plain": [
     16,
     197
    ],
    "interval_kappa": [
     163,
     438
    ]
   },
   {
    "point": "J2",
    "subject": "both3x_k78",
    "family": "both3x",
    "group": "outside",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k78.json",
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
     "seed_subject": 23480,
     "seed_train": 23580,
     "steps": 7200
    },
    "M_plain": 0.114954,
    "kappa": {
     "rung": "hidden96x2",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.130835,
     "D": 3.6094553509776723,
     "loc_plain": 0.9434279841220593,
     "loc_kappa": 0.8290253480806931
    },
    "delta_M": 0.015881000000000006,
    "seed_base": 140500,
    "interval_plain": [
     392,
     495
    ],
    "interval_kappa": [
     279,
     480
    ]
   },
   {
    "point": "J3",
    "subject": "both3x_k42",
    "family": "both3x",
    "group": "rev1",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_both3x_k42.json",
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
    "kappa": {
     "rung": "linear12",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.133453,
     "D": 2.017576673422878,
     "loc_plain": 0.8849597833770029,
     "loc_kappa": 0.8011739827350952
    },
    "delta_M": 0.008876999999999982,
    "seed_base": 141000,
    "interval_plain": [
     327,
     488
    ],
    "interval_kappa": [
     259,
     475
    ]
   },
   {
    "point": "J4",
    "subject": "width2x_k27",
    "family": "width2x",
    "group": "rev1",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k27.json",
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
    "kappa": {
     "rung": "linear12",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.167529,
     "D": 1.9796206855371576,
     "loc_plain": 0.27284296671165215,
     "loc_kappa": 0.17057359469170047
    },
    "delta_M": 0.008710000000000023,
    "seed_base": 141500,
    "interval_plain": [
     40,
     289
    ],
    "interval_kappa": [
     20,
     220
    ]
   },
   {
    "point": "J5",
    "subject": "width2x_k32",
    "family": "width2x",
    "group": "rev1",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k32.json",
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
    "kappa": {
     "rung": "affine18",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.16841,
     "D": 1.9500741081410764,
     "loc_plain": 0.2595958841779505,
     "loc_kappa": 0.16180501019756713
    },
    "delta_M": 0.008580000000000004,
    "seed_base": 142000,
    "interval_plain": [
     37,
     281
    ],
    "interval_kappa": [
     19,
     213
    ]
   },
   {
    "point": "J6",
    "subject": "width2x_k33",
    "family": "width2x",
    "group": "rev1",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k33.json",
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
    "kappa": {
     "rung": "affine18",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.182755,
     "D": 1.9416646976514216,
     "loc_plain": 0.11148736989879637,
     "loc_kappa": 0.05942083262441253
    },
    "delta_M": 0.008542999999999995,
    "seed_base": 142500,
    "interval_plain": [
     11,
     169
    ],
    "interval_kappa": [
     5,
     112
    ]
   },
   {
    "point": "J7",
    "subject": "both3x_k80",
    "family": "both3x",
    "group": "rev1",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k80.json",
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
    "kappa": {
     "rung": "affine20",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.131785,
     "D": 1.928936941234653,
     "loc_plain": 0.8945626144401493,
     "loc_kappa": 0.8192211787026962
    },
    "delta_M": 0.008487000000000008,
    "seed_base": 143000,
    "interval_plain": [
     337,
     490
    ],
    "interval_kappa": [
     272,
     478
    ]
   },
   {
    "point": "J8",
    "subject": "both3x_k47",
    "family": "both3x",
    "group": "rev1",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_both3x_k47.json",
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
    "kappa": {
     "rung": "affine18",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.131514,
     "D": 1.8964357060989707,
     "loc_plain": 0.7224594525571469,
     "loc_kappa": 0.8220532294327656
    },
    "delta_M": 0.008344000000000018,
    "seed_base": 143500,
    "interval_plain": [
     208,
     459
    ],
    "interval_kappa": [
     274,
     479
    ]
   },
   {
    "point": "J9",
    "subject": "width2x_k22",
    "family": "width2x",
    "group": "rev1",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_width2x_k22.json",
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
    "kappa": {
     "rung": "linear12",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.15719,
     "D": 1.8427973040568586,
     "loc_plain": 0.4146574728733388,
     "loc_kappa": 0.2948692830278353
    },
    "delta_M": 0.008108000000000004,
    "seed_base": 144000,
    "interval_plain": [
     77,
     361
    ],
    "interval_kappa": [
     45,
     302
    ]
   },
   {
    "point": "J10",
    "subject": "both3x_k82",
    "family": "both3x",
    "group": "rev1",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k82.json",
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
    "kappa": {
     "rung": "hidden384",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.140964,
     "D": 1.7239291503787963,
     "loc_plain": 0.801996963484888,
     "loc_kappa": 0.7074728412343356
    },
    "delta_M": 0.007585000000000008,
    "seed_base": 144500,
    "interval_plain": [
     259,
     475
    ],
    "interval_kappa": [
     199,
     455
    ]
   },
   {
    "point": "J11",
    "subject": "both3x_k48",
    "family": "both3x",
    "group": "rev1",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_both3x_k48.json",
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
    "kappa": {
     "rung": "linear12",
     "lam": 0.01,
     "stage_verdict": "A",
     "M_kappa": 0.132206,
     "D": 1.7000646070973446,
     "loc_plain": 0.883793161228374,
     "loc_kappa": 0.8147658805089002
    },
    "delta_M": 0.007479999999999987,
    "seed_base": 145000,
    "interval_plain": [
     326,
     488
    ],
    "interval_kappa": [
     269,
     477
    ]
   },
   {
    "point": "J12",
    "subject": "both2x_s10500",
    "family": "both2x",
    "group": "outside",
    "source": "m2r-results/search",
    "file": "m2r-results/search/ladder_both2x_s10500.json",
    "train": {
     "sizes": [
      8,
      48,
      48,
      48,
      48,
      4
     ],
     "seed_subject": 22290,
     "seed_train": 22390,
     "steps": 10500
    },
    "M_plain": 0.181053,
    "kappa": {
     "rung": "hidden24",
     "lam": 0.0,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.17394,
     "D": 1.6166523462945723,
     "loc_plain": 0.06788656048652679,
     "loc_kappa": 0.1135622720931196
    },
    "delta_M": 0.0071129999999999804,
    "seed_base": 145500,
    "interval_plain": [
     6,
     123
    ],
    "interval_kappa": [
     12,
     171
    ]
   },
   {
    "point": "J13",
    "subject": "both3x_k58",
    "family": "both3x",
    "group": "outside",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k58.json",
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
     "seed_subject": 23080,
     "seed_train": 23180,
     "steps": 7200
    },
    "M_plain": 0.117689,
    "kappa": {
     "rung": "linear12",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.124003,
     "D": 1.4350545359909965,
     "loc_plain": 0.9299003901403065,
     "loc_kappa": 0.8893395439807327
    },
    "delta_M": 0.006314,
    "seed_base": 146000,
    "interval_plain": [
     375,
     494
    ],
    "interval_kappa": [
     332,
     489
    ]
   },
   {
    "point": "J14",
    "subject": "width3x_s9000",
    "family": "width3x",
    "group": "outside",
    "source": "m2r-results/search",
    "file": "m2r-results/search/ladder_width3x_s9000.json",
    "train": {
     "sizes": [
      8,
      72,
      72,
      4
     ],
     "seed_subject": 22240,
     "seed_train": 22340,
     "steps": 9000
    },
    "M_plain": 0.17967,
    "kappa": {
     "rung": "affine20",
     "lam": 0.01,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.173552,
     "D": 1.3905073885322925,
     "loc_plain": 0.07542795758029568,
     "loc_kappa": 0.11656948402911632
    },
    "delta_M": 0.0061179999999999846,
    "seed_base": 146500,
    "interval_plain": [
     7,
     131
    ],
    "interval_kappa": [
     12,
     174
    ]
   },
   {
    "point": "J15",
    "subject": "both3x_k64",
    "family": "both3x",
    "group": "rev1",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k64.json",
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
    "kappa": {
     "rung": "affine20",
     "lam": 0.01,
     "stage_verdict": "A",
     "M_kappa": 0.138534,
     "D": 1.287548930375198,
     "loc_plain": 0.8076127141982928,
     "loc_kappa": 0.7398916829354926
    },
    "delta_M": 0.005665000000000003,
    "seed_base": 147000,
    "interval_plain": [
     263,
     476
    ],
    "interval_kappa": [
     218,
     463
    ]
   },
   {
    "point": "J16",
    "subject": "both3x_k50",
    "family": "both3x",
    "group": "rev1",
    "source": "t2-results/search",
    "file": "t2-results/search/ladder_both3x_k50.json",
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
    "kappa": {
     "rung": "affine18",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.136146,
     "D": 1.2564113834270187,
     "loc_plain": 0.8312161935369103,
     "loc_kappa": 0.7698429257372639
    },
    "delta_M": 0.005527999999999977,
    "seed_base": 147500,
    "interval_plain": [
     281,
     480
    ],
    "interval_kappa": [
     237,
     469
    ]
   },
   {
    "point": "J17",
    "subject": "both3x_k70",
    "family": "both3x",
    "group": "rev1",
    "source": "t3-results/search",
    "file": "t3-results/search/ladder_both3x_k70.json",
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
    "kappa": {
     "rung": "hidden384",
     "lam": 0.0,
     "stage_verdict": "A",
     "M_kappa": 0.133395,
     "D": 1.0652677558108703,
     "loc_plain": 0.8497171320985393,
     "loc_kappa": 0.8018191962407881
    },
    "delta_M": 0.0046870000000000245,
    "seed_base": 148000,
    "interval_plain": [
     296,
     483
    ],
    "interval_kappa": [
     259,
     475
    ]
   },
   {
    "point": "J18",
    "subject": "width3x_s7200",
    "family": "width3x",
    "group": "outside",
    "source": "m2r-results/search",
    "file": "m2r-results/search/ladder_width3x_s7200.json",
    "train": {
     "sizes": [
      8,
      72,
      72,
      4
     ],
     "seed_subject": 22050,
     "seed_train": 22150,
     "steps": 7200
    },
    "M_plain": 0.181232,
    "kappa": {
     "rung": "affine20",
     "lam": 0.01,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.18485,
     "D": 0.8223039770692746,
     "loc_plain": 0.06695462143974285,
     "loc_kappa": 0.05016282462924028
    },
    "delta_M": 0.0036179999999999823,
    "seed_base": 148500,
    "interval_plain": [
     6,
     121
    ],
    "interval_kappa": [
     4,
     100
    ]
   },
   {
    "point": "J19",
    "subject": "width1p5x",
    "family": "width1p5x",
    "group": "outside",
    "source": "m1h-results/parts",
    "file": "m1h-results/parts/width1p5x_product.json",
    "train": {
     "sizes": [
      8,
      36,
      36,
      4
     ],
     "seed_subject": 9050,
     "seed_train": 9150,
     "steps": 19200
    },
    "M_plain": 0.181457,
    "kappa": {
     "rung": "affine20",
     "lam": 0.01,
     "stage_verdict": "NON_CLOSURE",
     "M_kappa": 0.184373,
     "D": 0.6627524591304638,
     "loc_plain": 0.06579726390955287,
     "loc_kappa": 0.05216259196776803
    },
    "delta_M": 0.002916000000000002,
    "seed_base": 149000,
    "interval_plain": [
     6,
     120
    ],
    "interval_kappa": [
     4,
     103
    ]
   }
  ],
  "controls": {
   "control_pos": 150000,
   "control_neg": 150500
  },
  "boot_seed": 151000
 },
 "seed_numbering": "(kappa) ペアの提案乱数種は 140000+500*i(i は登録表の順 0〜18、J1〜J19)に提案番号 0〜499 を足し、(kappa) なしと (kappa) 付きの両腕で同じ乱数種を使う(最後は J19 の 149000〜149499)。対照は陽性 150000、陰性 150500。(P14) の推定値の報告用ブートストラップは 151000。",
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
  ],
  [
   120000,
   136999
  ]
 ],
 "control_seed_base": {
  "control_pos": 150000,
  "control_neg": 150500
 },
 "boot_seed": 151000,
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
  "arm": "(kappa) ペア19組の、kappa なしと kappa 付きの両腕(同一の提案乱数種)",
  "training": "登録表の被験体を部品と同じ乱数種・学習長で学習し直す。新規学習はしない"
 },
 "rules": {
  "p14_rho": 0.8494,
  "p14": "r = Phi^-1(k/500) - (a0 + c*[both3x] + b*(0.15 - M_腕))(k が 0 なら 0.5、500 なら 499.5 として計算。rho は残差に入らない)。判定に入れた組の (kappa) なしの腕の r と (kappa) 付きの腕の r のピアソン相関 rho^ が tanh(atanh(0.8494) -/+ 1.959964/sqrt(n-3))(端を含む、丸めない値で比べる。n=19 なら 0.6434〜0.9407)に入れば「支持」、外れれば「不支持」。符号の予測はしない。ブートストラップ区間は報告専用",
  "min_pairs": 4,
  "split_report": "報告用(判定外): 判定に入れた組を |M_kappa - M| の小さい順(同点は点の順)に並べ、前から ceil(n/2) 組を「小さい半分」、残りを「大きい半分」として、それぞれの残差相関を出す。族別((kappa) なしと付きの組が4組以上の族)も出す。(T5) の20組と合わせた組(rev1 の位置曲線の残差、(rho) は残差に入らない)でも同じ分け方で出す",
  "sign_report": "D >= 2 の組(J1〜J3)の (kappa) 付きの腕の受理数の向きは報告するだけで、判定に使わない"
 },
 "identity_rule": "学習し直した被験体の恒等段の一貫性(検定標本の掃引角最大、小数6桁)が登録表の M・M_kappa と一致しない被験体は、判定に入れず報告だけにする(THEORY-TRUST.md 第8.14節)",
 "controls_rule": "対照(陽性 500/500 受理、陰性 0/500 受理)が完全分離しなければ判定を出さない",
 "judgement_once": "判定は (kappa) ペア19組の両腕の実測がそろった時点で1回だけ行う。途中の集計で判定しない",
 "analysis_files": {
  "nichika/t6.py": "20fa6be43dd366053c34c59da263cca4571cabe38e3744997e865f709790864f",
  "scripts/drive_t6.py": "8ae60d60cced7cdb256f89292babd69aacda28f99d51af5f65c76de17741391d",
  "tests/test_t6.py": "6d417a43e7c65adfeebefc89d6db55393ba84f0542da0940aeb3ca4d360ecbbd",
  "theory/t6_check.py": "0de381c7075a105ae96362d4bbdfe22ce435391d4fa7b461dd95aa14aced63c8"
 }
}
```

## 検査

```
python3 -m unittest tests.test_t6 -v
python3 theory/t6_check.py
```

(tests/test_t6.py) は、上のブロックの (analysis_files) のハッシュ、(nichika/t6.py) の定数と登録表、`plan()` の出力が上のブロックと同じであること(浮動小数だけ相対 1e-12 の幅を許す)、第8.14節の登録ブロックの (SHA-256) と表、第8.2〜8.12節の登録ブロックが変わっていないこと、対象が rev1 の残り12被験体と母集団の外の7被験体で (T5) の組・遠方増点と重ならないこと、乱数種の帯が重ならないこと、判定規則と報告用の分け方を確かめる。(theory/t6_check.py) は (nichika) の部品を使わずに、第8.14節の登録ブロックと実測の部品だけから (P14) と報告用の分け方を再計算する。
