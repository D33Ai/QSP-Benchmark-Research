"""Count indexed equal-sum subsets directly from base-eight integer decks."""

import argparse
import hashlib
import json
from itertools import combinations
from math import prod
from pathlib import Path


def extract_rows(weights):
    """Certify that every occupied column is an exactly-two binary constraint."""
    if not weights or any(type(weight) is not int or weight <= 0 for weight in weights):
        raise ValueError("Expected a nonempty list of positive integer weights")
    by_digit = {}
    for index, value in enumerate(weights):
        position = 0
        while value:
            value, digit = divmod(value, 8)
            if digit not in (0, 1):
                raise ValueError(f"Non-binary octal digit at index {index}, column {position}")
            if digit:
                by_digit.setdefault(position, []).append(index)
            position += 1
    for position, indices in by_digit.items():
        if len(indices) != 4:
            raise ValueError(f"Column {position} has {len(indices)} ones, expected four")
    target = sum(2 * 8**position for position in by_digit)
    if 2 * target != sum(weights):
        raise ValueError("Digit-sum check failed")
    return [tuple(by_digit[p]) for p in sorted(by_digit)]


def min_fill_order(rows, n):
    graph = {i: set() for i in range(n)}
    for row in rows:
        for a, b in combinations(row, 2):
            graph[a].add(b)
            graph[b].add(a)
    order = []
    while graph:
        def score(v):
            neighbors = graph[v]
            missing = sum(b not in graph[a] for a, b in combinations(neighbors, 2))
            return missing, len(neighbors), v

        v = min(graph, key=score)
        neighbors = graph.pop(v)
        for u in neighbors:
            graph[u].remove(v)
            graph[u].update(neighbors - {u})
        order.append(v)
    return order


def projected_entries(domain, variables, values):
    """Extend a factor's lookup table to the ordered variables of a joint factor."""
    source = {v: 1 << i for i, v in enumerate(variables)}
    indices = [0]
    for v in domain:
        bit = source.get(v, 0)
        indices += [i | bit for i in indices]
    return [values[i] for i in indices]


def eliminate(rows, order):
    factors = [(row, [int(k.bit_count() == 2) for k in range(16)]) for row in rows]
    trace = []
    for v in order:
        incident = [factor for factor in factors if v in factor[0]]
        factors = [factor for factor in factors if v not in factor[0]]
        separator = tuple(sorted(set().union(*(scope for scope, _ in incident)) - {v}))
        domain = (v,) + separator
        joint = [1] * (1 << len(domain))
        for scope, values in incident:
            projected = projected_entries(domain, scope, values)
            joint = [a * b for a, b in zip(joint, projected)]
        residual = [joint[k] + joint[k + 1] for k in range(0, len(joint), 2)]
        factors.append((separator, residual))
        trace.append({"item": v, "separator_size": len(separator),
                      "residual_nonzero_entries": sum(value != 0 for value in residual)})
    if any(scope for scope, _ in factors):
        raise RuntimeError("Uneliminated variables remain")
    return prod(values[0] for _, values in factors), trace


def read_deck(path):
    raw = path.read_bytes()
    data = json.loads(raw)["weights_hex"]
    weights = [int(string, 16) for string in data]
    return weights, hashlib.sha256(raw).hexdigest()


def audit(path):
    weights, digest = read_deck(path)
    rows = extract_rows(weights)
    count, trace = eliminate(rows, min_fill_order(rows, len(weights)))
    return {"file": path.name, "sha256": digest, "indexed_weights": len(weights),
            "occupied_columns": len(rows), "indexed_balanced_subsets": count,
            "unordered_complement_pairs": count // 2,
            "peak_separator_size": max(step["separator_size"] for step in trace),
            "elimination_trace": trace}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decks", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    records = [audit(path) for path in sorted(args.decks)]
    result = json.dumps(records, indent=2) + "\n"
    if args.out:
        args.out.write_text(result, encoding="utf-8", newline="\n")
    else:
        print(result, end="")
