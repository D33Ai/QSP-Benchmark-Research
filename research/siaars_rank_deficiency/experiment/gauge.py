"""Cancel common row parities, certify small obstructions and lift attainable colorings."""
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent/'frozen'))
import contract
import engine
from proofcheck import decode_projection, replay_step
from vendor.checker import check_yes
from vendor.frozen import study


def normalized(supports, triples):
    forms=[sum(1<<j for j in support) for support in supports]
    out=[]
    for row in triples:
        a,b,c=(forms[v] for v in row)
        flip=(a&b)|(a&c)|(b&c)
        out.append((a^flip,b^flip,c^flip))
    names=sorted({m for row in out for m in row})
    idx={m:i for i,m in enumerate(names)}
    lines={i:tuple(idx[m] for m in row) for i,row in enumerate(out)}
    return names,lines


def components(lines):
    neighbors={}
    for row in lines.values():
        for v in row:
            neighbors.setdefault(v,set()).update(row)
    unseen=set(neighbors)
    parts=[]
    while unseen:
        start=min(unseen)
        stack=[start]
        group={start}
        while stack:
            fresh=neighbors[stack.pop()]-group
            group.update(fresh)
            stack.extend(fresh)
        unseen-=group
        parts.append(sorted(group))
    return parts


def linear_model(names,parts,n):
    # Rows represent normalized group forms. A private auxiliary flip for each
    # connected component leaves every triple in that component invariant.
    pivots={}
    for k,vs in enumerate(parts):
        for v in vs:
            mask=names[v]|(1<<(n+k))
            rhs=1<<v
            while mask:
                lead=mask.bit_length()-1
                if lead not in pivots:
                    pivots[lead]=(mask,rhs)
                    break
                prev,old=pivots[lead]
                mask^=prev
                rhs^=old
    return pivots


def exact_color(rows,site):
    pos={v:i for i,v in enumerate(site)}
    masks=[sum(1<<pos[v] for v in row) for row in rows]
    for bits in range(1<<len(site)):
        if all(0<(m&bits).bit_count()<3 for m in masks):
            return {v:(bits>>i)&1 for v,i in pos.items()}
    return None


def verify_no(weights,result):
    cert=result['gauge_certificate']
    lines,table=decode_projection(weights,cert['projection'])
    forms=[None]*len(table)
    for items,v in table.items(): forms[v]=items
    _,norm=normalized(forms,lines.values())
    for step in cert['steps']: norm=replay_step(norm,step)
    sites=cert['sites']
    if not 1<=len(sites)<=12 or sites not in components(norm):raise ValueError('bad component')
    domain=set(sites)
    rows=[r for r in norm.values() if r[0] in domain]
    if exact_color(rows,sites) is not None:raise ValueError('projected obstruction is colorable')
    return True


def solve(weights):
    try: parsed=study.recognize(weights)
    except study.Unsupported:return {'status':'UNSUPPORTED'}
    groups,triples=parsed[4:6]
    basis=study.image_basis(groups)
    if len(basis)==len(groups):return {'status':'FULL_RANK'}
    names,lines=normalized(groups,triples)
    parts=components(lines)
    pivots=linear_model(names,parts,len(weights))
    meta=dict(groups=len(groups),deficit=len(groups)-len(basis),normalized_groups=len(names),
              normalized_quotient_deficit=len(names)-len(pivots))
    if meta['normalized_quotient_deficit']:
        return dict(status='DEFER',reason='dependent_normalized_image',**meta)
    history=[]
    steps=[]
    while (found:=contract.next_motif(lines)) is not None:
        ids,ports,inside=found
        steps.append(dict(rows=ids,ports=ports))
        history.append((ports,inside))
        keep=min(ports)
        lines={i:tuple(keep if v in ports else v for v in row) for i,row in lines.items() if i not in ids}
    colors={}
    for site in sorted(components(lines),key=len):
        domain=set(site)
        rows=[row for row in lines.values() if row[0] in domain]
        if len(site)<=12:
            hit=exact_color(rows,site)
            if hit is None:
                result=dict(status='NO',gauge_certificate=dict(projection=contract.projection(parsed),steps=steps,sites=site),**meta)
                verify_no(weights,result)
                return result
        else:
            r=engine.coloring(rows)
            if r['status']!='YES':return dict(status='DEFER',reason='cycle_horizon_or_degree',**meta)
            hit=r['colors']
        colors.update(hit)
    for ports,inside in reversed(history):
        b=colors[min(ports)]
        colors.update((v,b) for v in ports)
        colors.update((v,1-b) for v in inside)
    y=sum(1<<v for v,b in colors.items() if b)
    physical=0
    for lead,(row,rhs) in sorted(pivots.items()):
        if ((rhs&y).bit_count()^(row&physical).bit_count())&1:
            physical|=1<<lead
    original={i:sum((physical>>j)&1 for j in group)%2 for i,group in enumerate(groups)}
    if not all(len({original[v] for v in row})==2 for row in triples):raise ValueError('bad lift')
    selected=contract.lift(parsed,basis,original)
    check_yes(weights,selected)
    return dict(status='YES',selected=selected,contractions=len(steps),**meta)
