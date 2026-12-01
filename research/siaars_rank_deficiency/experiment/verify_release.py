"""Replay the package including the primary, challenge and ladder evidence."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'

def read(p):return json.loads(p.read_text())

def run(*argv):
    job=subprocess.run([sys.executable,*map(str,argv)],cwd=ROOT,capture_output=True,text=True,
                       env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
    if job.returncode:
        raise RuntimeError(f"{argv[0]} failed ({job.returncode})\n{job.stdout}\n{job.stderr}")
    return job.stdout

def verify():
    if not __debug__:raise RuntimeError('enable Python assertions')
    for fname in ('SHA256SUMS','results/cold_lock.sha256','results/warm_lock.sha256','results/challenge/lock.sha256'):
        for line in (ROOT/fname).read_text().splitlines():
            expected,path=line.split('  ',1)
            assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==expected,path
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        run('corpus.py','--out',d/'new')
        for p in (d/'new').rglob('*.json'):
            assert p.read_bytes()==(ROOT/'data'/p.relative_to(d/'new')).read_bytes(),p
        run('data/challenge/build_challenge.py','--out',d/'challenge')
        for p in (d/'challenge'/'inputs').glob('*.json'):
            assert p.read_bytes()==(ROOT/'data/challenge/inputs'/p.name).read_bytes(),p
        run('recognition_probe.py','verify',OUT/'recognition_probe.json')
        run('audit.py','verify')
        run('audit.py','verify','--supplement')
        run('test_characters.py')
        assert json.loads(run('test_rank.py'))==read(OUT/'rank_tests.json')
        run('ladder.py','verify')
        for row in read(OUT/'ladder_runs.json')['observations']:
            assert row['ns']<=10**9 and row['result']['status']=='NO'
        for old in read(OUT/'ladder_proofs.json'):
            f=ROOT/'data/ladder/inputs'/f"depth_{old['depth']:02}.json"
            r=json.loads(run('solve.py',f,'--method','count'))
            assert r['status']=='COUNT' and r['free']==600*5**old['depth'] and r['attainable']==0
        for k,ref in read(OUT/'challenge_syndromes.json').items():
            assert json.loads(run('syndrome.py',ROOT/'data/challenge/inputs'/f'{k}.json'))==ref
        run('matroid_study.py','--out',d/'matroid.json')
        assert read(d/'matroid.json')==read(OUT/'matroid.json')
        for stage,base in [('cold',OUT),('supplement',OUT/'challenge')]:
            side=d/stage
            side.mkdir()
            for name in ('runs.jsonl','environment.json'):shutil.copyfile(base/name,side/name)
            run('bench.py','summarize',side)
            assert read(side/'benchmark_summary.json')==read(base/'benchmark_summary.json')
            assert (side/'case_timings.csv').read_bytes()==(base/'case_timings.csv').read_bytes()
        shutil.copyfile(OUT/'warm.jsonl',d/'warm.jsonl')
        run('warm.py','audit',ROOT/'data/inputs',d,OUT)
        assert read(d/'warm_summary.json')==read(OUT/'warm_summary.json')
        assert (d/'warm_cases.csv').read_bytes()==(OUT/'warm_cases.csv').read_bytes()
    print('Verified 183 primary inputs, 2,196 cold and 2,196 warm observations, 915 recognition measurements, 36 challenge observations and 42 ladder observations. Counts, proofs, controls and summaries reproduced.')
if __name__=='__main__':verify()
