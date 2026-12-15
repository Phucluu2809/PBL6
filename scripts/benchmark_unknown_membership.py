"""System-wide open-set membership benchmark after all five existing selectors."""

from collections import defaultdict
from dataclasses import dataclass
from itertools import product

import numpy as np

from models_v5.december import TEST_DAYS
from scripts.benchmark_open_set_next import (
    SELECTORS, RULES, Case, add_rates, find_cutoffs, gallery_scenarios, legacy_cutoffs,
    score_vector, setup, write_csv, write_json,
)
from scripts.benchmark_three_model_ensemble import cases


TARGETS = (0., .10, .25, .50)
METHODS = ("nearest", "single", "session", "session_no_a1", "diagonal", "mahalanobis_nearest",
           "mahalanobis", "genuine_absolute", "impostor")
VERIFIERS = ("no_a1", "radius", "capped", "margin_or", "margin_and")


@dataclass(frozen=True)
class Search:
    case: Case
    row: object
    membership: dict
    details: dict


def prototypes(trials, features, refs, *, per_session=True):
    groups = defaultdict(list)
    for j in refs:
        trial = trials[j]
        groups[trial.label, trial.session].append(j)
    result = defaultdict(list)
    for (label, _), indices in groups.items():
        result[label].append((features[indices].mean(axis=0), tuple(indices)))
    if not per_session:
        return {p: [(np.mean([x for x, _ in rows], axis=0),
                     tuple(j for _, indices in rows for j in indices))] for p, rows in result.items()}
    return dict(result)


def shrink_covariance(residuals, weights, shrink):
    weights = np.asarray(weights, dtype=float)
    weights /= weights.sum()
    # Second moment about genuine zero, with a diagonal shrinkage target.
    moment = (residuals * weights[:, None]).T @ residuals
    diagonal = np.diag(np.diag(moment))
    floor = max(1e-6, 1e-3 * float(np.median(np.diag(moment))))
    return (1 - shrink) * moment + shrink * diagonal + floor * np.eye(moment.shape[0])


def memberships(scores, threshold):
    if not scores or threshold is None:
        return ()
    return tuple(p for p, score in scores.items() if score >= threshold)


def system_decision(candidate, supported, verifier_pass, *, mode):
    if not supported:
        return "UNKNOWN", None
    if mode == "detector":
        return "MEMBER_EVIDENCE", None
    if supported == (candidate,) and verifier_pass:
        return "KNOWN", candidate
    return "UNCERTAIN", None


def novel_cases(inputs, day):
    held_sessions = {trial.session for trial in inputs.trials if trial.day == day}
    output = []
    for c in inputs.protocols["december_cross"]:
        trial = inputs.trials[c.query]
        if trial.day != day:
            continue
        refs = tuple(j for j in c.gallery if inputs.trials[j].day != day
                     and inputs.trials[j].session not in held_sessions)
        people = {inputs.trials[j].label for j in refs}
        if len(people) >= 2 and trial.label not in people:
            output.append(Case(c.query, refs, "gallery_unknown_only"))
    return output


