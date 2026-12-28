# Fixed-parameter scaling to 256-bit / 512-cell

500 reads per application trial, not 500 per sigma. Mean low-read voltage 5.450 V,
Isense 100 nA, high read 8 V, BL 0.7 V. Original device equations unchanged.
No parameter reoptimization was performed at 512 cells. All settings transferred
from the earlier 128-bit test. The two-sigma schedule was originally optimized
for count linearity, NOT for adjacent ranking accuracy.

Accuracy A_h = P(C_h>C_(h+1)) + 0.5 P(tie). The reported mean weights every adjacent
pair equally: 128 pairs at 128 bits; 256 pairs at 256 bits. Each candidate has a fixed
random mismatch mask, IID WL/read noise shared across candidate strings. Counts
are compared WITHIN a trial, never after averaging repeat trials.

Independent fresh 32-layout x 4-trial test at 256 bits; 128-bit figures reuse the
saved independent prior test of the SAME parameters. Length tests are not paired.
At 256 bits, gap=1 is half the normalized distance increment of gap=1 at 128 bits;
gap=2 is included as a secondary fair normalized-resolution diagnostic.

## Results

[
  {
    "bits": 128,
    "cells": 256,
    "scheme": "baseline",
    "label": "Single sigma 0.060 V",
    "mean_adjacent_accuracy": 0.647552490234375,
    "strict_correct_fraction": 0.52587890625,
    "tie_fraction": 0.24334716796875,
    "reversed_fraction": 0.23077392578125,
    "K75": 23,
    "total_adjacent_pairs": 128,
    "mean_gap2_accuracy": 0.7548289862204725,
    "linear_reference_RMSE_counts": 120.0745011381172,
    "mean_count_h0": 500.0,
    "mean_count_hmax": 0.0078125,
    "accuracy_95low": 0.6441650390625,
    "accuracy_95high": 0.6510009765625
  },
  {
    "bits": 256,
    "cells": 512,
    "scheme": "baseline",
    "label": "Single sigma 0.060 V",
    "mean_adjacent_accuracy": 0.5628814697265625,
    "strict_correct_fraction": 0.25592041015625,
    "tie_fraction": 0.613922119140625,
    "reversed_fraction": 0.130157470703125,
    "K75": 13,
    "total_adjacent_pairs": 256,
    "mean_gap2_accuracy": 0.6147212009803922,
    "linear_reference_RMSE_counts": 208.47676921139018,
    "mean_count_h0": 500.0,
    "mean_count_hmax": 0.0,
    "accuracy_95low": 0.560577392578125,
    "accuracy_95high": 0.5651096343994141
  },
  {
    "bits": 128,
    "cells": 256,
    "scheme": "selected_single",
    "label": "Single sigma 0.055 V",
    "mean_adjacent_accuracy": 0.6588134765625,
    "strict_correct_fraction": 0.51629638671875,
    "tie_fraction": 0.2850341796875,
    "reversed_fraction": 0.19866943359375,
    "K75": 35,
    "total_adjacent_pairs": 128,
    "mean_gap2_accuracy": 0.7696850393700787,
    "linear_reference_RMSE_counts": 79.44502379810228,
    "mean_count_h0": 500.0,
    "mean_count_hmax": 0.1171875,
    "accuracy_95low": 0.6551513671875,
    "accuracy_95high": 0.662353515625
  },
  {
    "bits": 256,
    "cells": 512,
    "scheme": "selected_single",
    "label": "Single sigma 0.055 V",
    "mean_adjacent_accuracy": 0.5690460205078125,
    "strict_correct_fraction": 0.2591552734375,
    "tie_fraction": 0.619781494140625,
    "reversed_fraction": 0.121063232421875,
    "K75": 16,
    "total_adjacent_pairs": 256,
    "mean_gap2_accuracy": 0.6204656862745098,
    "linear_reference_RMSE_counts": 182.14324839358795,
    "mean_count_h0": 500.0,
    "mean_count_hmax": 0.0,
    "accuracy_95low": 0.5671077728271484,
    "accuracy_95high": 0.5708316802978516
  },
  {
    "bits": 128,
    "cells": 256,
    "scheme": "variance_single",
    "label": "Single sigma 0.05377 V (variance matched)",
    "mean_adjacent_accuracy": 0.6593017578125,
    "strict_correct_fraction": 0.5081787109375,
    "tie_fraction": 0.30224609375,
    "reversed_fraction": 0.1895751953125,
    "K75": 39,
    "total_adjacent_pairs": 128,
    "mean_gap2_accuracy": 0.7689160925196851,
    "linear_reference_RMSE_counts": 76.29245858284942,
    "mean_count_h0": 500.0,
    "mean_count_hmax": 0.2421875,
    "accuracy_95low": 0.6566459655761718,
    "accuracy_95high": 0.6619880676269532
  },
  {
    "bits": 256,
    "cells": 512,
    "scheme": "variance_single",
    "label": "Single sigma 0.05377 V (variance matched)",
    "mean_adjacent_accuracy": 0.5683441162109375,
    "strict_correct_fraction": 0.255706787109375,
    "tie_fraction": 0.625274658203125,
    "reversed_fraction": 0.1190185546875,
    "K75": 20,
    "total_adjacent_pairs": 256,
    "mean_gap2_accuracy": 0.6227481617647059,
    "linear_reference_RMSE_counts": 175.70912257718845,
    "mean_count_h0": 500.0,
    "mean_count_hmax": 0.0,
    "accuracy_95low": 0.5669708251953125,
    "accuracy_95high": 0.5695652008056641
  },
  {
    "bits": 128,
    "cells": 256,
    "scheme": "two_sigma",
    "label": "Two sigmas: 0.045 / 0.060 V; 225 / 275 reads",
    "mean_adjacent_accuracy": 0.715850830078125,
    "strict_correct_fraction": 0.66351318359375,
    "tie_fraction": 0.10467529296875,
    "reversed_fraction": 0.2318115234375,
    "K75": 50,
    "total_adjacent_pairs": 128,
    "mean_gap2_accuracy": 0.8593134842519685,
    "linear_reference_RMSE_counts": 19.848139831385474,
    "mean_count_h0": 500.0,
    "mean_count_hmax": 5.5390625,
    "accuracy_95low": 0.7125846862792968,
    "accuracy_95high": 0.7193603515625
  },
  {
    "bits": 256,
    "cells": 512,
    "scheme": "two_sigma",
    "label": "Two sigmas: 0.045 / 0.060 V; 225 / 275 reads",
    "mean_adjacent_accuracy": 0.586883544921875,
    "strict_correct_fraction": 0.33685302734375,
    "tie_fraction": 0.50006103515625,
    "reversed_fraction": 0.1630859375,
    "K75": 14,
    "total_adjacent_pairs": 256,
    "mean_gap2_accuracy": 0.657046568627451,
    "linear_reference_RMSE_counts": 156.25554087938215,
    "mean_count_h0": 500.0,
    "mean_count_hmax": 0.0,
    "accuracy_95low": 0.5844879150390625,
    "accuracy_95high": 0.589202880859375
  }
]

