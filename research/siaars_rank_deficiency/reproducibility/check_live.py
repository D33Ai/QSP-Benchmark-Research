"""Run one fresh SIAARS and Z3 decision per primary input. Output must be a new file."""
import argparse
import ctypes
import ctypes.util
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
from collections import Counter


def live(experiment, destination):
    sys.path.insert(0, str(experiment))
    import bench
    from frozen.vendor.checker import check_yes

    truth = json.loads((experiment / 'results/audit.json').read_text())['details']
    inputs = sorted((experiment / 'data/inputs').glob('*.json'))
    assert {p.stem for p in inputs} == set(truth)
    frozen_roster = json.loads((experiment / 'results/environment.json').read_text())['input_digests']
    cpu = bench.pin()
    z3 = ctypes.CDLL(ctypes.util.find_library('z3') or 'libz3.so.4')
    z3.Z3_get_full_version.restype = ctypes.c_char_p
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONHASHSEED='0')
    results = []
    for index, path in enumerate(inputs):
        key = path.stem
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert frozen_roster[key] == digest
        weights = [int(w, 16) for w in json.loads(path.read_text())['weights_hex']]
        for method in (('candidate', 'sat') if index % 2 == 0 else ('sat', 'candidate')):
            elapsed, decision = bench.timed(path, method, env)
            status = decision['status']
            if status == 'YES':
                check_yes(weights, decision['selected'])
            results.append({'id': key, 'sha256': digest, 'arm': method, 'ns': elapsed,
                            'status': status, 'expected': truth[key]['truth'],
                            'matches': status == truth[key]['truth'],
                            'path': decision.get('path'), 
                            **({'selected': decision['selected']} if status == 'YES' else {})})
    tally = {method: dict(Counter(o['status'] for o in results if o['arm'] == method))
             for method in ('candidate', 'sat')}
    bundle = {'purpose': 'One-pass local decision reproduction; performance estimates use the original repeated matched pilot.',
              'python': platform.python_version(), 'platform': platform.platform(),
              'z3': z3.Z3_get_full_version().decode(), 'pinned_cpu': cpu,
              'budget_ns_per_call': bench.DEADLINE_NS, 'expected_inputs': len(inputs),
              'matching_decisions': sum(r['matches'] for r in results), 'statuses': tally,
              'observations': results}
    with destination.open('x') as out:
        json.dump(bundle, out, separators=(',', ':'))
        out.write('\n')
    print(json.dumps({k: v for k, v in bundle.items() if k != 'observations'}, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('experiment', type=Path)
    p.add_argument('destination', type=Path)
    args = p.parse_args()
    live(args.experiment.resolve(), args.destination)
