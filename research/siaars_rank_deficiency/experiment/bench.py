"""Single-core cold-process pilot for the rank-deficient SIAARS routing extension."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
FROZEN = ROOT / 'frozen'
ARMS = ('previous', 'candidate', 'sat', 'rank')
REPEATS = 3
DEADLINE_NS = 1_000_000_000
SEED = 20261130711


def solve(method, weights):
    """Run one method. The new code can intercept only the frozen DEPENDENT handoff."""
    frozen = str(FROZEN)
    if frozen not in sys.path:
        sys.path.insert(0, frozen)
    if method == 'sat':
        from vendor.sat_backend import solve as generic_sat
        return dict(generic_sat(weights), path='sat')
    if method == 'rank':
        import solver
        return solver.solve(weights)
    import engine
    if method == 'previous':
        return engine.dispatch('candidate', weights)
    if method != 'candidate':
        raise ValueError(f'unknown method {method}')

    def fallback(_, raw):
        old = engine.contract.solve(raw)
        if old['status'] in ('YES', 'NO'):
            return dict(old, path='contract')
        if old['status'] == 'LARGE':
            extra = engine.circuit(raw)
            if extra['status'] == 'YES':
                return dict(extra, path='circuit')
        if old['status'] == 'DEPENDENT':
            import gauge
            gauged = gauge.solve(raw)
            if gauged['status'] in ('YES', 'NO'):
                return dict(gauged, path='gauge')
            import solver
            result = solver.solve(raw)
            if result['status'] in ('YES', 'NO'):
                return dict(result, path='rank', gauge_handoff=gauged['status'])
            return dict(engine.sat_backend.solve(raw), path='sat_fallback',
                        rank_handoff=result['status'], gauge_handoff=gauged['status'])
        return dict(engine.sat_backend.solve(raw), path='sat_fallback')

    return engine.previous_router.solve(weights, fallback)


def worker(method, path):
    raw = json.loads(path.read_text())
    weights = [int(v, 16) for v in raw['weights_hex']]
    result = solve(method, weights)
    if result['status'] == 'YES':
        selected = result['selected']
        if (not isinstance(selected, list) or len(set(selected)) != len(selected)
            or any(type(i) is not int or not 0 <= i < len(weights) for i in selected)
            or 2*sum(weights[i] for i in selected) != sum(weights)):
            raise ValueError('invalid integer witness')
    print(json.dumps(result, separators=(',', ':')))


def timed(path, arm, env):
    import subprocess
    import time
    start = time.perf_counter_ns()
    with subprocess.Popen([sys.executable, __file__, 'worker', arm, str(path)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env) as job:
        try:
            remaining = (DEADLINE_NS - (time.perf_counter_ns() - start)) / 1e9
            data, error = job.communicate(timeout=max(0, remaining))
            ns = time.perf_counter_ns() - start
            if ns > DEADLINE_NS:
                result = {'status': 'TIMEOUT'}
            elif job.returncode:
                result = {'status': 'ERROR', 'exit_code': job.returncode, 'error':error.decode()[-1000:]}
            else:
                result = json.loads(data)
        except subprocess.TimeoutExpired:
            job.kill()
            job.communicate()
            ns = time.perf_counter_ns() - start
            result = {'status': 'TIMEOUT'}
    return ns, result


def jobs(keys):
    import random
    rng = random.Random(SEED)
    schedule = [(key, repeat) for key in sorted(keys) for repeat in range(REPEATS)]
    rng.shuffle(schedule)
    orders = {key: rng.sample(ARMS, len(ARMS)) for key in sorted(keys)}
    for key, repeat in schedule:
        start = repeat
        order = orders[key]
        for position, arm in enumerate(order[start:] + order[:start]):
            yield key, repeat, position, arm


def pin():
    import os
    if hasattr(os, 'sched_getaffinity'):
        cpu = min(os.sched_getaffinity(0))
        os.sched_setaffinity(0, {cpu})
        return cpu
    return None


def run(inputs, out):
    from hashlib import sha256
    import os
    import platform
    files = {p.stem:p.resolve() for p in inputs.glob('*.json')}
    if not files:
        raise ValueError('empty corpus')
    out.mkdir(parents=True, exist_ok=True)
    ledger = out / 'runs.jsonl'
    if ledger.exists():
        raise FileExistsError('use a fresh results directory')
    hashes = {key:sha256(path.read_bytes()).hexdigest() for key,path in files.items()}
    cpu = pin()
    procinfo = Path('/proc/cpuinfo')
    model = next((s.split(':', 1)[1].strip() for s in procinfo.read_text().splitlines()
                  if s.startswith('model name')), None) if procinfo.exists() else None
    env = dict(os.environ, PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1',
               OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    import ctypes
    from ctypes.util import find_library
    lib = ctypes.CDLL(find_library('z3') or 'libz3.so.4')
    lib.Z3_get_full_version.restype = ctypes.c_char_p
    (out / 'environment.json').write_text(json.dumps(dict(
        platform=platform.platform(), cpu=model, pinned_cpu=cpu, python=sys.version,
        z3=lib.Z3_get_full_version().decode(), repeats=REPEATS, deadline_ns=DEADLINE_NS,
        seed=SEED, inputs=len(files), arms=ARMS, input_digests=hashes
    ), indent=2, sort_keys=True)+'\n')
    with ledger.open('x',buffering=1) as f:
        for key, repeat, position, arm in jobs(files):
            ns, result = timed(files[key], arm, env)
            row = dict(result, id=key, sha256=hashes[key], arm=arm, repeat=repeat,
                       position=position, ns=ns)
            f.write(json.dumps(row,separators=(',', ':'))+'\n')
    summarize(out)


def summarize(out):
    from collections import Counter, defaultdict
    import csv
    import statistics
    ledger = out / 'runs.jsonl'
    metadata = json.loads((out / 'environment.json').read_text())
    hashes = metadata['input_digests']
    grouped = defaultdict(list)
    records = [json.loads(l) for l in ledger.read_text().splitlines()]
    expected = list(jobs(hashes))
    if [(r['id'],r['repeat'],r['position'],r['arm']) for r in records] != expected:
        raise ValueError('ledger differs from fixed roster or schedule')
    for r in records:
        if r['sha256']!=hashes[r['id']]:
            raise ValueError('input digest mismatch')
        grouped[r['id'],r['arm']].append(r)
    catalog_path = ROOT / 'data/catalog_new.json'
    catalog = {c['id']: c for c in json.loads(catalog_path.read_text())} if catalog_path.exists() else {}
    table = []
    for key in sorted(hashes):
        fresh = catalog.get(key, {})
        row = dict(id=key, cohort='archive' if key.startswith('archive_') else 'new',
                   family=fresh.get('family', ''), declared_truth=fresh.get('truth', ''),
                   relaxed_truth=fresh.get('free_truth') or '')
        for arm in ARMS:
            obs = grouped[key,arm]
            row[arm+'_status']='|'.join(sorted({r['status'] for r in obs}))
            row[arm+'_path']='|'.join(sorted({r.get('path','') for r in obs}))
            row[arm+'_ms']=statistics.median(min(r['ns'],DEADLINE_NS) for r in obs)/1e6
        table.append(row)
    def describe(scope):
        result = {'inputs':len(scope)}
        for arm in ARMS:
            result[arm+'_statuses']=dict(Counter(r[arm+'_status'] for r in scope))
            result[arm+'_paths']=dict(Counter(r[arm+'_path'] for r in scope))
        for baseline in ('previous','sat'):
            matched=[r for r in scope if r[baseline+'_status']==r['candidate_status']
                     and r['candidate_status'] in ('YES','NO')]
            ratios=[r[baseline+'_ms']/r['candidate_ms'] for r in matched]
            result['vs_'+baseline]=dict(matched=len(ratios),faster=sum(v>1 for v in ratios),
                geomean=statistics.geometric_mean(ratios) if ratios else None,
                baseline_capped_sum_ms=sum(r[baseline+'_ms'] for r in scope),
                candidate_capped_sum_ms=sum(r['candidate_ms'] for r in scope))
        return result
    scope={'all':table,'archive':[r for r in table if r['cohort']=='archive'],
           'new':[r for r in table if r['cohort']=='new'],
           'rank_routed':[r for r in table if r['candidate_path']=='rank'],
           'gauge_routed':[r for r in table if r['candidate_path']=='gauge'],
           'changed_route':[r for r in table if r['candidate_path']!=r['previous_path']],
           'same_route':[r for r in table if r['candidate_path']==r['previous_path']]}
    scope['fresh_relaxed_yes_actual_no'] = [
        r for r in table if r['cohort']=='new' and r['declared_truth']=='NO' and r['relaxed_truth']=='YES'
    ]
    for family in sorted({r['family'] for r in table if r['family']}):
        scope['family_'+family] = [r for r in table if r['family']==family]
    summary={k:describe(rows) for k,rows in scope.items()}
    summary['observations']=len(records)
    summary['n_errors']=sum(r['status']=='ERROR' for r in records)
    (out/'benchmark_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    with (out/'case_timings.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=table[0]);wr.writeheader();wr.writerows(table)
    return summary


if __name__ == '__main__':
    if len(sys.argv)==4 and sys.argv[1]=='worker':
        worker(sys.argv[2],Path(sys.argv[3]))
    elif len(sys.argv)==4 and sys.argv[1]=='run':
        run(Path(sys.argv[2]),Path(sys.argv[3]))
    elif len(sys.argv)==3 and sys.argv[1]=='summarize':
        summarize(Path(sys.argv[2]))
    else:
        sys.exit('Usage: python3 bench.py run INPUTS OUTPUT | summarize OUTPUT | worker ARM INPUT.json')
