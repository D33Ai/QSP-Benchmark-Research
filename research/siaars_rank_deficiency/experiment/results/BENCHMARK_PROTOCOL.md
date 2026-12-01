# Rank-deficiency routing pilot

Each input is an array of indexed integers in hexadecimal under the JSON field `weights_hex`. A worker receives a method and an input file. The outer supervisor hashes every file and records the roster before timing. No truth metadata is supplied to a worker. The cold harness uses four arms.

| Arm | Policy |
|---|---|
| previous | November 30 SIAARS sparse router with prior raw-row, contraction, full-rank circuit and Z3 policies |
| candidate | Same routing policy, with a component-complement gauge attempt and then a guarded rank-aware exact search on the previous contraction solver's explicit DEPENDENT handoff |
| sat | Generic Boolean Z3 encoding of the indexed integer rows |
| rank | Standalone new rank-aware solver, including explicit refusals and budget exits |

Shuffle all (input,repeat) pairs with seed 20261130711, then launch all four arms consecutively per pair. The four-arm permutation is random per input and cyclically rotated once per repeat. The process starts a fresh interpreter for each observation. The one-second hard wall budget includes launch, imports, input loading, solving, inline checks and evidence emission. Killing an expired process can return after the deadline, and late output cannot count as a decision. The parent runs on one logical CPU when affinity is available. It never runs two solvers concurrently.

Report the median charged time for every input and arm, with late times capped at one second. Geometric-mean speed comparisons include only inputs on which both arms returned the same decision in all three repeats. The decision-evidence audit is separate from speed scoring. STATUS counts and paths in the summary are per unique input, with differences across repetitions retained as joined strings. The warm time and compilation comparisons from the previous project are separate experiments.
