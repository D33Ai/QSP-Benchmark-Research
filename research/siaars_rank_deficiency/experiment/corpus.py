"""Seeded row construction for the rank-deficient PARTITION pilot; no solver imports."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import argparse
import json
import random


def cyclic(n,offset=2):
    return [tuple((i+j)%n for j in (0,1,offset)) for i in range(n)]


def expanded(base,depth,rng):
    rows=list(base)
    for _ in range(depth):
        labels=sorted({v for r in rows for v in r})
        old=rng.choice(labels)
        fresh=max(labels)+1
        local=cyclic(7,3)
        ports=[fresh+p for p in local.pop(rng.randrange(7))]
        rng.shuffle(ports)
        it=iter(ports)
        rows=[tuple(next(it) if v==old else v for v in row) for row in rows]
        rows.extend(tuple(fresh+v for v in row) for row in local)
    return rows


def masked(rows,sites,pad):
    src=max(max(r) for r in rows)+1
    forms=[]
    for i,row in enumerate(rows):
        extra=tuple(range(src,src+pad)) if i in sites else ()
        src+=len(extra)
        forms.append([tuple(sorted((v,*extra))) for v in row])
    return forms


def crossed(rows,points,rng):
    """Exchange one source occurrence between two groups for each pair of points."""
    pts=sorted({v for row in rows for v in row})
    chosen={v for p in points for v in p}
    width={v:(3 if v in chosen else 1) for v in pts}
    src=0
    base={}
    for v in pts:
        base[v]=list(range(src,src+width[v]))
        src+=width[v]
    forms=[[list(base[v]) for v in row] for row in rows]
    for a,b in points:
        def slot(v):
            return rng.choice([(j,k) for j,row in enumerate(rows) for k,p in enumerate(row) if p==v])
        i,j=slot(a)
        k,l=slot(b)
        forms[i][j][0],forms[k][l][0]=forms[k][l][0],forms[i][j][0]
    return [[tuple(sorted(f)) for f in row] for row in forms]


def materialize(forms,seed):
    rng=random.Random(seed)
    sizes=Counter(v for row in forms for f in row for v in f)
    assert set(sizes.values())=={3}
    sources={p:i for i,p in enumerate(sorted(sizes))}
    n=len(sources)
    digits=[]
    def item():
        nonlocal n
        j=n;n+=1
        return j
    core=[]
    for fs in forms:
        outputs=[]
        for support in fs:
            positions=[sources[v] for v in support]
            assert len(positions)%2 and len(positions)==len(set(positions))
            if len(positions)==1:
                outputs.append(positions[0])
                continue
            out=item()
            outputs.append(out)
            # Connect a path of K4 blocks. Each block has four external sockets.
            count=(len(positions)-1)//2
            links=[item() for _ in range(count-1)]
            rng.shuffle(positions);free=iter([*positions,out])
            for i in range(count):
                edge={p:item() for p in combinations(range(4),2)}
                assignments=[]
                if i:assignments.append(links[i-1])
                if i<count-1:assignments.append(links[i])
                assignments.extend(next(free) for _ in range(4-len(assignments)))
                rng.shuffle(assignments)
                for k,j in enumerate(assignments):
                    digits.append([j,*[z for pair,z in edge.items() if k in pair]])
        core.append(len(digits))
        digits.append([*outputs,item()])
    ip=list(range(n));rp=list(range(len(digits)))
    rng.shuffle(ip);rng.shuffle(rp)
    weights=[0]*n
    for i,row in enumerate(digits):
        assert len(row)==len(set(row))==4
        for v in row:weights[ip[v]] |= 1 << (3*rp[i])
    assert all(1<=v.bit_count()<=3 for v in weights)
    hints=[{'digit':rp[d], 'forms':[[ip[sources[v]] for v in f] for f in row]} for d,row in zip(core,forms)]
    return weights,hints


def rank(masks):
    pivots={}
    for x in masks:
        while x:
            v=x.bit_length()-1
            if v not in pivots:
                pivots[v]=x
                break
            x^=pivots[v]
    return len(pivots)


def crossing_truth(forms):
    groups=sorted({tuple(f) for row in forms for f in row})
    gpos={f:i for i,f in enumerate(groups)}
    cols={v:sum(1<<i for i,f in enumerate(groups) if v in f) for f in groups for v in f}
    image={0}
    for c in cols.values():image |= {y^c for y in image}
    rows=[sum(1<<gpos[f] for f in row) for row in forms]
    def is_valid(y): return all(0<(y&m).bit_count()<3 for m in rows)
    return ('YES' if any(is_valid(y) for y in image) else 'NO',
            'YES' if any(is_valid(y) for y in range(1<<len(groups))) else 'NO')


def make(out):
    d=out/'inputs';d.mkdir(parents=True,exist_ok=True)
    hf=out/'construction_hints';hf.mkdir(exist_ok=True)
    catalog=[]
    master=random.Random(620856)
    def emit(family,description,weights,hints,**meta):
        key='rd%03d'%len(catalog)
        path=d/(key+'.json')
        path.write_text(json.dumps({'weights_hex':list(map(hex,weights))},separators=(',',':'))+'\n')
        (hf/(key+'.json')).write_text(json.dumps(hints,separators=(',',':'))+'\n')
        catalog.append(dict(id=key,family=family,description=description,n=len(weights),sha256=sha256(path.read_bytes()).hexdigest(),**meta))
    def add(family,description,forms,truth,free,**extra):
        seed=master.randrange(2**31)
        w,h=materialize(forms,seed)
        fs={tuple(f) for row in forms for f in row}
        rank_a=rank([sum(1<<p for p in f) for f in fs])
        emit(family,description,w,h,truth=truth,free_truth=free,groups=len(fs),rank=rank_a,codim=len(fs)-rank_a,seed=seed,**extra)
    for no in (False,True):
        base=cyclic(7,3 if no else 2)
        name='fano' if no else 'cyclic7'
        val='NO' if no else 'YES'
        for k,pad in ((0,0),(1,2),(1,4),(1,6),(2,2),(3,2),(5,2),(7,2)):
            sites=master.sample(range(len(base)),k)
            # A single masked row of Fano can take values independently; six rows color after deleting one line.
            add('masked_core' if k else 'full_rank_control',name,masked(base,sites,pad),val,'YES' if k else val,k=k,padding=pad)
        for depth in (1,2,4,8,16):
            sub=expanded(base,depth,master)
            # Mask every row. Every occurrence then has a unique support and the free relaxation is trivially YES.
            add('nested_mask',name,masked(sub,set(range(len(sub))),2),val,'YES',depth=depth)
        for j in range(6):
            points=list(range(7));master.shuffle(points)
            pairs=[tuple(points[t:t+2]) for t in range(0,2*(1+j%3),2)]
            forms=crossed(base,pairs,master)
            t,f=crossing_truth(forms)
            add('crossed_ports',name,forms,t,f,pairs=len(pairs))
        for size in (12,24,48,96):
            block=base+[tuple(v+7 for v in row) for row in cyclic(size)]
            forms=masked(block,{0},2)
            add('disconnected',name+'+cyclic',forms,val,'YES',attached=size)
    for n in (12,24,48,96):
        base=cyclic(n)
        for k in (1,n//4):
            add('large_cyclic','cyclic',masked(base,master.sample(range(n),k),2),'YES','YES',k=k)
    emit('unsupported','indexed_chain',[1,9,8,1,8,1,8],[],truth='YES',free_truth=None,groups=None,rank=None,codim=None)
    emit('unsupported','odd_digit',[1,8,8],[],truth='NO',free_truth=None,groups=None,rank=None,codim=None)
    (out/'catalog_new.json').write_text(json.dumps(catalog,indent=2)+'\n')
    return catalog


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'data')
    print(len(make(p.parse_args().out)))
