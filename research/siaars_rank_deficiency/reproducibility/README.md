# Reproduce the partition study

Use the release’s complete experiment ZIP. The examples below assume that `experiment/` and `reproducibility/` sit side by side after extraction. The first command needs Python 3.10 or newer, with assertions enabled, and uses the standard library. The original timings used Python 3.12.14 on one Linux logical CPU. A second publication check used Python 3.12.16.

## Replay the evidence

```sh
cd experiment
python3 -B verify_release.py
python3 -B solve.py data/challenge/inputs/codim1_obstruction.json
python3 -B solve.py data/challenge/inputs/codim1_twist_control.json --method count
python3 -B solve.py data/ladder/inputs/depth_32.json --method count
```

The verifier checks file digests and the cold, warm and supplementary timing locks. It regenerates the 56 new primary inputs, replays integer witnesses and NO evidence, and reconstructs the timing tables from the archived observations. The three example outputs are NO, 360 attainable of 1,320 mixed group assignments, and zero attainable of 13,969,838,619,232,177,734,375,000 mixed group assignments. Counts of grouped assignments can differ from counts of indexed integer subsets.

```sh
cd ..
python3 -B reproducibility/review_summary.py experiment
```

This independent summary reader rebuilds the primary handoff counts and speed ratios from the individual timing observations. It also checks the 366 results and all 268 integer witnesses from the December 1 publication check. Expected output is stored in `publication_audit.json`. The 183 input files have distinct byte-level SHA-256 digests. Multiple files still share a construction, so this count does not measure family diversity.

## Rerun the solvers

For fresh generic SAT and complete-router timings, use Linux with a discoverable native Z3 library. The study used Z3 4.13.3.0. A fresh file path preserves the delivered evidence.

```sh
python3 -B reproducibility/check_live.py experiment /tmp/siaars-fresh-decisions.json
```

This starts a separate process with the same one-second deadline for each solver and input. It alternates SIAARS-first and Z3-first by input. All 366 recorded calls on December 1 agreed with the checked ground truths. These extra calls answer the reproducibility question on an already disclosed corpus. For a new timing comparison with the original randomized schedule and repeats, use the cold and warm commands in `experiment/README.md`. Report every timeout and record CPU, Python and Z3 versions.

## Earlier exact-reference comparison

`frozen_generalization_pilot.zip` contains the 43-input exploratory predecessor, including the published recognizer, the exact affine indexed-subset counter, four equal-budget decision arms and separate recognition-only probes. To replay its design lock and evidence from this directory, run:

```sh
python3 -m zipfile -e frozen_generalization_pilot.zip /tmp/siaars-generalization
(cd /tmp/siaars-generalization/qsp_generalization && python3 -B verify.py --catalog pilot/catalog.json --design-lock)
```

The archived pilot has 645 observations, including recognition probes. Its exact affine method finished 19 of the 43 decisions within one second. For the seven indexed weights [1, 9, 8, 1, 8, 1, 8], both full enumeration and the affine reference return 18 equal-partition subsets. This is a control. All recorded tests in these artifacts are internally constructed and exploratory. `BLINDED_VALIDATION.md` supplies a protocol for a separate custodian to create a new holdout.

## Public artifact provenance

The checksum-preserved solver and timer files are the ones in the original timing locks. The public packaging extracts the 31 inherited NO records into a plain JSON file, and the post-run audit reads this file directly. Each certificate remains tied to the SHA-256 digest of the integer input. Both the historical evidence bundle and this self-contained edition passed the full replay. The full release uses only synthetic partition decks, the study implementations, evidence and measurements.
