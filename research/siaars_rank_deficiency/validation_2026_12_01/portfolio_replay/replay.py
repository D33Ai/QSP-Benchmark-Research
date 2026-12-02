"""Re-run the public candidate with an optional bounded method at its generic handoff."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from unittest.mock import patch


def verify_subset(weights, selected):
    return (isinstance(selected, list) and len(selected) == len(set(selected)) and
            all(type(i) is int and 0 <= i < len(weights) for i in selected) and
            2 * sum(weights[i] for i in selected) == sum(weights))


def write_json(path, data):
    path.write_bytes((json.dumps(data, indent=2) + "\n").encode("utf-8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--experiment", type=Path, required=True)
    ap.add_argument("--bounded", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="New output folder")
    args = ap.parse_args()
    exp, bounded, out = args.experiment.resolve(), args.bounded.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    sys.path[:0] = [str(exp), str(exp / "frozen")]
    import bench
    import engine
    generic = engine.sat_backend.solve
    node = ("const r=require('node:fs').readFileSync(0,'utf8');"
            "console.log(JSON.stringify(require(process.argv[1]).solve(r)))")
    predictions = []
    handoffs = []

    def solve_handoff(weights):
        payload = json.dumps({"weights_hex": [hex(v) for v in weights]})
        try:
            job = subprocess.run(["node", "-e", node, str(bounded)], input=payload, check=True,
                                 capture_output=True, text=True, timeout=3)
            answer = json.loads(job.stdout)
        except subprocess.TimeoutExpired:
            answer = {"decision": "DEFER", "reason": "process watchdog"}
        status = answer["decision"]
        handoffs.append({"decision": status, "reason": answer["reason"],
                         "used_generic": status == "DEFER"})
        if status == "DEFER":
            return generic(weights)
        if status not in {"YES", "NO"}:
            raise ValueError(f"Unexpected bounded decision {status}")
        return {"status": status, "selected": answer.get("witness", [])}

    # The benchmark entry point is used unchanged. A deferral resumes the original solver.
    with patch.object(engine.sat_backend, "solve", solve_handoff):
        for case in sorted((exp / "data/inputs").glob("*.json")):
            raw = case.read_bytes()
            values = [int(v, 16) for v in json.loads(raw)["weights_hex"]]
            prior_handoffs = len(handoffs)
            answer = bench.solve("candidate", values)
            row = {"id": case.stem, "sha256": hashlib.sha256(raw).hexdigest(),
                   "status": answer["status"], "route": answer["path"]}
            if len(handoffs) > prior_handoffs:
                event = handoffs[-1]
                row["bounded"] = event
                row["route"] = "generic_after_deferral" if event["used_generic"] else "bounded_raw"
            if row["status"] == "YES":
                if not verify_subset(values, answer["selected"]):
                    raise AssertionError(f"Invalid integer witness on {case.stem}")
                row["selected"] = answer["selected"]
            predictions.append(row)
    locked = out / "predictions.json"
    write_json(locked, predictions)
    ledger_bytes = locked.read_bytes()
    ledger = json.loads(ledger_bytes)
    mismatches = []
    for row in ledger:
        ref = json.loads((exp / "evidence" / (row["id"] + ".json")).read_bytes())
        if (row["sha256"], row["status"]) != (ref["sha256"], ref["truth"]):
            mismatches.append(row["id"])
    report = {"measurement_revision": "4242eb2b7b3fa02a3155c0db6e3a86b0ec6dbe74",
              "predictions_sha256": hashlib.sha256(ledger_bytes).hexdigest(),
              "algorithm_file_sha256": hashlib.sha256(bounded.read_bytes()).hexdigest(),
              "input_count": len(ledger), "outcomes": dict(Counter(x["status"] for x in ledger)),
              "routes": dict(Counter(x["route"] for x in ledger)), "bounded_calls": len(handoffs),
              "generic_calls": sum(e["used_generic"] for e in handoffs),
              "verified_yes_witnesses": sum("selected" in x for x in ledger), "mismatches": mismatches,
              "python": platform.python_version(), "os": platform.system(),
              "node": subprocess.check_output(["node", "--version"], text=True).strip(),
              "design": "Development replay on public data. No comparative latency estimate."}
    write_json(out / "audit.json", report)
    print(json.dumps(report, indent=2))
    if mismatches or len(ledger) != 183:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