class Detector:
    def __init__(self, bench, archive_cases):
        self.trials = bench.inputs.trials
        self.features = np.asarray(bench.matrix[4], dtype=float)
        self.cache = {}
        residuals, groups = [], []
        for c in archive_cases:
            q = self.trials[c.query]
            if any(self.trials[j].session == q.session or self.trials[j].day == q.day for j in c.gallery):
                raise ValueError("Archive query day/session also in fit gallery.")
            matched = self.prototypes(c.gallery).get(q.label)
            if matched:
                # One residual per query; equal total weight for each person/session.
                residuals.append(self.features[c.query] - np.mean([p for p, _ in matched], axis=0))
                groups.append((q.label, q.session))
        if len(set(groups)) < 2:
            raise ValueError("Insufficient genuine archive sessions.")
        count = {g: groups.count(g) for g in set(groups)}
        people_count = {p: sum(g[0] == p for g in count) for p, _ in count}
        weights = [1 / (count[g] * people_count[g[0]]) for g in groups]
        self.covariance = {name: shrink_covariance(np.stack(residuals), weights, alpha)
                           for name, alpha in (("diagonal", 1.), ("mahalanobis", .75))}
        # Background is fitted only from archive queries. Keep the hardest three identities
        # per query after removing the true person, then aggregate by query session.
        genuine, hard = defaultdict(list), defaultdict(list)
        for c in archive_cases:
            q = self.trials[c.query]
            score, _ = self.distance(c.query, c.gallery, "mahalanobis")
            if q.label in score:
                genuine[q.label, q.session].append(score[q.label])
            refs = tuple(j for j in c.gallery if self.trials[j].label != q.label)
            scores, _ = self.distance(c.query, refs, "mahalanobis")
            for p in sorted(scores, key=lambda p: (scores[p], p))[:3]:
                hard[p, q.session].append(scores[p])
        self.genuine = {key: float(np.median(v)) for key, v in genuine.items()}
        self.hard = {key: float(np.median(v)) for key, v in hard.items()}
        if not self.genuine or not self.hard:
            raise ValueError("Insufficient archive genuine or hard-impostor background.")
        self.global_genuine = float(np.median(list(self.genuine.values())))
        hard_all = np.asarray(list(self.hard.values()))
        self.global_hard = float(np.median(hard_all))
        self.global_scale = max(float(1.4826 * np.median(abs(hard_all - self.global_hard))), 1e-6)
        self.parameters = {"genuine_query_residuals": len(residuals), "genuine_identity_sessions": len(count),
                           "covariance": {k: v.tolist() for k, v in self.covariance.items()},
                           "covariance_condition": {k: float(np.linalg.cond(v)) for k, v in self.covariance.items()},
                           "global_genuine": self.global_genuine, "global_hard": self.global_hard,
                           "global_scale": self.global_scale, "hard_identity_session_groups": len(self.hard)}

    def prototypes(self, refs, *, per_session=True):
        key = (tuple(refs), per_session)
        if key not in self.cache:
            self.cache[key] = prototypes(self.trials, self.features, refs, per_session=per_session)
        return self.cache[key]

    def distance(self, q, refs, method):
        if method in ("nearest", "mahalanobis_nearest"):
            groups = defaultdict(list)
            for j in refs:
                groups[self.trials[j].label].append((self.features[j], (j,)))
        else:
            groups = self.prototypes(refs, per_session=method != "single")
        entries = [(p, prototype, indices) for p, samples in groups.items() for prototype, indices in samples]
        if not entries:
            return {}, {}
        delta = self.features[q] - np.stack([prototype for _, prototype, _ in entries])
        if method == "session_no_a1":
            delta = np.delete(delta, np.arange(6, 12), axis=1)
        covariance = self.covariance.get("mahalanobis" if method == "mahalanobis_nearest" else method)
        transformed = np.linalg.solve(covariance, delta.T).T if covariance is not None else delta
        values = np.sqrt(np.maximum(0., np.einsum("ij,ij->i", delta, transformed)))
        distances, support = {}, {}
        for (label, _, indices), distance in zip(entries, values, strict=True):
            if label not in distances or distance < distances[label]:
                distances[label] = float(distance)
                support[label] = tuple(self.trials[j].id for j in indices)
        return distances, support

    def stats(self, person):
        genuine = [v for (p, _), v in self.genuine.items() if p == person]
        hard = [v for (p, _), v in self.hard.items() if p == person]
        rg = (sum(genuine) + 4 * self.global_genuine) / (len(genuine) + 4)
        center = float(np.median(hard)) if hard else self.global_hard
        spread = float(1.4826 * np.median(abs(np.asarray(hard) - center))) if len(hard) >= 2 else self.global_scale
        location = (len(hard) * center + 4 * self.global_hard) / (len(hard) + 4)
        scale = max(.25 * self.global_scale, (len(hard) * spread + 4 * self.global_scale) / (len(hard) + 4))
        return {"genuine_radius": rg, "impostor_location": location, "impostor_scale": scale,
                "genuine_count": len(genuine), "impostor_count": len(hard),
                "fallback": not genuine or len(hard) < 2}

    def score(self, case):
        scores, details = {}, {}
        for method in METHODS[:-2]:
            distance, refs = self.distance(case.query, case.gallery, method)
            scores[method] = {p: -value for p, value in distance.items()}
            details[method] = {"distance": distance, "references": refs}
        scores["genuine_absolute"], scores["impostor"] = {}, {}
        values = {}
        for person, distance in details["mahalanobis"]["distance"].items():
            stats = self.stats(person)
            absolute = 1 - distance / max(self.global_genuine, 1e-6)
            genuine = 1 - distance / max(stats["genuine_radius"], 1e-6)
            impostor = (stats["impostor_location"] - distance) / stats["impostor_scale"]
            scores["genuine_absolute"][person] = min(absolute, genuine)
            scores["impostor"][person] = min(absolute, genuine, impostor)
            values[person] = {"distance": distance, **stats, "absolute": absolute,
                              "genuine": genuine, "impostor": impostor}
        details["cohort"] = values
        return scores, details


