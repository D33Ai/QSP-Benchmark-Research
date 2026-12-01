"""Generate and independently verify an unbounded codimension-one NO family."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import random
import sys
from time import perf_counter_ns

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'data/challenge'))
import build_challenge
import corpus
import audit
from bench import timed

DEPTHS=(0,1,2,4,8,16,32)


def expanded(forms,target):
    top=max(j for row in forms for f in row for j in f)+1
    # Fano minus line {0,1,3}. Its other four points are interiors.
    seven=corpus.cyclic(7,3)
    terminals=iter(tuple([top+j] for j in seven[0]))
    rows=[[tuple(next(terminals)) if tuple(f)==(target,) else tuple(f) for f in row] for row in forms]
    if any(True for _ in terminals):raise ValueError('expected three substitutions')
    rows.extend([tuple((top+j,) for j in row) for row in seven[1:]])
    return rows,top+2


def create(data):
    (data/'inputs').mkdir(parents=True,exist_ok=True)
    forms,_=build_challenge.blueprint('obstruction')
    target=8
    catalog=[]
    for d in range(max(DEPTHS)+1):
        if d in DEPTHS:
            # Keep t=0 identical to the surgical obstruction.
            seed=509120+d
            w,_=corpus.materialize(forms,seed)
            path=data/'inputs'/('depth_%02d.json'%d)
            path.write_text(json.dumps({'weights_hex':list(map(hex,w))},separators=(',',':'))+'\n')
            catalog.append({'depth':d,'id':path.stem,'items':len(w),'sha256':sha256(path.read_bytes()).hexdigest(),'seed':seed})
        forms,target=expanded(forms,target)
    audit.write(data/'catalog.json',catalog)
    return catalog


def relation(forms):
    pivots={}
    deps=[]
    for i,form in enumerate(forms):
        u,v=form,1<<i
        while u:
            j=u.bit_length()-1
            if j not in pivots:
                pivots[j]=(u,v);break
            x,y=pivots[j];u^=x;v^=y
        else:
            deps.append(v)
    if len(deps)!=1:raise ValueError('expected exactly one row dependency')
    return deps[0]


def direct_counts(graph,h):
    """Enumerate all raw-decoded grouped colorings component by component, without peeling."""
    syndrome=[1,0]
    for component in components(graph):
        live=sorted(component)
        if len(live)>20:raise ValueError('small-direct cap exceeded')
        index={v:i for i,v in enumerate(live)}
        masks=[sum(1<<index[v] for v in e) for e in graph.values() if e[0] in component]
        q=sum(1<<i for i,v in enumerate(live) if (h>>v)&1)
        counts=[0,0]
        for flags in range(1<<len(live)):
            if all(0 < (flags&m).bit_count() < 3 for m in masks):
                counts[(flags&q).bit_count()%2]+=1
        z,o=syndrome
        syndrome=[z*counts[0]+o*counts[1],o*counts[0]+z*counts[1]]
    return {'free':sum(syndrome),'attainable':syndrome[0]}


def components(graph):
    adj=defaultdict(set)
    for e in graph.values():
        for v in e:adj[v].update(e)
    todo=set(adj)
    while todo:
        u=min(todo);s={u};queue=[u]
        while queue:
            new=adj[queue.pop()]-s
            s.update(new);queue.extend(new)
        yield s
        todo-=s


def local_counts(lines,ids,ports):
    inside=sorted({v for i in ids for v in lines[i]}-set(ports))
    ix={v:j for j,v in enumerate([*ports,*inside])}
    masks=[sum(1<<ix[v] for v in lines[i]) for i in ids]
    return Counter(flags&7 for flags in range(128) if all(0<(flags&m).bit_count()<3 for m in masks))


def proof(raw,depth):
    w=[int(x,16) for x in raw['weights_hex']]
    proj=audit.project(w)
    rows,fs=audit.decode(w,proj)
    h=relation(fs)
    lines=dict(enumerate(rows));steps=[]
    before=direct_counts(lines,h) if depth<=2 else None
    while (match:=audit.contract.next_motif(lines)):
        ids,t,inner=match
        if any((h>>v)&1 for v in [*t,*inner]):raise ValueError('contraction touches global dependency')
        if local_counts(lines,ids,t)!={0:5,7:5}:raise ValueError('local multiplicity failed')
        step={'rows':ids,'ports':t}
        lines=audit.replay_step(lines,step)
        steps.append(step)
    final=direct_counts(lines,h)
    free=final['free']*5**len(steps)
    hits=final['attainable']*5**len(steps)
    group_count=len(fs)
    assert (len(w),group_count,len(steps))==(74+12*depth,18+6*depth,depth)
    assert (free,hits)==(600*5**depth,0)
    assert before is None or before=={'free':free,'attainable':hits}
    return dict(depth=depth,groups=group_count,rank=group_count-1,items=len(w),relation_sites=list(audit.bits(h)),
                free=free,attainable=hits,unpeeled_direct=before,contractions=steps,residual=final,
                projection=proj)


def replay(data,out):
    proofs=[]
    for case in audit.read(data/'catalog.json'):
        p=data/'inputs'/(case['id']+'.json')
        assert sha256(p.read_bytes()).hexdigest()==case['sha256']
        proofs.append(proof(audit.read(p),case['depth']))
    return proofs


def speed(data,out):
    cases=audit.read(data/'catalog.json')
    jobs=[(r['id'],a,i) for r in cases for i in range(3) for a in ('candidate','sat')]
    random.Random(112813).shuffle(jobs)
    env=dict(os.environ,PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1')
    cpu=max(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None
    if cpu is not None:os.sched_setaffinity(0,{cpu})
    rows=[]
    for k,a,i in jobs:
        ns,record=timed(data/'inputs'/(k+'.json'),a,env)
        if record['status'] not in ('NO','TIMEOUT','DEFER','UNKNOWN','ERROR'):raise ValueError('wrong decision')
        rows.append(dict(id=k,arm=a,repeat=i,ns=ns,result=record))
    return dict(seed=112813,budget_s=1,pinned_cpu=cpu,repeats=3,observations=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['run','verify'])
    p.add_argument('--data',type=Path,default=ROOT/'data/ladder')
    p.add_argument('--out',type=Path,default=ROOT/'results')
    a=p.parse_args()
    if a.mode=='run':
        create(a.data)
        a.out.mkdir(parents=True,exist_ok=True)
        audit.write(a.out/'ladder_proofs.json',replay(a.data,a.out))
        audit.write(a.out/'ladder_runs.json',speed(a.data,a.out))
    else:
        assert replay(a.data,a.out)==audit.read(a.out/'ladder_proofs.json')
        rows=audit.read(a.out/'ladder_runs.json')['observations']
        assert Counter((r['id'],r['arm'],r['repeat']) for r in rows)==Counter(product(['depth_%02d'%d for d in DEPTHS],('candidate','sat'),range(3)))
        assert all(r['result']['status'] in ('NO','TIMEOUT','DEFER','UNKNOWN','ERROR') for r in rows)
        assert all(r['ns']<=10**9 for r in rows if r['result']['status']=='NO')
        print('Verified all seven raw decks, seven contraction chains, three unpeeled enumerations and 42 observations.')
