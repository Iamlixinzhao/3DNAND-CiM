# 512-cell-specific voltage and noise optimization

This study redesigns operating points for 256 bits / 512 physical cells rather
than transferring the 128-bit optimum. All schemes use 500 total reads, identical
fixed Level-1 devices, 100 nA sensing threshold, BL 0.7 V, high WL 8 V.

## Protocol and search scope

{
  "bits": 256,
  "cells": 512,
  "reads_per_trial": 500,
  "block_reads": 25,
  "initial_mu_grid": [
    5.4,
    5.44,
    5.48,
    5.52,
    5.56,
    5.6,
    5.64,
    5.68,
    5.72
  ],
  "initial_sigma_grid": [
    0.0,
    0.025,
    0.04,
    0.055,
    0.07,
    0.085,
    0.1,
    0.125,
    0.15,
    0.18
  ],
  "exploratory_bounds": "Numerical model search, not a verified hardware WL safety window",
  "objectives": [
    "coverage75",
    "mean_accuracy"
  ],
  "primary_objective": "K75 coverage first, mean A tie-break; separate mean-A winner",
  "accuracy": "A_h=P(C_h>C_h+1)+0.5P(tie); h=0..255 equally weighted",
  "two_sigma": "Common mu within each schedule; low sigma first n1 reads, high sigma remaining 500-n1; n1=25..475 step25",
  "boundary_rule": "Once only: if any initial single/two winner for either objective uses mu=5.72 or sigma=0.18, add mu5.76,5.80 and sigma0.21,0.24 over expanded Cartesian grid",
  "refinement": "Top1 per family/objective after boundary scan: mu +/-0.01 V; each sigma +/-0.0075 V; deduplicate; same bounds [5.38,5.82] and sigma[0,0.25]",
  "shortlist": "Top2 per family per objective after refinement, plus fixed unretuned references; select winner per family/objective on fresh selection only",
  "splits": {
    "train": {
      "layouts": 6,
      "repeats": 2,
      "seed": 2026110310
    },
    "selection": {
      "layouts": 12,
      "repeats": 2,
      "seed": 2026110311
    },
    "test": {
      "layouts": 48,
      "repeats": 4,
      "seed": 2026110312
    }
  },
  "noise": "clip(sum12_uniform-6,-2,2); IID WL/read and shared by candidate strings; sigma scale not exact SD",
  "masks": "Uniform independent-cardinality layout per h, fixed across reads/repeats",
  "query": "Fixed SL->low-WL->high-WL ordering, same as prior experiments",
  "beta": 0.002,
  "lambda_per_V": 0.02,
  "VT_H": 5.312,
  "VT_L": -2.369,
  "Vread_high": 8.0,
  "VBL": 0.7,
  "Isense": 1e-07,
  "model_scope": "Same assumed Level-1 MOS, body tied source, no subthreshold/parasitic/readout-noise/IV-calibration changes",
  "kernel_sha256": "6a5769031b5f096474a2e5bf678b1455ae63d17b0cf7178784e80bab732d66bd",
  "worst_uniform_all_on_threshold_V": 5.472820416728185,
  "all_on_shortcut": "If mu-2sigma >= U, every read/candidate is provably on under clipped noise; exact constant prefixes used",
  "no_test_retuning": true,
  "old_results": "Previous 512-cell data NOT reused for training/selection/test"
}

