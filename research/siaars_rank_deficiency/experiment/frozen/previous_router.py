"""Bound a cheap raw-row search before the existing certified-contraction/SAT route."""
from collections import Counter
from time import perf_counter_ns


def solve(weights,prior):
    from vendor.checker import rows_from_weights,check_no,check_yes
    if len(weights)<=80:
        rows=rows_from_weights(weights)
        for r,js in rows.items():
            if len(js)%2:
                cert=dict(mode='odd_digit',digit=r)
                check_no(weights,cert)
                return dict(status='NO',path='odd_digit',proof=cert)
        target=[(tuple(js),len(js)//2) for js in rows.values()]
        visits=0
        def branch(known):
            nonlocal visits
            visits+=1
            if visits>96:return 'DEFER',None
            known=known.copy()
            while True:
                old=len(known);choice=None;best_tightness=10
                for row,k in target:
                    ones=sum(known.get(j,0) for j in row)
                    free=[j for j in row if j not in known]
                    need=k-ones
                    if need<0 or need>len(free):return 'NO',None
                    if need==0 or need==len(free):
                        known.update((j,int(need>0)) for j in free)
                    elif len(free)<best_tightness:
                        choice=free[0];best_tightness=len(free)
                if len(known)==old:break
            if choice is None:return 'YES',[j for j,b in known.items() if b]
            halves=[]
            for b in (0,1):
                status,e=branch(known|{choice:b})
                if status!='NO':return status,e
                halves.append(e)
            return 'NO',[choice,*halves]
        status,e=branch({})
        if status=='YES':
            check_yes(weights,e);return dict(status=status,path='row_search',selected=e,visits=visits)
        if status=='NO':
            cert=dict(mode='raw',tree=e)
            check_no(weights,cert);return dict(status=status,path='row_search',proof=cert,visits=visits)
    return prior('hybrid',weights)