## Paired comparisons within the 512-cell experiment

[
  {
    "comparison": "two_sigma minus baseline",
    "mean_gain": 0.0240020751953125,
    "gain_95low": 0.0213165283203125,
    "gain_95high": 0.0266876220703125
  },
  {
    "comparison": "two_sigma minus selected_single",
    "mean_gain": 0.0178375244140625,
    "gain_95low": 0.014693832397460938,
    "gain_95high": 0.02102737426757812
  },
  {
    "comparison": "two_sigma minus variance_single",
    "mean_gain": 0.0185394287109375,
    "gain_95low": 0.016006088256835936,
    "gain_95high": 0.0208282470703125
  }
]

Complete-layout bootstrap preserves repeat/distance/shared-WL dependencies.
Intervals are approximate finite-sample inference; K75 is a noisy thresholded
point estimate, not a certified population coverage count. Per-h bands are pointwise,
not simultaneous. The study is synthetic pairwise ranking, NOT Recall@K.

## Independent LTspice sample audit

[
  {
    "case": "single_060_h000",
    "decisions": 4,
    "mismatches": 0,
    "max_current_abs_error_nA": 0.0004285141103174857,
    "max_input_gate_error_V": 2.3799999659956939e-07
  },
  {
    "case": "single_060_h064",
    "decisions": 4,
    "mismatches": 0,
    "max_current_abs_error_nA": 0.000778783260091277,
    "max_input_gate_error_V": 2.3799999659956939e-07
  },
  {
    "case": "single_060_h128",
    "decisions": 4,
    "mismatches": 0,
    "max_current_abs_error_nA": 0.00012956036243640557,
    "max_input_gate_error_V": 2.3799999659956939e-07
  },
  {
    "case": "single_060_h256",
    "decisions": 4,
    "mismatches": 0,
    "max_current_abs_error_nA": 6.924949502913812e-05,
    "max_input_gate_error_V": 2.3799999659956939e-07
  },
  {
    "case": "two_sigma_h000",
    "decisions": 4,
    "mismatches": 0,
    "max_current_abs_error_nA": 0.00018226842561294698,
    "max_input_gate_error_V": 2.3823053130200833e-07
  },
  {
    "case": "two_sigma_h064",
    "decisions": 4,
    "mismatches": 0,
    "max_current_abs_error_nA": 0.00048297010831824456,
    "max_input_gate_error_V": 2.3823053130200833e-07
  },
  {
    "case": "two_sigma_h128",
    "decisions": 4,
    "mismatches": 0,
    "max_current_abs_error_nA": 0.00017732304513798467,
    "max_input_gate_error_V": 2.3823053130200833e-07
  },
  {
    "case": "two_sigma_h256",
    "decisions": 4,
    "mismatches": 0,
    "max_current_abs_error_nA": 9.376321942080252e-05,
    "max_input_gate_error_V": 2.3823053130200833e-07
  }
]