Search size: {
  "candidates": [
    {
      "family": "single",
      "mu": 5.49,
      "sigma1": 0.0475,
      "sigma2": 0.0475,
      "n1": 500
    },
    {
      "family": "single",
      "mu": 5.53,
      "sigma1": 0.07,
      "sigma2": 0.07,
      "n1": 500
    },
    {
      "family": "single",
      "mu": 5.51,
      "sigma1": 0.0625,
      "sigma2": 0.0625,
      "n1": 500
    },
    {
      "family": "two",
      "mu": 5.49,
      "sigma1": 0.04,
      "sigma2": 0.0625,
      "n1": 275
    },
    {
      "family": "two",
      "mu": 5.48,
      "sigma1": 0.0325,
      "sigma2": 0.055,
      "n1": 300
    },
    {
      "family": "two",
      "mu": 5.48,
      "sigma1": 0.0325,
      "sigma2": 0.0475,
      "n1": 300
    },
    {
      "family": "two",
      "mu": 5.49,
      "sigma1": 0.04,
      "sigma2": 0.0625,
      "n1": 300
    },
    {
      "family": "single",
      "mu": 5.45,
      "sigma1": 0.06,
      "sigma2": 0.06,
      "n1": 500
    },
    {
      "family": "two",
      "mu": 5.45,
      "sigma1": 0.045,
      "sigma2": 0.06,
      "n1": 225
    }
  ],
  "references": [
    {
      "family": "single",
      "mu": 5.45,
      "sigma1": 0.06,
      "sigma2": 0.06,
      "n1": 500
    },
    {
      "family": "two",
      "mu": 5.45,
      "sigma1": 0.045,
      "sigma2": 0.06,
      "n1": 225
    }
  ],
  "points_evaluated": 119,
  "schedules_scored": 10265
}

Mean-accuracy and K75-coverage candidates were selected separately, per family,
on independent selection data. Coverage means number of h/h+1 pairs with A_h>=0.75;
ties score 0.5. Count-linearity RMSE is a secondary diagnostic and final tie-break
only after ranking criteria, not the primary objective. No data rescaling, imposed monotonicity or
curve smoothing. Every pairwise count comparison occurs WITHIN a 500-read trial.

## Frozen selected settings and untouched final results

