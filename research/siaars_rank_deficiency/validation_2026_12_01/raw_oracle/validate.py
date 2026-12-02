"""Differential checks with literal subset sums and invariant relabelings."""

import argparse
import json
from itertools import combinations
from pathlib import Path
import random

from indexed_oracle import eliminate, extract_rows, min_fill_order, read_deck
from integer_crosscheck import count_integer_subsets


def literal_enumeration(weights):
    sums = [0]
    for weight in weights:
        sums += [subtotal + weight for subtotal in sums]
    return sum(2 * subtotal == sum(weights) for subtotal in sums)


def compare(weights, expected):
    rows = extract_rows(weights)
    by_factors, _ = eliminate(rows, min_fill_order(rows, len(weights)))
    by_choices, witness, _ = count_integer_subsets(weights)
    if (by_factors, by_choices) != (expected, expected):
        raise AssertionError((by_factors, by_choices, expected))
    if by_choices and (len(set(witness)) != len(witness)
                       or any(i < 0 or i >= len(weights) for i in witness)
                       or 2 * sum(weights[i] for i in witness) != sum(weights)):
        raise AssertionError("Independent witness verification failed")


def encode(rows, n):
    return [sum(8**k for k, row in enumerate(rows) if i in row) for i in range(n)]


def validate(paths):
    rng = random.Random(20261201)
    five_rows = list(combinations(range(5), 4))
    fixtures = [[1, 1, 1, 1], encode(five_rows, 5), encode([(0, 1, 2, 3), (4, 5, 6, 7)], 8)]
    while len(fixtures) < 131:
        n = rng.randint(4, 10)
        rows = [rng.sample(range(n), 4) for _ in range(rng.randint(1, 12))]
        deck = encode(rows, n)
        if all(deck):
            fixtures.append(deck)

    outcomes = []
    for deck in fixtures:
        truth = literal_enumeration(deck)
        compare(deck, truth)
        outcomes.append(truth)
    assert outcomes[:3] == [6, 0, 36]

    rejected = [[2, 1, 1, 1], [1, 1, 1], [1, 1, 1, 1, 1], [0, 1, 1, 1, 1]]
    for deck in rejected:
        try:
            extract_rows(deck)
        except ValueError:
            continue
        raise AssertionError(f"Unsupported deck was accepted: {deck}")

    transformed = []
    for path in sorted(paths):
        weights, digest = read_deck(path)
        size = (max(weights).bit_length() + 2) // 3
        initial = count_integer_subsets(weights)[0]
        for name in ("reverse_items", "reverse_digits", "shuffle_items_and_digits"):
            order = list(range(size))
            if name == "reverse_digits":
                order.reverse()
            elif name == "shuffle_items_and_digits":
                rng.shuffle(order)
            deck = [sum(((w >> (3 * j)) & 7) << (3 * order[j]) for j in range(size)) for w in weights]
            if name == "reverse_items":
                deck.reverse()
            elif name == "shuffle_items_and_digits":
                rng.shuffle(deck)
            compare(deck, initial)
            transformed.append({"source_sha256": digest, "variant": name, "index_count": initial})
    return {"seed": 20261201, "literal_fixtures": len(fixtures),
            "literal_yes": sum(value > 0 for value in outcomes),
            "literal_no": outcomes.count(0), "malformed_or_out_of_scope_rejected": len(rejected),
            "challenge_relabelings": transformed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decks", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    text = json.dumps(validate(args.decks), indent=2) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8", newline="\n")
    else:
        print(text, end="")
