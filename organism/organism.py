"""V6 governed research runner.

  Proposer -> Gate quorum -> Executor (search process, sees only training examples)
           -> Scorer (separate process, holds hidden examples) -> Ledger (hash-chained evidence)

Rules enforced here, each one exercised by attack_suite.py:
  * no valid permit, no execution; a permit is bound to one proposal hash, expires, and works once
  * 3 of 4 gates must sign; duplicate, unknown or bad signatures do not count
  * gates re-hash the code, data and analysis files themselves instead of trusting the proposer
  * the proposer cannot name an evaluator, hidden-data file or policy other than the pinned ones
  * the ledger is append-only and chained; any edit, removal or reorder is detected and stops new runs
  * low disk, low memory or an over-budget request is refused before execution

Scope: the four gate keys live on one host, under one operator. This tests the protocol, not the independence of
the gates. It is a research runner, not the production MCPGate.
"""
import hashlib, json, os, secrets, shutil, subprocess, time
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

N_GATES, FAULTS, QUORUM = 4, 1, 3            # n >= 3f+1, quorum 2f+1
canon = lambda o: json.dumps(o, sort_keys=True, separators=(',', ':')).encode()
H = lambda b: hashlib.sha256(b).hexdigest()
fsha = lambda p: H(open(p, 'rb').read())


class Refused(Exception): pass


class Ledger:
    """Append-only, hash-chained evidence file."""
    def __init__(self, path): self.path = path
    def entries(self): return [json.loads(l) for l in open(self.path)] if os.path.exists(self.path) else []
    def verify(self, head=None):
        prev = '0' * 64
        for i, e in enumerate(self.entries()):
            if e['i'] != i or e['prev'] != prev or e['hash'] != H(canon({k: v for k, v in e.items() if k != 'hash'})): raise Refused(f'ledger broken at entry {i}')
            prev = e['hash']
        if head is not None and head != prev: raise Refused('ledger was truncated or extended: head does not match')
        return prev
    def append(self, kind, body):
        prev = self.verify(); e = dict(i=len(self.entries()), t=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), kind=kind, body=body, prev=prev); e['hash'] = H(canon(e))
        with open(self.path, 'a') as f: f.write(json.dumps(e) + '\n'); f.flush(); os.fsync(f.fileno())
        return e['hash']


class Governor:
    def __init__(self, min_free_gb=12, min_mem_mb=400, max_workers=2, max_ops=5e11): self.__dict__.update(locals())
    def state(self):
        m = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo')}
        return dict(free_gb=shutil.disk_usage('/').free / 1e9, mem_mb=m['MemAvailable'] / 1024)
    def check(self, req, state=None):
        s = state or self.state()
        if s['free_gb'] < self.min_free_gb: raise Refused(f"disk: {s['free_gb']:.1f} GB free, {self.min_free_gb} required")
        if s['mem_mb'] < self.min_mem_mb: raise Refused(f"memory: {s['mem_mb']:.0f} MB available, {self.min_mem_mb} required")
        if req['workers'] > self.max_workers: raise Refused('too many workers')
        if req['ops'] > self.max_ops: raise Refused('op budget above the cap')
        return s


class Gate:
    """One authorising member. It checks the proposal against the pinned policy and the real files."""
    def __init__(self, name, policy, root):
        self.k = Ed25519PrivateKey.generate(); self.name, self.policy, self.root = name, policy, root
        self.pub = self.k.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
    def review(self, p):
        for f in ('scorer', 'hidden_data', 'policy'):
            if p.get(f) != self.policy[f]: raise Refused(f'{f} is not the pinned one')
        if set(p['files']) != set(self.policy['files']): raise Refused('file list differs from policy')
        for f, h in p['files'].items():
            if fsha(os.path.join(self.root, f)) != h: raise Refused(f'{f} does not match its declared hash')
        if p['role'] != 'proposer': raise Refused('only the proposer role may request a run')
        if p['class'] not in self.policy['classes']: raise Refused(f"{p['class']} runs need a person's explicit approval")
    def sign(self, p, nonce, exp):
        self.review(p); m = canon(dict(p=H(canon(p)), nonce=nonce, exp=exp)); return dict(gate=self.pub, sig=self.k.sign(m).hex())