{
  "roles": [
    {
      "role": "single_coverage75",
      "id": "single_v5.53000000_s0.07000000_s20.07000000_n500",
      "family": "single",
      "mu": 5.53,
      "sigma1": 0.07,
      "sigma2": 0.07,
      "n1": 500,
      "mean_accuracy": 0.59521484375,
      "coverage60": 75,
      "coverage70": 67,
      "coverage75": 66,
      "line_RMSE": 215.23493131275387,
      "accuracy95low": 0.593658447265625,
      "accuracy95high": 0.5967819213867188,
      "K75_estimator_bootstrap95": [
        61.0,
        66.0
      ],
      "tie_fraction": 0.6963297526041666,
      "reversed_fraction": 0.056620279947916664,
      "mean_count_h0": 500.0,
      "mean_count_h256": 65.09375,
      "accuracy_distance_difference_2": 0.6374489379084968,
      "accuracy_distance_difference_4": 0.6546545619235836,
      "accuracy_distance_difference_8": 0.6624100568942436,
      "accuracy_distance_difference_16": 0.6690871369294605
    },
    {
      "role": "single_mean_accuracy",
      "id": "single_v5.51000000_s0.06250000_s20.06250000_n500",
      "family": "single",
      "mu": 5.51,
      "sigma1": 0.0625,
      "sigma2": 0.0625,
      "n1": 500,
      "mean_accuracy": 0.599365234375,
      "coverage60": 107,
      "coverage70": 73,
      "coverage75": 45,
      "line_RMSE": 162.21147729738496,
      "accuracy95low": 0.5978996276855468,
      "accuracy95high": 0.6010442097981771,
      "K75_estimator_bootstrap95": [
        41.0,
        51.0
      ],
      "tie_fraction": 0.6015625,
      "reversed_fraction": 0.099853515625,
      "mean_count_h0": 500.0,
      "mean_count_h256": 3.0416666666666665,
      "accuracy_distance_difference_2": 0.6632455065359477,
      "accuracy_distance_difference_4": 0.7084465579710145,
      "accuracy_distance_difference_8": 0.7217725066934404,
      "accuracy_distance_difference_16": 0.7301607883817427
    },
    {
      "role": "two_coverage75",
      "id": "two_v5.49000000_s0.04000000_s20.06250000_n300",
      "family": "two",
      "mu": 5.49,
      "sigma1": 0.04,
      "sigma2": 0.0625,
      "n1": 300,
      "mean_accuracy": 0.6324869791666666,
      "coverage60": 123,
      "coverage70": 67,
      "coverage75": 52,
      "line_RMSE": 125.4174034806161,
      "accuracy95low": 0.6307370503743489,
      "accuracy95high": 0.6343180338541667,
      "K75_estimator_bootstrap95": [
        52.0,
        58.0
      ],
      "tie_fraction": 0.3830159505208333,
      "reversed_fraction": 0.17600504557291666,
      "mean_count_h0": 500.0,
      "mean_count_h256": 9.729166666666666,
      "accuracy_distance_difference_2": 0.7071589052287581,
      "accuracy_distance_difference_4": 0.7775650527009222,
      "accuracy_distance_difference_8": 0.8298401941097724,
      "accuracy_distance_difference_16": 0.8587050484094052
    },
    {
      "role": "two_mean_accuracy",
      "id": "two_v5.49000000_s0.04000000_s20.06250000_n300",
      "family": "two",
      "mu": 5.49,
      "sigma1": 0.04,
      "sigma2": 0.0625,
      "n1": 300,
      "mean_accuracy": 0.6324869791666666,
      "coverage60": 123,
      "coverage70": 67,
      "coverage75": 52,
      "line_RMSE": 125.4174034806161,
      "accuracy95low": 0.6307370503743489,
      "accuracy95high": 0.6343180338541667,
      "K75_estimator_bootstrap95": [
        52.0,
        58.0
      ],
      "tie_fraction": 0.3830159505208333,
      "reversed_fraction": 0.17600504557291666,
      "mean_count_h0": 500.0,
      "mean_count_h256": 9.729166666666666,
      "accuracy_distance_difference_2": 0.7071589052287581,
      "accuracy_distance_difference_4": 0.7775650527009222,
      "accuracy_distance_difference_8": 0.8298401941097724,
      "accuracy_distance_difference_16": 0.8587050484094052
    }
  ],
  "all_statistics": {
    "single_v5.53000000_s0.07000000_s20.07000000_n500": {
      "family": "single",
      "mu": 5.53,
      "sigma1": 0.07,
      "sigma2": 0.07,
      "n1": 500,
      "mean_accuracy": 0.59521484375,
      "coverage60": 75,
      "coverage70": 67,
      "coverage75": 66,
      "line_RMSE": 215.23493131275387,
      "accuracy95low": 0.593658447265625,
      "accuracy95high": 0.5967819213867188,
      "K75_estimator_bootstrap95": [
        61.0,
        66.0
      ],
      "tie_fraction": 0.6963297526041666,
      "reversed_fraction": 0.056620279947916664,
      "mean_count_h0": 500.0,
      "mean_count_h256": 65.09375,
      "accuracy_distance_difference_2": 0.6374489379084968,
      "accuracy_distance_difference_4": 0.6546545619235836,
      "accuracy_distance_difference_8": 0.6624100568942436,
      "accuracy_distance_difference_16": 0.6690871369294605
    },
    "single_v5.51000000_s0.06250000_s20.06250000_n500": {
      "family": "single",
      "mu": 5.51,
      "sigma1": 0.0625,
      "sigma2": 0.0625,
      "n1": 500,
      "mean_accuracy": 0.599365234375,
      "coverage60": 107,
      "coverage70": 73,
      "coverage75": 45,
      "line_RMSE": 162.21147729738496,
      "accuracy95low": 0.5978996276855468,
      "accuracy95high": 0.6010442097981771,
      "K75_estimator_bootstrap95": [
        41.0,
        51.0
      ],
      "tie_fraction": 0.6015625,
      "reversed_fraction": 0.099853515625,
      "mean_count_h0": 500.0,
      "mean_count_h256": 3.0416666666666665,
      "accuracy_distance_difference_2": 0.6632455065359477,
      "accuracy_distance_difference_4": 0.7084465579710145,
      "accuracy_distance_difference_8": 0.7217725066934404,
      "accuracy_distance_difference_16": 0.7301607883817427
    },
    "two_v5.49000000_s0.04000000_s20.06250000_n300": {
      "family": "two",
      "mu": 5.49,
      "sigma1": 0.04,
      "sigma2": 0.0625,
      "n1": 300,
      "mean_accuracy": 0.6324869791666666,
      "coverage60": 123,
      "coverage70": 67,
      "coverage75": 52,
      "line_RMSE": 125.4174034806161,
      "accuracy95low": 0.6307370503743489,
      "accuracy95high": 0.6343180338541667,
      "K75_estimator_bootstrap95": [
        52.0,
        58.0
      ],
      "tie_fraction": 0.3830159505208333,
      "reversed_fraction": 0.17600504557291666,
      "mean_count_h0": 500.0,
      "mean_count_h256": 9.729166666666666,
      "accuracy_distance_difference_2": 0.7071589052287581,
      "accuracy_distance_difference_4": 0.7775650527009222,
      "accuracy_distance_difference_8": 0.8298401941097724,
      "accuracy_distance_difference_16": 0.8587050484094052
    },
    "single_v5.45000000_s0.06000000_s20.06000000_n500": {
      "family": "single",
      "mu": 5.45,
      "sigma1": 0.06,
      "sigma2": 0.06,
      "n1": 500,
      "mean_accuracy": 0.5620930989583333,
      "coverage60": 77,
      "coverage70": 29,
      "coverage75": 9,
      "line_RMSE": 208.4748580544128,
      "accuracy95low": 0.5602010091145834,
      "accuracy95high": 0.5638633728027345,
      "K75_estimator_bootstrap95": [
        7.0,
        17.0
      ],
      "tie_fraction": 0.615966796875,
      "reversed_fraction": 0.12992350260416666,
      "mean_count_h0": 500.0,
      "mean_count_h256": 0.0,
      "accuracy_distance_difference_2": 0.6133680555555555,
      "accuracy_distance_difference_4": 0.6690649703557312,
      "accuracy_distance_difference_8": 0.6971427376171352,
      "accuracy_distance_difference_16": 0.7132607192254495
    },
    "two_v5.45000000_s0.04500000_s20.06000000_n225": {
      "family": "two",
      "mu": 5.45,
      "sigma1": 0.045,
      "sigma2": 0.06,
      "n1": 225,
      "mean_accuracy": 0.587982177734375,
      "coverage60": 115,
      "coverage70": 41,
      "coverage75": 8,
      "line_RMSE": 156.31930869155505,
      "accuracy95low": 0.586090087890625,
      "accuracy95high": 0.5899658203125,
      "K75_estimator_bootstrap95": [
        11.0,
        21.0
      ],
      "tie_fraction": 0.4992879231770833,
      "reversed_fraction": 0.16237386067708334,
      "mean_count_h0": 500.0,
      "mean_count_h256": 0.0,
      "accuracy_distance_difference_2": 0.6574959150326798,
      "accuracy_distance_difference_4": 0.736526268115942,
      "accuracy_distance_difference_8": 0.7679572456492637,
      "accuracy_distance_difference_16": 0.7820928423236515
    }
  },
  "paired_improvements": [
    {
      "role": "single_coverage75",
      "reference": "single_v5.45000000_s0.06000000_s20.06000000_n500",
      "mean_gain": 0.03312174479166674,
      "gain95low": 0.030740610758463505,
      "gain95high": 0.035532887776692675
    },
    {
      "role": "single_mean_accuracy",
      "reference": "single_v5.45000000_s0.06000000_s20.06000000_n500",
      "mean_gain": 0.03727213541666674,
      "gain95low": 0.03508453369140629,
      "gain95high": 0.03963216145833326
    },
    {
      "role": "two_coverage75",
      "reference": "two_v5.45000000_s0.04500000_s20.06000000_n225",
      "mean_gain": 0.04450480143229163,
      "gain95low": 0.04184951782226559,
      "gain95high": 0.04721094767252614
    },
    {
      "role": "two_mean_accuracy",
      "reference": "two_v5.45000000_s0.04500000_s20.06000000_n225",
      "mean_gain": 0.04450480143229163,
      "gain95low": 0.04184951782226559,
      "gain95high": 0.04721094767252614
    }
  ],
  "ltspice_audit": {
    "jobs": [
      {
        "case": "case0",
        "job": "case0_part0",
        "decisions": 8,
        "mismatches": 0,
        "max_current_abs_error_nA": 0.0005919957856704044,
        "gate_error_V": 2.3800106951910038e-07
      },
      {
        "case": "case0",
        "job": "case0_part1",
        "decisions": 8,
        "mismatches": 0,
        "max_current_abs_error_nA": 0.0002815170318890935,
        "gate_error_V": 2.3800106951910038e-07
      },
      {
        "case": "case0",
        "job": "case0_part2",
        "decisions": 4,
        "mismatches": 0,
        "max_current_abs_error_nA": 0.0001492992396518883,
        "gate_error_V": 2.3800106951910038e-07
      },
      {
        "case": "case1",
        "job": "case1_part0",
        "decisions": 8,
        "mismatches": 0,
        "max_current_abs_error_nA": 0.0007161418125356774,
        "gate_error_V": 2.3826067430121611e-07
      },
      {
        "case": "case1",
        "job": "case1_part1",
        "decisions": 8,
        "mismatches": 0,
        "max_current_abs_error_nA": 0.00041146108742268824,
        "gate_error_V": 2.3826067430121611e-07
      },
      {
        "case": "case1",
        "job": "case1_part2",
        "decisions": 4,
        "mismatches": 0,
        "max_current_abs_error_nA": 0.00020534685065055084,
        "gate_error_V": 2.3826067430121611e-07
      },
      {
        "case": "case2",
        "job": "case2_part0",
        "decisions": 8,
        "mismatches": 0,
        "max_current_abs_error_nA": 0.0006666880381204218,
        "gate_error_V": 2.381671500018001e-07
      },
      {
        "case": "case2",
        "job": "case2_part1",
        "decisions": 8,
        "mismatches": 0,
        "max_current_abs_error_nA": 0.0003948628091210498,
        "gate_error_V": 2.381671500018001e-07
      },
      {
        "case": "case2",
        "job": "case2_part2",
        "decisions": 4,
        "mismatches": 0,
        "max_current_abs_error_nA": 0.00021464074962243448,
        "gate_error_V": 2.381671500018001e-07
      }
    ],
    "total_decisions": 60,
    "total_disagreements": 0,
    "cases": [
      {
        "case": "case0",
        "id": "single_v5.53000000_s0.07000000_s20.07000000_n500",
        "spec": {
          "family": "single",
          "mu": 5.53,
          "sigma1": 0.07,
          "sigma2": 0.07,
          "n1": 500
        }
      },
      {
        "case": "case1",
        "id": "single_v5.51000000_s0.06250000_s20.06250000_n500",
        "spec": {
          "family": "single",
          "mu": 5.51,
          "sigma1": 0.0625,
          "sigma2": 0.0625,
          "n1": 500
        }
      },
      {
        "case": "case2",
        "id": "two_v5.49000000_s0.04000000_s20.06250000_n300",
        "spec": {
          "family": "two",
          "mu": 5.49,
          "sigma1": 0.04,
          "sigma2": 0.0625,
          "n1": 300
        }
      }
    ]
  },
  "K75_scope": "Point estimate, bootstrap of the non-smooth estimator, not certified population coverage"
}

Complete-layout bootstrap preserves repeats, distance correlations and shared-WL
noise. Confidence bands are pointwise. K75 point estimates/estimator bootstrap
are not finite-sample certification of true population coverage. This is a
best-found bounded search, not proof of global optimality or impossibility.

The search range is an exploratory circuit-model domain, NOT a validated gate
driver/reliability window. Earlier 5.30..5.60 V limits were hypothetical, not
hardware measurements; they are not silently enforced here. The noise law is
the existing clipped 12-uniform Gaussian approximation, not an exact unbounded
normal. Sigma is generator scale. Body tied to source; no subthreshold, readout
noise, capacitance, transient, cell variation or I-V calibration introduced.
Query-drive polarity remains fixed. Counts are not retrieval Recall@K.
Full curves and accuracy statistics are mathematical current-model simulations;
any LTspice audit below is an independent small numerical check, not full MC.
