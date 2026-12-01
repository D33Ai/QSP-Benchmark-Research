"""Differential tests of the affine-search arm, budget handling, and negative evidence."""
from collections import Counter
from copy import deepcopy
from itertools import combinations
from pathlib import Path
import json
import random
from corpus import cyclic, expanded, masked, materialize
from rank_check import verify_no
from solver import EquationSpace, checks_for, search_component, solve
from proofcheck import decode_projection, replay_step
from vendor.frozen import study
import contract

ROOT = Path(__file__).resolve().parent


def bits(mask, size):
    return {i for i in range(size) if mask >> i & 1}


def algebra_tests():
    rng = random.Random(147123)
    summary = Counter()
    for t in range(320):
        # Independent truth oracle enumerates the source bits directly, without elimination.
        n = rng.randrange(3,9)
        g = rng.randrange(3,min(12, (1<<n)-1)+1)
        masks = rng.sample(range(1,1<<n),g)
        groups = [bits(m,n) for m in masks]
        attainable = {sum(((x&m).bit_count()%2)<<i for i,m in enumerate(masks)) for x in range(1<<n)}
        checks = checks_for(groups)
        assert attainable == {y for y in range(1<<g) if all((y&m).bit_count()%2==0 for m in checks)}
        possible = list(combinations(range(g),3))
        rows = dict(enumerate(rng.sample(possible,rng.randrange(1,min(3*g,len(possible))+1))))
        mixed = {y for y in attainable if all(len({(y>>i)&1 for i in e})==2 for e in rows.values())}
        stats = {'nodes':0, 'max_depth':0}
        y,_=search_component(rows,checks,stats,node_cap=20000)
        assert (y is not None)==bool(mixed) and (y is None or y in mixed)
        summary['affine_cases_YES' if y is not None else 'affine_cases_NO']+=1
    for _ in range(60):
        n=7
        eq=[(rng.randrange(1<<n),rng.randrange(2)) for _ in range(rng.randrange(12))]
        possible={v for v in range(1<<n) if all((m&v).bit_count()%2==b for m,b in eq)}
        space=EquationSpace().impose(eq)
        assert (space is not None)==bool(possible)
        if space: assert space.representative() in possible
    summary['equation_system_controls']=60
    return summary


def parse_file(key):
    spec=json.loads((ROOT/'data/inputs'/(key+'.json')).read_text())
    return [int(s,16) for s in spec['weights_hex']]


def corrupt(weights, evidence, mutate):
    bad=deepcopy(evidence)
    replacement=mutate(bad)
    try:
        verify_no(weights,bad if replacement is None else replacement)
    except (ValueError,IndexError,KeyError):
        return
    raise AssertionError('corrupt proof verified')


def run():
    summary=algebra_tests()
    for k in ('rd001','rd007','rd024','rd030'):
        w=parse_file(k)
        r=solve(w,0)
        assert r['status']=='DEFER' and r['nodes']==0 and 'certificate' not in r and 'selected' not in r
        r=solve(w)
        assert r['status']==('NO' if k in ('rd024','rd030') else 'YES')
        if r['status']=='YES':
            assert 2*sum(w[i] for i in r['selected'])==sum(w)
        else:
            assert verify_no(w,r['certificate'])
        summary['zero_cap_deferrals']+=1
    assert solve(parse_file('rd000'))['status']=='FULL_RANK'
    assert solve(parse_file('rd054'))['status']=='UNSUPPORTED'
    summary['scope_guards']=2

    # Mask a base row disjoint from the insertion. This leaves an intact motif in a
    # dependent negative, so the refutation must survive both renumbering and contraction.
    expanded_rows=expanded(cyclic(7,3),1,random.Random(893))
    untouched=next(i for i,e in enumerate(expanded_rows[:7]) if all(v<7 for v in e))
    forms=masked(expanded_rows,[untouched],2)
    for seed in range(10):
        w,_=materialize(forms,seed+380)
        parsed=study.recognize(w)
        decoded, terms=decode_projection(w,contract.projection(parsed))
        assert decoded==dict(enumerate(parsed[5]))
        assert all(frozenset(form)==parsed[4][index] for form,index in terms.items())
        r=solve(w)
        assert r['status']=='NO' and r['contractions']==1
        cert=r['certificate']
        assert verify_no(w,cert)
        after=replay_step(decoded,cert['steps'][0])
        assert len(after)==len(decoded)-6
        assert r['nodes']>1
        limited=solve(w,1)
        assert limited['status']=='DEFER' and limited['nodes']==1 and 'certificate' not in limited
        corrupt(w,cert,lambda p:p.update(tree=None))
        corrupt(w,cert,lambda p:p.update(tree=max(after)+9999))
        corrupt(w,cert,lambda p:p['projection'].pop() and None)
        corrupt(w,cert,lambda p:p['steps'][0]['ports'].__setitem__(1,p['steps'][0]['ports'][0]))
        corrupt(w,cert,lambda p:p['tree'].__setitem__(1,None) if p['tree'][1] is not None else p['tree'].__setitem__(2,None))
        summary['renumbered_contracted_NO_proofs']+=1
        summary['partial_tree_deferrals']+=1
        summary['rejected_corrupt_proofs']+=5
    return dict(summary)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
