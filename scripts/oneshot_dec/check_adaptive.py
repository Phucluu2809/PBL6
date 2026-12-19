"""Independent integrity, counterfactual and reference-quality checks for round 2."""
from pathlib import Path
from itertools import product
import hashlib
import json
import numpy as np
from adaptive import CenteredGallery, describe, multi

OUT = Path(__file__).resolve().parents[2]/'runtime/shape_dec'


def synthetic():
    # A constant background cannot make a strong channel. Confirm no NaNs.
    b, w, e = [np.zeros((n, 5)) for n in (60, 90, 120)]
    quiet = describe(b, w, e)
    assert np.all(quiet.reliability == .2) and np.isfinite(multi(quiet, quiet))
    b[:, 0] = np.arange(60)
    w[:, 0] = 500
    t = describe(b, w, e)
    assert 0 < t.offset[0] <= t.noise[0]
    assert describe(b, -w, e).offset[0] == 0
    for bad in (w[:89], w*np.nan):
        try:
            describe(b, bad, e)
        except ValueError:
            continue
        raise AssertionError("Bad phase accepted")
    refs = np.eye(3)
    gallery = CenteredGallery(refs)
    again = gallery.score(refs[2])
    gallery.score(refs[0])
    assert gallery.score(refs[2]) == again
    np.testing.assert_allclose(CenteredGallery(refs[::-1]).score(refs[2])['G'], again['G'][::-1])
    np.testing.assert_allclose(CenteredGallery(refs+9).score(refs[2]+9)['G'], again['G'])


def hits(rows, m):
    return sum(r['pred'][m] == r['truth'] for r in rows)


def change(rows, before, after):
    a = sum(r['pred'][before] != r['truth'] == r['pred'][after] for r in rows)
    b = sum(r['pred'][before] == r['truth'] != r['pred'][after] for r in rows)
    return [a, b]


def audit():
    payload = json.loads((OUT/'adaptive_results.json').read_text(encoding='utf8'))
    old = (OUT/'architecture_results.json').read_bytes()
    assert hashlib.sha256(old).hexdigest() == payload['previous_sha256']
    first_round = json.loads(old)
    names = payload['order']
    all_rows, demo, stats, swaps, diagnostics = [], [], {}, [], {}
    for d, rec in payload['records'].items():
        trace = payload['traces'][d]
        bank = [sorted([k for k in trace if k.startswith(p)], key=lambda k: trace[k]['time'])
                for p in names]
        first = tuple(g[0] for g in bank)
        assert set(rec) == {' '.join(ref) for ref in product(*bank)}
        for key, rows in rec.items():
            refs = tuple(key.split())
            assert len(rows) == len(trace)-3
            assert {r['query'] for r in rows} == set(trace)-set(refs)
            prior = {r['query']: r for r in first_round[d][key]}
            for r in rows:
                q = r['query']
                assert r['truth'] == next(p for p in names if q.startswith(p))
                assert r['live'] == (refs == first and trace[q]['time'] >
                                     max(trace[k]['time'] for k in refs))
                for m, s in r['scores'].items():
                    assert len(s) == 3 and np.isfinite(s).all() and s.count(max(s)) == 1
                    assert names[np.argmax(s)] == r['pred'][m]
                assert all(r['pred'][m] == p for m, p in prior[q]['pred'].items())
        flat = [r for rows in rec.values() for r in rows]
        live = [r for r in flat if r['live']]
        assert len(flat) == {'4': 48, '18': 48, '19': 144}[d]
        assert len(live) == {'4': 4, '18': 3, '19': 6}[d]
        all_rows.extend(flat)
        demo.extend(live)
        unique = {}
        for key, rows in rec.items():
            for r in rows:
                for i, ref in enumerate(key.split()):
                    pair = tuple(sorted([ref, r['query']]))
                    unique[pair] = (names[i] == r['truth'], {
                        m: r['scores'][m][i] for m in ('V4', 'D', 'E', 'F', 'F_wait')
                    })
        assert len(unique) == len(trace)*(len(trace)-1)//2
        diagnostics[d] = dict(
            same_other={m: [float(np.mean([s[m] for same, s in unique.values() if same == v]))
                            for v in (True, False)] for m in ('V4', 'D', 'E', 'F', 'F_wait')},
            reliability=np.mean([t['reliability'] for t in trace.values()], 0).tolist(),
            shifted=int(np.count_nonzero([t['offset'] for t in trace.values()])))
        for m in live[0]['pred']:
            counts = [hits(rows, m) for rows in rec.values()]
            stats.setdefault(m, {})[d] = dict(live=hits(live, m), total=sum(counts),
                                               low=min(counts), high=max(counts))
        # Swap one reference, keeping all other references and later queries identical.
        for i, pool in enumerate(bank):
            alt = list(first)
            alt[i] = pool[1]
            end = max(trace[k]['time'] for k in alt)
            later = lambda r: trace[r['query']]['time'] > end
            base = list(filter(later, live))
            new = list(filter(later, rec[' '.join(alt)]))
            assert [r['query'] for r in base] == [r['query'] for r in new]
            if base:
                q1, q2 = [float(np.mean(trace[k]['reliability'])) for k in pool[:2]]
                swaps.append(dict(day=d, person=names[i], quality=[q1, q2], n=len(base),
                                  original=hits(base, 'V4'), second=hits(new, 'V4'),
                                  chosen=hits(new if q2 > q1 else base, 'V4')))
        print(d, 'weights', np.round(np.mean([t['reliability'] for t in trace.values()], 0), 3),
              'adjusted', np.count_nonzero([t['offset'] for t in trace.values()]))
    assert len(demo) == 13 and len(all_rows) == 240
    for m, days in stats.items():
        base = 'Multi' if m.startswith('D') else 'V4'
        cm = [[sum(r['truth'] == p and r['pred'][m] == v for r in demo) for v in names] for p in names]
        days.update(cm=cm, demo_change=change(demo, base, m), all_change=change(all_rows, base, m),
                    baseline=base, live=hits(demo, m), total=hits(all_rows, m))
        if m in ['V4', 'D', 'E', 'F', 'G', 'E_weight', 'Amp', 'F_wait']:
            print(m, cm, days['demo_change'], days['all_change'],
                  [(days[d]['low'], days[d]['high']) for d in ('4','18','19')])
    print('swaps', swaps)
    result = dict(metrics=stats, swaps=swaps, diagnostics=diagnostics)
    (OUT/'adaptive_summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2),
                                              encoding='utf8')
    print('OK: 48 galleries, 240 decisions per model, 13 chronological queries')


if __name__ == '__main__':
    synthetic()
    audit()
