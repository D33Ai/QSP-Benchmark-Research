"""Recheck the whole ledger and derive image-sensitive decision evidence from raw integers.

A projector supplies hints. The frozen independent checker derives linear expressions by
XORing actual quartet rows. A separate bit-parallel truth table tests the attainable
group assignments; row-difference components and checked contractions work on larger NO.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import argparse
import json
from functools import lru_cache
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'frozen'))
from proofcheck import decode_projection, replay_step
from vendor import checker
from vendor.frozen import study
import contract

LIMIT = 18


def read(p):
    return json.loads(p.read_text())


def write(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,separators=(',',':'),sort_keys=True)+'\n')


def require(ok,message):
    if not ok:
        raise ValueError(message)


def bits(mask):
    while mask:
        v = mask & -mask
        yield v.bit_length()-1
        mask ^= v


def row_image(forms):
    """Give each independent physical column a coordinate; span all attainable outputs."""
    cols=defaultdict(int)
    for i,form in enumerate(forms):
        for j in bits(form):
            cols[j] |= 1<<i
    pivots={}
    for col in cols.values():
        residual=col
        while residual:
            j=residual.bit_length()-1
            if j not in pivots:
                pivots[j]=residual
                break
            residual ^= pivots[j]
    return list(pivots.values())


def tables(columns, length):
    """One Python integer per output bit; one bit position per choice of basis coefficients."""
    rank=len(columns)
    require(rank<=LIMIT,'truth table above cap')
    size=1<<rank
    full=(1<<size)-1
    signals=[0]*length
    for j,col in enumerate(columns):
        # Sequence of 2^j zeroes then 2^j ones; geometric series across the whole truth table.
        step=1<<j
        block=(1<<step)-1
        vals=((full//((1<<(2*step))-1))*block)<<step
        for i in bits(col):
            signals[i] ^= vals
    return signals,full


def mixed_table(rows,columns,n):
    signals,valid=tables(columns,n)
    for a,b,c in rows:
        valid &= (signals[a]^signals[b]) | (signals[a]^signals[c])
    return valid.bit_count()


def difference_components(rows,forms):
    pairs=[(forms[a]^forms[b],forms[a]^forms[c]) for a,b,c in rows]
    parent=list(range(len(pairs)))
    def find(v):
        while parent[v]!=v:
            parent[v]=parent[parent[v]]
            v=parent[v]
        return v
    seen={}
    for i,(x,y) in enumerate(pairs):
        for j in bits(x|y):
            if j in seen: parent[find(i)]=find(seen[j])
            else:seen[j]=i
    blocks=defaultdict(list)
    for i in range(len(pairs)):blocks[find(i)].append(i)
    return pairs,sorted(blocks.values(),key=lambda ix:(len(ix),ix))


def difference_count(pairs,ix):
    forms=[x for i in ix for x in pairs[i]]
    image=row_image(forms)
    if len(image)>LIMIT:return None
    signals,valid=tables(image,len(forms))
    for j in range(0,len(forms),2):
        valid &= signals[j] | signals[j+1]
    return valid.bit_count()


def raw_triangle(a,b):
    """If differences (a,b) are two overlapping source pairs, recover the base NAE row."""
    if a.bit_count()==b.bit_count()==2 and (a&b).bit_count()==1:
        return tuple(bits(a|b))
    return None


def peel_component(pairs,ix):
    graph={i:raw_triangle(*pairs[i]) for i in ix}
    if any(row is None for row in graph.values()):return None
    steps=[]
    while True:
        match=contract.next_motif(graph)
        if not match:break
        ids,ports,_=match
        step={'rows':ids,'ports':ports}
        graph=replay_step(graph,step)
        steps.append(step)
    sites=sorted({v for row in graph.values() for v in row})
    if len(sites)>LIMIT:return None
    local={v:i for i,v in enumerate(sites)}
    rem=[tuple(local[v] for v in row) for row in graph.values()]
    val=mixed_table(rem,[1<<v for v in range(len(sites))],len(sites))
    return steps,val


def relaxed_witness(rows,n):
    """Unconstrained color search with unit propagation. A returned assignment checks in linear time."""
    degrees=Counter(v for e in rows for v in e)
    order=sorted(degrees,key=lambda j:(-degrees[j],j))
    stack=[{}]
    count=0
    while stack and count<5000:
        fixed=stack.pop()
        count+=1
        conflict=False
        while True:
            changed=False
            for edge in rows:
                colors={fixed[v] for v in edge if v in fixed}
                if len(colors)==2:continue
                open_=[v for v in edge if v not in fixed]
                if not open_:
                    conflict=True
                    break
                if len(open_)==1:
                    fixed[open_[0]]=1-next(iter(colors))
                    changed=True
            if conflict or not changed:break
        if conflict:continue
        u=next((v for v in order if v not in fixed),None)
        if u is None:
            return [fixed[i] for i in range(n)]
        stack.extend((fixed|{u:1},fixed|{u:0}))
    return None


def project(w):
    parsed=study.recognize(w)
    return contract.projection(parsed)


def decode(w,hints):
    lines,terms=decode_projection(w,hints)
    rows=[lines[i] for i in range(len(lines))]
    forms=[0]*len(terms)
    for items,i in terms.items():forms[i]=sum(1<<j for j in items)
    return rows,forms


def checked_free(rows,colors,n):
    require(len(colors)==n and all(type(b) is int and b in (0,1) for b in colors),'nonbinary relaxed colors')
    require(all(len({colors[v] for v in edge})==2 for edge in rows),'bad free witness')


@lru_cache(maxsize=1)
def archived_negative_records():
    """Archived, input-hashed certificates shipped directly in the public release."""
    return read(ROOT/'evidence/archived_no_records.json')


def check_archive_no(key,w,h):
    e=archived_negative_records()[key]
    require(e['truth']=='NO' and e['input_sha256']==h,'archive input hash mismatch')
    if e.get('mode') in ('raw','odd_digit','projection'):
        checker.check_no(w,e)
    elif e.get('kind')=='motif' or e.get('mode')=='contract_refutation':
        from proofcheck import check
        check(w,dict(status='NO',certificate=e['certificate'],residual=e['residual']))
    elif e.get('kind')=='component':
        rows,_=decode(w,e['projection'])
        sites=e['sites']
        graph=[tuple(sites.index(v) for v in row) for row in rows if set(row)<=set(sites)]
        require(len(set(sites))==len(sites) and mixed_table(graph,[1<<i for i in range(len(sites))],len(sites))==0,'invalid archive core refutation')
    else:raise ValueError('unsupported archive proof format')


def analyze_case(w,attempts,existing=None,key=None,digest=None):
    if existing is None:
        e={}
        try:e['projection']=project(w)
        except study.Unsupported:pass
    else:e=existing.copy()
    whole_count=None
    n,r=None,None
    if 'projection' in e:
        rows,forms=decode(w,e['projection'])
        n=len(forms);columns=row_image(forms);r=len(columns)
        if r<=LIMIT:whole_count=mixed_table(rows,columns,n)
        free_count=mixed_table(rows,[1<<i for i in range(n)],n) if n<=LIMIT else None
    else:rows=forms=None;free_count=None
    if existing is None:
        yes=next((x for x in attempts if x['status']=='YES'),None)
        if yes:
            checker.check_yes(w,yes['selected'])
            e.update(truth='YES',kind='integer_sum',selected=yes['selected'])
        elif whole_count==0:
            e.update(truth='NO',kind='exhaustive_image')
        elif rows is not None:
            pairs,blocks=difference_components(rows,forms)
            for ix in blocks:
                count=difference_count(pairs,ix)
                if count==0:
                    e.update(truth='NO',kind='difference_component',row_ids=ix)
                    break
                if count is None:
                    peel=peel_component(pairs,ix)
                    if peel is not None and peel[1]==0:
                        e.update(truth='NO',kind='cancelled_triangles',row_ids=ix,steps=peel[0])
                        break
        if 'truth' not in e:
            odd=next((d for d,js in checker.rows_from_weights(w).items() if len(js)%2),None)
            if odd is not None:
                e.update(truth='NO',kind='raw_proof',proof={'mode':'odd_digit','digit':odd})
        if 'truth' not in e:
            for trial in attempts:
                if trial['status']!='NO':continue
                if 'proof' in trial:
                    e.update(truth='NO',kind='raw_proof',proof=trial['proof']);break
                if 'certificate' in trial:
                    if 'tree' in trial['certificate']:
                        e.update(truth='NO',kind='affine_proof',certificate=trial['certificate'])
                    else:e.update(truth='NO',kind='frozen_motif',certificate=trial['certificate'],residual=trial['residual'])
                    break
        if 'truth' not in e and key in archived_negative_records():
            e.update(truth='NO',kind='archived_refutation')
        require('truth' in e,'missing independent proof for '+str(key))
        if rows is not None:
            if e['truth']=='YES':
                picked=sum(1<<j for j in e['selected'])
                wfree=[(m&picked).bit_count()%2 for m in forms]
            else:wfree=relaxed_witness(rows,n)
            if wfree is not None:e['free_colors']=wfree
    t=e['truth']
    if t=='YES':
        checker.check_yes(w,e['selected'])
        require(whole_count!=0,'YES with empty image restriction')
    elif e['kind']=='exhaustive_image':
        require(whole_count==0,'false image refutation')
    elif e['kind']=='difference_component':
        pairs,_=difference_components(rows,forms)
        require(difference_count(pairs,e['row_ids'])==0,'colorable image component')
    elif e['kind']=='cancelled_triangles':
        pairs,_=difference_components(rows,forms)
        graph={i:raw_triangle(*pairs[i]) for i in e['row_ids']}
        require(all(v is not None for v in graph.values()),'invalid cancelled triple')
        for s in e['steps']:graph=replay_step(graph,s)
        sites=sorted({v for edge in graph.values() for v in edge})
        index={v:i for i,v in enumerate(sites)}
        rem=[tuple(index[v] for v in edge) for edge in graph.values()]
        require(mixed_table(rem,[1<<j for j in range(len(sites))],len(sites))==0,'colorable reduced component')
    elif e['kind']=='archived_refutation':
        check_archive_no(key,w,digest)
    elif e['kind']=='raw_proof':checker.check_no(w,e['proof'])
    elif e['kind']=='frozen_motif':
        from proofcheck import check
        check(w,dict(status=t,certificate=e['certificate'],residual=e['residual']))
    elif e['kind']=='affine_proof':
        from rank_check import verify_no
        verify_no(w,e['certificate'])
    else:raise ValueError('unknown truth mode')
    require(t in ('YES','NO'),'missing validated truth')
    if 'free_colors' in e:
        checked_free(rows,e['free_colors'],n)
        free='YES'
    elif free_count==0:free='NO'
    else:free='UNDETERMINED'
    if whole_count is not None:require(bool(whole_count)==(t=='YES'),'truth mismatch against attainable colors')
    return e,{'truth':t,'mode':e['kind'],'groups':n,'rank':r,'relaxation':free,
              'attainable_colorings':whole_count,'free_colorings':free_count}


def supplemental(mode,results,evidence):
    """Post-pilot codimension-one controls, kept outside the timed roster."""
    from bench import solve
    folder=ROOT/'data/challenge'
    report={}
    out=evidence/'supplement'
    for item in read(folder/'catalog.json'):
        key=item['id']
        path=folder/'inputs'/(key+'.json')
        w=[int(v,16) for v in read(path)['weights_hex']]
        h=sha256(path.read_bytes()).hexdigest()
        ep=out/(key+'.json')
        if mode=='build':
            trials=[dict(arm=a,**solve(a,w)) for a in ('previous','candidate','sat','rank')]
            e,d=analyze_case(w,trials,key=key,digest=h)
            write(ep,dict(sha256=h,evidence=e,trials=trials))
        else:
            packed=read(ep)
            require(h==packed['sha256'],'supplement hash mismatch')
            trials=packed['trials']
            e,d=analyze_case(w,trials,existing=packed['evidence'],key=key,digest=h)
        require({x['arm'] for x in trials}=={'previous','candidate','sat','rank'} and len(trials)==4,'supplement methods')
        for t in trials:
            require(t['status']==e['truth'],'supplement verdict mismatch')
            if t['status']=='YES':checker.check_yes(w,t['selected'])
            if 'gauge_certificate' in t:
                import gauge
                gauge.verify_no(w,t)
            if 'certificate' in t and 'tree' in t['certificate']:
                from rank_check import verify_no
                verify_no(w,t['certificate'])
        report[key]=d
    timed_path=results/'challenge/runs.jsonl'
    timed=[json.loads(line) for line in timed_path.read_text().splitlines()]
    expected=Counter(product(report,('previous','candidate','sat','rank'),range(3)))
    require(expected==Counter((r['id'],r['arm'],r['repeat']) for r in timed),'incomplete supplement timing observations')
    tally=Counter()
    for r in timed:
        key=r['id']
        p=folder/'inputs'/(key+'.json');w=[int(v,16) for v in read(p)['weights_hex']]
        require(r['sha256']==sha256(p.read_bytes()).hexdigest(),'supplement timing input digest')
        if r['status'] in ('YES','NO'):
            require(r['status']==report[key]['truth'] and 0<=r['ns']<=10**9,'incorrect or over-budget supplement decision')
            tally[r['status']]+=1
        else:require(r['status'] in ('TIMEOUT','DEFER','UNKNOWN'),'unexpected supplement timing status')
        if r['status']=='YES':checker.check_yes(w,r['selected'])
        if 'gauge_certificate' in r:
            import gauge
            gauge.verify_no(w,r);tally['gauge_proofs']+=1
        if 'certificate' in r:
            if 'tree' in r['certificate']:
                from rank_check import verify_no
                verify_no(w,r['certificate']);tally['affine_proofs']+=1
            else:
                from proofcheck import check
                check(w,r);tally['contraction_proofs']+=1
        if 'proof' in r:checker.check_no(w,r['proof']);tally['raw_proofs']+=1
    timed_report={'trials':len(timed),'checks':dict(tally)}
    if mode=='build':write(results/'challenge/audit.json',timed_report)
    else:require(timed_report==read(results/'challenge/audit.json'),'supplement timing audit mismatch')
    if mode=='build':write(results/'supplement_audit.json',report)
    else:require(report==read(results/'supplement_audit.json'),'supplement derivation changed')
    print(json.dumps(report,indent=2))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['build','verify'])
    p.add_argument('--inputs',type=Path,default=ROOT/'data/inputs')
    p.add_argument('--results',type=Path,default=ROOT/'results')
    p.add_argument('--evidence',type=Path,default=ROOT/'evidence')
    p.add_argument('--supplement',action='store_true')
    a=p.parse_args()
    if a.supplement:return supplemental(a.mode,a.results,a.evidence)
    cases={f.stem:f for f in a.inputs.glob('*.json')}
    ledger=[json.loads(line) for line in (a.results/'runs.jsonl').read_text().splitlines()]
    expected=Counter(product(cases,('previous','candidate','sat','rank'),range(3)))
    require(expected==Counter((r['id'],r['arm'],r['repeat']) for r in ledger),'incomplete/duplicate ledger')
    fresh={x['id']:x for x in read(ROOT/'data/catalog_new.json')} if (ROOT/'data/catalog_new.json').exists() else {}
    bykey=defaultdict(list)
    for r in ledger:bykey[r['id']].append(r)
    tally=Counter(); details={}
    for key,path in sorted(cases.items()):
        w=[int(v,16) for v in read(path)['weights_hex']]
        h=sha256(path.read_bytes()).hexdigest()
        trials=bykey[key];ep=a.evidence/(key+'.json')
        previous=read(ep) if a.mode=='verify' else None
        if previous is not None:require(previous['sha256']==h,'evidence input mismatch')
        e,details[key]=analyze_case(w,trials,previous,key,h)
        e['sha256']=h
        if a.mode=='build':write(ep,e)
        if key in fresh:
            item=fresh[key]
            require(item['sha256']==h and item['truth']==e['truth'],'constructor claim disagrees with independent evidence')
            require((item['rank'],item['groups'])==(details[key]['rank'],details[key]['groups']),'constructor rank or dimension disagrees')
            if item['free_truth'] is not None:
                require(item['free_truth']==details[key]['relaxation'],'constructor free coloring verdict disagrees')
        for r in trials:
            require(r['sha256']==h,'ledger input mismatch')
            status=r['status']
            if status in ('YES','NO'):
                require(status==e['truth'] and 0<=r['ns']<=10**9,'incorrect or over-budget decision')
                if status=='YES':
                    checker.check_yes(w,r['selected']);tally['integer_witnesses']+=1
                else:
                    tally['NO_decisions']+=1
                    if 'gauge_certificate' in r:
                        import gauge
                        gauge.verify_no(w,r);tally['gauge_proofs']+=1
                    if 'proof' in r:checker.check_no(w,r['proof']);tally['raw_proofs']+=1
                    if 'certificate' in r:
                        if 'tree' in r['certificate']:
                            from rank_check import verify_no
                            verify_no(w,r['certificate']);tally['affine_proofs']+=1
                        else:
                            from proofcheck import check
                            check(w,r);tally['contraction_NO_proofs']+=1
                if status=='YES' and 'certificate' in r and 'steps' in r['certificate'] and 'tree' not in r['certificate'] and 'residual' in r and r.get('path')=='contract':
                    from proofcheck import check
                    check(w,r);tally['contraction_YES_proofs']+=1
            else:
                require(status in ('TIMEOUT','DEFER','FULL_RANK','DEPENDENT','UNSUPPORTED','LARGE','UNKNOWN'),f'unexpected status {status}')
                tally[status]+=1
    negative=[k for k,v in details.items() if v['truth']=='NO' and v['relaxation']=='YES']
    report=dict(inputs=len(cases),trials=len(ledger),checks=dict(tally),free_yes_raw_no=negative,
                truth=dict(Counter(x['truth'] for x in details.values())),details=details)
    dest=a.results/'audit.json'
    if a.mode=='build':write(dest,report)
    else:require(read(dest)==report,'stored audit mismatch')
    print(json.dumps({k:v for k,v in report.items() if k!='details'},indent=2))

if __name__=='__main__':main()
