"""SIAARS sparse integer research release. Accepts indexed weights_hex JSON."""
import argparse
import json
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('--method',default='candidate',choices=('candidate','previous','sat','rank','gauge','count'))
    args=p.parse_args()
    try:
        v=json.loads(args.input.read_text())['weights_hex']
        if not isinstance(v,list) or not all(isinstance(x,str) for x in v):
            raise ValueError('weights_hex must be a list of hexadecimal strings')
        weights=[int(x,16) for x in v]
        from frozen.vendor.checker import rows_from_weights
        rows_from_weights(weights)
    except (KeyError,TypeError,OSError,ValueError) as e:
        print(json.dumps(dict(status='INVALID_INPUT',reason=str(e))))
        return 2
    if args.method=='count':
        from character_count import solve
        result=solve(weights)
    elif args.method=='gauge':
        from gauge import solve
        result=solve(weights)
    else:
        import bench
        result=bench.solve(args.method,weights)
    print(json.dumps(result,indent=2))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
