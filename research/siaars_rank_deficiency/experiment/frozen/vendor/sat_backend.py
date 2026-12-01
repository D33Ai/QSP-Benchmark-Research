"""Generic Boolean CNF over indexed items. No structural or generator imports."""
import ctypes
from ctypes.util import find_library
from itertools import combinations
import re


def solve(weights):
    rows = {}
    for j, w in enumerate(weights):
        digits = format(w, 'o')[::-1]
        if w <= 0 or set(digits) - {'0', '1'} or digits.count('1') > 3:
            raise ValueError('outside sparse integer promise')
        for d, digit in enumerate(digits):
            if digit == '1':
                rows.setdefault(d, []).append('x' + str(j))
    if not rows or any(len(row) > 4 for row in rows.values()):
        raise ValueError('outside sparse integer promise')
    script = ['(set-option :produce-models true)', '(set-logic QF_UF)']
    variables = [f'x{i}' for i in range(len(weights))]
    script += [f'(declare-const {v} Bool)' for v in variables]
    clauses = 0
    for row in rows.values():
        if len(row) % 2:
            script.append('(assert false)')
            clauses += 1
            continue
        for group in combinations(row, len(row)//2 + 1):
            script += ['(assert (or ' + ' '.join(group) + '))',
                       '(assert (or ' + ' '.join(f'(not {v})' for v in group) + '))']
            clauses += 2
    script.append('(check-sat-using sat)')
    lib = ctypes.CDLL(find_library('z3') or 'libz3.so.4')
    ptr = ctypes.c_void_p
    def bind(name, result, *args):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = result, args
        return fn
    config = bind('Z3_mk_config', ptr)()
    ctx = bind('Z3_mk_context', ptr, ptr)(config)
    evaluate = bind('Z3_eval_smtlib2_string', ctypes.c_char_p, ptr, ctypes.c_char_p)
    try:
        ans = evaluate(ctx, '\n'.join(script).encode()).decode().strip()
        if ans == 'unsat':
            return dict(status='NO', clauses=clauses)
        if ans == 'unknown':
            return dict(status='UNKNOWN', clauses=clauses)
        if ans != 'sat':
            raise RuntimeError(ans[:200])
        model = evaluate(ctx, ('(get-value ('+' '.join(variables)+'))').encode()).decode()
        assignments = dict(re.findall(r'\((x\d+) (true|false)\)', model))
        if set(assignments) != set(variables):
            raise RuntimeError('incomplete SAT model')
        return dict(status='YES', selected=[i for i,v in enumerate(variables) if assignments[v]=='true'],
                    clauses=clauses)
    finally:
        bind('Z3_del_context', None, ptr)(ctx)
        bind('Z3_del_config', None, ptr)(config)
