# Re-encoding the three matched integer decks

This regression tests the published router and grouped counter after shuffling item indices and occupied octal-digit positions. It starts with the three raw challenge JSON files. The checker first verifies binary digits and four incidences per occupied column. Under these conditions column totals cannot carry. Reordering columns preserves every equality between a subset sum and its complement.

Run from this directory with Python 3.10 or later and an extracted copy of the [measurement release](https://github.com/D33Ai/QSP-Benchmark-Research/tree/4242eb2b7b3fa02a3155c0db6e3a86b0ec6dbe74/research/siaars_rank_deficiency/experiment).

```sh
python -B check_reencodings.py /path/to/experiment --out replay.json
```

The seeded experiment produced 12 distinct re-encodings for each of three structures. All 36 returned the original free and attainable grouped counts, and the candidate decisions agreed with the grouped counter. For the 24 YES runs, the script mapped the returned indices back to the original deck and checked exact equality of both integer sums in both representations. The 36 hashes and outputs are recorded in `results.json`. This is a regression test on three public structures. Independent generalization requires newly authored instances.
