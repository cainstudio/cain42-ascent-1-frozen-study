import json, os, sys, time
B='/root/cain-work/v6-evolution-20261215'; sys.path.insert(0,f'{B}/organism')
from organism import *; import policy
R=f'{B}/ascent'; L=Ledger(f'{B}/freeze/EVIDENCE_LEDGER.jsonl'); pol=policy.build(R)
gates=[Gate(f'gate{i}',pol,R) for i in range(4)]; gov=Governor(); X=Executor({g.pub for g in gates},L,gov,R)
L.append('FREEZE',dict(prereg=fsha(f'{B}/freeze/ASCENT1_PREREGISTRATION.md'),sums=fsha(f'{B}/freeze/FROZEN.sha256'),tsr=fsha(f'{B}/freeze/FROZEN.sha256.tsr'),policy=pol['policy'],gates=[g.pub for g in gates],resources=gov.state()))
for c in ('main','small'):
    p=policy.proposal(R,pol,'frozen_internal_validation',{'main':1.2e10,'small':3e9}[c]); p['config']=c; p['proposal_id']=f'ASCENT-1-{c}'
    pm=Authority(gates).permit(p); L.append('PROPOSAL',p)
    X.run(p,pm,[['nice','-n','5','python3','worker.py',f'config_{c}.json',str(i),'2',f'runs/{c}_{i}.jsonl'] for i in (0,1)],R)
    L.append('ROWS',{f'{c}_{i}':fsha(f'{R}/runs/{c}_{i}.jsonl') for i in (0,1)}|dict(resources=gov.state()))
    print(c,'finished',flush=True)
