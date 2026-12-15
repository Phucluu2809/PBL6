"""Isolate GMD vetoes and compare frozen V3/V4/F36 membership representations."""

from collections import Counter, defaultdict
import json

import numpy as np
import torch
from torch.nn import functional as F

from models_v5.december import TEST_DAYS
from scripts.benchmark_baseline_v5 import apply_alignment
from scripts.benchmark_open_set_next import Benchmark, Case, SELECTORS, RULES, decide_row, gallery_scenarios
from scripts.benchmark_open_set_next import legacy_cutoffs, setup, write_csv, write_json
from scripts.benchmark_unknown_membership import Detector, grid, memberships, native_cases, novel_cases, prototypes


TARGETS = (.10, .25, .50)
STRESS_TARGET = (.25,)
METHODS = ("f36_nearest", "v3_nearest", "v3_prototype", "v4_nearest", "v4_prototype",
           "multi_mean", "multi_min", "f36_hard_only", "legacy_impostor")
VERIFIERS = ("no_a1", "radius", "capped")
VETOES = ("gallery_pass", "candidate_pass", "candidate_unique", "hard_evidence_only")


def unit_embeddings(bench):
    """Recreate the exact V3 and weighted V4 embeddings used by the selector."""
    inputs = bench.inputs
    states = bench.matrix[-1]
    tensors = []
    for front, state in zip(inputs.fronts[:2], states[:2], strict=True):
        x = apply_alignment(front, tuple(np.asarray(value) for value in state["alignment"]))
        tensors.append(torch.from_numpy(((x - inputs.encoder.center) / inputs.encoder.scale).astype("float32")))
    x3, x4 = tensors
    cnn = inputs.encoder.model.eval()
    with torch.inference_mode():
        v3 = F.normalize(cnn.encode(inputs.v3(inputs.context, x3)), dim=1)
        v4 = torch.cat([np.sqrt(w) * F.normalize(cnn.encode(x), dim=1)
                        for w, x in zip(inputs.weights,
                                       (x4, inputs.v4a(inputs.context, x4), inputs.v4b(inputs.context, x4)),
                                       strict=True)], dim=1)
    embeddings = {"v3": v3.numpy(), "v4": v4.numpy()}
    for i, value in enumerate(embeddings.values()):
        np.testing.assert_allclose(value @ value.T, bench.matrix[0][..., i], rtol=1e-5, atol=1e-6)
    return embeddings


def combine_identity_scores(v3, v4, f36, scales):
    if set(v3) != set(v4) or set(v3) != set(f36):
        raise ValueError("Each fused score requires evidence for the same identity in all representations.")
    def z(value, key):
        center, spread = scales[key]
        return (value - center) / spread

    cnn = {p: .5 * (z(v3[p], "v3") + z(v4[p], "v4")) for p in v3}
    stats = {p: z(f36[p], "f36") for p in v3}
    return ({p: .5 * (cnn[p] + stats[p]) for p in v3},
            {p: min(cnn[p], stats[p]) for p in v3})


def veto_rule(rule, candidate, supported):
    if rule == "gallery_pass":
        return bool(supported)
    if rule in ("candidate_pass", "hard_evidence_only"):
        return candidate in supported
    if rule == "candidate_unique":
        return supported == (candidate,)
    raise ValueError(f"Unknown veto rule: {rule}")


def restrict_gallery(inputs, case, enrolled, *, people_limit=None, references_per_person=None):
    """Deterministic gallery stress variant. Sample only existing gallery references."""
    by_person = defaultdict(list)
    for j in case.gallery:
        by_person[inputs.trials[j].label].append(j)
    target = inputs.trials[case.query].label
    people = sorted(by_person, key=lambda p: min(inputs.trials[j].id for j in by_person[p]))
    if people_limit is not None and len(people) > people_limit:
        if enrolled:
            people = [target, *[p for p in people if p != target][:people_limit - 1]]
        else:
            people = people[:people_limit]
    allowed = set()
    for person in people:
        # Give distinct sessions first choice, breaking ties with stable trial UUID.
        ordered = sorted(by_person[person], key=lambda j: inputs.trials[j].id)
        unique, repeated, sessions = [], [], set()
        for j in ordered:
            session = inputs.trials[j].session
            (repeated if session in sessions else unique).append(j)
            sessions.add(session)
        allowed.update((unique + repeated)[:references_per_person])
    return Case(case.query, tuple(j for j in case.gallery if j in allowed), case.protocol)


