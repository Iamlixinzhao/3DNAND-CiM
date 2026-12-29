# Conventional baseline: Samsung 980 PRO read-out + host Hamming distance

This file documents exactly what `baselines.py` (function `baseline(N)`) assumes for the
conventional system that the 3D NAND CiM design is compared against.

## Data flow (three steps)

1. **Read from SSD.** The stored data are the N pre-computed **128-bit binary codes**
   (Hamming embeddings / hashes), not raw data. Total read volume = N x 128 bits.
2. **Move into host memory.** Bus/PCIe transfer energy is already inside the drive-level SSD
   figure (step 1). On the host, each 128-bit code costs ceil(128/64) = **2 DRAM accesses of 64 bits**.
3. **Compute Hamming distance on the host.** Every code is compared exactly with the query
   (query assumed already resident). Modeled as 2 x 128 / 32 = **8 32-bit operations per code**
   (XOR / popcount / accumulate approximated as 32-bit adds). No CPU instruction-fetch, cache
   or SIMD overhead is modeled.

## Energy constants

| Step | Constant | Formula | Source |
|---|---|---|---|
| SSD read | **~108.9 pJ/bit** | 6.1 W / (7,000 MB/s x 8) | Samsung 980 PRO datasheet (2 TB, active read). **Drive-level** (controller, DRAM cache, PCIe included), not NAND-chip energy |
| DRAM access | **1.3 nJ** per 64-bit access (low) / 2.6 nJ (high) | N x 2 x E_DRAM | Horowitz, ISSCC 2014 |
| Hamming compute | **0.1 pJ** per 32-bit op | N x 8 x 0.1 pJ | Horowitz, ISSCC 2014 |

**Low vs high** differ only in the DRAM access energy (1.3 vs 2.6 nJ). Slides and figures use
**low only** (decision of 28 Dec 2026): it is the most favorable case for the baseline, so the
reported savings are conservative.

## Resulting baseline energy (low)

| N | SSD read (uJ) | DRAM (uJ) | Compute (uJ) | Total low (uJ) | Total high (uJ) |
|---:|---:|---:|---:|---:|---:|
| 10^4 | 139.4 | 26 | 0.008 | 165.44 | 191.44 |
| 10^5 | 1,394.4 | 260 | 0.08 | 1,654.37 | 1,914.37 |
| 10^6 | 13,943.7 | 2,600 | 0.8 | 16,543.66 | 19,143.66 |

The SSD read dominates (~84% of the low total).

## Latency models (energy is identical for both)

| Model | Formula | 10^4 / 10^5 / 10^6 | Meaning |
|---|---|---|---|
| SSD streaming readout | N x 16 B / 7,000 MB/s | 0.023 / 0.229 / 2.29 ms | Full-bandwidth commercial SSD; all channels/dies parallel (optimistic lower bound) |
| Flash-Cosmos serial page read | ceil(N x 128 / 131,072) pages x t_R, t_R = 22.5 us | 10 / 98 / 977 pages = 0.225 / 2.21 / 22.0 ms | One 16 KiB page after another, no parallelism (conservative). Only t_R is borrowed from Flash-Cosmos (MICRO 2022, SLC mode); the system itself is not reproduced |

Our latency = T (500) x sensing time x batches (P = 16,384 strings: 1 / 7 / 62 batches).
Our worst case (22.5 us per read) uses the same t_R, so its ratio to the serial-page model is
500 x batches / pages (e.g. 500 / 10 = 50x at N = 10^4).

## Caveats

* Omitting CPU overhead makes the baseline look cheaper than reality; using drive-level SSD
  power makes it look more expensive than chip-level NAND reads. A chip-level page-read energy
  (collaborator data or ISSCC) is pending and will replace 108.9 pJ/bit.
