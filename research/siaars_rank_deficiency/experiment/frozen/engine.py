"""Bounded even-cycle witness search, with exact SIAARS baseline and fallback."""
from collections import Counter, defaultdict, deque
from itertools import product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'frozen'))
import contract
import previous_router
from vendor import checker, sat_backend
from vendor.frozen import study


def match(rows):
    """Injectively assign every row to one of its labels by augmenting paths."""
    point_owner = {}
    row_owner = {}
    for root in range(len(rows)):
        queue = deque([root])
        reached = {root}
        parent = {}
        while queue:
            row = queue.popleft()
            for v in rows[row]:
                if v in parent:
                    continue
                parent[v] = row
                if v not in point_owner:
                    while True:
                        row = parent[v]
                        old = row_owner.get(row)
                        row_owner[row] = v
                        point_owner[v] = row
                        if old is None:
                            break
                        v = old
                    break
                other = point_owner[v]
                if other not in reached:
                    queue.append(other)
                    reached.add(other)
            else:
                continue
            break
        else:
            raise ValueError('row matching failed')
    return row_owner


def short_even(vertices, arcs, limit):
    def visit(path, used):
        v = path[-1]
        for w in arcs[v]:
            if w == path[0] and len(path) % 2 == 0:
                return tuple(path)
            if w > path[0] and w not in used and len(path) < limit:
                cycle = visit(path + [w], used | {w})
                if cycle:
                    return cycle
        return None
    for v in sorted(vertices):
        cycle = visit([v], {v})
        if cycle:
            return cycle
    return None


def coloring(rows, limit=8):
    if not 2 <= limit <= 16:
        raise ValueError('cycle horizon must be between 2 and 16')
    degree = Counter(v for row in rows for v in row)
    if any(len(row) != 3 or len(set(row)) != 3 for row in rows) or any(d > 3 for d in degree.values()):
        return {'status': 'OUTSIDE'}
    owner = match(rows)
    arcs = {v: [] for v in degree}
    incoming = defaultdict(set)
    for i, v in owner.items():
        arcs[v] = [w for w in rows[i] if w != v]
        for w in arcs[v]:
            incoming[w].add(v)
    colors = {}
    def extend(seeds):
        colors.update(seeds)
        q = deque(seeds)
        while q:
            v = q.popleft()
            for u in sorted(incoming[v]):
                if u not in colors:
                    colors[u] = 1 - colors[v]
                    q.append(u)
    extend({v: 0 for v in degree if not arcs[v]})
    remaining = set(degree) - colors.keys()
    cycles = []
    while remaining:
        seed = min(remaining)
        component = {seed}
        stack = [seed]
        while stack:
            v = stack.pop()
            for w in arcs[v]:
                if w not in component:
                    component.add(w)
                    stack.append(w)
        # By the incidence-count lemma, these are isolated strongly connected components.
        if not component <= remaining:
            raise ValueError('component invariant failed')
        cycle = short_even(component, arcs, limit)
        if not cycle:
            return {'status': 'DEFER', 'component_size': len(component), 'horizon': limit}
        cycles.append(cycle)
        extend({v: i % 2 for i, v in enumerate(cycle)})
        if not component <= colors.keys():
            raise ValueError('incomplete propagation')
        remaining -= component
    if any(len({colors[v] for v in row}) != 2 for row in rows):
        raise ValueError('invalid mixed-triple witness')
    return {'status': 'YES', 'colors': colors, 'cycles': cycles, 'owner': list(owner.values())}


def circuit(weights):
    try:
        parsed = study.recognize(weights)
    except study.Unsupported:
        return {'status': 'UNSUPPORTED'}
    groups, rows = parsed[4:6]
    basis = study.image_basis(groups)
    if len(basis) != len(groups):
        return {'status': 'DEPENDENT', 'rank': len(basis), 'groups': len(groups)}
    r = coloring(rows)
    if r['status'] != 'YES':
        return r
    selected = contract.lift(parsed, basis, r['colors'])
    checker.check_yes(weights, selected)
    return {'status': 'YES', 'selected': selected, 'cycles': r['cycles'], 'groups': len(groups)}


def dispatch(method, weights):
    if method == 'sat':
        return dict(sat_backend.solve(weights), path='sat')
    if method == 'motif':
        return contract.solve(weights)
    if method == 'circuit':
        return circuit(weights)
    if method not in ('previous', 'candidate'):
        raise ValueError(method)
    def fallback(_, w):
        old = contract.solve(w)
        if old['status'] in ('YES', 'NO'):
            return dict(old, path='contract')
        if method == 'candidate' and old['status'] == 'LARGE':
            extra = circuit(w)
            if extra['status'] == 'YES':
                return dict(extra, path='circuit')
        return dict(sat_backend.solve(w), path='sat_fallback')
    return previous_router.solve(weights, fallback)


def count_width_one(weights, cap=12):
    try:
        parsed = study.recognize(weights)
    except study.Unsupported:
        return {'status': 'UNSUPPORTED'}
    if parsed[2] or any(len(g) != 1 for g in parsed[4]):
        return {'status': 'UNSUPPORTED'}
    rows = dict(enumerate(parsed[5]))
    steps = []
    while True:
        hit = contract.next_motif(rows)
        if not hit:
            break
        ids, ports, _ = hit
        steps.append({'rows': ids, 'ports': ports})
        rows = {i: tuple(min(ports) if v in ports else v for v in edge)
                for i, edge in rows.items() if i not in ids}
    sites = sorted({v for edge in rows.values() for v in edge})
    if len(sites) > cap:
        return {'status': 'LARGE', 'residual': len(sites)}
    residual = 0
    for bits in product((0,1), repeat=len(sites)):
        colors = dict(zip(sites, bits))
        residual += all(len({colors[v] for v in edge}) == 2 for edge in rows.values())
    return {'status': 'COUNT', 'indexed_subsets': str(residual * 5**len(steps)),
            'residual_count': residual, 'steps': steps, 'residual': len(sites)}
