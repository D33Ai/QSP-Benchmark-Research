"""Independent differential controls for parity checks that intersect removable motifs.

The reference keeps explicit coloring bitmasks. It expands every base coloring in
constructor order using the complete six-row local truth table. For graphs with
at most 16 labels it also exhausts the full unreduced Boolean cube. Neither
reference contracts a gadget, computes signed weights, or applies a Fourier sum.
"""
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import argparse
import json
import random

ROOT=Path(__file__).resolve().parent
GADGET=((0,3,4),(0,5,6),(1,3,5),(1,4,6),(2,3,6),(2,4,5))
CUBE=list(combinations(range(4),3))
FANO=[tuple((i+j)%7 for j in (0,1,3)) for i in range(7)]
CYCLE=[tuple((i+j)%7 for j in (0,1,2)) for i in range(7)]


def satisfies(pattern,masks):
    return all(0<(pattern&m).bit_count()<3 for m in masks)


def masks(rows):
    return [sum(1<<j for j in row) for row in rows]


def span_extend(checks,mask):
    span={0}
    for c in checks:
        span|={s^c for s in span}
    return mask not in span


def build(base,depth,mode,rng):
    rows=list(base)
    n=max(max(row) for row in rows)+1
    start_n=n
    initial=masks(rows)
    current=[m for m in range(1<<n) if satisfies(m,initial)]
    last=list(range(n))
    lift={p:[] for p in (0,1)}
    for bits in range(128):
        if satisfies(bits,masks(GADGET)):
            terminals=bits&7
            if terminals not in (0,7):
                raise ValueError('broken construction')
            lift[int(terminals==7)].append(bits>>3)
    for k in range(depth):
        if mode=='nested_interiors' and k: v=rng.choice(last[3:])
        elif mode=='nested_terminals' and k: v=rng.choice(last[:3])
        elif mode=='parallel': v=k%start_n
        else:v=rng.randrange(n)
        # Preserve v as the first terminal and add six new labels.
        last=[v,*range(n,n+6)]
        order=last[:3]
        rng.shuffle(order)
        ports=iter(order)
        rows=[tuple(next(ports) if i==v else i for i in edge) for edge in rows]
        rows.extend(tuple(last[i] for i in edge) for edge in GADGET)
        grown=[]
        for state in current:
            p=(state>>v)&1
            extended=state | ((3*p)<<n)
            grown.extend(extended | (internal<<(n+2)) for internal in lift[p])
        current=grown
        n+=6
    # Scramble every group ID, row order and port order before invoking the candidate.
    perm=list(range(n));rng.shuffle(perm)
    rows=[tuple(rng.sample([perm[v] for v in edge],3)) for edge in rows]
    rng.shuffle(rows)
    current=[sum(1<<perm[v] for v in range(n) if state>>v&1) for state in current]
    if n<=16:
        realized=masks(rows)
        all_truth=[s for s in range(1<<n) if satisfies(s,realized)]
        if set(all_truth)!=set(current) or len(set(current))!=len(current):
            raise ValueError('inverse expansion disagreed with direct raw group search')
    return rows,current,[perm[v] for v in last],n


def physical_invariant():
    # Prove the premise on the actual input representations, including on the two
    # supplemental datasets. The complete theorem is by induction on contraction.
    from audit import project,decode
    from vendor.frozen import study
    import contract
    count=Counter()
    for folder in ('data/inputs','data/challenge/inputs','data/ladder/inputs'):
        for p in sorted((ROOT/folder).glob('*.json')):
            w=[int(x,16) for x in json.loads(p.read_text())['weights_hex']]
            count['deck_observations']+=1
            try: hints=project(w)
            except study.Unsupported:
                count['unsupported']+=1
                continue
            rows,forms=decode(w,hints)
            count['recognized']+=1
            degree=Counter(v for row in rows for v in row)
            contributors={}
            for i,mask in enumerate(forms):
                while mask:
                    bit=mask&-mask
                    contributors.setdefault(bit.bit_length()-1,[]).append(i)
                    mask^=bit
            if set(contributors)!={j for j,x in enumerate(w) if x.bit_count()==3}:
                raise ValueError('decoded supports differ from physical sources')
            if any(sum(degree[i] for i in sites)!=3 for sites in contributors.values()):
                raise ValueError('source incidence identity failed')
            exclusive={sites[0] for sites in contributors.values() if len(sites)==1}
            live=dict(enumerate(rows))
            while (m:=contract.next_motif(live)):
                ids,ports,inside=m
                if not (set(ports)|set(inside))<=exclusive:
                    raise ValueError('physical contraction touched a potentially dependent label')
                count['neutral_steps_checked']+=1
                live={k:tuple(min(ports) if v in ports else v for v in e) for k,e in live.items() if k not in ids}
                if any(degree[v]!=d for v,d in Counter(v for e in live.values() for v in e).items()):
                    raise ValueError('contraction changed a surviving vertex degree')
    return dict(count)


