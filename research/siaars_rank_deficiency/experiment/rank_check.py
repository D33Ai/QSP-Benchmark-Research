"""NO-certificate replay via raw source-bit equations, independent of solver search."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'frozen'))
from proofcheck import decode_projection, replay_step


def verify_no(weights, certificate):
    lines, terms = decode_projection(weights, certificate['projection'])
    for step in certificate['steps']:
        lines = replay_step(lines, step)
    # A group bit is the XOR of a raw, independently decoded set of item bits.
    forms = {identifier: set(items) for items, identifier in terms.items()}

    def reduce_system(pivots, equations):
        new = pivots.copy()
        for left, rhs in equations:
            row = set(left)
            while row:
                k = min(row)
                if k not in new:
                    new[k] = frozenset(row), rhs
                    break
                fixed, b = new[k]
                row.symmetric_difference_update(fixed)
                rhs ^= b
            else:
                if rhs == 1:
                    return None
        return new

    def visit(pivots, node):
        if pivots is None:
            if node is not None:
                raise ValueError('expected an inconsistency leaf')
            return
        leaf = type(node) is int
        if leaf:
            r = node
        elif isinstance(node,list) and len(node)==3 and type(node[0]) is int:
            r = node[0]
        else:
            raise ValueError('consistent affine branch is missing a refutation')
        if r not in lines:
            raise ValueError('unknown constraint in affine split')
        a,b,c = lines[r]
        ab, ac = forms[a] ^ forms[b], forms[a] ^ forms[c]
        left = reduce_system(pivots, [(ab, 1)])
        right = reduce_system(pivots, [(ab, 0), (ac, 1)])
        if leaf:
            if left is not None or right is not None:
                raise ValueError('claimed forced monochrome row still has an admissible split')
        else:
            visit(left, node[1])
            visit(right, node[2])

    visit({}, certificate['tree'])
    return True
