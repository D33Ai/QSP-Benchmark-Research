# One missing parity dimension can reverse the partition decision

The deck `data/challenge/inputs/codim1_obstruction.json` has 74 indexed weights and 18 recovered groups. Exactly **600** assignments satisfy all the recovered mixed-triple constraints if the groups may be colored freely. **None** satisfies the single additional parity equation required by the source items. The raw integer partition decision is NO. Rank deficiency one is the smallest possible for a discrepancy in the full-rank equivalence. This example establishes sufficiency of one missing dimension, without a claim of minimal numbers of weights or groups.

## The two constraints that disagree

Take the seven Fano triples on the integers modulo seven, with row i containing i, i+1 and i+3. Split the three occurrences of point zero between A on one row and B on its other two rows. Every proper coloring of this split system forces **A ≠ B**. If A equaled B, identifying them would color all seven Fano triples. That is impossible: each pair of Fano points occurs on exactly one line. A mixed triple contains one monochromatic pair, so seven mixed lines would give seven monochromatic pairs. Every division of seven points into two colors has at least nine monochromatic pairs.

In a disjoint second copy, delete one Fano line. Name its three exposed points C, D, W. Coloring every remaining line with both colors forces **C = D = W**, since otherwise the deleted line could also be restored. Conversely, either common terminal color extends, for example by giving the four interior points the opposite color. Finally add the disconnected triple E0, E1, E2.

Make the source map satisfy **A = B ⊕ C ⊕ D**. The punctured system's equality C = D now forces A = B, contradicting the split system. Without the source relation, a solution exists: color the six intact lines in the first system, assign A opposite the other two points on its split line, color the punctured system independently, and give the E triple both colors. Direct counting gives 10 choices on the split system, 10 on the punctured system and 6 on the E triple, hence 600. These counts treat a coloring and its complement as distinct.

## A valid sparse integer realization

The construction supplies the following source forms. Every addition is XOR.

| Group | Source form | Occurrences in core rows |
|---|---|---:|
| A | p ⊕ q ⊕ r | 1 |
| B, C, D | p, q, r respectively | 2 each |
| W | x ⊕ y ⊕ z | 2 |
| E0, E1, E2 | x ⊕ s ⊕ t, y ⊕ s ⊕ t, z ⊕ s ⊕ t respectively | 1 each |
| Remaining ten ordinary Fano points | A private source each | 3 each |

Every physical source occurs exactly three times. Every width-three occurrence is implemented by a four-row complete-graph parity gadget with six interior items and one output item. The other occurrences enter their rows directly. The 74 weights comprise 18 physical source items, 14 private core slacks and 42 items across six parity gadgets. All 38 occupied base-eight digits have frequency four. A selected subset partitions exactly when it selects two items at every digit, with no carry.

The B,C,D source coordinates can be chosen independently, and they fix A. The four forms for W and E0–E2 are independent. For any choice of those four bits, take s⊕t = W⊕E0⊕E1⊕E2 and solve for x, y, z from the E bits. The ten ordinary coordinates are private. Thus the rank is exactly 3+4+10 = 17. The only lost dimension is the relation on A, B, C, D. Any attainable mixed coloring lifts because each width-three parity gadget extends every compatible boundary pattern and each core slack is uniquely determined.

## Matched controls

| Deck | Weights | Groups / rank | Free mixed colorings | Attainable mixed colorings | Integer decision |
|---|---:|---:|---:|---:|---|
| Split Fano plus punctured Fano | 74 | 18 / 17 | 600 | 0 | NO |
| One incidence swap inside the punctured block | 74 | 18 / 17 | 1,320 | 360 | YES |
| Cyclic triples in the split block | 74 | 18 / 17 | 3,240 | 1,680 | YES |

The first control changes two variable-to-row incidences by exchanging their endpoints and preserves every row size and group degree. The edited punctured block can now realize C ≠ D. The second replaces the first seven triples by (i, i+1, i+2) before splitting point zero. The group supports, occurrence counts, item counts and matrix rank match the obstruction in both controls. Raw integer and digit orders are independently shuffled. The counts in the table refer to group assignments. Distinct source or gadget completions can yield multiple indexed integer witnesses for one coloring.

## Reproduce and inspect

The supplemental cases were designed after the main 56 fresh cases. Their results have a separate denominator. The generator and independent raw-input audit are included. The generator's construction hints are optional and are kept outside the solver input directory.

```bash
python3 data/challenge/build_challenge.py --out /tmp/siaars-codim1
diff -rq /tmp/siaars-codim1/inputs data/challenge/inputs
```

`results/supplement_audit.json` gives the independent counts and decision evidence. The obstruction SHA-256 is `d57d1796e0896eb09f4ec1fab25c173126ab26dea1c9b3ec2c78961b06988c26`.
