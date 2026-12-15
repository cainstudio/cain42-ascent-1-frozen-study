"""With uniform costs the ASCENT engine must return the same program and op count as DISCOP-2's engine2.so."""
import sys; sys.path.insert(0,'/root/cain-work/mission-2027-dossier-20261215/discop1-successor/src')
import eng, eng2
T=eng2.load_dev_tasks(); T=[t for t in T if t['family']=='list'][:120]+[t for t in T if t['family']=='arc1d'][::45]
bad=[0,0];nb=[0,0];oa=[0,0];ob=[0,0]
for hand in (0,1):
    for t in T:
        a=eng2.attempt(t,eng2.Ops((),eng2.HAND if hand else ()),16000,5); b=eng.attempt(t,eng.Ops((),eng.HAND if hand else (),U=1),16000,5)
        oa[hand]+=a['ok'];ob[hand]+=b['ok'];bad[hand]+= a['sol']!=b['sol'] or a['ops']!=b['ops']
print('tasks per condition',len(T),'| mismatches plain,hand =',bad,'| solved engine2',oa,'ascent',ob)
