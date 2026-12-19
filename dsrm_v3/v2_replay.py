from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
R=D.parent
sys.path.insert(0,str(R))
from BAN_GIAO_ROBONOSE_DSRM.dsrm.v2 import match_v2
def read(p):return json.loads(p.read_text(encoding='utf8'))
q=read(R/'runtime/ensemble/one_shot_open_set/results.json')['queries']
ids=q['demo_after_enrollment']['gallery_bme_capped'][0]['gallery']
pkg=R/'person_classifier_dec01_04/ten_people/RoboNose_Delta'
refs={x['person']:pkg/'data'/x['source'] for x in read(D/'dec/base/lock.json')['train'] if x['uuid'] in ids}
paths={read(p)['trial_id']:p.parent for base in (R/'data/test',pkg/'TEST_3_NGUOI') for p in base.rglob('metadata.json') if 'trial_id' in read(p)}
out=[]
for r in read(D/'scores.json')['cases']:
    a,b=[match_v2(paths[r['uuid']],refs,kinetic=k) for k in (False,True)]
    assert a['inputs']['query']['raw_sha256']==r['sha256']
    out.append([r['person'],a['candidate'],a['research_decision'],b['research_decision']])
print(out)
(D/'v2_replay.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')
