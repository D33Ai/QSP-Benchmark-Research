"""Derive the publication audit from raw ledgers and verify the dated live replay."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from statistics import geometric_mean, median

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def ledger(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def describe(rows):
    by_arm = defaultdict(list)
    for row in rows:
        by_arm[row['id'], row['arm']].append(row)
    ids = sorted({r['id'] for r in rows})
    cohorts = {'all': ids, 'archive': [k for k in ids if k.startswith('archive_')],
               'new': [k for k in ids if not k.startswith('archive_')]}
    result = {}
    for name, keys in cohorts.items():
        medians = {}
        paths = {}
        for key in keys:
            for arm in ('previous', 'candidate'):
                trials = by_arm[key, arm]
                assert trials and all(r['status'] in ('YES','NO') for r in trials)
                path, = {r['path'] for r in trials}
                paths[key, arm] = path
                medians[key, arm] = median(r['ns'] for r in trials)
        speed = geometric_mean(medians[k,'previous'] / medians[k,'candidate'] for k in keys)
        handoffs = {arm: sum(paths[k,arm] == 'sat_fallback' for k in keys)
                    for arm in ('previous', 'candidate')}
        result[name] = {'cases': len(keys), 'generic_sat_handoffs': handoffs,
                        'geomean_speed_vs_previous': round(speed, 6)}
    return result


def review(experiment):
    results = experiment / 'results'
    cold = ledger(results / 'runs.jsonl')
    warm = ledger(results / 'warm.jsonl')
    data = {}
    digests = {}
    truth = {}
    for p in sorted((experiment / 'data/inputs').glob('*.json')):
        k = p.stem
        digests[k] = hashlib.sha256(p.read_bytes()).hexdigest()
        data[k] = [int(w,16) for w in read(p)['weights_hex']]
        evidence = read(experiment / 'evidence' / (k + '.json'))
        assert evidence['sha256'] == digests[k]
        truth[k] = evidence['truth']
    assert len(set(digests.values())) == len(digests)
    live = read(HERE / 'live_decisions.json')
    seen = set()
    checked = 0
    for row in live['observations']:
        key = row['id']
        pair = key, row['arm']
        assert pair not in seen and row['arm'] in ('candidate', 'sat')
        seen.add(pair)
        assert row['sha256'] == digests[key]
        assert row['expected'] == row['status'] == truth[key] and row['matches']
        assert 0 <= row['ns'] <= live['budget_ns_per_call']
        if row['status'] == 'YES':
            bits = row['selected']
            w = data[key]
            assert len(set(bits)) == len(bits)
            assert all(type(i) is int and 0 <= i < len(w) for i in bits)
            assert 2 * sum(w[i] for i in bits) == sum(w)
            checked += 1
    assert len(seen) == 2 * len(digests)
    for row in cold + warm:
        assert row['sha256'] == digests[row['id']]
        if row['status'] in ('YES', 'NO'):
            assert row['status'] == truth[row['id']]
    return {'scope':'Constructed local pilot plus a one-pass publication replication on the same inputs.',
            'frozen_input_files':len(digests),
            'distinct_input_file_sha256':len(set(digests.values())),
            'unique_truth_counts':dict(Counter(truth.values())),
            'cold_observations':len(cold), 'warm_observations':len(warm),
            'cold':describe(cold), 'warm':describe(warm),
            'parser':read(results/'recognition_probe.json')['summary'],
            'challenge':read(results/'supplement_audit.json'),
            'dated_live_replication':{'date':'2026-12-01','observations':len(seen),
                    'verified_raw_integer_witnesses':checked,'python':live['python'],'z3':live['z3']},
            'external_blinded_validation':False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('experiment',type=Path)
    args = parser.parse_args()
    print(json.dumps(review(args.experiment),indent=2))
