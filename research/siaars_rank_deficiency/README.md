# Hidden Parity Beyond the Fano Family
## Rank-Aware Solver Routing for Sparse Integer Partition

**Kellar A. Moore and Troy Hamner · D33 AI · Research preprint for technical review · December 1, 2026**

**Research goal.** Given only a list of integers, can a solver recognize when the numbers encode a simpler parity puzzle, use that structure to decide whether the list splits into two equal sums, and produce an answer someone else can check? We test where this shortcut works, what breaks it, and whether it saves time compared with a general SAT solver.

[Read the research paper (PDF)](paper/paper.pdf) · [LaTeX source](paper/paper.tex) · [Download the replication package](downloads/SIAARS_Rank_Deficiency_Replication.zip) · [Reproduce the results](reproducibility/README.md)

**Interactive companion.** Color the 18 groups, inspect the 14 exact triples and toggle the hidden parity relation. The browser enumerates all 262,144 assignments per deck and reconstructs exact integer witnesses for attainable colorings of both controls. Download the file and open it in a browser to run it offline. [Download the interactive lab](https://github.com/D33Ai/QSP-Benchmark-Research/raw/refs/heads/main/research/siaars_rank_deficiency/SIAARS_Hidden_Parity_Lab.html?download=1) · [HTML source](SIAARS_Hidden_Parity_Lab.html)

**December 1 research report.** Kellar A. Moore and Troy Hamner (co-contributor), D33 AI. Read the raw-integer counting cross-check, the bounded fallback experiment and the evidence for the next promotion decision. [Research report PDF](validation_2026_12_01/SIAARS_Research_Report.pdf) · [Validation code and raw records](validation_2026_12_01/README.md).

### Why one parity equation matters

Imagine coloring groups red or blue. Each triple must contain both colors. A coloring can satisfy every triple while assigning colors the original integers could never produce together. In a 74-weight example there are **600** ways to satisfy the visible triples. One additional parity equation rules out all 600. Exchanging the endpoints of two connections gives a puzzle with the same size and rank, where **360** group colorings do yield partitions. A group coloring can correspond to multiple integer subsets. [Construction and matched controls](experiment/CHALLENGE.md)

SIAARS (Super Intelligence Assisted Algorithmic Route and Solver) first looks for color flips shared across a row. When dependencies remain, it can search among assignments compatible with the source integers. A verified subset establishes YES. Structural contradictions can establish NO. The complete router can hand the problem to Z3 when its structural methods decline. The published recognizer is frozen. The new code changes how recognized structure is used.

### What transferred, and how fast?

In the first 43-input pilot the frozen recognizer accepted all 24 deliberately compatible out-of-family inputs and decided 21 within one second. It declined all six near misses. Fourteen rewired inputs covered eight size-and-seed constructions, including some encoded at several widths. Generic Z3 decided 43/43 and the historical exact affine counter completed 19/43 under the same deadline. The latter computes a stronger output, the number of indexed subsets. [Frozen pilot, with code, inputs and timings](reproducibility/frozen_generalization_pilot.zip)

The later experiment compared two complete SIAARS routers and direct Z3 on 183 inputs. All three agreed on **134 YES and 49 NO**. The 56 newly constructed cases include 54 based on Fano or cyclic cores and two unsupported controls. They principally test new parity dependencies and encodings. The pilots overlap and their counts should be read separately.

| Cohort | Generic SAT handoffs, previous → new | Cold speedup | Warm speedup |
|---|---:|---:|---:|
| All 183 inputs | 57 → 7 | 1.11× | 1.56× |
| 127 archived inputs | 11 → 7 | 1.01× | 1.05× |
| 56 new inputs | 46 → 0 | 1.38× | 3.86× |

Speedups compare the new router with the previous one, using the geometric mean of per-input median time ratios. Cold runs used fresh processes. Warm runs reused workers. All timed calls had a one-second budget on one logical CPU. In a separately designed three-case challenge the cold ratio was **0.93×**. A separate parser probe accepted 166 inputs and declined 17. Median parser times were 0.383 ms and 0.021 ms, respectively.

![Per-input cold and warm speed ratios for all 183 inputs, showing gains concentrated on the 50 cases that switched routes](figures/route_speedups.png)

### What the result means for complexity

For inputs with the recognized structure, let *d* count the independent parity restrictions and *k* be the size of the largest connected component remaining after the paper's legal reductions. The exact grouped-count algorithm takes at most **2^(d+k) × poly(L)** bit operations for binary input length *L*. This identifies a polynomial-time subcase when both parameters are bounded. Neither parameter has a proven universal bound here. The construction and timings leave P versus NP open. [Definitions and proofs](experiment/THEORY.md)

### Run the example

From this research directory, or after extracting the replication ZIP, use Python 3.10 or newer with assertions enabled.

```sh
python3 -B experiment/solve.py experiment/data/challenge/inputs/codim1_obstruction.json
python3 -B experiment/solve.py experiment/data/challenge/inputs/codim1_twist_control.json --method count
python3 -B experiment/verify_release.py
```

The first two commands return NO and 360 attainable group colorings, respectively. Evidence replay uses the Python standard library. Fresh timings and generic SAT calls require a native Z3 library. The December 1 rerun repeated both complete candidate and direct SAT decisions on every input and checked all 268 new YES witnesses. The data were constructed and evaluated within the same research effort. Independently checked decisions and external blinded validation answer different questions. [Audit and rerun instructions](reproducibility/README.md) · [External holdout protocol](reproducibility/BLINDED_VALIDATION.md)

[Solver implementation](experiment/solver.py) · [Complete router and timing harness](experiment/bench.py) · [Recorded outcomes](experiment/results/) · [Raw primary inputs](experiment/data/inputs/) · [November preprint](../hidden_parity/README.md)

[Cite this preprint (BibTeX)](cite.bib)
