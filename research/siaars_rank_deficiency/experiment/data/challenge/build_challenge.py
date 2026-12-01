"""Surgical codimension-one obstruction; generated after the 56-case roster froze."""
from hashlib import sha256
from itertools import combinations,product
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from corpus import cyclic,materialize,rank


def blueprint(kind):
    # Number logical grouped variables in distinct ranges, independent of raw labels.
    A,B,C,D,W,E0,E1,E2=range(8)
    core=cyclic(7,2 if kind=='cyclic_control' else 3)
    ports=iter((A,B,B))
    first=[tuple(next(ports) if v==0 else 7+v for v in row) for row in core]
    f=cyclic(7,3)
    boundary=f.pop(0)
    rename=dict(zip(boundary,(C,D,W)))
    rename.update(dict(zip(sorted(set(range(7))-set(boundary)),range(14,18))))
    second=[tuple(rename[v] for v in row) for row in f]
    if kind=='twist_control':
        second=twist(second,C,D)
    lines=first+second+[(E0,E1,E2)]
    # Source IDs, before arbitrary raw item/digit permutations.
    forms={A:(0,1,2),B:(0,),C:(1,),D:(2,),W:(3,4,5),
           E0:(3,6,7),E1:(4,6,7),E2:(5,6,7)}
    forms.update({v:(v,) for v in range(8,18)})
    return [[forms[v] for v in row] for row in lines],lines


def twist(rows,c,d):
    # First one-swap edit preserving all degrees and releasing C=D.
    for i,j in combinations(range(len(rows)),2):
        for a in sorted(set(rows[i])-set(rows[j])):
            for b in sorted(set(rows[j])-set(rows[i])):
                trial=list(rows)
                trial[i]=tuple(b if v==a else v for v in rows[i])
                trial[j]=tuple(a if v==b else v for v in rows[j])
                if len(set(map(frozenset,trial)))!=len(trial):continue
                sites=sorted({v for row in trial for v in row})
                for bits in product((0,1),repeat=len(sites)):
                    y=dict(zip(sites,bits))
                    if y[c]!=y[d] and all(len({y[v] for v in row})==2 for row in trial):return trial
    raise ValueError('no releasing edit')


def make(out):
    inputs=out/'inputs';inputs.mkdir(parents=True,exist_ok=True)
    hints=out/'hints';hints.mkdir(exist_ok=True)
    entries=[]
    for i,kind in enumerate(('obstruction','twist_control','cyclic_control')):
        fs,rows=blueprint(kind)
        w,projection=materialize(fs,509120+i)
        masks=[sum(1<<v for v in row) for row in rows]
        def mixed(y):return all(0<(y&m).bit_count()<3 for m in masks)
        # The sole dependency is A xor B xor C xor D, represented at bits 0..3.
        assert rank([sum(1<<v for v in f) for row in fs for f in row])==17
        free=[y for y in range(1<<18) if mixed(y)]
        allowed=[y for y in free if (y&15).bit_count()%2==0]
        assert free and bool(allowed)==(kind!='obstruction')
        k='codim1_'+kind
        path=inputs/(k+'.json')
        path.write_text(json.dumps({'weights_hex':list(map(hex,w))},separators=(',',':'))+'\n')
        (hints/(k+'.json')).write_text(json.dumps(projection,separators=(',',':'))+'\n')
        entries.append(dict(id=k,family='postdesign_codimension_one',truth='YES' if allowed else 'NO',
                        free_truth='YES',groups=18,rank=17,codim=1,n=len(w),sha256=sha256(path.read_bytes()).hexdigest(),
                        free_count=len(free),liftable_group_count=len(allowed),seed=509120+i))
    (out/'catalog.json').write_text(json.dumps(entries,indent=2)+'\n')
    return entries


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=HERE)
    print(json.dumps(make(p.parse_args().out),indent=2))
