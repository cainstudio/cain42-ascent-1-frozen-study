"""Independent scorer. Holds the hidden examples; imports no search code; interprets programs with its own Python
implementation of the 47 primitives (a second implementation, so an engine bug cannot score itself correct).
Usage: scorer.py <hidden.json> <rows.jsonl>... > scores.jsonl"""
import collections, json, sys

NAMES = ('LEN HEAD LAST MAXI MINI SUM MODE NTH COUNT INDEX ADD SUB MUL DIVI MODI TAIL INIT REV SORT UNIQ DEDUP CUMSUM DIFF SINGLE RUNS TAKE DROP CONS APP '
         'FGT FLT FEQ FNE MADD MMUL MMOD MDIV MEQ POS EVERY ROT REP RANGE CONCAT ZADD ZMAX ZMUL').split()
UN = set('LEN HEAD LAST MAXI MINI SUM MODE TAIL INIT REV SORT UNIQ DEDUP CUMSUM DIFF SINGLE RUNS'.split())
class Bad(Exception): pass
def tdiv(a, b): q = abs(a) // abs(b); return q if (a < 0) == (b < 0) else -q
def ck(c):
    if not c: raise Bad
def ap(n, a, b):
    l = a if n in UN else b; k = a[0] if a else None
    if n == 'LEN': return [len(l)]
    if n in ('HEAD', 'LAST', 'MAXI', 'MINI', 'TAIL', 'INIT'): ck(l); return {'HEAD': l[:1], 'LAST': l[-1:], 'MAXI': [max(l)], 'MINI': [min(l)], 'TAIL': l[1:], 'INIT': l[:-1]}[n]
    if n == 'SUM': return [sum(l)]
    if n == 'MODE':
        c = collections.Counter(v for v in l if v); ck(c); m = max(c.values()); return [next(v for v in l if v and c[v] == m)]
    if n == 'NTH': ck(1 <= k <= len(l)); return [l[k - 1]]
    if n == 'COUNT': return [l.count(k)]
    if n == 'INDEX': ck(k in l); return [l.index(k) + 1]
    if n == 'ADD': return [k + b[0]]
    if n == 'SUB': return [k - b[0]]
    if n == 'MUL': return [k * b[0]]
    if n == 'DIVI': ck(b[0]); return [tdiv(k, b[0])]
    if n == 'MODI': ck(b[0] >= 1); return [k % b[0]]
    if n == 'REV': return l[::-1]
    if n == 'SORT': return sorted(l)
    if n == 'UNIQ': return list(dict.fromkeys(l))
    if n == 'DEDUP': return [v for i, v in enumerate(l) if not i or v != l[i - 1]]
    if n == 'CUMSUM':
        o, s = [], 0
        for v in l: s += v; o.append(s)
        return o
    if n == 'DIFF': return [y - x for x, y in zip(l, l[1:])]
    if n == 'SINGLE': return [k]
    if n == 'RUNS':
        o = []
        for i, v in enumerate(l):
            if i and v == l[i - 1]: o[-1] += 1
            else: o.append(1)
        return o
    if n == 'TAKE': ck(k >= 0); return l[:k]
    if n == 'DROP': ck(k >= 0); return l[k:]
    if n == 'CONS': return [k] + l
    if n == 'APP': return l + [k]
    if n == 'FGT': return [v for v in l if v > k]
    if n == 'FLT': return [v for v in l if v < k]
    if n == 'FEQ': return [v for v in l if v == k]
    if n == 'FNE': return [v for v in l if v != k]
    if n == 'MADD': return [v + k for v in l]
    if n == 'MMUL': return [v * k for v in l]
    if n == 'MMOD': ck(k >= 1); return [v % k for v in l]
    if n == 'MDIV': ck(k); return [tdiv(v, k) for v in l]
    if n == 'MEQ': return [int(v == k) for v in l]
    if n == 'POS': return [i + 1 for i, v in enumerate(l) if v == k]
    if n == 'EVERY': ck(k >= 1); return l[::k]
    if n == 'ROT': return [l[(i - k) % len(l)] for i in range(len(l))]
    if n == 'REP': ck(b[0] >= 0); ck(b[0] <= 64); return [k] * b[0]
    if n == 'RANGE': ck(b[0] - k <= 64); return list(range(k, b[0] + 1))
    if n == 'CONCAT': return a + b
    ck(len(a) == len(b)); return [x + y if n == 'ZADD' else x * y if n == 'ZMUL' else max(x, y) for x, y in zip(a, b)]
def ev(p, x):
    def r(i):
        t = p[i]
        if t >= 200: ck(t == 200); return list(x), i + 1
        if t >= 100: return [t - 100], i + 1
        a, i = r(i + 1); b = None
        if NAMES[t] not in UN: b, i = r(i)
        o = ap(NAMES[t], a, b); ck(len(o) <= 64 and all(-999 <= v <= 999 for v in o)); return o, i
    o, i = r(0); ck(i == len(p)); return o
def correct(p, ex):
    try: return all(ev(p, a if isinstance(a, list) else [a]) == (b if isinstance(b, list) else [b]) for a, b in ex)
    except (Bad, IndexError): return False
if __name__ == '__main__':
    HID = {t['id']: t for t in json.load(open(sys.argv[1]))}
    s1 = lambda i, p: 0 if p is None else 1 if correct(p, HID[i]['train']) and correct(p, HID[i]['hidden']) else -1
    for fn in sys.argv[2:]:
        for l in open(fn):
            d = json.loads(l); o = {k: d[k] for k in ('seed', 'arm', 'C', 'log', 'search_cpu_s', 'cpu_s', 'peak_rss_mb')}
            assert set(d['answers']) <= set(d['pool']) and len(set(d['pool'])) == len(d['pool'])
            o['pool'] = {i: s1(i, d['answers'].get(i)) for i in d['pool']}
            for k in ('fresh', 'arc', 'child'):
                if k in d: o[k] = {i: [s1(i, p), n] for i, (p, n) in d[k].items()}
            if 'child_log' in d: o['child_log'] = d['child_log']
            print(json.dumps(o))
