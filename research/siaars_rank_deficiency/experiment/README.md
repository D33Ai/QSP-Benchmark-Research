# SIAARS rank-deficient sparse partition experiment

**Super Intelligence Assisted Algorithmic Route and Solver** · Research release for technical review · November 30, 2026

See the research paper linked from the project landing page for the main result and scorecard. **CHALLENGE.md** contains the 74-weight counterexample, its matching YES controls and the direct contradiction. **THEORY.md** contains the structural theorems, hypotheses, complexity bounds and sources.

## Try the research router

Use Python 3.10+ with assertions enabled. All examples below are run from the extracted package directory. Structural methods and the evidence replay use the standard library. Direct or fallback SAT in the timing harness requires a discoverable native Z3 library (libz3.so.4 on the tested Linux host). The standalone command does not impose the harness's process deadline.

```bash
python3 solve.py data/challenge/inputs/codim1_obstruction.json
python3 solve.py data/challenge/inputs/codim1_twist_control.json --method count
python3 solve.py data/ladder/inputs/depth_32.json --method count
```

The default route checks the original indexed weights. It reuses the November 30 baseline and adds two attempts when certified contraction returns DEPENDENT. First it cancels any common flip within each triple and tests whether the normalized map can realize all assignments up to connected-component complements. Next it splits the remaining affine space on row differences, abandoning the search at its limits. Both structural routes verify YES on the integer input and replay their NO evidence. A deferral hands control to Z3. The separate counting command returns **grouped** coloring counts or a documented deferral at its resource limits. The number of indexed subsets may include multiple source and gadget completions for a single grouping.

## Verify the delivered research

```bash
python3 verify_release.py
```

This checks every file hash, replays both cold audits, the warm summary, construction evidence, exhaustive character-count tests, corrupt-proof controls, the Rado diagnostic and the separate seven-depth challenge. No private checkout, external service, network access or SAT installation is needed to verify the recorded decisions. See the individual commands in the script to inspect one layer. The verifier also regenerates the 56 fresh primary inputs. The 31 inherited NO certificates are stored directly in `evidence/archived_no_records.json`. The original recognizer and exact indexed-subset counter are preserved under `frozen/vendor/frozen/` with source hashes. The earlier generalization study and its independent-review protocol are described in the paper and in the reproducibility guide.

## Rerun the timed experiment

Use a new directory for measurements. The original observation ledgers are retained for comparison.

```bash
python3 bench.py run data/inputs rerun/cold
python3 audit.py build --inputs data/inputs --results rerun/cold --evidence rerun/evidence
python3 warm.py run data/inputs rerun/warm
python3 warm.py audit data/inputs rerun/warm rerun/cold
```

The primary roster has 183 opaque inputs (127 previous and 56 additions). Four arms each got three cold runs, including a standalone affine diagnostic. The two complete routers each got six warm runs in persistent processes. Each call had one second; the three-arm primary decision comparisons fully completed. Timing includes a separate process per cold observation, and file read, result transmission and checks inside the selected route in warm observations. See `results/BENCHMARK_PROTOCOL.md` and `results/WARM_PROTOCOL.md` for the exact clocks and counterbalancing. All speedups in the note are geometric means of per-input median ratios against the preceding SIAARS sparse router on this host. Results for earlier API, QUBO or domain benchmarks use different workloads.

## Cost of recognition on the current roster

A separate diagnostic timed only the published frozen recognizer on preloaded integers from all 183 primary cases. Each input received one warmup and five timed calls in a fixed shuffled order on one CPU. The parser accepted 166 cases in a median 0.383 ms and declined 17 in 0.021 ms (medians of per-input medians). These 915 observations are independent timings of preprocessing, excluded from the full-router speed ratios. Reproduce using `python3 recognition_probe.py run /tmp/recognition.json`.

## Evidence map

| Location | Use |
|---|---|
| `data/inputs/`, `data/catalog_new.json`, `corpus.py` | 183 primary raw decks and the deterministic fresh generator |
| `results/cold_lock.sha256`, `results/warm_lock.sha256` | Hashes for the sealed comparisons; local design locks |
| `results/runs.jsonl`, `results/case_timings.csv`, `results/benchmark_summary.json` | Complete cold observations, case paths and summary |
| `recognition_probe.py`, `results/recognition_probe.json` | Individual parser-only timings, acceptance status and verification |
| `results/warm.jsonl`, `results/warm_cases.csv`, `results/warm_summary.json` | Persistent-worker observations and matched speedups |
| `audit.py`, `evidence/`, `results/audit.json` | Independent raw-input truth evidence, proof/witness replay, and relaxations |
| `data/challenge/`, `results/challenge/`, `results/challenge_syndromes.json` | Supplementary rank-one counterexample, two matched controls, separate timing and syndrome tables |
| `data/ladder/`, `ladder.py`, `results/ladder_*.json` | Seven depth tests and two equal-budget timing arms per depth |
| `solver.py`, `rank_check.py`, `gauge.py`, `bench.py` | Timed candidate and proof verification |
| `character_count.py`, `syndrome.py`, `test_characters.py` | Exact grouped counts via signed sums or explicit parity histograms |
| `matroid_study.py`, `results/matroid.json` | Separate, untimed independent-transversal analysis and reference tests |

The three rank-one challenge cases, the depth ladder, counting work and matroid diagnostic are post-design studies. Their evidence is separate from the 183-case speed comparison. The 32-insertion ladder is intentionally constructed to preserve one obstruction. It measures scaling on that construction. The project has no externally authored blinded validation in this release. The new package is an offline research candidate; the published repositories received no changes.
