# Complete 183-input coverage replay

This experiment calls the pinned public candidate's normal `bench.solve("candidate", weights)` entry point. At its generic SAT handoff, an optional bounded raw-octal decision route gets the first attempt. A deferral resumes the original generic solver. The production router and the originally published benchmark are separate from this research replay.

The portfolio made 183 decisions. All 134 YES witnesses were checked by indexing the input integers and comparing both sums exactly. The candidate returned 49 NO decisions. The bounded route handled seven inputs and generic SAT received zero calls. The JSON prediction ledger was written before the audit opened the 183 frozen evidence labels. All input hashes and decisions matched. The archived labels were public during development. This is a same-corpus eligibility and correctness check, with no matched latency comparison.

| Route | Inputs |
|---|---:|
| Contraction | 59 |
| Row search | 49 |
| Gauge normalization | 36 |
| Circuit | 17 |
| Rank | 14 |
| Bounded raw elimination or odd-column test | 7 |
| Existing odd-digit route | 1 |

Use Python 3.10 or later and Node.js 24. Run this command from `research/siaars_rank_deficiency` at the publication commit. Choose a new output directory. Native Z3 is needed if the raw route defers on a different input or host. The bounded route has a cooperative time budget. The replay adds a three-second process watchdog for the Node invocation.

```sh
python -B validation_2026_12_01/portfolio_replay/replay.py --experiment experiment --bounded validation_2026_12_01/bounded_route/probe.cjs --out fresh-portfolio-output
```

[Captured audit](recorded/audit.json) · [Frozen predictions and witness indices](recorded/predictions.json) · [Seven new certificates and independent checker](../bounded_route/)
