"""Exact bounded search over the attainable parity image of a recognized integer deck."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'frozen'))
import contract
from vendor.checker import check_yes
from vendor.frozen import study

from rank_check import verify_no


def checks_for(groups):
    """A relation for each dependent row of the group-by-source matrix."""
    pivots = {}
    relations = []
    for i, group in enumerate(groups):
        sources = sum(1 << j for j in group)
        relation = 1 << i
        while sources:
            pivot = sources.bit_length() - 1
            if pivot not in pivots:
                pivots[pivot] = sources, relation
                break
            old_sources, old_relation = pivots[pivot]
            sources ^= old_sources
            relation ^= old_relation
        else:
            relations.append(relation)
    return relations


def safe_contract(lines, checks):
    touched = 0
    for mask in checks:
        touched |= mask
    steps, undo = [], []
    while True:
        found = contract.next_motif(lines)
        if found is None:
            break
        rows, ports, interior = found
        if any(touched & (1 << p) for p in ports + interior):
            break
        removed, boundary = set(rows), set(ports)
        keep = min(ports)
        lines = {i: tuple(keep if v in boundary else v for v in edge)
                 for i, edge in lines.items() if i not in removed}
        steps.append({'rows': rows, 'ports': ports})
        undo.append((ports, interior))
    return lines, steps, undo


def components(lines, checks):
    """Each component is closed under both the triple constraints and image equations."""
    points = {v for edge in lines.values() for v in edge}
    leader = {v:v for v in points}
    def root(v):
        while leader[v] != v:
            leader[v] = leader[leader[v]]
            v = leader[v]
        return v
    def join(vertices):
        first = root(vertices[0])
        for v in vertices[1:]:
            leader[root(v)] = first
    for edge in lines.values():
        join(edge)
    for relation in checks:
        active = relation
        support = []
        while active:
            bit = active & -active
            support.append(bit.bit_length()-1)
            active ^= bit
        join(support)
    parts = {}
    for i, edge in lines.items():
        part = parts.setdefault(root(edge[0]), ({}, []))
        part[0][i] = edge
    for mask in checks:
        parts[root(mask.bit_length()-1)][1].append(mask)
    return sorted(parts.values(), key=lambda p:(len(p[0]), min(p[0])))


class EquationSpace:
    """Triangular GF(2) equations, one highest pivot per row."""
    def __init__(self, rows=None):
        self.rows = {} if rows is None else rows

    def residual(self, mask, rhs):
        while mask:
            row = self.rows.get(mask.bit_length() - 1)
            if row is None:
                break
            mask ^= row[0]
            rhs ^= row[1]
        return mask, rhs

    def impose(self, equations):
        sub = EquationSpace(self.rows.copy())
        for mask, rhs in equations:
            mask, rhs = sub.residual(mask, rhs)
            if mask:
                sub.rows[mask.bit_length()-1] = mask, rhs
            elif rhs:
                return None
        return sub

    def representative(self):
        bits = 0
        for pivot in sorted(self.rows):
            mask, rhs = self.rows[pivot]
            if ((mask & bits).bit_count() & 1) != rhs:
                bits |= 1 << pivot
        return bits


class BudgetExhausted(Exception):
    pass


def search_component(lines, checks, counters, node_cap):
    space = EquationSpace().impose((mask,0) for mask in checks)
    rows = []
    for i, (a,b,c) in lines.items():
        ab, ac = (1 << a) ^ (1 << b), (1 << a) ^ (1 << c)
        rows.append((i, ab, ac))

    def visit(space, depth):
        if counters['nodes'] >= node_cap or depth >= 192:
            raise BudgetExhausted
        counters['nodes'] += 1
        counters['max_depth'] = max(counters['max_depth'], depth)
        bits = space.representative()
        # Split at a row violated by this attainable representative. A valid
        # witness needs no additional decisions once all rows are mixed.
        best = None
        for i, ab, ac in rows:
            if (ab & bits).bit_count() & 1 or (ac & bits).bit_count() & 1:
                continue
            fixed_ab = space.residual(ab, 0)[0] == 0
            fixed_ac = space.residual(ac, 0)[0] == 0
            if fixed_ab and fixed_ac:
                return None, i
            priority = int(fixed_ab) + int(fixed_ac)
            if best is None or priority > best[0]:
                best = priority, i, ab, ac
        if best is None:
            return bits, None
        _, i, ab, ac = best
        proofs = []
        for alternative in (((ab, 1),), ((ab, 0), (ac, 1))):
            restricted = space.impose(alternative)
            if restricted is None:
                proofs.append(None)
                continue
            solution, proof = visit(restricted, depth+1)
            if solution is not None:
                return solution, None
            proofs.append(proof)
        return None, [i, *proofs]

    return visit(space, 0)


def solve_parsed(weights, parsed, node_cap=4096):
    groups, input_rows = parsed[4:6]
    checks = checks_for(groups)
    log = dict(groups=len(groups), rank=len(groups)-len(checks), deficit=len(checks))
    if not checks:
        return dict(status='FULL_RANK', **log)
    lines, steps, undo = safe_contract(dict(enumerate(input_rows)), checks)
    parts = components(lines, checks)
    log.update(components=len(parts), contractions=len(steps), nodes=0, max_depth=0)
    colors = {}
    for block, relations in parts:
        try:
            bits, tree = search_component(block, relations, log, node_cap)
        except BudgetExhausted:
            return dict(status='DEFER', reason='node_or_depth_budget', **log)
        if bits is None:
            proof = dict(projection=contract.projection(parsed), steps=steps, tree=tree)
            verify_no(weights, proof)
            return dict(status='NO', certificate=proof, **log)
        colors.update({v:(bits >> v)&1 for edge in block.values() for v in edge})
    for ports, interior in reversed(undo):
        color = colors[min(ports)]
        colors.update((v,color) for v in ports)
        colors.update((v,1-color) for v in interior)
    selected = contract.lift(parsed, study.image_basis(groups), colors)
    check_yes(weights, selected)
    return dict(status='YES', selected=selected, **log)


def solve(weights, node_cap=4096):
    try:
        parsed = study.recognize(weights)
    except study.Unsupported:
        return {'status':'UNSUPPORTED'}
    return solve_parsed(weights, parsed, node_cap)
