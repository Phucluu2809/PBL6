"""Matched reference-count enrollment comparison on available recorded galleries."""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import torch

from scripts.audit_cross_session_signal import OUTPUT
from scripts.benchmark_cross_session_preprocessing import evaluate
from scripts.benchmark_open_set_next import Benchmark, write_json
from scripts.benchmark_three_model_ensemble import Case
from scripts.benchmark_unknown_softmin import SoftminEvidence, folds


SEEDS = (11, 29, 47)


def matched_references(trials, gallery, seed, *, count):
    """Return choices of equal size for identities eligible in both designs."""
    by_identity = defaultdict(lambda: defaultdict(list))
    for j in gallery:
        t = trials[j]
        by_identity[t.label][t.session].append(j)

    def key(value):
        return sha256(f"{seed}/{value}".encode()).hexdigest()

    matched = {}
    across_sessions = count if count == 2 else 3
    per_session = count // across_sessions
    for identity, sessions in by_identity.items():
        same = [s for s, items in sessions.items() if len(items) >= count]
        different = [s for s, items in sessions.items() if len(items) >= per_session]
        if not same or len(different) < across_sessions:
            continue
        order = lambda s: sorted(sessions[s], key=lambda j: key(trials[j].id))
        first = order(min(same, key=key))[:count]
        spread = [j for s in sorted(different, key=key)[:across_sessions] for j in order(s)[:per_session]]
        matched[identity] = first, spread
    return matched


def matched_cohort(inputs, pairs, seed, count):
    mine, removed = ([], []), []
    # Construct both known/lạ from the same eligible identity set per raw query.
    for case, known in pairs:
        if not known:
            continue
        trial = inputs.trials[case.query]
        matched = matched_references(inputs.trials, case.gallery, seed, count=count)
        if trial.label not in matched or len(matched) < 3:
            removed.append({"uuid": trial.id, "true_eligible": trial.label in matched,
                            "matched_identity_count": len(matched), "reason": "insufficient_matched_identity_or_competition"})
            continue
        for v in (0, 1):
            for enrolled in (True, False):
                selected = {j for who, choices in matched.items() if enrolled or who != trial.label for j in choices[v]}
                galleries = tuple(j for j in case.gallery if j in selected)
                mine[v].append((Case(case.query, galleries, case.protocol), enrolled))
    return mine, removed


def main():
    torch.set_num_threads(1)
    torch.manual_seed(42)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    bench = Benchmark(Path("data").resolve(strict=True))
    ev = SoftminEvidence(bench)
    protocol = list(folds(bench))
    inventory, experiments = [], []
    for count in (2, 6):
        for seed in SEEDS:
            matched_folds = ([], [])
            for day, cal, cohorts, _ in protocol:
                paired_cal, removed_cal = matched_cohort(bench.inputs, cal, seed, count)
                test, removed_test = matched_cohort(bench.inputs, cohorts["cross"], seed, count)
                inventory.append({"references_per_identity": count, "seed": seed, "day": day,
                                  "calibration_pairs": len(paired_cal[0]) // 2, "test_pairs": len(test[0]) // 2,
                                  "excluded_calibration": removed_cal, "excluded_test": removed_test})
                if paired_cal[0] and test[0]:
                    for k in (0, 1):
                        matched_folds[k].append((day, paired_cal[k], {"cross": test[k]}, {}))
            for k, design in enumerate(("same_session", "spread_sessions")):
                if matched_folds[k]:
                    trace, results = evaluate(bench, ev, matched_folds[k])
                    experiments.append({"references_per_identity": count, "design": design, "seed": seed,
                                        "results": results, "folds": trace})
    status = "RUN" if experiments else "UNAVAILABLE_NO_MATCHED_TEST_AND_CALIBRATION_GALLERY"
    write_json(OUTPUT / "enrollment_results.json", {"status": status, "seeds": SEEDS, "inventory": inventory,
               "experiments": experiments, "prospective_collection": "NOT_RUN"})
    print(f"Enrollment {status}; {len(experiments)} seed/design comparisons.")


if __name__ == "__main__":
    main()
