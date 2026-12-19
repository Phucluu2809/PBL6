"""Read the old benchmark as a locked comparator, save round 2 separately."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import torch

from dataset import ROOT, groups, trio, keys
from adaptive import describe, v4_vectors, encode_phases, compare, CenteredGallery

sys.path.insert(0, str(ROOT/'runtime/pi_demo_review/BAN_GIAO_ROBONOSE_3_MODELS'))
from predict import TrialModel
from preprocess import CHANNEL_KEYS

OUT = ROOT/'runtime/shape_dec'


def evaluate():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    assert tuple(k for k, _ in keys) == tuple(CHANNEL_KEYS)
    old_bytes = (OUT/'architecture_results.json').read_bytes()
    old = json.loads(old_bytes)
    pi = json.loads(Path(__file__).with_name('pi_reference.json').read_text(encoding='utf8'))
    model = TrialModel('v4')
    records = {}
    traces = {}
    for d in (4, 18, 19):
        g = [t for t in groups[d] if t['p'] in trio]
        assert len({t['s'] for t in g}) == 1
        by = {t['label']: t for t in g}
        bank = [[t['label'] for t in g if t['p'] == p] for p in trio]
        trace = {}
        encoded = {}
        phases = {}
        for k, t in by.items():
            assert pi['hashes'][t['id']] == t['sha']
            trace[k] = describe(t['B'], t['W'], t['E'])
            arrays, _ = model.preprocessor.prepare((ROOT/t['path']).parent)
            encoded[k] = v4_vectors(model, arrays, trace[k])
            phases[k] = encode_phases(trace[k])
        traces[d] = {k: dict(time=t['time'], sha=t['sha'], offset=trace[k].offset.tolist(),
                             reliability=trace[k].reliability.tolist(), noise=trace[k].noise.tolist())
                     for k, t in by.items()}
        table = {(q, r): compare(trace[q], trace[r], encoded[q], encoded[r], phases[q], phases[r])
                 for q, r in itertools.permutations(by, 2)}
        for q, r in table:
            for m, score in table[q, r].items():
                if m not in ('Amp', 'Time'):
                    assert abs(score - table[r, q][m]) < 1e-6
        for refs in itertools.product(*bank):
            key = ' '.join(refs)
            previous = {r['query']: r for r in old[str(d)][key]}
            assert set(previous) == set(by) - set(refs)
            output = records.setdefault(d, {})[key] = []
            gallery = CenteredGallery([encoded[r]['V4'] for r in refs])
            for q in by:
                if q in refs:
                    continue
                scores = {m: [table[q, r][m] for r in refs] for m in table[q, refs[0]]}
                scores.update(gallery.score(encoded[q]['V4']))
                assert np.isfinite(list(scores.values())).all()
                pred = {m: trio[np.argmax(s)] for m, s in scores.items()}
                prev = previous[q]
                for m, baseline in [('D_base', 'Multi'), ('V4', 'V4')]:
                    np.testing.assert_allclose(scores[m], prev['scores'][baseline], atol=2e-6)
                    assert pred[m] == prev['pred'][baseline]
                pred.update(prev['pred'])
                after = by[q]['time'] > max(by[r]['time'] for r in refs)
                assert after == prev['live'] and prev['truth'] == by[q]['p']
                live = after and refs == tuple(b[0] for b in bank)
                output.append(dict(query=q, truth=by[q]['p'], live=live, pred=pred, scores=scores))
    data = dict(previous_sha256=hashlib.sha256(old_bytes).hexdigest(), order=trio,
                traces=traces, records=records)
    (OUT/'adaptive_results.json').write_text(json.dumps(data, ensure_ascii=False, indent=1,
                                                       allow_nan=False), encoding='utf8')
    print('Compared all original Multi and V4 scores against round 1.')


if __name__ == '__main__':
    evaluate()