class Evidence:
    def __init__(self, bench):
        self.bench = bench
        self.trials = bench.inputs.trials
        self.embeddings = unit_embeddings(bench)
        self.detector = Detector(bench, native_cases(bench))
        self.cache = {}
        self.prototype_cache = {}
        archive = bench.inputs.train
        # Fixed archive scale from cross-session reference pairs, never query-relative.
        different = np.asarray([[self.trials[i].session != self.trials[j].session
                                and self.trials[i].day != self.trials[j].day for j in archive]
                                for i in archive])
        self.scales = {}
        for i, name in enumerate(("v3", "v4", "f36")):
            values = bench.matrix[0][np.ix_(archive, archive, [i])][..., 0][different]
            self.scales[name] = (float(np.mean(values)), max(float(np.std(values)), 1e-6))

    def score(self, case, enrolled):
        key = case, enrolled
        if key in self.cache:
            return self.cache[key]
        row = self.bench.build(case, enrolled)
        raw = self.bench.matrix[0][case.query, list(case.gallery)]
        scores = {}
        labels = np.asarray(row.labels)
        for i, method in enumerate(("v3_nearest", "v4_nearest", "f36_nearest")):
            scores[method] = {p: float(raw[labels == p, i].max()) for p in row.people}
        for name, arrays in self.embeddings.items():
            key_proto = (name, case.gallery)
            if key_proto not in self.prototype_cache:
                self.prototype_cache[key_proto] = prototypes(self.trials, arrays, case.gallery)
            per_person = self.prototype_cache[key_proto]
            scores[name + "_prototype"] = {
                p: max(float(arrays[case.query] @ (value / max(float(np.linalg.norm(value)), 1e-9)))
                       for value, _ in samples)
                for p, samples in per_person.items()}
        scores["multi_mean"], scores["multi_min"] = combine_identity_scores(
            scores["v3_nearest"], scores["v4_nearest"], scores["f36_nearest"], self.scales)
        old, detail = self.detector.score(case)
        scores["legacy_impostor"] = old["impostor"]
        scores["f36_hard_only"] = {p: values["impostor"] for p, values in detail["cohort"].items()}
        self.cache[key] = row, scores
        return row, scores


def detector_threshold(rows, method, target):
    known = np.array([r.enrolled for r, _ in rows])
    values = np.array([max(scores[method].values()) for _, scores in rows])
    if not known.any() or known.all():
        raise ValueError("Membership calibration requires both enrolled and unknown searches.")
    feasible = []
    for t in grid(values):
        hit = values >= t
        false_pass = int((hit & ~known).sum())
        if false_pass / int((~known).sum()) <= target:
            feasible.append((int((hit & known).sum()), -false_pass, -t, t))
    return max(feasible)[-1]


