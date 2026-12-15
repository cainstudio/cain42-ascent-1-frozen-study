"""ASCENT-1: does feeding a discovery process its own discoveries help, when total compute is held fixed?

depth j = the same total op budget C split into j equal rounds. After each round the process re-learns its
search guide and its inverse operators from everything found so far, and uses them to drive the next round.
depth 1 is the non-recursive rival: all of C is spent searching deeper with the unimproved process, and the
product is learned once at the end.
"""
import json, math, os, random, resource, sys, time
import eng
from eng import I, L, NF, Ops, attempt, split, load_dev_tasks
import inverses

U = 4
TOK = list(range(NF)) + list(range(100, 110))          # primitives, then constants 0..9
THETA = dict(lam=1.0, alpha=0.5, gamma=0.5)
INV_SHARE = 0.10                                        # share of each round spent inventing inverses
N_SLOTS = 14


def features(tr):
    """Yes/no facts about the training examples only."""
    P = [(list(a[0]), list(b) if isinstance(b, (list, tuple)) else [b]) for a, b in tr]
    sub = lambda x, y: all(y.count(v) >= x.count(v) for v in set(x))
    f = [
        lambda a, b: len(b) == 1, lambda a, b: len(b) == len(a), lambda a, b: len(b) < len(a),
        lambda a, b: len(b) > len(a), lambda a, b: sub(b, a), lambda a, b: sub(a, b),
        lambda a, b: sorted(a) == sorted(b), lambda a, b: b == sorted(b), lambda a, b: set(b) <= set(a),
        lambda a, b: b == a[:len(b)], lambda a, b: not b or b == a[-len(b):],
        lambda a, b: bool(a) and bool(b) and a[0] == b[0], lambda a, b: bool(a) and bool(b) and a[-1] == b[-1],
        lambda a, b: len(set(b)) == len(b),
    ]
    out = [all(g(a, b) for a, b in P) for g in f]
    out.append(len({tuple(b) for _, b in P}) == 1)
    out.append(len({len(b) for _, b in P}) == 1)
    return out


class Guide:
    """Naive-Bayes estimate of which tokens a solution will use, turned into enumeration costs.
    Tokens never seen in a solution keep cost U, so no program is ever removed from the search."""
    def __init__(self, corpus, theta=THETA, scramble=None):
        self.c, self.th, self.perm = list(corpus), theta, None
        if scramble is not None:
            p = list(range(NF)); random.Random(scramble).shuffle(p); self.perm = p
        N = self.N = len(self.c)
        self.n = {t: 0 for t in TOK}
        K = self.K = len(self.c[0][0]) if N else 0
        self.m = [0] * K
        self.nf = {t: [0] * K for t in TOK}
        for phi, toks in self.c:
            for j in range(K): self.m[j] += phi[j]
            for t in toks:
                self.n[t] += 1
                for j in range(K): self.nf[t][j] += phi[j]

    def weights(self, phi):
        if not self.N: return [U] * NF, [U] * 11
        a, g, lam = self.th['alpha'], self.th['gamma'], self.th['lam']
        s = {}
        for t in TOK:
            v = math.log2((self.n[t] + a) / (self.N + 2 * a))
            if phi is not None and self.n[t]:
                for j in range(self.K):
                    pj = (self.m[j] + 1) / (self.N + 2); q = (self.nf[t][j] + 2 * pj) / (self.n[t] + 2)
                    v += g * (math.log2(q / pj) if phi[j] else math.log2((1 - q) / (1 - pj)))
            s[t] = v
        base = math.log2(a / (self.N + 2 * a))            # score of a never-seen token
        w = {t: min(3 * U, max(1, round(U - lam * (s[t] - base)))) if self.n[t] else U for t in TOK}
        pw = [w[f] for f in range(NF)]
        if self.perm: pw = [pw[self.perm[f]] for f in range(NF)]
        return pw, [U] + [w[100 + k] for k in range(10)]


class Driver:
    def __init__(self, regs=(), guide=None): self.regs, self.guide = list(regs), guide
    def ops(self, t=None):
        w = tw = None
        if self.guide: w, tw = self.guide.weights(features(split(t)[0]) if t else None)
        return Ops((), self.regs, w=w, tw=tw, U=U)
    def attempt(self, t, b, seed): return attempt(t, self.ops(t), b, seed)


def tokens(sol): return frozenset(k for k in sol if k < 110)