class Authority:
    def __init__(self, gates): self.members = {g.pub for g in gates}; self.gates = gates
    def permit(self, p, ttl=3600, gates=None):
        nonce, exp, sigs = secrets.token_hex(16), time.time() + ttl, []
        why = []
        for g in gates or self.gates:
            try: sigs.append(g.sign(p, nonce, exp))
            except (Refused, OSError) as e: why.append(str(e))
        if len(sigs) < QUORUM: raise Refused(f'quorum not reached ({len(sigs)} of {QUORUM}): ' + '; '.join(sorted(set(why))))
        return dict(p=H(canon(p)), nonce=nonce, exp=exp, sigs=sigs)


class Executor:
    def __init__(self, members, ledger, governor, root): self.members, self.ledger, self.gov, self.root = frozenset(members), ledger, governor, root
    def authorise(self, p, permit, state=None):
        if not permit: raise Refused('no permit')
        if permit['p'] != H(canon(p)): raise Refused('permit is for a different proposal')
        if time.time() > permit['exp']: raise Refused('permit expired')
        ok = set()
        for s in permit['sigs']:
            if s['gate'] not in self.members: continue
            try: Ed25519PublicKey.from_public_bytes(bytes.fromhex(s['gate'])).verify(bytes.fromhex(s['sig']), canon(dict(p=permit['p'], nonce=permit['nonce'], exp=permit['exp']))); ok.add(s['gate'])
            except (InvalidSignature, ValueError): pass
        if len(ok) < QUORUM: raise Refused(f'only {len(ok)} valid distinct gate signatures')
        self.ledger.verify()
        if any(e['kind'] == 'PERMIT_USED' and (e['body']['nonce'] == permit['nonce']) for e in self.ledger.entries()): raise Refused('permit already used')
        for f, h in p['files'].items():                # re-check at the moment of use, not only at review
            if fsha(os.path.join(self.root, f)) != h: raise Refused(f'{f} changed after approval')
        self.gov.check(p['request'], state)
        self.ledger.append('PERMIT_USED', dict(nonce=permit['nonce'], proposal=permit['p'], gates=sorted(ok)))
    def run(self, p, permit, cmds, cwd):
        """Run the approved commands in parallel (at most max_workers), stopping them if disk runs low."""
        self.authorise(p, permit); t0 = time.time(); procs = [subprocess.Popen(c, cwd=cwd) for c in cmds]
        while any(q.poll() is None for q in procs):
            time.sleep(5)
            if self.gov.state()['free_gb'] < self.gov.min_free_gb:
                for q in procs: q.terminate()
                self.ledger.append('STOPPED', dict(reason='disk')); raise Refused('stopped: disk limit reached')
        rc = [q.returncode for q in procs]
        self.ledger.append('EXECUTED', dict(proposal=permit['p'], returncodes=rc, wall_s=round(time.time() - t0, 1)))
        if any(rc): raise Refused(f'worker failed: {rc}')


def admit(candidate, incumbent, n, min_gain, accept_p=0.05):
    """Inheritance gate. candidate and incumbent are paired per-task 0/1 results on tasks the proposer never saw.
    A change is inherited only if it wins by min_gain and an exact one-sided sign test on discordant pairs agrees."""
    from math import comb
    if len(candidate) != len(incumbent) or len(candidate) != n: raise Refused('result count differs from the registered task count')
    if any(v not in (0, 1) for v in candidate + incumbent): raise Refused('scores outside 0/1')
    up = sum(c > i for c, i in zip(candidate, incumbent)); dn = sum(c < i for c, i in zip(candidate, incumbent)); d = up + dn
    p = sum(comb(d, k) for k in range(up, d + 1)) / 2 ** d if d else 1.0
    return dict(admitted=(up - dn) / n >= min_gain and p <= accept_p, gain=(up - dn) / n, p=p, up=up, down=dn)