def analyze(bench):
    inputs = bench.inputs
    evidence = Evidence(bench)
    modes = {"original": (None, None, TARGETS), "two_refs": (None, 2, STRESS_TARGET),
             "four_people_two_refs": (4, 2, STRESS_TARGET)}
    output, traces, grouped = [], [], defaultdict(Counter)
    for day in TEST_DAYS:
        others = set(TEST_DAYS) - {day}
        held = {t.session for t in inputs.trials if t.day == day}
        source = inputs.protocols["december_cross"]
        fit, _ = gallery_scenarios(inputs, (c for c in source if inputs.trials[c.query].day in others
                                            and inputs.trials[c.query].session not in held), others, held)
        test, _ = gallery_scenarios(inputs, (c for c in source if inputs.trials[c.query].day == day), others, held)
        cohorts = {"cross": test}
        if day == TEST_DAYS[-1]:
            cohorts["same_session"], _ = gallery_scenarios(inputs, inputs.protocols["december_verify"], {day})
            cohorts["unknown_only"] = [(c, False) for c in novel_cases(inputs, day)]
        for scenario, (max_people, max_refs, targets) in modes.items():
            def prepare(rows):
                return [evidence.score(restrict_gallery(inputs, case, enrolled, people_limit=max_people,
                                                        references_per_person=max_refs), enrolled)
                        for case, enrolled in rows]

            train = prepare(fit)
            evaluations = {name: prepare(rows) for name, rows in cohorts.items()}
            for target in targets:
                cutoffs = {m: detector_threshold(train, m, target) for m in METHODS}
                anchors = {(s, v): legacy_cutoffs([r for r, _ in train], s, v, target)
                           for s in SELECTORS for v in VERIFIERS}
                for cohort, searches in evaluations.items():
                    for r, scores in searches:
                        traces.append({"day": day, "scenario": scenario, "cohort": cohort, "target": target,
                                       "uuid": r.trial.id, "enrolled": r.enrolled, "true_label": r.label,
                                       "gallery": dict(zip(r.references, r.labels, strict=True)),
                                       "ranking_top1": {s: next(iter(c), None) for s, c in r.candidates.items()},
                                       "scores": scores, "detector_cutoffs": cutoffs})
                    for detector in METHODS:
                        supported = [memberships(scores[detector], cutoffs[detector]) for _, scores in searches]
                        record = Counter(known=0, unknown=0, member_known=0, member_unknown=0)
                        for (row, _), people in zip(searches, supported, strict=True):
                            label = "known" if row.enrolled else "unknown"
                            record[label] += 1
                            record["member_" + label] += bool(people)
                        grouped[scenario, cohort, target, detector, "detector_only", "", ""].update(record)
                        for selector in SELECTORS:
                            for verifier in VERIFIERS:
                                for rule in (("hard_evidence_only",) if detector == "f36_hard_only" else
                                             ("gallery_pass", "candidate_pass", "candidate_unique")):
                                    stats = Counter(known=0, unknown=0, known_correct=0, unknown_false_accept=0,
                                                    known_wrong_accept=0, lost_known_correct=0, blocked_unknown=0)
                                    for (row, _), people in zip(searches, supported, strict=True):
                                        state, candidate = decide_row(row, selector, RULES[verifier],
                                                                      anchors[selector, verifier])
                                        accepted = state == "KNOWN" and veto_rule(rule, candidate, people)
                                        stats["known" if row.enrolled else "unknown"] += 1
                                        stats["known_correct"] += row.enrolled and accepted and candidate == row.label
                                        stats["unknown_false_accept"] += not row.enrolled and accepted
                                        stats["known_wrong_accept"] += row.enrolled and accepted and candidate != row.label
                                        stats["lost_known_correct"] += (row.enrolled and state == "KNOWN"
                                                                       and candidate == row.label and not accepted)
                                        stats["blocked_unknown"] += not row.enrolled and state == "KNOWN" and not accepted
                                    grouped[scenario, cohort, target, detector, rule, selector, verifier].update(stats)
                                    output.append({"day": day, "scenario": scenario, "cohort": cohort, "target": target,
                                                   "detector": detector, "rule": rule, "selector": selector,
                                                   "verifier": verifier, "cutoff": cutoffs[detector], **stats})
    fields = ("known", "unknown", "member_known", "member_unknown", "known_correct", "unknown_false_accept",
              "known_wrong_accept", "lost_known_correct", "blocked_unknown")
    pooled = [{"scenario": a, "cohort": c, "target": t, "detector": m, "rule": r,
               "selector": s, "verifier": v, **{k: counts[k] for k in fields}}
              for (a, c, t, m, r, s, v), counts in grouped.items()]
    return pooled, output, traces, evidence.scales


def main():
    output, benchmark = setup()
    pooled, folds, traces, scales = analyze(benchmark)
    write_json(output / "membership_multirep.json", {"parameters": benchmark.parameters,
                                                     "archive_score_scales": scales, "results": pooled,
                                                     "folds": folds, "traces": traces})
    write_csv(output / "membership_multirep.csv", pooled)
    print(f"Wrote {len(folds)} calibrated policy rows and {len(traces)} query traces.")


if __name__ == "__main__":
    main()
