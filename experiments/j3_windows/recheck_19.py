"""Replay the 19 December web session with every one-shot gallery and segment count."""
import json
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "delivery/RoboNose_J3_55"), str(ROOT)]
from j3.session import load, calibration, quality_info
from j3.calibration import transform
from j3.pairwise_model import PairwiseAdaptiveMatcher
from robonose_s3.l2_web import catalog, read


def run():
    ids = read(ROOT / "runtime/session_quality/results.json")["19"]["ids"]
    rows, paths = catalog()
    trials = {k: load(paths[uid]) for k, uid in ids.items()}
    assert len({(t.boot, t.quality.session) for t in trials.values()}) == 1
    assert len({t.signal_id for t in trials.values()}) == 9
    names = {row["id"]: row for row in rows}
    stats = {k: dict(time=names[uid]["time"][11:19], **quality_info(trials[k])) for k, uid in ids.items()}
    groups = list(product(*[[k for k in ids if k.startswith(p)] for p in "DPT"]))
    assert len(groups) == 24
    old = read(ROOT / "delivery/J3_6_120/decisions.json")
    results = {}
    for n in range(6, 121):
        cal = calibration(n)
        encoded = {k: transform(t.signals, cal)[1] for k, t in trials.items()}
        expected = {(tuple(r["ref"]), r["query"]):r["prediction"] for r in old[str(n)] if r["day"] == "19"}
        assert len(expected) == 144
        cases = {}
        for group in groups:
            refs = sorted(group, key=lambda k: trials[k].start)
            model = PairwiseAdaptiveMatcher(cal, mode="only_time")
            model.enroll([dict(sid=trials[k].quality.session, id=ids[k], person=k[0],
                               sha=trials[k].quality.sha, signals=trials[k].signals) for k in refs])
            cutoff = max(trials[k].end for k in group)
            predictions = {k:model.score(x)["pred"] for k,x in encoded.items() if k not in group}
            assert all(v == expected[group,k] for k,v in predictions.items())
            after = [k for k in predictions if trials[k].start > cutoff]
            cases[" ".join(group)] = dict(pred=predictions, hits=sum(k[0]==v for k,v in predictions.items()),
                                         after=after,live=sum(k[0]==predictions[k] for k in after))
        results[n] = cases
        if n%20 == 0:
            print(n, flush=True)
    dest = ROOT / "runtime/handoff_j3/recheck_19.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(dict(samples=stats, results=results), ensure_ascii=False), encoding="utf8")
    print("Verified", len(results)*144, "predictions")


if __name__ == "__main__":
    run()
