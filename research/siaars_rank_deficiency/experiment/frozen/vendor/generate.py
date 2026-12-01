"""Independent incidence-first constructor. Does not import any solver or published generator."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import hashlib
import json
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parent
MASTER = 20261128


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def seven(fano):
    steps = (0, 1, 3 if fano else 2)
    return [tuple((i + j) % 7 for j in steps) for i in range(7)]


def connected(lines):
    seen = {lines[0][0]}
    for _ in lines:
        for row in lines:
            if seen.intersection(row):
                seen.update(row)
    return seen == set().union(*map(set, lines))


def rewired(n, seed):
    # A random walk on cubic triple systems. Reject duplicate edges, disconnected
    # cores and vertex-transitive pair-multiplicity signatures.
    rng = random.Random(seed)
    while True:
        rows = [list((i + j) % n for j in range(3)) for i in range(n)]
        for _ in range(18 * n):
            a, b = rng.sample(range(n), 2)
            x, y = rng.randrange(3), rng.randrange(3)
            if rows[a][x] in rows[b] or rows[b][y] in rows[a]:
                continue
            rows[a][x], rows[b][y] = rows[b][y], rows[a][x]
        pairs = Counter(tuple(sorted(p)) for row in rows for p in combinations(row, 2))
        signature = {tuple(sorted(v for p, v in pairs.items() if i in p)) for i in range(n)}
        if len(set(tuple(sorted(t)) for t in rows)) == n and len(signature) > 1 and connected(rows):
            return rows


def substituted(steps):
    # Removing a line from a Fano core forces its three ports to share a color.
    # Replace one vertex by such a gadget, using a separate port per incidence.
    rows = seven(True)
    for _ in range(steps):
        point = max(max(t) for t in rows)
        fresh = point + 1
        plug = [tuple(x + fresh for x in line) for line in seven(True)]
        ports = iter(plug[0])
        rows = [tuple(next(ports) if x == point else x for x in t) for t in rows] + plug[1:]
    return rows


class Deck:
    def __init__(self):
        self.rows = []
        self.items = 0

    def item(self):
        self.items += 1
        return self.items - 1

    def row(self, items):
        self.rows.append(list(items))
        return len(self.rows) - 1


def encode(lines, width, rng, mutation=None):
    d = Deck()
    points = sorted(set().union(*map(set, lines)))
    boundary = {p: [d.item() for _ in range(width if width else 1 + 2 * (i % 4))]
                for i, p in enumerate(points)}
    hints, internal_edges, sockets = [], [], []
    for line in lines:
        ports = []
        for point in line:
            inputs = list(boundary[point])
            if len(inputs) == 1:
                ports.append((inputs[0], []))
                continue
            output = d.item()
            blocks = (len(inputs) - 1) // 2
            nodes = []
            for _ in range(blocks):
                edges = {pair: d.item() for pair in combinations(range(4), 2)}
                clique = [d.row([v for pair, v in edges.items() if a in pair]) for a in range(4)]
                rng.shuffle(clique)
                nodes.append(clique)
                internal_edges.append((clique, list(edges.values())))
            free = []
            for k, clique in enumerate(nodes):
                free.extend(clique[(1 if k else 0):(3 if k+1 < blocks else 4)])
                if k:
                    bridge = d.item()
                    d.rows[nodes[k-1][-1]].append(bridge)
                    d.rows[clique[0]].append(bridge)
            rng.shuffle(free)
            d.rows[free.pop()].append(output)
            rng.shuffle(inputs)
            for j, row in zip(inputs, free, strict=True):
                d.rows[row].append(j)
                sockets.append((point, j, row))
            ports.append((output, [r for block in nodes for r in block]))
        slack = d.item()
        row = d.row([slack] + [o for o, _ in ports])
        hints.append({'core': row, 'ports': ports})

    if mutation == 'overlap':
        a = sockets[0]
        b = next(x for x in sockets if x[0] != a[0])
        for old, new in [(a, b), (b, a)]:
            d.rows[old[2]][d.rows[old[2]].index(old[1])] = new[1]
    if mutation == 'edge_switch':
        # Swap endpoints of two K4 internal edges, preserving every row/item degree.
        a, b = internal_edges[0], internal_edges[-1]
        ea, eb = a[1][0], b[1][0]
        ra = next(r for r in a[0] if ea in d.rows[r])
        rb = next(r for r in b[0] if eb in d.rows[r])
        d.rows[ra][d.rows[ra].index(ea)] = eb
        d.rows[rb][d.rows[rb].index(eb)] = ea
        hints = []
    if mutation == 'split':
        k = internal_edges[0][0][0] if internal_edges else 0
        left, right = d.rows[k][:2], d.rows[k][2:]
        d.rows[k] = left
        newrow = d.row(right)
        # Two exact-one pairs imply the previous even quartet. Both may
        # therefore participate in the same checked XOR row combination.
        for line in hints:
            for _, region in line['ports']:
                if k in region:
                    region.append(newrow)
    if mutation == 'odd':
        d.row([d.rows[hints[0]['core']][0]])
        hints = []
    return d, hints


def other(kind, size):
    d = Deck()
    if kind == 'pair_cycle':
        nodes = [d.item() for _ in range(size)]
        for i in range(size):
            d.row([nodes[i], nodes[(i+1)%size]])
    elif kind == 'clone_k5':
        # All five four-subsets exact-two => all bits equal => contradiction.
        occurrences = defaultdict(list)
        for clause in combinations(range(5), 4):
            ids = []
            for v in clause:
                clone = d.item()
                occurrences[v].append(clone)
                ids.append(clone)
            d.row(ids)
        for clones in occurrences.values():
            for a, b in zip(clones, clones[1:]):
                t = d.item()
                d.row([a, t])
                d.row([t, b])
    elif kind == 'chain':
        joint = [d.item() for _ in range(size+1)]
        for a, b in zip(joint, joint[1:]):
            d.row([a, b, d.item(), d.item()])
    return d


def serialize(d, hints, seed):
    rng = random.Random(seed)
    rp, jp = list(range(len(d.rows))), list(range(d.items))
    rng.shuffle(rp)
    rng.shuffle(jp)
    weights = [0] * d.items
    for r, row in enumerate(d.rows):
        assert len(set(row)) == len(row) and 1 <= len(row) <= 4
        for j in row:
            weights[jp[j]] |= 1 << (3 * rp[r])
    assert all(w and w.bit_count() <= 3 for w in weights)
    plans = [{'core': rp[h['core']], 'ports': [[jp[j], [rp[r] for r in region]]
                                               for j, region in h['ports']]} for h in hints]
    return weights, plans


def make(out):
    specs = []
    def put(family, n, w, seed, mod=None):
        specs.append((family, n, w, seed, mod))
    for f in ('control_fano', 'control_cycle'):
        for w in (1, 3):
            put(f, 7, w, 67)
    for s in (101, 307):
        for w in (1, 3, 5, 9):
            put('rewired', 8, w, s)
    for n in (12, 16, 20):
        for s in (101, 307):
            put('rewired', n, 1, s)
    for n, widths in [(1,(1,3,5)),(2,(1,3)),(3,(1,))]:
        for w in widths:
            put('substitution', n, w, 781)
    for s in (101, 307):
        put('mixed_width', 8, 0, s)
        put('overlap', 8, 3, s, 'overlap')
        put('near_switch', 8, 3, s, 'edge_switch')
        put('near_split', 8, 3, s, 'split')
    put('near_split_no', 1, 3, 781, 'split')
    put('near_odd', 8, 3, 307, 'odd')
    for n in (5, 6, 11, 12):
        put('pair_cycle', n, 0, 945)
    put('clone_k5', 5, 0, 912)
    for n in (2, 4, 8):
        put('chain', n, 0, 333)
    put('indexed_control', 0, 0, 0)
    catalog, hints = [], {}
    order = list(range(len(specs)))
    random.Random(MASTER).shuffle(order)
    for idx, (family,n,w,s,mod) in zip(order, specs):
        key = f'i{idx:03d}'
        plans = []
        if family == 'indexed_control':
            ws = [1,9,8,1,8,1,8]
        else:
            layout_seed = MASTER + 101*n + 127*s + 29*w
            if family in ('pair_cycle','clone_k5','chain'):
                deck = other(family,n)
            else:
                if family.startswith('control'):
                    lines = seven(family == 'control_fano')
                elif family in ('substitution','near_split_no'):
                    lines = substituted(n)
                else:
                    lines = rewired(n,s)
                deck, plans = encode(lines,w,random.Random(layout_seed),mod)
            ws, plans = serialize(deck,plans,layout_seed)
        raw = {'weights_hex': [hex(x) for x in ws]}
        path = out/'inputs'/f'{key}.json'
        dump(path, raw)
        hints[key] = plans
        catalog.append(dict(id=key, family=family, parameter=n, width=w, seed=s, mutation=mod,
                            n_items=len(ws), input_bits=sum(x.bit_length() for x in ws),
                            occupied_digits=len({i for x in ws for i, c in enumerate(oct(x)[:1:-1]) if c=='1'}),
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    dump(out/'catalog.json', sorted(catalog,key=lambda c:c['id']))
    dump(out/'audit_hints.json', hints)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    make(p.parse_args().out)