Audit runtime amendment (original failed job retained, not accepted):
{
  "reason": "Original combined 8-string job exceeded 300-second runtime limit",
  "changes": "One string per job; fixed subset of the SAME independently seeded inputs; no model/solver-option changes",
  "original_protocol_sha256": "b7d406fa414df7756735be8202178b75f81e550c867713b6283d4b1a3609a343",
  "jobs": [
    {
      "tag": "single_060_h000",
      "case": "single_060",
      "rows": [
        0,
        1,
        8,
        9
      ],
      "reads": 4,
      "hs": [
        0
      ],
      "folder": "spice_split",
      "net_sha256": "c2f1125efafc06a6615f4675c848807eae3c4bf25fb18b4a22e6b5d6c5be087a"
    },
    {
      "tag": "single_060_h064",
      "case": "single_060",
      "rows": [
        0,
        1,
        8,
        9
      ],
      "reads": 4,
      "hs": [
        64
      ],
      "folder": "spice_split",
      "net_sha256": "4c33c3995c6603376af50ba206f2a111c40b22e00ce36a88e0e8a87c0a04eacc"
    },
    {
      "tag": "single_060_h128",
      "case": "single_060",
      "rows": [
        0,
        1,
        8,
        9
      ],
      "reads": 4,
      "hs": [
        128
      ],
      "folder": "spice_split",
      "net_sha256": "1493b412ded9d5732861496e78e1ca79c1f78ef8d528b6add7d1367905fb0cf8"
    },
    {
      "tag": "single_060_h256",
      "case": "single_060",
      "rows": [
        0,
        1,
        8,
        9
      ],
      "reads": 4,
      "hs": [
        256
      ],
      "folder": "spice_split",
      "net_sha256": "f382a1f8c4ee90127dabbd4500fec945ba7d6eeca6c9c8e883f4ecf323077550"
    },
    {
      "tag": "two_sigma_h000",
      "case": "two_sigma",
      "rows": [
        0,
        1,
        8,
        9
      ],
      "reads": 4,
      "hs": [
        0
      ],
      "folder": "spice_split",
      "net_sha256": "3d42053ddfeaf9fac7837ae6cb2033577321f7f17fb502d52a214a8e468ce5aa"
    },
    {
      "tag": "two_sigma_h064",
      "case": "two_sigma",
      "rows": [
        0,
        1,
        8,
        9
      ],
      "reads": 4,
      "hs": [
        64
      ],
      "folder": "spice_split",
      "net_sha256": "5409fce706d328e16fb638b5063045c662854fb7b6d7b604d26af9480e683fcf"
    },
    {
      "tag": "two_sigma_h128",
      "case": "two_sigma",
      "rows": [
        0,
        1,
        8,
        9
      ],
      "reads": 4,
      "hs": [
        128
      ],
      "folder": "spice_split",
      "net_sha256": "0888a96f1be24e28b690a71756ca1e274e847e537ef3635ffd9ffbb91a8f90f3"
    },
    {
      "tag": "two_sigma_h256",
      "case": "two_sigma",
      "rows": [
        0,
        1,
        8,
        9
      ],
      "reads": 4,
      "hs": [
        256
      ],
      "folder": "spice_split",
      "net_sha256": "7def1ecec1d839a61c5db6180b53a0212d08143f92c69d43dff94e598e413f21"
    }
  ],
  "decisions": 32
}

The small LTspice audit checks numerical consistency only; the full 500-read
accuracy table comes from the mathematical current-threshold kernel. These are
not measured silicon results. The noise is the existing clipped 12-uniform
Gaussian approximation, not an unbounded exact Gaussian. Body tied to source,
no body effect, subthreshold conduction, parasitics, readout noise or transients;
query polarity order fixed. Inputs reproducible from protocol seed; mismatch
masks and complete per-trial counts saved, original prior study left untouched.