def slack(row, selector, method, anchors, scales):
    candidate = next(iter(row.candidates[selector]), None)
    if candidate is None:
        return None

    def branch(name):
        cutoff = anchors.get(name)
        if cutoff is None:
            return None
        score = score_vector(row, RULES[name], candidate)
        return min((v - t) / s for v, t, s in zip(score, cutoff, scales[name], strict=True))

    if method in RULES:
        return branch(method)
    a, b = branch("no_a1"), branch("radius")
    if a is None or b is None:
        return None
    return max(a, b) if method == "margin_or" else min(a, b)


def grid(values):
    values = sorted({float(v) for v in values if v is not None and np.isfinite(v)})
    return [*values, float(np.nextafter(values[-1], np.inf))] if values else []


def make_trials(bench, detector, cases_with_labels):
    return [Search(c, bench.build(c, enrolled), *detector.score(c)) for c, enrolled in cases_with_labels]


def measure(searches, outcomes):
    counters = dict.fromkeys(("known", "unknown", "known_correct", "known_wrong_accept", "unknown_false_accept",
                              "member_known", "member_unknown", "uncertain", "invalid", "no_candidate",
                              "known_rejected", "unknown_rejected", "uncalibrated"), 0)
    traces = []
    for search, (state, confirmed, supported, candidate) in zip(searches, outcomes, strict=True):
        row = search.row
        group = "known" if row.enrolled else "unknown"
        counters[group] += 1
        counters["member_" + group] += bool(supported) or state == "MEMBER_EVIDENCE"
        counters["known_correct"] += row.enrolled and confirmed == row.label
        counters["known_wrong_accept"] += row.enrolled and confirmed is not None and confirmed != row.label
        counters["unknown_false_accept"] += not row.enrolled and confirmed is not None
        counters["uncertain"] += state == "UNCERTAIN"
        counters["no_candidate"] += candidate is None and state != "MEMBER_EVIDENCE"
        counters["uncalibrated"] += state == "UNCALIBRATED"
        counters[group + "_rejected"] += state == "UNKNOWN"
        traces.append([state, confirmed, supported, candidate])
    return add_rates(counters), traces


def fit_policy(searches, selector, detector, method, anchor, scales, target, mode, *, fixed_slack=0.):
    known = np.asarray([s.row.enrolled for s in searches], dtype=bool)
    if not known.any() or known.all():
        return None
    candidates = [next(iter(s.row.candidates[selector]), None) for s in searches]
    correct = np.asarray([p == s.row.label for p, s in zip(candidates, searches, strict=True)])
    values = [s.membership[detector] for s in searches] if detector else [{} for s in searches]
    slacks = [slack(s.row, selector, method, anchor, scales) for s in searches] if method else []
    slack_values = np.asarray([v if v is not None else -np.inf for v in slacks])
    member_grid = grid(v for scores in values for v in scores.values()) if detector else [None]
    slack_grid = grid(slacks) if mode in ("joint", "margin") else [fixed_slack]
    if not member_grid or not slack_grid:
        return None
    if detector is None:
        allowed = np.ones((1, len(searches)), dtype=bool)
    else:
        support = []
        for threshold in member_grid:
            discovered = [memberships(s, threshold) for s in values]
            support.append([bool(p) for p in discovered] if mode == "detector" else
                           [p == (c,) for p, c in zip(discovered, candidates, strict=True)])
        allowed = np.asarray(support, dtype=bool)
    accepted = (allowed[:, None, :] if mode == "detector" else
                allowed[:, None, :] & (slack_values[None, :] >= np.asarray(slack_grid)[:, None])[None, :, :])
    false = (accepted & ~known).sum(axis=-1)
    right = (accepted & known & (True if mode == "detector" else correct)).sum(axis=-1)
    wrong = np.zeros_like(right) if mode == "detector" else (accepted & known & ~correct).sum(axis=-1)
    best = None
    for i, j in np.argwhere((false / int((~known).sum()) <= target) & (wrong == 0)):
        member_cutoff, slack_cutoff = member_grid[i], slack_grid[j]
        key = (right[i, j], -wrong[i, j], -false[i, j], -(member_cutoff or 0.), -slack_cutoff)
        if best is None or key > best[0]:
            best = key, (member_cutoff, slack_cutoff)
    return best[1] if best else None


