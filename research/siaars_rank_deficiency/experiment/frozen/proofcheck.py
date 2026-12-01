"""Certificate replay from raw indexed weights, without importing any solver or generator."""
from itertools import product
from vendor.checker import rows_from_weights, check_yes, insist


def decode_projection(weights, description):
    rows=rows_from_weights(weights)
    insist(all(len(row)==4 for row in rows.values()),'expected quartets')
    core={r for r,items in rows.items() if any(weights[j].bit_count()==1 for j in items)}
    used=set()
    terms={}
    lines={}
    for k,h in enumerate(description):
        r=h['core']
        insist(r in core and r not in used,'invalid or repeated core row')
        used.add(r)
        items=set(rows[r])
        slack=[j for j in items if weights[j].bit_count()==1]
        ports=h['ports']
        insist(len(slack)==1 and len(ports)==3 and {j for j,src in ports}==items-set(slack),
               'incorrect core boundary')
        site=[]
        for j,src in ports:
            # Every quartet has even selected parity. XORing its row gives an identity
            # for the named port in every solution of the original integer input.
            form={j}
            for r0 in src:
                insist(r0 in rows and r0 not in core,'invalid source for projected parity')
                form.symmetric_difference_update(rows[r0])
            form=tuple(sorted(form))
            site.append(terms.setdefault(form,len(terms)))
        insist(len(set(site))==3,'core row has repeated initial group')
        lines[k]=tuple(site)
    insist(used==core,'omitted core rows')
    return lines,terms


def replay_step(lines, step):
    ids=step['rows']
    ports=step['ports']
    insist(len(ids)==len(set(ids))==6 and all(i in lines for i in ids),'invalid six-row scope')
    local=[lines[i] for i in ids]
    labels=sorted(set().union(*map(set,local)))
    insist(len(labels)==7 and len(ports)==len(set(ports))==3 and set(ports)<=set(labels),
           'invalid local variables')
    external=[line for i,line in lines.items() if i not in ids]
    interior=set(labels)-set(ports)
    insist(all(not interior.intersection(row) for row in external),'interior leaks outside the scope')
    hits=[p for row in external for p in row if p in ports]
    insist(sorted(hits)==sorted(ports) and sum(bool(set(row)&set(ports)) for row in external)==3,
           'terminals do not connect to three distinct external rows')
    # Exhaust local assignments using only the supplied rows. Both directions
    # matter for equality substitution and later reconstruction of witnesses.
    order=ports+sorted(interior)
    local_positions=[tuple(order.index(x) for x in t) for t in local]
    patterns=set()
    for bits in product((0,1),repeat=7):
        if all(0<bits[a]+bits[b]+bits[c]<3 for a,b,c in local_positions):
            patterns.add(bits[:3])
    insist(patterns=={(0,0,0),(1,1,1)},'six rows do not imply the claimed equality relation')
    keep=min(ports)
    return {i:tuple(keep if x in ports else x for x in row) for i,row in lines.items() if i not in ids}


def check(weights,outcome):
    proof=outcome['certificate']
    lines,terms=decode_projection(weights,proof['projection'])
    for step in proof['steps']:
        lines=replay_step(lines,step)
    live=sorted(set().union(*map(set,lines.values())))
    insist(len(live)==outcome['residual'] and len(live)<=12,'unverified residual bound')
    if outcome['status']=='YES':
        selected=outcome['selected']
        check_yes(weights,selected)
        selected=set(selected)
        colors={k:len(set(expr)&selected)%2 for expr,k in terms.items()}
        for step in proof['steps']:
            insist(len({colors[x] for x in step['ports']})==1,'integer witness disagrees at terminals')
        insist(all(0<sum(colors[x] for x in row)<3 for row in lines.values()),'bad residual witness')
    else:
        insist(outcome['status']=='NO','unexpected status')
        pos={x:k for k,x in enumerate(live)}
        masks=[tuple(pos[v] for v in t) for t in lines.values()]
        for flags in range(1<<len(live)):
            if all(0<sum((flags>>i)&1 for i in triple)<3 for triple in masks):
                raise ValueError('claimed NO has a residual coloring')
    return len(proof['steps'])
