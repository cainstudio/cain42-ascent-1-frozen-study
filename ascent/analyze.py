"""ASCENT-1 analysis with fixed decision rules. Standard library only. Usage: analyze.py scores.jsonl hidden.json config.json
Unit of inference: both tasks and process runs (seeds) are treated as random. Intervals come from a two-way bootstrap
that resamples tasks and seeds together; p-values from a one-sided sign-flip permutation over seeds, Holm-corrected
within the primary family."""
import collections, json, random, sys

def load(fn): return [json.loads(l) for l in open(fn)]

def paired(R, a, b, key='pool', cut=None):
    """{(seed, task): correct(a) - correct(b)}"""
    X = collections.defaultdict(dict); out = {}
    for d in R:
        if d['arm'] in (a, b) and key in d: X[d['arm']][d['seed']] = d[key]
    for s in sorted(set(X[a]) & set(X[b])):
        g = lambda v: int((v if key == 'pool' else v[0]) == 1 and (cut is None or v[1] <= cut))
        assert set(X[a][s]) == set(X[b][s]), 'arms scored on different tasks'
        for t in X[a][s]: out[s, t] = g(X[a][s][t]) - g(X[b][s][t])
    return out

def stats(D, cl=None, B=4000, seed=1):
    if not D: return None
    rng = random.Random(seed); S = sorted({s for s, _ in D}); cid = (lambda t: cl[t]) if cl else (lambda t: t); C = sorted({cid(t) for _, t in D})
    M = {s: collections.defaultdict(lambda: [0, 0]) for s in S}
    for (s, t), v in D.items(): e = M[s][cid(t)]; e[0] += v; e[1] += 1
    bs = []
    for _ in range(B):
        w = collections.Counter(rng.choices(C, k=len(C))); n = z = 0
        for s in rng.choices(S, k=len(S)):
            for c, k in w.items():
                e = M[s].get(c)
                if e: n += k * e[0]; z += k * e[1]
        bs.append(n / z if z else 0)
    bs.sort(); sm = [sum(e[0] for e in M[s].values()) / sum(e[1] for e in M[s].values()) for s in S]; obs = sum(sm); P = 20000
    ge = sum(sum(v if rng.random() < .5 else -v for v in sm) >= obs - 1e-12 for _ in range(P))
    return dict(diff=round(sum(D.values()) / len(D), 5), lo=round(bs[int(.025 * B)], 5), hi=round(bs[int(.975 * B)], 5), p=(ge + 1) / (P + 1), seeds=len(S), clusters=len(C),
                seeds_up_tie_down=[sum(v > 0 for v in sm), sum(v == 0 for v in sm), sum(v < 0 for v in sm)])

def holm(ps):
    o = sorted(ps, key=ps.get); out, m = {}, 0
    for i, k in enumerate(o): m = max(m, min(1, ps[k] * (len(o) - i))); out[k] = m
    return out

def verdict(r, p, sesoi):
    if p <= .05 and r['lo'] > 0: return 'SUPPORTED' if r['diff'] >= sesoi else 'REAL_BUT_BELOW_BAR'
    return 'NO_MEANINGFUL_GAIN' if r['hi'] < sesoi else 'INCONCLUSIVE'

def analyze(R, hid, cfg):
    cl = {t['id']: t['cluster'] for t in hid}; A = collections.defaultdict(list)
    for d in R: A[d['arm']].append(d)
    seeds = {a: sorted(d['seed'] for d in v) for a, v in A.items()}
    if set(A) != set(cfg['arms']) or any(v != sorted(cfg['seeds']) for v in seeds.values()): raise SystemExit('INVALID: rows missing, duplicated or extra')
    out = dict(arms={}, checks={}, primary={}, secondary={})
    mean = lambda v: sum(v) / len(v)
    for a, v in A.items():
        ops = [sum(r['ops'] for r in d['log']) for d in v]; ok = [sum(x == 1 for x in d['pool'].values()) for d in v]
        out['arms'][a] = dict(solved=round(mean(ok), 2), rate=round(mean(ok) / cfg['pool'], 4), wrong=round(mean([sum(x == -1 for x in d['pool'].values()) for d in v]), 2), ops=round(mean(ops)), max_budget_use=round(max(o / d['C'] for o, d in zip(ops, v)), 4), min_budget_use=round(min(o / d['C'] for o, d in zip(ops, v)), 4),
            solved_per_million_ops=round(mean([k / o * 1e6 for k, o in zip(ok, ops)]), 3), inverses=round(mean([d['log'][-1]['inverses'] for d in v]), 2), cpu_s=round(mean([d['cpu_s'] for d in v]), 1), peak_rss_mb=max(d['peak_rss_mb'] for d in v),
            by_round=[round(mean([d['log'][i]['total'] for d in v]), 1) for i in range(len(v[0]['log']))],
            **{k + '_rate': round(mean([mean([x[0] == 1 for x in d[k].values()]) for d in v]), 4) for k in ('fresh', 'arc', 'child') if k in v[0]})
    pr = {k: stats(paired(R, *c), cl) for k, c in cfg['primary'].items()}; h = holm({k: r['p'] for k, r in pr.items()})
    for k, r in pr.items(): out['primary'][k] = dict(contrast=cfg['primary'][k], **r, p_holm=h[k], verdict=verdict(r, h[k], cfg['sesoi']))
    for k, (a, b, key) in cfg['secondary'].items(): out['secondary'][k] = dict(contrast=[a, b, key], **(stats(paired(R, a, b, key), cl) or {}))
    ch = out['checks']
    used = [x['ops'] / (cfg['C'] * cfg['arms'][a].get('compute', 1)) for a, x in out['arms'].items() if cfg['arms'][a].get('compute', 1) == 1]
    ch['equal_compute'] = dict(spread=round(max(used) / min(used) - 1, 4), limit=.02, ok=max(used) / min(used) - 1 <= .02 and all(x['max_budget_use'] <= 1.001 for x in out['arms'].values()))
    for k, (a, b, need) in cfg['controls'].items():
        r = stats(paired(R, a, b), cl); ch[k] = dict(contrast=[a, b], **r, ok=(r['lo'] > 0 and r['diff'] >= cfg['sesoi']) if need == 'must_win' else abs(r['diff']) < cfg['sesoi'])
    out['valid'] = all(c['ok'] for c in ch.values())
    return out

if __name__ == '__main__':
    r = analyze(load(sys.argv[1]), json.load(open(sys.argv[2])), json.load(open(sys.argv[3]))); print(json.dumps(r, indent=1))