def evaluate():
    from character_count import signed_count
    rng=random.Random(11093678)
    counts=Counter()
    record=[]
    def check(rows,states,parity,n,depth,note):
        expected=sum(all((m&s).bit_count()%2==0 for m in parity) for s in states)
        r=signed_count(rows,parity,cap=12,max_deficit=6)
        if r['status']!='COUNT' or (int(r['attainable']),int(r['free']),r['contractions'])!=(expected,len(states),depth):
            raise AssertionError((note,parity,n,expected,len(states),depth,r))
        counts[note]+=1
        counts['oracle_comparisons']+=1
        record.append((n,depth,parity,expected,len(states)))
    rows,states,last,n=build(CUBE,1,'parallel',rng)
    for h in range(1,1<<n):
        check(rows,states,[h],n,1,'all_nonzero_single_checks_on_ten_groups')
    examples=[]
    for name,base,depth in [('cube',CUBE,0),('cube',CUBE,2),('cube',CUBE,5),
                            ('cycle',CYCLE,2),('cycle',CYCLE,4),('fano',FANO,3)]:
        for mode in ('nested_interiors','nested_terminals','parallel','mixed'):
            rows,states,last,n=build(base,depth,mode,rng)
            counts['raw_group_cube_crosschecks']+=int(n<=16)
            counts['generated_graphs']+=1
            # A pair of interior labels is special: the surviving assignments can
            # have unequal syndrome multiplicities. The row count alone loses this.
            tests=[[]]
            if depth:
                i,j=last[3:5]
                tests.extend([[1<<i|1<<j], [1<<i|1<<j,1<<last[0]|1<<last[6]]])
            for d in range(1,min(n,5)+1):
                sample=[]
                while len(sample)<d:
                    h=rng.randrange(1,1<<n)
                    if span_extend(sample,h):sample.append(h)
                tests.append(sample)
            for parity in tests:
                check(rows,states,parity,n,depth,'nested_parallel_or_mixed')
            examples.append(dict(base=name,depth=depth,mode=mode,n=n,
                                 free=len(states),constraints_tested=len(tests)))
    # Couple two components only through parity checks passing through both interiors.
    left,lstates,li,nl=build(CUBE,1,'mixed',rng)
    right,rstates,ri,nr=build(CUBE,1,'mixed',rng)
    combined=left+[tuple(v+nl for v in row) for row in right]
    full=[a | (b<<nl) for a in lstates for b in rstates]
    cross=(1<<li[4]) | (1<<(nl+ri[3]))
    other=(1<<li[3]) | (1<<(nl+ri[5]))
    for parity in ([cross],[cross,other],[cross,other,cross^other],[0,cross,cross]):
        check(combined,full,parity,nl+nr,2,'cross_component_and_redundant_checks')
    # Compare raw-input entry point with construction-side base counts and with the
    # independently replayed contraction/weighted-syndrome ladder proof.
    from character_count import solve
    catalog=json.loads((ROOT/'data/ladder/catalog.json').read_text())
    proofs={p['depth']:p for p in json.loads((ROOT/'results/ladder_proofs.json').read_text())}
    ladder=[]
    for item in catalog:
        depth=item['depth']
        path=ROOT/'data/ladder/inputs'/(item['id']+'.json')
        assert sha256(path.read_bytes()).hexdigest()==item['sha256']
        w=[int(v,16) for v in json.loads(path.read_text())['weights_hex']]
        v=solve(w)
        expected=600*5**depth
        if (v['status'],v['free'],v['attainable'],v['deficit'])!=('COUNT',expected,0,1):
            raise AssertionError((item,v))
        if (proofs[depth]['free'],proofs[depth]['attainable'])!=(expected,0):
            raise ValueError('ladder audit disagrees')
        counts['raw_ladder_comparisons']+=1
        ladder.append(dict(depth=depth,free=expected,attainable=0,contractions=v['contractions'],
                           neutral=v['neutral_steps'],residual_max_component=v['residual_max_component']))
    return {'seed':11093678,'raw_ladder':ladder,'physical_invariant':physical_invariant(),'counts':dict(counts),'families':examples,
            'expected_values_digest':sha256(json.dumps(record,separators=(',',':')).encode()).hexdigest()}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--write',action='store_true')
    a=p.parse_args()
    target=ROOT/'results/character_tests.json'
    result=evaluate()
    if a.write:target.write_text(json.dumps(result,indent=2)+'\n')
    elif json.loads(target.read_text())!=result:raise ValueError('archived test report differs')
    print(json.dumps(result['counts'],indent=2))
