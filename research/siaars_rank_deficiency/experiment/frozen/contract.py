"""Proof-producing contraction on full-image parity layouts. The detector sees raw weights only."""
from collections import defaultdict
from itertools import combinations, product
from time import perf_counter_ns
from vendor.frozen import study
from proofcheck import check


def projection(parsed):
    cols,_,paths,outputs,_,_,slacks=parsed
    sources={}
    for blocks,_,locations in paths:
        output,={j for j in locations.values() if j in outputs}
        sources[output]=[r for block in blocks for r in block]
    incident=defaultdict(list)
    for j,ds in enumerate(cols):
        for r in ds:
            incident[r].append(j)
    return [dict(core=cols[s][0],ports=[[j,sources.get(j,[])] for j in incident[cols[s][0]] if j!=s])
            for s in slacks]


def next_motif(lines):
    incidence=defaultdict(list)
    pair_lines=defaultdict(list)
    for i,edge in lines.items():
        for v in edge:
            incidence[v].append(i)
        for a,b in combinations(edge,2):
            pair_lines[min(a,b),max(a,b)].append(i)
    # Anchor at the smallest internal label. Each of its three incident lines
    # contains exactly one of the other internal vertices and one boundary port.
    for v in sorted(incidence):
        if len(incidence[v])!=3:
            continue
        choices=[[x for x in lines[i] if x>v and len(incidence[x])==3] for i in incidence[v]]
        for peers in product(*choices):
            inside={v,*peers}
            if len(inside)!=4:
                continue
            edges=[pair_lines.get(p,()) for p in combinations(sorted(inside),2)]
            if any(len(es)!=1 for es in edges):
                continue
            ids={es[0] for es in edges}
            if len(ids)!=6:
                continue
            by_port=defaultdict(set)
            for i in ids:
                outside=set(lines[i])-inside
                if len(outside)!=1:
                    break
                port=next(iter(outside))
                by_port[port].update(inside.intersection(lines[i]))
            else:
                if len(by_port)!=3 or any(endpoints!=inside for endpoints in by_port.values()):
                    continue
                exits=[set(incidence[p])-ids for p in by_port]
                if all(len(e)==1 for e in exits) and len(set.union(*exits))==3:
                    return sorted(ids),sorted(by_port),sorted(inside)
    return None


def choose_coloring(lines,live):
    for bits in product((0,1),repeat=len(live)):
        colors=dict(zip(live,bits))
        if all(0<sum(colors[v] for v in row)<3 for row in lines.values()):
            return colors
    return None


def preimage(basis,colors):
    # Augment elimination with source-item masks to invert the surjective parity map.
    pivots={}
    for j,column in basis:
        v,mask=column,1<<j
        while v:
            h=v.bit_length()-1
            if h not in pivots:
                pivots[h]=(v,mask)
                break
            other,used=pivots[h]
            v^=other
            mask^=used
    target=sum(1<<v for v,b in colors.items() if b)
    picked=0
    while target:
        other,used=pivots[target.bit_length()-1]
        target^=other
        picked^=used
    return picked


def lift(parsed,basis,colors):
    cols,pairs,paths,outputs,_,lines,slacks=parsed
    picked=preimage(basis,colors)
    bits=[None]*len(cols)
    for j,ds in enumerate(cols):
        if len(ds)==3:
            bits[j]=(picked>>j)&1
    for j,support in outputs.items():
        bits[j]=sum(bits[k] for k in support)%2
    for line,slack in zip(lines,slacks):
        bits[slack]=2-sum(colors[v] for v in line)
    for blocks,bridges,locations in paths:
        for k,block in enumerate(blocks):
            if k<len(bridges):
                right=bridges[k]
                bits[right]=sum(bits[locations[d]] for d in block if locations[d]!=right)%2
            ports=tuple(bits[locations[d]] for d in block)
            for (a,b),value in zip(study.PAIRS,study.LOCAL[ports][0]):
                bits[pairs[(block[a],block[b])]]=value
    if any(b not in (0,1) for b in bits):
        raise ValueError('incomplete lifted assignment')
    return [j for j,b in enumerate(bits) if b]


def solve(weights,cap=12):
    start=perf_counter_ns()
    try:
        parsed=study.recognize(weights)
    except study.Unsupported:
        return dict(status='UNSUPPORTED',recognize_ns=perf_counter_ns()-start)
    recognized=perf_counter_ns()
    groups=parsed[4]
    basis=study.image_basis(groups)
    result=dict(groups=len(groups),rank=len(basis),recognize_ns=recognized-start)
    if len(basis)!=len(groups):
        return dict(status='DEPENDENT',**result)
    lines=dict(enumerate(parsed[5]))
    steps=[]
    undo=[]
    before=perf_counter_ns()
    while True:
        found=next_motif(lines)
        if found is None:
            break
        ids,ports,interior=found
        steps.append(dict(rows=ids,ports=ports))
        undo.append((ports,interior))
        boundary=set(ports)
        remove=set(ids)
        keep=min(ports)
        lines={i:tuple(keep if x in boundary else x for x in edge) for i,edge in lines.items()
               if i not in remove}
    result.update(detect_ns=perf_counter_ns()-before,contractions=len(steps))
    live=sorted(set().union(*map(set,lines.values())))
    result['residual']=len(live)
    if len(live)>cap:
        return dict(status='LARGE',**result)
    colors=choose_coloring(lines,live)
    if colors is None:
        result['status']='NO'
    else:
        for ports,interior in reversed(undo):
            b=colors[min(ports)]
            colors.update((v,b) for v in ports)
            colors.update((v,1-b) for v in interior)
        result.update(status='YES',selected=lift(parsed,basis,colors))
    result['certificate']=dict(projection=projection(parsed),steps=steps)
    verify_start=perf_counter_ns()
    check(weights,result)
    result['check_ns']=perf_counter_ns()-verify_start
    return result
