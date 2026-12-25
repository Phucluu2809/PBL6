"""Offline J3 replay for 100 s of exposure. Times exclude manual transitions."""
import numpy as np

from experiments.j3_wait_sweep import (
    ROOT, build, digest, encode, evaluate, features, lock, stream, summarize, write_table,
)

OUT = ROOT / "runtime/j3_exposure100"
BASE, EXPOSURE, RECOVERY = 40, 100, 60


def main():
    data, tasks, _ = build()
    pairs = lock(data, tasks)
    streams = {k: stream(k, a, p)[0] for k, (a, p) in data.items()}
    original = {k: encode(a, 120) for k, (a, _) in data.items()}
    evaluate(pairs, original, original, "native", 270, 60, 90, 120, False)
    full = features(data, streams, (BASE, 40, 120))
    cuts = {w: features(data, streams, (BASE, w, EXPOSURE)) for w in range(46)}
    mask = np.isfinite(next(iter(cuts[40].values())))
    for k in data:
        np.testing.assert_array_equal(cuts[40][k][mask], full[k][mask])
        for v in cuts.values():
            np.testing.assert_array_equal(np.isfinite(v[k]), mask)
    print("Complete dimensions", mask.sum(), "/", len(mask))
    predictions, plans, offsets = [], [], []

    def score(w, e, q, ref, old=False):
        rows = evaluate(pairs, q, ref, "timed", BASE+w+e, BASE, w, e, old)
        report = dict(**summarize(rows), recovery=RECOVERY, cycle=BASE+w+e+RECOVERY,
                      test_all=sum(r["correct"] for r in rows if r["day"]==18),
                      day21_all=sum(r["correct"] for r in rows if r["day"]==21))
        return rows, report

    for w, e, v in [(40, 120, full)] + [(w, EXPOSURE, v) for w, v in cuts.items()]:
        for old in (False, True):
            rows, report = score(w, e, v, original if old else v, old)
            predictions.extend(rows)
            plans.append(report)
            if w % 5 == 0 or report["retained"] == 11:
                print(w, e, old, report["cycle"], report["retained"],
                      report["all_queries"], report["lost"], flush=True)
    assert plans[0]["retained"] == 11 and plans[0]["all_queries"] == "12/17"
    OUT.mkdir(exist_ok=True, parents=True)
    write_table(OUT/"plans.csv", plans)
    write_table(OUT/"predictions.csv", predictions)
    # Independent shifts in the two recording windows. Varying the start
    # also moves the end, keeping exactly 100 s each time.
    for rw, ref in cuts.items():
        for qw, query in cuts.items():
            if abs(rw-qw) <= 10 or (33 <= rw <= 43 and 25 <= qw <= 35):
                rows, report = score(qw, EXPOSURE, query, ref)
                offsets.append(dict(ref_wait=rw, query_wait=qw,
                                    ref_cycle=BASE+rw+EXPOSURE+RECOVERY, **report))
                if (rw,qw) == (38,30):
                    write_table(OUT/"ref38_query30.csv", [dict(ref_wait=rw, **r) for r in rows])
    for shift in (1, 2, 5):
        cases = [r for r in offsets if abs(r["ref_wait"]-38)<=shift
                 and abs(r["query_wait"]-30)<=shift]
        assert len(cases) == (2*shift+1)**2
        print("38/30", shift, sum(r["retained"]==11 for r in cases),
              len(cases), min(r["retained"] for r in cases))
    stability = []
    for w in range(5,41):
        grid = [r for r in offsets if max(abs(r[k]-w) for k in ("ref_wait","query_wait")) <= 5]
        assert len(grid) == 121
        stable = sum(r["retained"] == 11 for r in grid)
        fixed = sum(r["retained"] == 11 and r["ref_wait"] == w for r in grid)
        stability.append(dict(wait=w, cycle=BASE+w+EXPOSURE+RECOVERY, both_121=stable,
                              fixed_ref_11=fixed, worst_retained=min(r["retained"] for r in grid)))
    assert all(digest(p/"raw.csv")==a.quality.sha for a, p in data.values())
    write_table(OUT/"offsets.csv", offsets)
    write_table(OUT/"stability.csv", stability)


if __name__ == "__main__":
    main()
