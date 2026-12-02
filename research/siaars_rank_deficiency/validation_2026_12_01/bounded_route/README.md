# Bounded raw-octal routing on seven archived SAT fallbacks

The archived research router sent seven of its 183 public inputs to SAT. This classical prefilter decided all seven after inspection of their raw digit profiles. Four positive cases have exact integer subset witnesses. The three negative cases have independently replayable certificates. Selection by prior route and inspection of the digit profiles make this a development-set result. Independent-family coverage and relative speed against direct Z3 remain open.

## Results

| Archived input | Fresh decision | Certificate | Peak separator width | First pass, ms | Warm median, ms |
|---|---|---|---:|---:|---:|
| i014 | NO | Odd frequency at octal position 6, counting from zero | — | 1.019 | 0.331 |
| i020 | YES | 106 selected weights | 9 | 9.033 | 3.664 |
| i022 | NO | Empty factor under the supplied elimination order | 9 | 25.948 | 7.778 |
| i031 | YES | 104 selected weights | 8 | 11.090 | 3.364 |
| i040 | YES | 106 selected weights | 7 | 3.665 | 3.342 |
| i042 | YES | 104 selected weights | 9 | 3.897 | 3.568 |
| new054 | NO | Empty factor under the supplied elimination order | 6 | 0.307 | 0.205 |

All seven passed the input guard. The prefilter decided seven, deferred zero and disagreed with zero archived answers. The first-run decisions were saved before consulting the evidence files for this comparison. Each timing covers in-memory JSON decoding through the decision and, for YES, integer witness verification. Fourteen retained measurements per case followed two warm-up rounds in one Node v24.14.1 process, with rotated forward and reverse order. File reads, process launch, certificate replay and SAT fallback are outside these measurements. The timing host was shared. This study did not make simultaneous measurements of Z3.

## Route and proof

The input contract is a JSON string containing an array named weights_hex. Each entry must be an unsigned hexadecimal integer string with a 0x prefix. The solver examines its octal expansion and accepts digit values 0 and 1. Every occupied position must contain at most seven ones. Each subset and its complement therefore have carry-free octal sums. Equality holds exactly when the subset uses half the ones at each position. An odd row immediately certifies impossibility.

For even rows the solver creates one Boolean variable per indexed weight and imposes an exact-half constraint per occupied digit. Within a width cap of 12, a deterministic minimum-fill ordering selects a variable, with degree and input order breaking ties. Width is the number of other live variables in the bucket. Each assignment to the remaining variables survives if either value of the eliminated variable satisfies every relation in its bucket. An empty result certifies NO. A complete elimination records enough choices to reconstruct a subset. The final arbitrary-precision sum check verifies it against the original integers.

A malformed or unsupported input, absence of any remaining variable within the width cap, or expiration of the 250 ms cooperative wall-clock budget produces DEFER for an exact fallback. The time check runs during digit scanning and elimination. Individual operations can finish slightly after the deadline. The first replay of a 12,000-variable synthetic timeout control returned DEFER in 250.233 ms. The width cap is a bound under the chosen ordering. A width deferral does not prove that every ordering exceeds 12.

## Reproduction

The research dataset is pinned at commit 4242eb2b7b3fa02a3155c0db6e3a86b0ec6dbe74. Use Node.js 24. From the public repository's `research/siaars_rank_deficiency` directory, run these three commands. Each script uses only built-in Node modules.

~~~sh
node validation_2026_12_01/bounded_route/probe.cjs --experiment experiment
node validation_2026_12_01/bounded_route/check.cjs --experiment experiment
node validation_2026_12_01/bounded_route/verify-certificates.cjs --experiment experiment
~~~

From another working directory, use the absolute paths to the scripts and dataset. Omitting the experiment option searches the script directory and its ancestors. The first two commands write replay-decisions.json and replay-validation.json next to the scripts. The third independently verifies certificates against the original weights without consulting any solver, generator or truth label.

| File | Purpose |
|---|---|
| probe.cjs | Deterministic prefilter and raw seven-input replay. Import solve(rawJSONString) for integration. |
| check.cjs | Independent brute force on 150 small generated inputs, width and format guards, cooperative timeout control, warm timing, raw witness checks and comparison with archived evidence. |
| verify-certificates.cjs | Independent verifier using string-valued relations for NO and direct integer sums for YES. |
| decisions.json | Immutable first-run decisions, raw positive witnesses and elapsed times before archived comparison. |
| validation.json | Immutable original brute-force results, width guard, comparison with archive and warm samples. |
| certificates.json | Four raw subset witnesses, one odd digit position and two explicit orders for the independent verifier. |

The original 150 synthetic cases had 93 feasible and 57 infeasible outcomes, all matching brute-force integer partition. A width-13 control exceeded the cap, and nonbinary-digit and carry-risk controls deferred. Portability, malformed-input handling, supplemental timeout testing and explicit NO traces were added after the captured timing run. Replaying the final source reproduced all seven decisions and independently verified all seven certificates.

[Public research experiment and data](https://github.com/D33Ai/QSP-Benchmark-Research/tree/4242eb2b7b3fa02a3155c0db6e3a86b0ec6dbe74/research/siaars_rank_deficiency)

