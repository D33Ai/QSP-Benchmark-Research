# Counting indexed partitions from the original integers

D33 AI, December 1, 2026. Research by Kellar A. Moore with co-contributor Troy Hamner.

Two separately implemented Python programs counted the indexed equal-sum subsets in the three 74-weight challenge decks. Each starts from the hexadecimal integer list. Neither consumes grouped colorings, source maps, construction hints, solver output, expected answers, or the other program. Each subset and its complement count separately. Equal-valued weights at different indices remain distinct. For these nonempty decks each unordered partition corresponds to exactly two indexed subsets.

| Raw deck | Balanced indexed subsets | Unordered partitions | Peak separator in the first method |
|---|---:|---:|---:|
| Obstruction | 0 | 0 | 7 items |
| Incidence-swap control | 66,240 | 33,120 | 7 items |
| Cyclic control | 386,400 | 193,200 | 7 items |

The published grouped-coloring counts are 0, 360 and 1,680 in the same order. Multiple choices of physical items can realize a single coloring. The mean indexed completion counts are 184 and 230 per attainable coloring in the two controls. These are aggregate ratios. The calculation gives exact results for three public, purpose-built decks. The maximum separator size of seven is specific to these instances and this elimination order.

## Why the first count is exact

1. Read each input integer in base eight, preserving its item index. Verify every digit is zero or one and every occupied column contains exactly four ones across all items. Every challenge deck has 38 such columns. A selected subset therefore contributes an integer between zero and four in each column. Both the full sum and every subset sum are carry-free. The half-total has digit two in every occupied column. Integer equality is equivalent to selecting exactly two of the four participating items at each column.
2. Create one Boolean variable per indexed item and a 0/1 factor per column. Multiplying all factors gives one exactly on the balanced subsets. Summing this product over all binary vectors therefore yields their count.
3. To eliminate an item, multiply all factors that contain its variable, then add the two entries for the two index choices at each boundary assignment. All other factors are independent of that variable and can be pulled outside the sum. This preserves the global count after every elimination. The last product of scalar factors is the exact integer result. The deterministic min-fill order only controls the size of tables. On these decks each temporary joint factor involved at most eight Boolean variables. The per-step record in `counts.json` includes the eliminated index, separator size and count of nonzero residual entries.

## Cross-check by residual target recursion

The second implementation computes the true half-total from the raw integer sum, independently decodes its octal digits, and verifies aggregate input digit sums fit without a carry. For an item of weight w, a target is reached either by omitting the item and keeping the target or by including it and subtracting w. The branches enumerate disjoint indexed choices. A suffix can contribute at most the sum of its remaining digits to each column, so a componentwise shortage or negative residual prunes the branch. A zero residual has one completion because all weights are positive. Packed digits have a spare guard bit per column so that bound checks cannot borrow across columns. A frontier heuristic orders items and memoization reuses suffix/target states. The program recovers one witness per positive deck and re-sums the original integers at its recorded indices. `integer_counts.json` stores exact counts, witness indices and decimal witness sums. A declared state limit raises an error if exhausted.

The two algorithms share the carry-free observation and the source files. They calculate the result by different recursions, providing an internal check of the preprint's YES/NO decisions without using generator metadata. External generalization and runtime comparisons require separate experiments.

## Validation

Both methods agreed with literal subset enumeration on 131 small decks, including duplicate values, disjoint columns, overlapping columns, 65 feasible decks and 66 infeasible decks. Four inputs outside the first counter's contract were rejected. Three fixed relabelings of each published challenge deck preserved each count in both implementations. Item permutations relabel the decisions. Digit permutations preserve the same carry-free column equalities. The nine transformed decks exercise these symmetries and remain members of the original constructions. `validation.json` supplies the seed and results.

## Replay

Use Python 3.10 or newer and no third-party packages. From this directory run the commands below with the three actual file paths in place of `DECK1 DECK2 DECK3`. Each output is deterministic and includes the original input digests or the deterministic test seed. Write to fresh output paths to retain the recorded evidence.

```sh
python -B indexed_oracle.py DECK1 DECK2 DECK3 --out replay_counts.json
python -B integer_crosscheck.py DECK1 DECK2 DECK3 --out replay_integer_counts.json
python -B validate.py DECK1 DECK2 DECK3 --out replay_validation.json
```

The inputs are the three JSON files in the [pinned challenge input directory](https://github.com/D33Ai/QSP-Benchmark-Research/tree/4242eb2b7b3fa02a3155c0db6e3a86b0ec6dbe74/research/siaars_rank_deficiency/experiment/data/challenge/inputs). Compare the raw integer calculation with the [published grouped analysis](https://github.com/D33Ai/QSP-Benchmark-Research/blob/4242eb2b7b3fa02a3155c0db6e3a86b0ec6dbe74/research/siaars_rank_deficiency/experiment/CHALLENGE.md).
