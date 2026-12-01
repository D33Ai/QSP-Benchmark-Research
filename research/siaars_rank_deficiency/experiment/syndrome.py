"""Count attainable group colorings by combining local parity histograms."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent/'frozen'))
from vendor.frozen import study

def parity_checks(groups):
    """Return independent relations among the grouped linear forms, as bitmasks."""
    basis={}
    checks=[]
    for i,g in enumerate(groups):
        vector=sum(1<<j for j in g)
        relation=1<<i
        while vector:
            h=vector.bit_length()-1
            if h not in basis:
                basis[h]=vector,relation
                break
            a,b=basis[h]
            vector^=a
            relation^=b
        if not vector:
            checks.append(relation)
    return checks

def counts(weights, component_cap=18, deficit_cap=12):
    try:
        _,_,_,_,groups,rows,_=study.recognize(weights)
    except study.Unsupported:
        return dict(status='UNSUPPORTED')
    checks=parity_checks(groups)
    if len(checks)>deficit_cap:
        return dict(status='DEFER',reason='deficit_cap',deficit=len(checks))
    neighbors=[set() for _ in groups]
    for row in rows:
        for v in row:neighbors[v].update(row)
    unseen=set(range(len(groups)))
    tables=[]
    combined=Counter({0:1})
    free=1
    while unseen:
        stack=[min(unseen)]
        sites=set(stack)
        while stack:
            fresh=neighbors[stack.pop()]-sites
            sites.update(fresh)
            stack.extend(fresh)
        unseen-=sites
        if len(sites)>component_cap:return dict(status='DEFER',reason='component_cap',size=len(sites))
        ordered=sorted(sites)
        idx={v:i for i,v in enumerate(ordered)}
        rowm=[sum(1<<idx[v] for v in row) for row in rows if row[0] in sites]
        cm=[sum(1<<idx[v] for v in sites if check>>v&1) for check in checks]
        local=Counter()
        for y in range(1<<len(sites)):
            if all(0 < (m&y).bit_count() < 3 for m in rowm):
                tag=sum(((m&y).bit_count()%2)<<i for i,m in enumerate(cm))
                local[tag]+=1
        free*=sum(local.values())
        merged=Counter()
        for s,c in combined.items():
            for t,b in local.items(): merged[s^t]+=c*b
        combined=merged
        tables.append(dict(group_indices=ordered,local_counts=dict(sorted(local.items()))))
    return dict(status='COUNT',groups=len(groups),deficit=len(checks),checks=[hex(s) for s in checks],
                free_group_colorings=free,attainable_group_colorings=combined[0],components=tables)

if __name__=='__main__':
    w=[int(v,16) for v in json.loads(Path(sys.argv[1]).read_text())['weights_hex']]
    print(json.dumps(counts(w),indent=2))