def outcomes(searches, selector, detector, method, anchors, scales, cutoffs, *, mode):
    for search in searches:
        candidate = next(iter(search.row.candidates[selector]), None)
        if cutoffs is None:
            yield "UNCALIBRATED", None, (), candidate
            continue
        mt, vt = cutoffs
        supported = memberships(search.membership[detector], mt) if detector else ()
        evidence = slack(search.row, selector, method, anchors, scales) if method else None
        passed = evidence is not None and evidence >= vt
        if not detector:
            state, confirmed = ("KNOWN", candidate) if passed else ("UNCERTAIN", None)
        else:
            state, confirmed = system_decision(candidate, supported, passed, mode=mode)
        yield state, confirmed, supported, candidate


def native_cases(bench):
    inputs = bench.inputs
    archive = inputs.train
    archive_cases = cases(inputs.trials, archive, archive, "archive", cross_session=True)
    return [Case(c.query, tuple(j for j in c.gallery if inputs.trials[j].day != inputs.trials[c.query].day),
                 c.protocol) for c in archive_cases]


def run(bench):
    inputs = bench.inputs
    archive_cases = native_cases(bench)
    detector = Detector(bench, archive_cases)
    archive_rows, _ = gallery_scenarios(inputs, archive_cases, {inputs.trials[i].day for i in inputs.train})
    archive = [bench.build(c, enrolled) for c, enrolled in archive_rows]
    scales = {}
    for method in VERIFIERS[:3]:
        values = np.array([score_vector(r, RULES[method], p) for r in archive for p in r.people])
        scales[method] = np.maximum((np.quantile(values, .75, axis=0) - np.quantile(values, .25, axis=0)) / 1.349,
                                     1e-6).tolist()
    archive_anchors = {target: {selector: {m: find_cutoffs(archive, selector, RULES[m], target)
                                           for m in VERIFIERS[:3]} for selector in SELECTORS} for target in TARGETS}
    output, diagnostics, summary, curve = [], [], defaultdict(list), []
    for day in TEST_DAYS:
        others = set(TEST_DAYS) - {day}
        held = {t.session for t in inputs.trials if t.day == day}
        source = inputs.protocols["december_cross"]
        fit, _ = gallery_scenarios(inputs, (c for c in source if inputs.trials[c.query].day in others
                                            and inputs.trials[c.query].session not in held), others, held)
        test, _ = gallery_scenarios(inputs, (c for c in source if inputs.trials[c.query].day == day), others, held)
        cohorts = {"calibration": make_trials(bench, detector, fit), "cross": make_trials(bench, detector, test)}
        if day == TEST_DAYS[-1]:
            aux, _ = gallery_scenarios(inputs, inputs.protocols["december_verify"], {day})
            cohorts["same_session"] = make_trials(bench, detector, aux)
            cohorts["unknown_only"] = make_trials(bench, detector, [(c, False) for c in novel_cases(inputs, day)])
        assert all(inputs.trials[j].session not in held and inputs.trials[j].day != day
                   for c, _ in fit + test for j in c.gallery)
        assert all(inputs.trials[c.query].session not in held for c, _ in fit)
        for cohort, searches in cohorts.items():
            for i, s in enumerate(searches):
                r = s.row
                diagnostics.append({"fold": day, "cohort": cohort, "index": i, "uuid": r.trial.id,
                                    "session": r.trial.session, "enrolled": r.enrolled, "true_label": r.label,
                                    "gallery": dict(zip(r.references, r.labels, strict=True)),
                                    "gallery_sessions": [inputs.trials[j].session for j in s.case.gallery],
                                    "candidates": r.candidates, "membership": s.membership, "evidence": s.details,
                                    "verifier_scores": r.scores,
                                    "verifier_candidate_evidence": {
                                        selector: {m: score_vector(r, RULES[m], r.candidates[selector][0])
                                                   for m in VERIFIERS[:3]} if r.candidates[selector] else {}
                                        for selector in SELECTORS},
                                    "raw_v3_v4_f36": r.raw.tolist()})
        calibration = cohorts.pop("calibration")
        for method in METHODS:
            for threshold in grid(max(s.membership[method].values()) for s in calibration if s.membership[method]):
                known = [max(s.membership[method].values()) >= threshold for s in calibration if s.row.enrolled]
                unknown = [max(s.membership[method].values()) >= threshold for s in calibration if not s.row.enrolled]
                curve.append({"day": day, "detector": method, "threshold": threshold,
                              "known_pass": sum(known), "unknown_pass": sum(unknown),
                              "known": len(known), "unknown": len(unknown)})
        for target in TARGETS:
            anchor_rows = [s.row for s in calibration]
            local = {selector: {m: legacy_cutoffs(anchor_rows, selector, m, target) for m in VERIFIERS[:3]}
                     for selector in SELECTORS}
            inner = archive_anchors[target]
            margin_thresholds = {(selector, method): fit_policy(calibration, selector, None, method,
                                                               inner[selector], scales, target, "margin")
                                 for selector in SELECTORS for method in VERIFIERS[3:]}
            tasks = [("detector", "fixed_bme", d, None) for d in METHODS]
            tasks += [(mode, selector, d, v) for selector in SELECTORS for v in VERIFIERS
                      for mode, d in [("baseline", None), *((mode, d) for mode in ("veto", "joint")
                                                            for d in METHODS)]]
            for mode, selector, d, method in tasks:
                anchors = (inner if method in VERIFIERS[3:] else local)[selector] if method else {}
                actual_mode = "margin" if mode == "baseline" and method in ("margin_or", "margin_and") else mode
                if actual_mode == "baseline":
                    cutoffs = (None, 0.) if anchors[method] is not None else None
                elif mode == "veto" and method in ("margin_or", "margin_and"):
                    margin_cutoff = margin_thresholds[selector, method]
                    cutoffs = None if margin_cutoff is None else fit_policy(
                        calibration, selector, d, method, anchors, scales, target, mode,
                        fixed_slack=margin_cutoff[1])
                elif actual_mode == "margin":
                    cutoffs = margin_thresholds[selector, method]
                else:
                    cutoffs = fit_policy(calibration, selector, d, method, anchors, scales, target, actual_mode)
                calibration_stats, _ = measure(calibration, outcomes(calibration, selector, d, method,
                                                                     anchors, scales, cutoffs, mode=actual_mode))
                for cohort, searches in cohorts.items():
                    counts, results = measure(searches, outcomes(searches, selector, d, method,
                                                                  anchors, scales, cutoffs, mode=actual_mode))
                    key = (cohort, target, mode, selector, d, method)
                    summary[key].append(counts)
                    output.append({"day": day, "cohort": cohort, "target": target, "mode": mode, "selector": selector,
                                   "detector": d, "verifier": method, "cutoffs": cutoffs, "anchors": anchors,
                                   "calibration": calibration_stats, "metrics": counts, "outcomes": results})
        print(f"Completed held day {day}", flush=True)
    pooled = []
    for (cohort, target, mode, selector, d, method), samples in summary.items():
        counts = {k: sum(s[k] for s in samples) for k in samples[0] if k not in ("tpir", "fpir", "fnir")}
        pooled.append({"cohort": cohort, "target": target, "mode": mode, "selector": selector, "detector": d,
                       "verifier": method, **add_rates(counts)})
    return output, diagnostics, pooled, curve, {**detector.parameters, "slack_scales": scales}


def main():
    output, bench = setup()
    folds, diagnostics, pooled, curve, parameters = run(bench)
    write_json(output / "membership_results.json", {"parameters": {**bench.parameters, **parameters},
                                                    "results": pooled, "folds": folds, "membership_curve": curve})
    write_json(output / "membership_diagnostics.json", {"excluded_qc": bench.inputs.excluded, "queries": diagnostics})
    write_csv(output / "membership_results.csv", pooled)
    print(f"Wrote {len(folds)} fold/cohort policy results and {len(diagnostics)} reusable query traces.")


if __name__ == "__main__":
    main()
