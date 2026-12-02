"""Exact equal-sum subset counting with integer target recursion and memoization."""

import argparse
from functools import cache
from hashlib import sha256
import json
from pathlib import Path


def count_integer_subsets(items, max_states=2_000_000):
    """Memoize include/exclude choices with componentwise residual bounds."""
    if not items or any(type(w) is not int or w <= 0 for w in items):
        raise ValueError("Expected a nonempty list of positive integer weights")
    n = len(items)
    slots = (max(items).bit_length() + 2) // 3
    shifts = [3 * k for k in range(slots)]
    def digits(value):
        return [(value >> s) & 7 for s in shifts]

    vectors = [digits(value) for value in items]
    if any(sum(col) > 7 for col in zip(*vectors)):
        raise ValueError("Suffix pruning requires carry-free digit sums")
    if sum(items) % 2:
        return 0, [], 0
    def pack(vector):
        return sum(d << (4 * j) for j, d in enumerate(vector))

    # A spare high bit per nibble lets a single subtraction compare all digits.
    guard = pack([8] * slots)
    def within(lower, upper):
        return ((guard + upper - lower) & guard) == guard

    supports = [{j for j, digit in enumerate(vector) if digit} for vector in vectors]
    frequencies = [sum(j in support for support in supports) for j in range(slots)]
    remaining_counts = frequencies.copy()
    todo = set(range(n))
    order = []
    while todo:
        active = {j for j in range(slots) if 0 < remaining_counts[j] < frequencies[j]}
        def frontier_score(index):
            support = supports[index]
            opened = sum(remaining_counts[j] == frequencies[j] and frequencies[j] > 1 for j in support)
            closed = sum(remaining_counts[j] == 1 and j in active for j in support)
            return opened - closed, -len(support & active), index
        chosen = min(todo, key=frontier_score)
        order.append(chosen)
        todo.remove(chosen)
        for j in supports[chosen]:
            remaining_counts[j] -= 1
    ordered = [(i, pack(vectors[i])) for i in order]
    totals = [0] * (n + 1)
    for i in reversed(range(n)):
        w = ordered[i][1]
        totals[i] = totals[i + 1] + w
    states = 0

    @cache
    def count(i, remainder):
        nonlocal states
        states += 1
        if states > max_states:
            raise RuntimeError(f"Exceeded the pre-set {max_states}-state limit")
        if not within(remainder, totals[i]):
            return 0
        if remainder == 0 or remainder == totals[i]:
            return 1
        w = ordered[i][1]
        include = count(i + 1, remainder - w) if within(w, remainder) else 0
        return count(i + 1, remainder) + include

    target = pack(digits(sum(items) // 2))
    result = count(0, target)
    witness = []
    if result:
        remaining = target
        for i, (index, weight) in enumerate(ordered):
            if remaining and within(weight, remaining) and count(i + 1, remaining - weight):
                witness.append(index)
                remaining -= weight
        if remaining or 2 * sum(items[i] for i in witness) != sum(items):
            raise AssertionError("Returned index witness fails the exact integer check")
    return result, sorted(witness), states


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("decks", nargs="+", type=Path)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    records = []
    for path in sorted(args.decks):
        raw = path.read_bytes()
        items = [int(x, 16) for x in json.loads(raw)["weights_hex"]]
        count, witness, states = count_integer_subsets(items)
        records.append({"file":path.name, "sha256":sha256(raw).hexdigest(),
                        "indexed_balanced_subsets": count, "recursive_states": states,
                        "sample_zero_based_subset": witness,
                        "sample_subset_sum": str(sum(items[i] for i in witness)) if count else None})
    result = json.dumps(records, indent=2) + "\n"
    if args.out:
        args.out.write_text(result, encoding="utf-8", newline="\n")
    else:
        print(result, end="")
