# Hidden parity in sparse integer partition

**D33 AI research report · December 1, 2026**  
**Kellar A. Moore, D33 AI**  
**Troy Hamner, co-contributor, D33 AI**

[Download the research report (PDF)](SIAARS_Research_Report.pdf) · [Original preprint and LaTeX](../paper/) · [Interactive experiment](../SIAARS_Hidden_Parity_Lab.html) · [Raw challenge inputs](../experiment/data/challenge/inputs/)

## What SIAARS contributes

SIAARS routes an optimization problem to a solver that fits its structure and checks what the returned evidence establishes. The public sparse-partition experiment uses classical computation. A tempting shortcut treats the recovered local groups as independently colorable. Our 74-weight example shows exactly why that shortcut can give a false YES and how to recover the missing compatibility check from the physical source map.

## Three ways to check the same decision

1. **Mathematical argument.** The split Fano block forces A and B to differ. The punctured block forces C and D to agree. The physical source map requires A XOR B XOR C XOR D to vanish. The three conditions cannot hold together. A compatible assignment lifts through the verified gadgets back to a partition of the integers. The original proof also specifies the hypotheses for legal contractions and for exact grouped counting in time exponential in the parity deficit and residual component size. [Challenge](../experiment/CHALLENGE.md) · [Theory](../experiment/THEORY.md)
2. **Grouped enumeration.** Enumerating all 262,144 group assignments in each of three matched decks reproduces the free and attainable counts below. For every attainable control coloring, one reconstructed subset balanced on the 74 original integers. The two controls retain the same group count, rank and item count as the obstruction. [Group-level verifier and evidence](downloads/SIAARS_December_Research_Evidence.zip)
3. **Direct indexed counting.** Two algorithms take only the raw integers. One verifies the carry-free columns and eliminates individual item variables. The other branches on integer inclusion against the target sum, with independently implemented suffix bounds. Both return the same indexed counts and decisions. They share a verified no-carry arithmetic premise. Neither uses SIAARS's groups, Fano labels, generator hints or parity certificate. Complements count separately. [Counters, traces, witnesses and checks](raw_oracle/)

| 74-weight deck | Locally mixed group colorings | Attainable group colorings | Indexed balanced subsets | Unordered partitions |
|---|---:|---:|---:|---:|
| Obstruction | 600 | 0 | 0 | 0 |
| Incidence-swap control | 1,320 | 360 | 66,240 | 33,120 |
| Cyclic control | 3,240 | 1,680 | 386,400 | 193,200 |

Distinct completions can lift one group coloring to many indexed subsets. The largest separator used by the raw variable-elimination counter contained seven variables on each of these three inputs. Twelve seeded relabelings of each input also preserved every grouped count and decision. All 24 positive re-encodings supplied witnesses that balanced on the transformed and original weights. These 36 encodings exercise three structures. [Relabeling stress test](reencodings/)

## Routing results

On the original 183 public inputs, the new research router reduced generic SAT handoffs from 57 to 7. The 50 inputs that changed routes were all faster in the published cold and warm comparisons. The per-case geometric-mean speedups for this subgroup were 1.48× cold and 5.08× warm. Across all 183, they were 1.11× and 1.56×. The original seven remaining handoffs cost about 22% more warm time as a group. The extra gauge and rank stages were never entered on those seven. Native solver timing is needed to identify the cause. [Original timing ledgers](../experiment/results/) · [Replay evidence](downloads/SIAARS_December_Research_Evidence.zip)

An exploratory raw-digit route tests whether verified, carry-free columns can be split in half. It returns a checked indexed subset or an exact contradiction when elimination fits its width and time budgets. Otherwise it defers. On the seven known residual cases, this route returned four verifiable YES decisions and three NO decisions. Six used elimination with observed separator widths from 6 to 9. One failed an odd-column test immediately. This is evidence on an already disclosed development set. [Bounded decision route and raw records](bounded_route/)

**Complete candidate replay.** When called at the published candidate's generic handoff, the optional route handled all seven calls. The complete portfolio matched 183 of 183 frozen reference outcomes, with 134 checked YES witnesses, 49 NO decisions and zero generic SAT calls. An independent checker replayed the three new NO certificates and checked the four new witnesses. This replay measures coverage. A matched, end-to-end timing comparison against native Z3 is outstanding. [Replay code, prediction ledger and checks](portfolio_replay/)

## Novelty and the next decision

The specific contribution is the sparse integer realization, matched controls, and proof of when a structural reduction preserves physical feasibility and grouped counts. Per-instance algorithm portfolios, Fano colorability, character projection and variable elimination have published precedents. Historical priority for this combination remains open. The experiment gives a checkable decision on specified instances and a parameterized result on recognized layouts. P versus NP and physical quantum advantage remain open in this work. The PDF discusses the closest prior results and the assumptions needed for each claim.

For a stronger falsification test, independently generate small **positive** admissible instances with parity coupling across components and several legal orders of contraction. Deduplicate indexed witnesses by group assignment and compare the counts before and after each contraction. One admissible failure of the factor-of-five identity warrants publishing the smallest counterexample. Positive cases are essential because zero on both sides can conceal a multiplicity error.

For a promotion decision, freeze the candidate before a custodian supplies at least 200 unseen inputs in four or more strata. Report the entire roster, including wrong answers, unresolved cases and timeouts. The proposed gate requires a geometric mean of per-case prior/candidate capped cost ratios of at least 1.10×, a family-clustered 95% lower bound above 1, zero wrong or unverified candidate claims, unchanged or better checked coverage, and at most a 10% cost regression in every stratum. Direct Z3 is a separate matched comparator. The scorer's four synthetic cases exercise the protocol. External blinded validation is outstanding.

[Download the blinded scoring kit](downloads/SIAARS_Holdout_Scoring_Kit.zip) · [Archive checksums and replay instructions](downloads/) · [Custodian protocol](../reproducibility/BLINDED_VALIDATION.md)
