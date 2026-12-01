"""Paired persistent-worker pilot. Every response carries the complete cold-worker evidence."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import selectors
import statistics
import subprocess
import sys
import time
from bench import worker, pin, DEADLINE_NS

ROOT=Path(__file__).resolve().parent
ARMS=('previous','candidate')
REPEATS=6
SEED=930357

def child(arm):
    print('READY',flush=True)
    for line in sys.stdin:
        worker(arm,Path(json.loads(line)))
        sys.stdout.flush()

class Worker:
    def __init__(self,arm):
        self.arm=arm
        self.start()
    def start(self):
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0',
                 OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
        self.proc=subprocess.Popen([sys.executable,__file__,'child',self.arm],
                    stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=env,bufsize=0)
        if self.proc.stdout.readline().strip()!=b'READY':
            raise RuntimeError('persistent worker failed to start')
        self.selector=selectors.DefaultSelector()
        self.selector.register(self.proc.stdout,selectors.EVENT_READ)
    def stop(self):
        self.selector.close()
        self.proc.kill()
        self.proc.communicate()
    def call(self,path):
        start=time.perf_counter_ns()
        self.proc.stdin.write((json.dumps(str(path))+'\n').encode())
        pieces=[]
        while True:
            remaining=(DEADLINE_NS-(time.perf_counter_ns()-start))/1e9
            if remaining<=0 or not self.selector.select(remaining):
                break
            block=os.read(self.proc.stdout.fileno(),65536)
            if not block:
                ns=time.perf_counter_ns()-start
                self.stop();self.start()
                return dict(ns=ns,status='ERROR',reason='worker_exited')
            pieces.append(block)
            if block.endswith(b'\n'):
                ns=time.perf_counter_ns()-start
                if ns<=DEADLINE_NS:return dict(json.loads(b''.join(pieces)),ns=ns)
                break
        ns=time.perf_counter_ns()-start
        self.stop();self.start()
        return dict(ns=ns,status='TIMEOUT')


def experiment(inputs,out):
    pin()
    files={p.stem:p.resolve() for p in inputs.glob('*.json')}
    hashes={k:sha256(p.read_bytes()).hexdigest() for k,p in files.items()}
    if not files:raise ValueError('no inputs')
    out.mkdir(parents=True,exist_ok=True)
    path=out/'warm.jsonl'
    if path.exists():raise FileExistsError('use a fresh output directory')
    rng=random.Random(SEED)
    pool={a:Worker(a) for a in ARMS}
    try:
        keys=sorted(files);rng.shuffle(keys)
        for k in keys:
            for a in rng.sample(ARMS,2):pool[a].call(files[k])
        jobs=[(k,r) for k in keys for r in range(REPEATS)]
        rng.shuffle(jobs)
        flips={k:rng.randrange(2) for k in keys}
        with path.open('x',buffering=1) as f:
            for k,r in jobs:
                order=ARMS if (flips[k]+r)%2 else ARMS[::-1]
                for pos,arm in enumerate(order):
                    res=pool[arm].call(files[k])
                    f.write(json.dumps(dict(res,id=k,arm=arm,repeat=r,position=pos,sha256=hashes[k]),
                                       separators=(',',':'))+'\n')
    finally:
        for w in pool.values():w.stop()


def audit(inputs,out,truth_dir):
    truths=json.loads((truth_dir/'audit.json').read_text())['details']
    expected=json.loads((truth_dir/'environment.json').read_text())['input_digests']
    files={p.stem:p for p in inputs.glob('*.json')}
    if set(files)!=set(expected) or set(files)!=set(truths):raise ValueError('roster mismatch')
    rows=[json.loads(l) for l in (out/'warm.jsonl').read_text().splitlines()]
    indices=Counter((r['id'],r['arm'],r['repeat']) for r in rows)
    positions=Counter((r['id'],r['arm'],r['position']) for r in rows)
    if indices!=Counter({(k,a,r):1 for k in files for a in ARMS for r in range(REPEATS)}) or positions!=Counter(
                {(k,a,p):REPEATS//2 for k in files for a in ARMS for p in range(2)}):
        raise ValueError('unbalanced or incomplete warm ledger')
    grouped=defaultdict(list)
    for r in rows:grouped[r['id'],r['arm']].append(r)
    cases=[]
    for k,p in sorted(files.items()):
        digest=sha256(p.read_bytes()).hexdigest()
        if digest!=expected[k]:raise ValueError('wrong truth digest')
        w=[int(v,16) for v in json.loads(p.read_text())['weights_hex']]
        row=dict(id=k,cohort='archive' if k.startswith('archive_') else 'new',truth=truths[k]['truth'])
        for a in ARMS:
            obs=grouped[k,a]
            for r in obs:
                if digest!=r['sha256']:raise ValueError('warm input digest mismatch')
                if r['status'] in ('ERROR','TIMEOUT'):continue
                if r['status']!=row['truth'] or r['ns']>DEADLINE_NS:raise ValueError('incorrect or late answer')
                if r['status']=='YES':
                    s=r['selected']
                    if (not isinstance(s,list) or len(s)!=len(set(s)) or
                            any(type(i) is not int or not 0<=i<len(w) for i in s) or
                            2*sum(w[i] for i in s)!=sum(w)):
                        raise ValueError('bad warm integer witness')
            row[a+'_status']='|'.join(sorted({r['status'] for r in obs}))
            row[a+'_path']='|'.join(sorted({r.get('path','') for r in obs}))
            row[a+'_ms']=statistics.median(min(r['ns'],DEADLINE_NS) for r in obs)/1e6
        cases.append(row)
    def compare(scope):
        matched=[c for c in scope if all(c[a+'_status']==c['truth'] for a in ARMS)]
        ratio=[c['previous_ms']/c['candidate_ms'] for c in matched]
        return dict(cases=len(scope),matched=len(matched),faster=sum(x>1 for x in ratio),
                    geomean=statistics.geometric_mean(ratio) if ratio else None,
                    previous_sum_ms=sum(r['previous_ms'] for r in scope),
                    candidate_sum_ms=sum(r['candidate_ms'] for r in scope))
    result=dict(calls=len(rows),statuses=dict(Counter(r['status'] for r in rows)),all=compare(cases),
                new=compare([c for c in cases if c['cohort']=='new']),archive=compare([c for c in cases if c['cohort']=='archive']),
                changed=compare([c for c in cases if c['previous_path']!=c['candidate_path']]),
                unchanged=compare([c for c in cases if c['previous_path']==c['candidate_path']]),
                gauge=compare([c for c in cases if c['candidate_path']=='gauge']),
                rank=compare([c for c in cases if c['candidate_path']=='rank']))
    with (out/'warm_cases.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=cases[0]);wr.writeheader();wr.writerows(cases)
    (out/'warm_summary.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    if sys.argv[1]=='child':child(sys.argv[2])
    elif sys.argv[1]=='run':experiment(Path(sys.argv[2]),Path(sys.argv[3]))
    elif sys.argv[1]=='audit':audit(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]))
    else:sys.exit('Usage: warm.py run INPUTS OUTPUT | audit INPUTS OUTPUT COLD_TRUTH_DIR')
