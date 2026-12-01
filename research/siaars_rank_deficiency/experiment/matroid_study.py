"""Exploratory physical row-difference kernel, independent of the timed router.

An indexed triple of parity forms (a,b,c) is mixed iff at least one value in
{a^b, a^c, b^c} evaluates to one. An independent representative per row gives
consistent linear equations. When a transversal is impossible, isolate a
deficient kernel and retain an independently checkable extension certificate.
"""
from collections import Counter, deque
from itertools import chain, combinations
import argparse
import json
import random
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'frozen'))
import contract
from vendor.frozen import study
from vendor.checker import check_yes


class Basis:
    """Gaussian elimination tracking coordinates in the chosen physical vectors."""
    def __init__(self):
        self.pivots={}
        self.vectors=[]

    def reduce(self, v):
        witness=0
        while v:
            prev=self.pivots.get(v.bit_length()-1)
            if prev is None:break
            old,mask=prev
            v^=old
            witness^=mask
        return v,witness

    def add(self, v):
        reduced,mask=self.reduce(v)
        if not reduced:return False
        mask^=1<<len(self.vectors)
        self.pivots[reduced.bit_length()-1]=reduced,mask
        self.vectors.append(v)
        return True


def basis_of(vectors):
    b=Basis()
    for v in vectors:b.add(v)
    return b


def set_bits(v):
    while v:
        bit=v & -v
        yield bit.bit_length()-1
        v^=bit


def deficiency_kernel(rows):
    """Augment a maximum independent system of row representatives.

    Stop at the set of rows reachable from all uncovered rows. Every candidate
    there is spanned by selected vectors of reachable rows. Outside choices
    remain jointly independent modulo that span. The output includes the
    certificate needed to check these facts without replaying path searches.
    """
    assigned={}
    while True:
        owners=sorted(assigned)
        basis=basis_of(assigned[i] for i in owners)
        if len(basis.vectors)!=len(owners):raise ValueError('dependent partial choice')
        parents={r:None for r in range(len(rows)) if r not in assigned}
        q=deque(parents)
        augment=None
        while q and augment is None:
            i=q.popleft()
            for v in rows[i]:
                rem,mask=basis.reduce(v)
                if rem:
                    augment=i,v
                    break
                for j in set_bits(mask):
                    r=owners[j]
                    if r not in parents:
                        parents[r]=(i,v)
                        q.append(r)
        if augment is None:
            S=sorted(parents)
            kept={r:assigned[r] for r in owners if r not in parents}
            D=len(rows)-len(assigned)
            ks=basis_of(chain.from_iterable(rows[r] for r in S))
            if len(ks.vectors)!=len(S)-D:raise ValueError('bad deficiency certificate')
            # Any solution on S extends with a 1 for every selected outside difference.
            for r,v in kept.items():
                if v not in rows[r] or not ks.add(v):raise ValueError('invalid quotient certificate')
            return S,kept,D
        r,v=augment
        while True:
            assigned[r]=v
            if parents[r] is None:break
            r,v=parents[r]


def physical_point(vectors,values):
    """Find one source assignment with prescribed evaluations of independent forms."""
    independent=Basis()
    for v in vectors:
        if not independent.add(v):raise ValueError('constraints not independent')
    x=0
    for lead,(row,mask) in sorted(independent.pivots.items()):
        if ((row&x).bit_count() ^ (mask&values).bit_count())&1:
            x|=1<<lead
    return x


def kernel_solve(rows,rank_cap):
    S,other,D=deficiency_kernel(rows)
    ks=basis_of(chain.from_iterable(rows[r] for r in S))
    k=len(ks.vectors)
    full_rank=len(basis_of(chain.from_iterable(rows)).vectors)
    result=dict(rows=len(rows),difference_rank=full_rank,maximum_transversal=len(rows)-D,
                kernel_rows=len(S),kernel_rank=k,deficiency=D,
                kernel_ids=S, outside_representatives={r:hex(v) for r,v in other.items()})
    if k>rank_cap:return dict(status='DEFER',**result)
    # The third choice is the XOR of the first two on this family. Check it too
    # to support degenerate synthetic examples with zero or repeated differences.
    constraints=[[ks.reduce(v)[1] for v in rows[r]] for r in S]
    for values in range(1<<k):
        if all(any((m&values).bit_count()%2 for m in options) for options in constraints):
            ext=values | (((1<<len(other))-1)<<k)
            x=physical_point(ks.vectors+list(other.values()),ext)
            if not all(any((v&x).bit_count()%2 for v in opts) for opts in rows):raise ValueError('bad extension')
            return dict(status='YES',source=x,**result)
    return dict(status='NO',**result)


def differences(forms, triples):
    return [tuple(forms[i]^forms[j] for i,j in combinations(row,2)) for row in triples]


def self_test():
    rng=random.Random(1621884)
    totals=Counter()
    for t in range(300):
        n=rng.randint(1,8)
        m=rng.randint(0,9)
        rows=[]
        for _ in range(m):
            a,b,c=[rng.randrange(1<<n) for _ in range(3)]
            rows.append((a^b,a^c,b^c))
        cert=kernel_solve(rows,8)
        exact=any(all(any((v&x).bit_count()%2 for v in options) for options in rows) for x in range(1<<n))
        assert exact==(cert['status']=='YES')
        best=max(len(S)-len(basis_of(v for r in S for v in rows[r]).vectors)
                 for k in range(m+1) for S in combinations(range(m),k))
        assert cert['deficiency']==best
        totals[cert['status']]+=1
        totals['shrunk']+=cert['kernel_rank']<cert['difference_rank']
    return dict(totals)


def evaluate_decks(directory,cap):
    by_id={}
    for p in sorted(directory.glob('*.json')):
        weights=[int(x,16) for x in json.loads(p.read_text())['weights_hex']]
        try:parsed=study.recognize(weights)
        except study.Unsupported:continue
        groups=parsed[4]
        preimage_basis=study.image_basis(groups)
        if len(preimage_basis)==len(groups):continue
        forms=[sum(1<<j for j in g) for g in groups]
        cert=kernel_solve(differences(forms,parsed[5]),cap)
        if cert['status']=='YES':
            x=cert.pop('source')
            colors={i:(v&x).bit_count()%2 for i,v in enumerate(forms)}
            selected=contract.lift(parsed,preimage_basis,colors)
            check_yes(weights,selected)
            cert['selected']=selected
        by_id[p.stem]=cert
    return by_id


def study_roster(out,cap):
    tests=self_test()
    by_id=evaluate_decks(ROOT/'data/inputs',cap)
    challenge=evaluate_decks(ROOT/'data/challenge/inputs',cap)
    statuses=Counter(c['status'] for c in by_id.values())
    data=dict(mode='post-hoc, untimed diagnostic',rank_cap=cap,synthetic_checks=tests,
              input_count=len(by_id),statuses=dict(statuses),
              rank_reduced=sum(c['kernel_rank']<c['difference_rank'] for c in by_id.values()),
              empty_kernels=sum(c['kernel_rank']==0 and c['kernel_rows']==0 for c in by_id.values()),cases=by_id, supplemental_cases=challenge)
    out.write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n')
    print({k:v for k,v in data.items() if k not in ('cases','supplemental_cases')})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'results/matroid.json')
    parser.add_argument('--rank-cap',type=int,default=15)
    args=parser.parse_args()
    study_roster(args.out,args.rank_cap)
