"""Small independent evidence verifier; imports neither generators nor any solver.
Input = indexed numeric deck + integer subset or UNSAT derivation and branch tree.
"""
from collections import defaultdict


def insist(ok, message):
    if not ok:
        raise ValueError(message)


def rows_from_weights(weights):
    at = defaultdict(list)
    insist(len(weights)>0, 'empty deck')
    for j, w in enumerate(weights):
        insist(type(w) is int and w > 0 and w.bit_count() <= 3, 'invalid weight')
        while w:
            low = w & -w
            position = low.bit_length()-1
            insist(position % 3 == 0, 'non-octal digit position')
            at[position//3].append(j)
            w ^= low
    insist(all(len(js)<=4 for js in at.values()), 'frequency above four')
    return dict(at)


def check_yes(weights, indices):
    insist(isinstance(indices,list) and all(type(i) is int and 0<=i<len(weights) for i in indices),
           'bad index')
    insist(len(set(indices))==len(indices), 'repeated index')
    insist(2*sum(weights[i] for i in indices)==sum(weights), 'unequal exact integer sums')


def constraints(weights, evidence):
    rows = rows_from_weights(weights)
    mode = evidence['mode']
    if mode == 'raw':
        return [(row, (len(row)+1)//2, len(row)//2) for row in rows.values()]
    insist(mode == 'projection' and all(len(row)%2==0 for row in rows.values()), 'invalid projection')
    forms, required = {}, []
    for line in evidence['lines']:
        quartet = rows[line['core']]
        ports = [entry[0] for entry in line['ports']]
        insist(len(quartet)==4 and len(ports)==len(set(ports))==3 and set(ports)<=set(quartet),
               'expected three different ports in a real quartet')
        clause = []
        for j, source_rows in line['ports']:
            # XOR of necessary parity equations gives j = XOR(expression) + offset mod 2.
            expr, offset = {j}, 0
            for r in source_rows:
                expr.symmetric_difference_update(rows[r])
                offset ^= (len(rows[r])//2) % 2
            term = (tuple(sorted(expr)),offset)
            clause.append(forms.setdefault(term,len(forms)))
        required.append((clause,1,2))
    return required


def check_tree(system, tree, fixed):
    # A row whose upper/lower sums already miss its interval is a closed leaf.
    assignment = fixed.copy()
    while True:
        added = False
        for row, lo, hi in system:
            values = [assignment.get(i) for i in row]
            ones = values.count(1)
            free = values.count(None)
            if lo > hi or ones > hi or ones + free < lo:
                insist(tree is None, 'unexpected descendants below a contradiction')
                return
            if free and (ones == hi or ones + free == lo):
                value = int(ones+free == lo)
                for i in row:
                    if i not in assignment:
                        assignment[i] = value
                        added = True
        if not added:
            break
    insist(isinstance(tree,list) and len(tree)==3, 'open leaf in proposed refutation')
    j, low, high = tree
    insist(type(j) is int and j not in assignment and any(j in row for row,_,_ in system),
           'invalid split variable')
    for bit, subtree in enumerate((low, high)):
        check_tree(system,subtree,assignment | {j:bit})


def check_no(weights, evidence):
    if evidence['mode']=='odd_digit':
        row = rows_from_weights(weights)[evidence['digit']]
        insist(len(row)%2==1,'digit has even frequency')
        return
    check_tree(constraints(weights,evidence),evidence['tree'],{})
