"""Check invariance under index permutations and no-carry octal column permutations."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile


def encoded_copy(values, rng):
    positions = sorted({p for v in values for p in range((v.bit_length() + 2) // 3)
                        if (v >> (3 * p)) & 7})
    column_map = positions.copy()
    rng.shuffle(column_map)
    for p in positions:
        column = [(v >> (3 * p)) & 7 for v in values]
        if set(column) - {0, 1} or sum(column) != 4:
            raise ValueError("Expected binary digits with four incidences per occupied column")
    index_map = list(range(len(values)))
    rng.shuffle(index_map)
    permuted = [sum(((values[i] >> (3 * old)) & 7) << (3 * new)
                    for old, new in zip(positions, column_map)) for i in index_map]
    return permuted, index_map


def invoke(solver, path, method):
    exit_data = subprocess.run(
        [sys.executable, "-B", str(solver), str(path), "--method", method],
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0"),
        capture_output=True, text=True, timeout=20, check=True)
    return json.loads(exit_data.stdout)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("experiment", type=Path, help="Pinned research release experiment directory")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    exp = args.experiment.resolve()
    rng = random.Random(20261201)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        deck = Path(tmp) / "deck.json"
        for raw in sorted((exp / "data/challenge/inputs").glob("*.json")):
            old = [int(v, 16) for v in json.loads(raw.read_bytes())["weights_hex"]]
            reference = invoke(exp / "solve.py", raw, "count")
            if reference["status"] != "COUNT":
                raise AssertionError("Original counting call did not complete")
            for iteration in range(12):
                values, old_indices = encoded_copy(old, rng)
                deck.write_bytes((json.dumps({"weights_hex": list(map(hex, values))},
                                             separators=(",", ":")) + "\n").encode())
                counts = invoke(exp / "solve.py", deck, "count")
                decision = invoke(exp / "solve.py", deck, "candidate")
                if (counts["status"], counts["free"], counts["attainable"]) != (
                        "COUNT", reference["free"], reference["attainable"]):
                    raise AssertionError("Re-encoding changed the projected count")
                expected = "YES" if counts["attainable"] else "NO"
                if decision["status"] != expected:
                    raise AssertionError("Decision disagrees with count")
                if expected == "YES":
                    selected = decision["selected"]
                    if len(selected) != len(set(selected)) or not all(
                            type(i) is int and 0 <= i < len(values) for i in selected):
                        raise AssertionError("Invalid subset indices")
                    if (2 * sum(values[i] for i in selected) != sum(values) or
                            2 * sum(old[old_indices[i]] for i in selected) != sum(old)):
                        raise AssertionError("Integer witness did not survive index mapping")
                rows.append({"deck": raw.stem, "trial": iteration + 1, "sha256":
                             hashlib.sha256(deck.read_bytes()).hexdigest(),
                             "free": counts["free"], "attainable": counts["attainable"],
                             "status": expected, "witness_checked_on_original": expected == "YES"})
    if len(rows) != 36 or len({row["sha256"] for row in rows}) != 36:
        raise AssertionError("Expected exactly 36 distinct re-encodings of the three decks")
    result = {"seed": 20261201, "python": sys.version.split()[0], "distinct_original_decks": 3,
              "reencodings": len(rows), "checked_witnesses": sum(
                  row["witness_checked_on_original"] for row in rows), "observations": rows}
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{len(rows)} re-encodings passed; {result['checked_witnesses']} integer witnesses checked")


if __name__ == "__main__":
    main()