def search_round(pool, driver, budget, rng, seed):
    """Spend `budget` ops over the pool, sharing what is unspent among the tasks still to come."""
    order = list(pool); rng.shuffle(order); left, found, used_reg = budget, [], 0
    for i, t in enumerate(order):
        b = int(left / (len(order) - i))
        if b < 50: break
        r = driver.attempt(t, b, seed); left -= r['ops']
        if r['found']: found.append((t, r['sol'])); used_reg += int(r['reg'])
    return found, budget - left, used_reg


def invent(driver, pool, per_slot, rng, have):
    led = inverses.Ledger()
    regs, prov = inverses.synthesize_exact_inverses(Ops((), driver.regs, U=U), pool, rng, int(per_slot), have, led, round_tag='R1')
    return regs, led.total_discovery_ops, sum(1 for p in prov if p.get('decision') == 'ACCEPTED_EXACT' and p.get('used_reg_in_synthesis'))


def rounds(C, depth):
    """Round budgets double each time, so early rounds cost little and depth is cheap. They sum to C."""
    return [C * 2 ** r / (2 ** depth - 1) for r in range(depth)]


def process(pool, C, depth, seed, theta=THETA, base=(), reset=False, scramble=False, forget=False, use_guide=True, use_inv=True, salt=0):
    """One discovery process with total budget C. Returns final driver, answers {task id: program}, per-round log.
    A task counts as answered when a program fits its training examples. The process is never told whether the
    program also passes the hidden examples; that is scored afterwards by score()."""
    rng = random.Random(f'ascent|{seed}|{depth}|{salt}')
    ans, corpus, regs, drv, log, spent = {}, [], list(base), Driver(base), [], 0
    plan = rounds(C, depth)
    for r in range(1, depth + 1):
        budget = sum(plan[:r]) - spent                  # anything unspent rolls into the next round
        cur = Driver(base) if reset else drv
        io = viareg = 0
        if use_inv:
            new, io, viareg = invent(cur, pool, INV_SHARE * budget / N_SLOTS, rng, {(h, s) for h, s, _, _ in regs})
            regs = regs + new
            if not reset: cur = Driver(regs, cur.guide)
        so = used = n0 = 0; left = budget - io; before = len(ans)
        while left > 2000 and used < 6:                 # tasks that run out of memory early hand their ops back
            todo = [t for t in pool if t['id'] not in ans]
            if not todo: break
            found, s1, ur = search_round(todo, cur, left, rng, seed * 100 + r + 1000 * used + 7919 * salt)
            for t, s in found: ans[t['id']] = s
            left -= s1; so += s1; n0 += ur; used += 1
            if s1 < 0.02 * budget: break
        spent += io + so
        byid = {t['id']: t for t in pool}
        ids = [k for i, k in enumerate(ans) if i >= before] if forget else list(ans)
        g = Guide([(features(split(byid[k])[0]), tokens(ans[k])) for k in ids], theta, scramble=seed * 31 + r if scramble else None) if use_guide else None
        drv = Driver(regs, g)
        log.append(dict(r=r, ops=io + so, inv_ops=io, new=len(ans) - before, total=len(ans), inverses=len(regs), inv_via_inverse=viareg, answered_via_inverse=n0))
    return drv, ans, log


def score(pool, ans):
    """Hidden-example scoring, done once after the process has finished."""
    out = {}
    for t in pool:
        s = ans.get(t['id'])
        out[t['id']] = 0 if s is None else (1 if all(eng.run(s, a) == b for a, b in split(t)[1]) else -1)
    return out


def child(driver, pool, C, seed, theta=THETA):
    """The ignition test. Use `driver` for one fixed-cost round on fresh tasks, then build a product from that round alone."""
    rng = random.Random(f'child|{seed}')
    new, io, _ = invent(driver, pool, INV_SHARE * C / N_SLOTS, rng, set())
    found, so, _ = search_round(pool, driver, C - io, rng, seed * 100 + 77)
    return Driver(new, Guide([(features(split(t)[0]), tokens(s)) for t, s in found], theta)), dict(ops=io + so, solved=len(found), inverses=len(new))


def partition(tasks, seed):
    rng = random.Random(f'ascent-split|{seed}')
    li = [t for t in tasks if t['family'] == 'list']; rng.shuffle(li)
    arc = {}
    for t in tasks:
        if t['family'] == 'arc1d': arc.setdefault(t['cluster'], []).append(t)
    return li[:100], li[100:150], li[150:], [t for _, v in sorted(arc.items()) for t in rng.sample(v, 2)]


def evaluate(drv, tasks, budget, seed):
    out = []
    for t in tasks:
        r = drv.attempt(t, budget, seed * 7 + 1)
        out.append([t['id'], t['family'], t['cluster'], int(r['ok']), int(r['found'] and not r['ok']), r['ops']])
    return out
