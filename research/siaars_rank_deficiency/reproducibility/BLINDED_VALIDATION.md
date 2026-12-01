# Independent blinded validation handoff

**Status.** The shipped pilot is exploratory. One workstream knew the recognizer and the construction recipes. Independent proof replay establishes individual ground truths. A genuinely blinded out-of-family accuracy or speed estimate still requires new, separately authored inputs.

## Before either party sees the other's results

1. An independent custodian defines a target sampling population, family strata, sample counts, sizes, seeds, permitted repeats and exclusions. Include accepted and rejected-looking layouts at similar sizes, unseen obstructions, matched feasible controls, near misses and valid sparse instances built without parity paths. Distinguish repeated relabelings from independent draws. If the population is a deliberate challenge set, report results for that set.
2. A runner commits to the frozen files, raw-integer input contract, methods, method order randomization, equal wall budget, repetition count, host policy and scoring. Use the files already fixed by the local design lock for literal replication. Any revised routing or budget policy gets its own separately frozen arm.
3. The custodian writes only one `weights_hex` array and an opaque random filename per public input. Preserve duplicate weights and the order of indexed items. Keep the construction code, family names, answer labels, witnesses, NO evidence, strata and salts private. Generate a 32-byte random salt, include it with the labels and provenance in a private opening file, and calculate its SHA-256 digest. Commit separately to a sorted list of SHA-256 hashes of the actual public input files. Date or independently witness the commitments before dispatch. The salt prevents dictionary attacks on a small label space.
4. Give the runner only the raw input directory and the agreed public commitments. The custodian withholds the opening. The runner does not tune thresholds, filter hard cases, rerun select timeouts or request labels during the trial.

## Run and lock predictions

Run the frozen cold harness from the extracted experiment directory on the opaque files. Choose opaque filenames that do not reuse primary-study case IDs. The timed workers receive a method name and a single input path.

```sh
python3 bench.py run holdout/inputs holdout/measured
sha256sum holdout/measured/runs.jsonl holdout/measured/environment.json
```

The runner sends the hashes to the custodian or an independent timestamped record before reveal. Preserve all rows including UNKNOWN, ERROR, UNSUPPORTED, INVALID_WITNESS and TIMEOUT. A timeout is never a negative decision. Use the environment record to verify the observed input roster and raw hashes.

## Reveal, verify and score

After locking predictions, exchange the opening and labeled provenance, check both commitments, and retain original bytes. Replay every YES against the raw integer sum. Replay every NO against an independently checkable proof or a fully described independent exact method. The bundled audit can use appropriate untrusted projection hints or raw-row search. If the evidence generator reaches its offline limit, carry the case as unresolved unless the custodian supplies separately verifiable evidence. Report any disagreements, unsupported inputs, invalid claims and unresolved cases individually.

Score recognized coverage, decision coverage, checked errors, process wall time and recognition-only overhead by predeclared stratum. Compare joint-solves latency alongside all-input deadline-capped costs and the count of cases uniquely solved by each arm. If reporting sampling uncertainty, resample independent core families or instances according to the declared sampling unit. Repeated shuffles, widths on the same core and timer repeats are dependent observations. All inputs in the present public release are now visible and belong to exploratory evaluation.
