"""Audit the first enrollment in each session using raw signals and frozen V4."""
import json
import os
import sys

import numpy as np
import torch
from dataset import groups, ROOT, trio, keys

out = ROOT/'runtime/shape_dec'
os.environ.setdefault('MPLCONFIGDIR', str(out/'mpl'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, str(ROOT/'runtime/pi_demo_review/BAN_GIAO_ROBONOSE_3_MODELS'))
from predict import TrialModel
from preprocess import CHANNEL_KEYS

channels = ['A0', 'A1', 'A2', 'A3', 'Gas', 'RH']


def variants(model, raw):
    arrays, info = model.preprocessor.prepare(raw.parent)
    assert info['baseline_reference'] == 'median_all_60_baseline'
    base = model.encode_prepared(arrays).numpy().reshape(3, 64)
    out = {'full': base}
    pre = model.preprocessor
    source, gain, target = pre.alignment
    for i, ch in enumerate(channels):
        # Suppress only the delta response, not the recorded baseline context.
        response = arrays['response'].copy()
        response[i] = 0.
        aligned = (response-source)*gain+target
        x = ((aligned-pre.center)/pre.scale).astype('float32')
        out[ch] = model.encode_prepared(dict(arrays, model_input=x)).numpy().reshape(3, 64)
    return out


def audit():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    assert CHANNEL_KEYS == tuple(k for k, _ in keys)
    model = TrialModel('v4')
    prev = json.loads((out/'adaptive_results.json').read_text(encoding='utf8'))
    result = {}
    selected = {}
    for day in (4, 18, 19):
        rows = sorted([t for t in groups[day] if t['p'] in trio], key=lambda t: t['time'])
        assert len({t['s'] for t in rows}) == 1
        refs = [next(t for t in rows if t['p']==p) for p in trio]
        key = ' '.join(t['label'] for t in refs)
        old = {r['query']:r for r in prev['records'][str(day)][key]}
        traces = {}
        ids = []
        vec = {}
        for t in rows:
            raw = ROOT/t['path']
            k = t['label']
            m = json.loads(raw.with_name('metadata.json').read_text(encoding='utf-8-sig'))
            assert m['session_id']==rows[0]['s'] and t['sha']==prev['traces'][str(day)][k]['sha']
            assert m['index'] not in ids
            ids.append(m['index'])
            vec[k] = variants(model, raw)
            traces[k] = dict(index=m['index'], time=t['time'], trial=t['id'], name=t['name'],
                             base=t['base'].tolist(), late=t['late'].tolist(),
                             wait_shift=(t['pre']-t['base']).tolist(),
                             exposure_from_wait=(t['late']-t['pre']+t['base']).tolist())
        assert ids==sorted(ids)
        exemplar = {4:'Phúc2', 18:'Phúc3', 19:'Dương2'}[day]
        selected[day] = refs+[next(t for t in rows if t['label']==exemplar)]
        queries = {}
        for k, r in old.items():
            scores = {}
            for ch in vec[k]:
                contributions = np.stack([(vec[k][ch]*vec[t['label']][ch]).sum(1) for t in refs])
                scores[ch] = contributions.sum(1).tolist()
                if ch == 'full':
                    parts = contributions.T
                    np.testing.assert_allclose(scores[ch], r['scores']['V4'], atol=1e-6)
            live = traces[k]['index']>max(traces[t['label']]['index'] for t in refs)
            assert live == r['live']
            winners = {ch:trio[int(np.argmax(s))] for ch,s in scores.items()}
            queries[k] = dict(live=live, truth=r['truth'], scores=scores, prediction=winners,
                              contributions=parts.tolist(), old_predictions=r['pred'])
            print(day,k, ''.join(v[0] for v in winners.values()), 'branch',
                  ''.join(trio[int(np.argmax(s))][0] for s in parts),np.round(parts,3).tolist())
        result[day] = dict(session_id=rows[0]['s'], refs=key, signals=traces, queries=queries)
    assert sum(len(v['queries']) for v in result.values())==14
    assert sum(q['live'] for v in result.values() for q in v['queries'].values())==13
    (out/'session_errors.json').write_text(json.dumps(dict(order=trio, channels=channels, sessions=result),
        ensure_ascii=False, indent=1, allow_nan=False), encoding='utf8')
    return selected


def plot(selected):
    fig, axes = plt.subplots(3, 3, figsize=(13.5,9))
    fig.subplots_adjust(left=.078, right=.975, top=.84, bottom=.105, hspace=.65, wspace=.24)
    fig.text(.045,.95,'Tín hiệu của một lượt kiểm tra so với ba mẫu chuẩn cùng phiên',
             fontsize=19, weight='bold', color='#142e46')
    fig.text(.045,.908,'Trừ trung vị 30 giây cuối BASELINE  •  Trung vị mỗi 5 giây  •  Vùng xám là WAIT  •  Mốc 0 là đầu EXPOSURE',
             fontsize=11, color='#41596b')
    for i,(day,rows) in enumerate(selected.items()):
        for j,c in enumerate((3,4,5)):
            ax = axes[i,j]
            ax.axvspan(-90,0,color='#ebeff2')
            ax.axhline(0,color='#85929d',lw=.7)
            ax.axvline(0,color='#82919e',lw=.8)
            for idx,t in enumerate(rows):
                x = np.vstack((t['W'][-90:], t['E']))[:,c]-t['base'][c]
                ax.plot(np.arange(-87.5,120,5),np.median(x.reshape(-1,5),axis=1),
                        lw=2.5 if idx==3 else 1.5,ls='--' if idx==3 else '-',
                        color=['#0871ad','#cd621b','#138269','#241c34'][idx],label=t['label'])
            ax.set_xlim(-90,120)
            ax.set_xticks([-90,-60,-30,0,30,60,90,120])
            ax.spines[['right','top']].set_visible(False)
            ax.tick_params(labelsize=9)
            ax.set_title(f'{day:02}/12  ·  '+['A3 (mV)','Gas (100 × Δ ln R)','RH (điểm %)'][j],
                         loc='left',fontsize=11,weight='bold',color='#142e46')
            if j==1:
                ax.legend(ncol=4,loc='upper center',bbox_to_anchor=(.5,-.16),frameon=False,
                          fontsize=10,handlelength=2.5)
    fig.text(.045,.015,'Thời gian tính bằng giây. Mỗi ô có thang dọc riêng. Nét đứt là mẫu cần nhận diện.',
             color='#41596b',fontsize=10)
    fig.savefig(ROOT/'docs/one_shot_session_traces.png',dpi=135)
    plt.close(fig)


if __name__=='__main__':
    plot(audit())
