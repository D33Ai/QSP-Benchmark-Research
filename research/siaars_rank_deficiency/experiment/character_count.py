"""Exact attainable group-coloring count with local gadget elimination and character sums."""
from itertools import product
from pathlib import Path
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent/'frozen'))
import contract
from vendor.frozen import study
from gauge import components
from syndrome import parity_checks


def signed_count(triples, checks, cap=16, max_deficit=10, max_work=8_000_000):
    """checks are homogeneous parity equations indexed by original nonnegative group IDs."""
    lines={i:tuple(row) for i,row in enumerate(triples)}
    labels={v for row in lines.values() for v in row}
    if not labels or any(type(v) is not int or v<0 for v in labels):
        raise ValueError('expected integer labels on a nonempty core')
    if any(len(row)!=3 or len(set(row))!=3 for row in lines.values()):
        raise ValueError('expected triples of distinct labels')
    valid_mask=sum(1<<v for v in labels)
    pivot={}
    for check in checks:
        if type(check) is not int or check<0 or check & ~valid_mask:
            raise ValueError('invalid parity mask')
        x=check
        while x:
            b=x.bit_length()-1
            if b not in pivot:
                pivot[b]=x
                break
            x^=pivot[b]
    basis=list(pivot.values())
    d=len(basis)
    if d>max_deficit:return dict(status='DEFER',reason='deficit_cap',deficit=d)
    active=0
    for check in basis:active|=check
    steps=[]
    neutral=0
    affected=set(v for v in labels if active>>v&1)
    while (hit:=contract.next_motif(lines)) is not None:
        ids,ports,inside=hit
        seven=ports+inside
        keep=min(ports)
        if affected.intersection(seven):
            pos={v:i for i,v in enumerate(seven)}
            edges=[tuple(pos[v] for v in lines[i]) for i in ids]
            legal=[bits for bits in product((0,1),repeat=7) if all(0<sum(bits[j] for j in row)<3 for row in edges)]
            if any(len(set(bits[:3]))!=1 for bits in legal) or sum(b[0]==0 for b in legal)!=5 or len(legal)!=10:
                raise ValueError('unexpected local transfer')
            steps.append((seven,keep,legal))
            affected.difference_update(seven)
            affected.add(keep)
        else:
            neutral+=1
        lines={i:tuple(keep if v in ports else v for v in row) for i,row in lines.items() if i not in ids}
    parts=components(lines)
    k=max(map(len,parts))
    meta=dict(deficit=d,contractions=len(steps)+neutral,neutral_steps=neutral,residual_max_component=k)
    if k>cap:return dict(status='DEFER',reason='residual_component_cap',**meta)
    if (1<<d)*(10*len(steps)+sum(1<<len(part) for part in parts))>max_work:
        return dict(status='DEFER',reason='work_cap',**meta)
    choices=[]
    for sites in parts:
        pos={v:i for i,v in enumerate(sites)}
        rows=[sum(1<<pos[v] for v in edge) for edge in lines.values() if edge[0] in pos]
        choices.append((sites,[b for b in range(1<<len(sites)) if all(0<(b&m).bit_count()<3 for m in rows)]))
    multiplier=5**neutral
    total=0
    free=None
    for s in range(1<<d):
        mask=0
        for i,h in enumerate(basis):
            if s>>i&1:mask^=h
        unary={v:(1,-1 if mask>>v&1 else 1) for v in labels}
        for seven,keep,legal in steps:
            weight=[0,0]
            for bits in legal:
                factor=1
                for v,b in zip(seven,bits):factor*=unary[v][b]
                weight[bits[0]]+=factor
            unary[keep]=tuple(weight)
        value=multiplier
        for sites,permitted in choices:
            subtotal=0
            for b in permitted:
                weight=1
                for i,v in enumerate(sites):weight*=unary[v][(b>>i)&1]
                subtotal+=weight
            value*=subtotal
        if s==0:free=value
        total+=value
    q,r=divmod(total,1<<d)
    if r or not 0<=q<=free:raise ValueError('nonintegral character sum or inconsistent count')
    return dict(status='COUNT',free=free,attainable=q,**meta)


def solve(weights,**limits):
    try: parsed=study.recognize(weights)
    except study.Unsupported:return dict(status='UNSUPPORTED')
    return signed_count(parsed[5],parity_checks(parsed[4]),**limits)


if __name__=='__main__':
    raw=json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(solve([int(v,16) for v in raw['weights_hex']]),indent=2))
