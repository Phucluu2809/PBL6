"""Prepare a frozen collection order and verify real pilot exports offline."""

import argparse
import csv
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from types import SimpleNamespace

import numpy as np

from robonose_s3.recorder import write_json
from robonose_s3.rescnn64 import _phase_values, _values
from scripts.audit_cross_session_signal import domain, file_manifest
from scripts.benchmark_one_shot_dsrm import load, phase_data


def plan_pilot(group, split, seed):
    rng = Random(seed)
    people = [f"{group}-{slot}" for slot in "ABCDEF"]
    slots = []

    def add(day, role, participant=None, position=None):
        slots.append({"slot": f"{group}-{len(slots)+1:02d}", "day": day, "role": role,
                      "participant": participant, "blank_position": position})

    for day in (1, 2):
        add(day, "blank", position="before")
        if day == 1:
            for person in people[:3]:
                add(day, "reference", person)
        known, unknown = people[:3] * 2, people[3:] * 2
        rng.shuffle(known)
        rng.shuffle(unknown)
        kinds = [(known, "known"), (unknown, "unknown")]
        if rng.randrange(2):
            kinds.reverse()
        for index in range(6):
            for queue, role in kinds:
                add(day, role, queue[index])
            if index == 2:
                add(day, "blank", position="mid_after_recovery")
        add(day, "blank", position="after")
    return {"schema": "robonose.dsrm.pilot.v1", "group": group, "split": split, "seed": seed,
            "participants": people, "slots": slots}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_plan(path, group, split, seed):
    if path.exists():
        raise ValueError(f"Plan already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, plan_pilot(group, split, seed))


def read_plan(path):
    plan = load(path)
    if not plan["group"].isascii() or not plan["group"].isalnum() or plan["split"] not in {"development", "holdout"}:
        raise ValueError("Use a coded alphanumeric group and a valid split")
    if plan != plan_pilot(plan["group"], plan["split"], plan["seed"]):
        raise ValueError("Plan differs from the frozen order")
    return plan


def read_bindings(path, plan_path):
    if not path.exists():
        return {"plan_sha256": digest(plan_path), "slots": {}}
    values = load(path)
    if values["plan_sha256"] != digest(plan_path):
        raise ValueError("Bindings do not match the frozen pilot plan")
    return values


def bind(plan_path, binding_path, data, slot, uid, consent):
    plan = read_plan(plan_path)
    item = next((r for r in plan["slots"] if r["slot"] == slot), None)
    if item is None:
        raise ValueError("Unknown slot")
    if item["role"] != "blank" and not consent:
        raise ValueError("Human trial requires consent confirmation")
    path, meta = file_manifest(data)[0][uid]
    if meta.get("mode") != "HARDWARE" or meta.get("status") != "COMPLETE" or meta.get("export_finalized") is not True:
        raise ValueError("Expected a finalized COMPLETE hardware trial")
    values = read_bindings(binding_path, plan_path)
    if slot in values["slots"] or any(r["uuid"] == uid for r in values["slots"].values()):
        raise ValueError("Slot or trial already bound")
    values["slots"][slot] = {"uuid": uid, "raw_sha256": digest(path.parent / "raw.csv"),
                             "consent_confirmed": bool(consent) if item["role"] != "blank" else None}
    binding_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(binding_path, values)


def control_stats(path, baseline):
    with (path.parent / "raw.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    recovery, t = _phase_values(rows, "RECOVERY", 60)
    if {r["air_path_commanded"] for r in recovery} != {"FILTERED_AIR"}:
        raise ValueError("Recovery route must be FILTERED_AIR")
    baseline = baseline[:, -30:]
    center = np.median(baseline, axis=-1)
    last = np.median(domain(_values(recovery, "RECOVERY"))[:, -15:], axis=-1)
    offset = np.arange(30) - 14.5
    return {"baseline_median": center.tolist(),
            "baseline_noise_mad_scaled": (1.4826*np.median(np.abs(baseline-center[:, None]), axis=-1)).tolist(),
            "baseline_slope_per_sample": ((baseline @ offset)/(offset @ offset)).tolist(),
            "recovery_minus_baseline": (last-center).tolist(), "recovery_end_mcu_s": float(t[-1]),
            "boot_ids": sorted({row["boot_id"] for row in rows})}


def check_pilot(plan, bindings, paths):
    results, used, used_hashes, observed_days = [], set(), set(), {}
    gallery = {}
    last_finished = None
    slot_ids = {r["slot"] for r in plan["slots"]}
    if set(bindings["slots"]) - slot_ids:
        raise ValueError("Bindings contain unknown slots")
    for slot in plan["slots"]:
        binding = bindings["slots"].get(slot["slot"])
        row = {**slot, "errors": []}
        results.append(row)
        if not binding:
            row["errors"].append("UNBOUND")
            continue
        try:
            uid = binding["uuid"]
            path, meta = paths[uid]
            raw_hash = binding["raw_sha256"]
            if uid in used or raw_hash in used_hashes:
                raise ValueError("Repeated raw trial")
            if meta["trial_id"] != uid or meta.get("mode") != "HARDWARE" or meta.get("status") != "COMPLETE" or meta.get("export_finalized") is not True:
                raise ValueError("Expected a finalized COMPLETE hardware trial")
            if slot["role"] != "blank" and binding["consent_confirmed"] is not True:
                raise ValueError("Missing consent confirmation")
            used.add(uid)
            used_hashes.add(raw_hash)
            start = datetime.fromisoformat(meta["started_at"])
            if start.tzinfo is None:
                raise ValueError("Expected an offset-aware start timestamp")
            finished = start.timestamp() + (meta["finished_mono_s"] - meta["started_mono_s"])
            if finished <= start.timestamp() or last_finished is not None and start.timestamp() <= last_finished:
                raise ValueError("Slot chronology differs from frozen plan")
            last_finished = finished
            session_day = meta["session_id"], start.date().isoformat()
            day = slot["day"]
            if observed_days.setdefault(day, session_day) != session_day:
                raise ValueError("Slots planned for the same day must share a session and date")
            if day == 2 and 1 in observed_days:
                first_session, first_date = observed_days[1]
                if session_day[0] == first_session or session_day[1] <= first_date:
                    raise ValueError("Day two requires a later date and another session")
            trial = SimpleNamespace(id=uid, raw_hash=raw_hash, session=meta["session_id"], day=session_day[1])
            baseline, _, _, qc = phase_data(path, trial)
            row.update(uuid=uid, raw_sha256=raw_hash, started_at=meta["started_at"], session=trial.session,
                       quality=meta.get("start_provenance"), marker=meta.get("sample_placement_marker"),
                       exposure_provenance=meta.get("exposure_provenance"), qc=qc)
            start_provenance = row["quality"]
            if not start_provenance or not start_provenance.get("quality", {}).get("version"):
                row["errors"].append("START_QUALITY_MISSING")
            if slot["participant"]:
                marker, expose = row["marker"], row["exposure_provenance"]
                if not marker or not expose:
                    row["errors"].append("PLACEMENT_OR_EXPOSE_MISSING")
                elif not (qc["baseline_end_mcu_s"] < marker["applied_mcu_mono_s"] <= expose["effective_mcu_mono_s"] <= qc["exposure_start_mcu_s"]
                          and marker["air_path_commanded"] == expose["air_path_commanded"] == "SAMPLE"
                          and marker["pump_pwm_pct"] == expose["pump_pwm_pct"] == 80
                          and np.isclose(expose["placement_to_expose_s"],
                                         expose["effective_mcu_mono_s"] - marker["applied_mcu_mono_s"], atol=.001, rtol=0)):
                    row["errors"].append("PLACEMENT_EXPOSE_INCONSISTENT")
            row["phase_diagnostics"] = control_stats(path, baseline)
            if slot["role"] == "reference":
                if not row["errors"]:
                    gallery[slot["participant"]] = {"uuid": uid, "raw_sha256": raw_hash}
            elif slot["participant"]:
                if len(gallery) != 3 or (slot["participant"] in gallery) != (slot["role"] == "known"):
                    row["errors"].append("GALLERY_NOT_LOCKED_OR_ROLE_INCONSISTENT")
                else:
                    row["gallery"] = dict(gallery)
        except (KeyError, OSError, ValueError, TypeError) as error:
            row["errors"].append(str(error))
    return {"status": "BLOCKED_REAL_ACQUISITION" if not bindings["slots"] else
                      "INCOMPLETE_OR_INVALID_EXPORTS" if any(row["errors"] for row in results) else "COLLECTION_VALIDATED",
            "split": plan["split"], "gallery": gallery, "slots": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("plan")
    create.add_argument("--group", required=True)
    create.add_argument("--split", required=True, choices=("development", "holdout"))
    create.add_argument("--seed", required=True, type=int)
    for command in ("bind", "check"):
        mode = sub.add_parser(command)
        mode.add_argument("--data", type=Path, required=True)
        mode.add_argument("--bindings", type=Path, required=True)
        if command == "bind":
            mode.add_argument("--slot", required=True)
            mode.add_argument("--trial", required=True)
            mode.add_argument("--consent-confirmed", action="store_true")
        else:
            mode.add_argument("--output", required=True, type=Path)
    for mode in sub.choices.values():
        mode.add_argument("--plan", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "plan":
        if not args.group.isascii() or not args.group.isalnum():
            parser.error("Use a coded alphanumeric group")
        write_plan(args.plan, args.group, args.split, args.seed)
    elif args.command == "bind":
        bind(args.plan, args.bindings, args.data, args.slot, args.trial, args.consent_confirmed)
    else:
        plan = read_plan(args.plan)
        bindings = read_bindings(args.bindings, args.plan)
        result = check_pilot(plan, bindings, file_manifest(args.data)[0]) if bindings["slots"] else check_pilot(plan, bindings, {})
        args.output.parent.mkdir(parents=True, exist_ok=True)
        write_json(args.output, result)
        print(result["status"])


if __name__ == "__main__":
    main()
