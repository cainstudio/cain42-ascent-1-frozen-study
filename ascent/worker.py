"""Search process. Reads only tasks_visible.json, which holds training examples and nothing else.
Usage: worker.py <config.json> <shard> <n_shards> <out.jsonl>   Resumable: finished (seed, arm) rows are skipped."""
import json, os, random, resource, sys, time
from ascent import *

cfg, shard, ns, out = json.load(open(sys.argv[1])), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
T = json.load(open('tasks_visible.json')); assert all(len(t['ex']) == t['ntrain'] for t in T), 'hidden examples present'
LIST = [t for t in T if t['family'] == 'list']; ARC = {}
for t in T:
    if t['family'] == 'arc1d': ARC.setdefault(t['cluster'], []).append(t)
done = {(d['seed'], d['arm']) for d in map(json.loads, open(out))} if os.path.exists(out) else set()
base = {'none': (), 'hand': eng.HAND}

def solve_set(drv, tasks, b, seed):
    r = {}
    for t in tasks:
        x = drv.attempt(t, b, seed * 7 + 1); r[t['id']] = [x['sol'] if x['found'] else None, x['ops']]
    return r

with open(out, 'a') as f:
    for sd in [s for i, s in enumerate(cfg['seeds']) if i % ns == shard]:
        rng = random.Random(f"{cfg['tag']}|{sd}"); li = list(LIST); rng.shuffle(li)
        pool, fresh = li[:cfg['pool']], li[cfg['pool']:]; arc = [t for _, v in sorted(ARC.items()) for t in rng.sample(v, 2)]
        for a, k in cfg['arms'].items():
            if (sd, a) in done: continue
            t0 = time.process_time(); k = dict(k); C = cfg['C'] * k.pop('compute', 1); b = base[k.pop('base', 'none')]
            drv, ans, log = process(pool, C, seed=sd, theta=cfg['theta'], base=b, **k)
            rec = dict(seed=sd, arm=a, C=C, pool=[t['id'] for t in pool], answers=ans, log=log, search_cpu_s=round(time.process_time() - t0, 2))
            if a in cfg['product_arms']:            # secondary: the finished process on tasks it never met
                rec['fresh'] = solve_set(drv, fresh, cfg['eval_ops'], sd); rec['arc'] = solve_set(drv, arc, cfg['eval_ops'], sd)
            if a in cfg['child_arms']:              # secondary: does a better process build a better successor?
                ch, cl = child(drv, fresh[:50], cfg['child_C'], sd, cfg['theta']); rec['child'] = solve_set(ch, fresh[50:], cfg['eval_ops'], sd); rec['child_log'] = cl
            rec['cpu_s'] = round(time.process_time() - t0, 2); rec['peak_rss_mb'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
            f.write(json.dumps(rec) + '\n'); f.flush()
        print(sd, 'done', flush=True)
