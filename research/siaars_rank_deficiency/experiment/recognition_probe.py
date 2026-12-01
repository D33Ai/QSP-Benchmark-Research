"""Time only the frozen structural recognizer on the primary indexed integer inputs."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import random
from statistics import median
from time import perf_counter_ns

from frozen.vendor.frozen import study

ROOT = Path(__file__).resolve().parent
REPEATS = 5
SEED = 20261130812


def recognize(weights):
    try:
        study.recognize(weights)
    except study.Unsupported:
        return "UNSUPPORTED"
    return "RECOGNIZED"


def summarize(rows):
    times = defaultdict(list)
    statuses = {}
    for row in rows:
        key = row["input"]
        status = row["status"]
        assert statuses.setdefault(key, status) == status
        assert row["ns"] > 0
        times[key].append(row["ns"])
    assert all(len(samples) == REPEATS for samples in times.values())
    by_status = defaultdict(list)
    for key, samples in times.items():
        by_status[statuses[key]].append(median(samples))
    return {key: {"inputs": len(values), "median_case_ns": median(values)}
            for key, values in sorted(by_status.items())}


def run(out):
    cpu = None
    if hasattr(os, "sched_getaffinity"):
        cpu = min(os.sched_getaffinity(0))
        os.sched_setaffinity(0, {cpu})
    decks = {p.stem: [int(w, 16) for w in json.loads(p.read_text())["weights_hex"]]
             for p in sorted((ROOT / "data/inputs").glob("*.json"))}
    expected = {key: recognize(weights) for key, weights in decks.items()}
    order = list(decks) * REPEATS
    random.Random(SEED).shuffle(order)
    rows = []
    for key in order:
        start = perf_counter_ns()
        status = recognize(decks[key])
        elapsed = perf_counter_ns() - start
        assert status == expected[key]
        rows.append({"input": key, "ns": elapsed, "status": status})
    data = {"seed": SEED, "repeats": REPEATS, "pinned_cpu": cpu,
            "summary": summarize(rows), "observations": rows}
    out.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(json.dumps(data["summary"], indent=2))


def verify(path):
    data = json.loads(path.read_text())
    assert data["summary"] == summarize(data["observations"])
    counts = Counter(r["input"] for r in data["observations"])
    assert counts == {p.stem: REPEATS for p in (ROOT / "data/inputs").glob("*.json")}
    expected = {r["input"]: r["status"] for r in data["observations"]}
    for p in (ROOT / "data/inputs").glob("*.json"):
        weights = [int(w, 16) for w in json.loads(p.read_text())["weights_hex"]]
        assert expected[p.stem] == recognize(weights)
    print(json.dumps(data["summary"], indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "verify"))
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    (verify if args.action == "verify" else run)(args.file)
