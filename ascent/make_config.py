import json
g=dict(lam=.25,alpha=.5,gamma=1.0)
arms=dict(PLAIN=dict(depth=1,use_inv=False),D1=dict(depth=1),D1_TWIN=dict(depth=1,salt=1),D1_X4=dict(depth=1,compute=4),D2=dict(depth=2),D4=dict(depth=4),D8=dict(depth=8),
 D2_SCRAMBLED=dict(depth=2,scramble=True),D2_NOINV=dict(depth=2,use_inv=False),D2_NOGUIDE=dict(depth=2,use_guide=False),D4_RESET=dict(depth=4,reset=True),D4_FORGET=dict(depth=4,forget=True),HAND1=dict(depth=1,base='hand'),HAND2=dict(depth=2,base='hand'))
cfg=dict(tag='ascent1-main',C=16e6,pool=150,seeds=list(range(1001,1031)),theta=g,arms=arms,product_arms=['PLAIN','D1','D2','D4','HAND1'],child_arms=['PLAIN','D1','D2','D4'],child_C=2e6,eval_ops=16000,sesoi=.03,
 primary=dict(P1_one_feedback_step=['D2','D1'],P2_compounding=['D4','D2'],P3_beats_human_operators=['D2','HAND1'],P4_guide_content_matters=['D2','D2_SCRAMBLED']),
 secondary=dict(S1_deep8_vs_deep4=['D8','D4','pool'],S2_deep8_vs_none=['D8','D1','pool'],S3_inheritance=['D4','D4_RESET','pool'],S4_memory_of_old_rounds=['D4','D4_FORGET','pool'],S5_inverses=['D2','D2_NOINV','pool'],S6_guide=['D2','D2_NOGUIDE','pool'],S7_vs_plain_search=['D2','PLAIN','pool'],S8_feedback_on_human=['HAND2','HAND1','pool'],S9_vs_human_with_feedback=['D2','HAND2','pool'],
  S10_fresh_tasks=['D2','D1','fresh'],S11_unfamiliar_family=['D2','D1','arc'],S12_unfamiliar_family_vs_plain=['D2','PLAIN','arc'],S13_successor_built_by_D2_vs_D1=['D2','D1','child'],S14_successor_built_by_D2_vs_plain=['D2','PLAIN','child'],S15_successor_built_by_D4_vs_D2=['D4','D2','child']),
 controls=dict(headroom_exists=['D1_X4','D1','must_win'],same_process_twice=['D1_TWIN','D1','must_be_flat']))
json.dump(cfg,open('config_main.json','w'),indent=1)
c=dict(cfg,tag='ascent1-small',C=4e6,seeds=list(range(2001,2031)),child_arms=[],product_arms=[]); c['secondary']={k:v for k,v in cfg['secondary'].items() if v[2]=='pool'}; json.dump(c,open('config_small.json','w'),indent=1)
json.dump(dict(cfg,tag='smoke',C=2e5,seeds=[1,2],child_C=1e5),open('config_smoke.json','w'),indent=1)
