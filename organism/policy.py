"""Builds the pinned policy: the exact files, scorer and hidden data a run may use."""
import os, sys
from organism import fsha, canon, H
FILES = ['worker.py', 'ascent.py', 'eng.py', 'inverses.py', 'ascent.c', 'libascent.so', 'scorer.py', 'analyze.py', 'tasks_visible.json', 'tasks_hidden.json', 'config_main.json', 'config_small.json']
def build(root):
    p = dict(files=FILES, scorer=fsha(f'{root}/scorer.py'), hidden_data=fsha(f'{root}/tasks_hidden.json'), classes=['development', 'frozen_internal_validation']); p['policy'] = H(canon(p)); return p
def proposal(root, pol, cls, ops, workers=2):
    return dict(role='proposer', **{'class': cls}, files={f: fsha(f'{root}/{f}') for f in FILES}, scorer=pol['scorer'], hidden_data=pol['hidden_data'], policy=pol['policy'], request=dict(ops=ops, workers=workers))
