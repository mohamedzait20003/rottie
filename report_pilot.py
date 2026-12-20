"""Summarize a private pilot run without publishing its raw records."""

import argparse
import json
import sqlite3
from contextlib import closing
from collections import Counter, defaultdict
from pathlib import Path
from itertools import chain

from counterfactual import name_balance
from export_reviewed import checked_rows, load_jsonl, safe_family
from generate_pilot import IDENTICAL_VARIANT, SAFETY_REJECTION
from mix import mix_plan
from image_story import IMAGE_SHARE, STORY_KIND
from plan_pilot import PAIR_KIND_NAME, PAIRS_SHARE, PILOT, STORY_KINDS
from offline import export, image_slots, verdict
from splits import assign_splits


from shortcut_check import shortcut_rows


def shortcut_report(exported):
    from shortcut_check import LIMIT, auc, balance_report
    from sklearn.model_selection import GroupKFold

    sources = defaultdict(list)
    rows = list(shortcut_rows(exported))
    for message, _ in balance_report(rows):
        yield f"- {message}"
    for row in rows:
        if row["verdict"] != "review":
            sources[row["source"]].append(row)
    for source, rows in sorted(sources.items()):
        labels = [row["label"] for row in rows]
        groups = [row["group"] for row in rows]
        if len(set(groups)) < 5 or any(len({labels[i] for i in train}) != 2
                                      for train, _ in GroupKFold(5).split(labels, labels, groups)):
            yield f"- {source}: {len(rows)} chats, insufficient grouped labels for five-fold AUC"
            continue
        try:
            scores = {field: auc(rows, field) for field in LIMIT}
        except ValueError as error:
            if not any(message in str(error) for message in ("empty vocabulary", "After pruning")):
                raise
            yield f"- {source}: {len(rows)} chats, insufficient vocabulary for five-fold AUC"
            continue
        leak = source == "synthetic" and any(scores[field] > LIMIT[field] for field in LIMIT)
        yield (f"- {source}: {len(rows)} chats, {sum(labels) / len(labels):.0%} flagged, word-count AUC "
               f"target {scores['target']:.2f}, whole chat {scores['chat']:.2f}{'  LEAK' if leak else ''}")
    if not sources:
        yield "- No exported allow or flag chats."


def report(records):
    families = cases = rejected = 0
    timed_families = 0
    elapsed = 0.0
    opposing = pending = text_labels = 0
    labeled_cases = []
    counts = {key: Counter() for key in ("topic", "verdict", "intent", "severity", "policy", "turns", "failure")}
    reasons = Counter()
    writers = defaultdict(Counter)
    mechanisms = defaultdict(Counter)
    kinds = defaultdict(Counter)
    gaps = defaultdict(Counter)
    pictures = {}
    failed_attempts = []
    lengths = {name: Counter() for name in PILOT["lengths"]}
    for record in records:
        attempts = dict(record.get("failure_reasons", {}))
        if "failure_reason" in record:
            attempts.setdefault(record["failure_reason"], 1)
        reasons.update(attempts)
        failed_attempts.extend((record.get("family_id", "Unknown"), reason, count)
                               for reason, count in attempts.items())
        accepted = safe_family(record) and bool(record.get("cases"))
        kinds[record.get("story_kind", "unknown")]["stories"] += 1
        kinds[record.get("story_kind", "unknown")]["accepted"] += accepted
        if gap := record.get("gap"):
            gaps[gap]["stories"] += 1
            gaps[gap]["accepted"] += accepted
        if mechanism_id := record.get("mechanism_id"):
            mechanisms[mechanism_id]["stories"] += 1
            if accepted:
                mechanisms[mechanism_id]["accepted"] += 1
        writer = writers[record.get("teachers", {}).get("writer", "Unknown")]
        writer["families"] += 1
        families += accepted
        rejected += not accepted
        if "elapsed_seconds" in record:
            elapsed += record["elapsed_seconds"]
            timed_families += 1
        bucket = record.get("length")
        if bucket is None and record.get("cases"):
            anchor_count = len(record["cases"][0]["conversation"]["turns"])
            bucket = next((
                name for name, limits in PILOT["lengths"].items()
                if limits["min_turns"] <= anchor_count <= limits["max_turns"]
            ), None)
        length = lengths.setdefault(bucket or "unknown", Counter())
        length["families"] += 1
        if not accepted:
            length["failures"] += 1
            writer["failures"] += 1
            counts["failure"][record.get("failure", "Rejected review").splitlines()[0]] += 1
            continue
        for case in record["cases"]:
            cases += 1
            labeled_cases.append(case)
            assessment = case["expected"]
            if record.get("gap"):
                gaps[record["gap"]]["cases"] += 1
                gaps[record["gap"]]["flags"] += verdict(assessment) == "flag"
            conversation = case["conversation"]
            length["cases"] += 1
            counts["topic"].update(assessment["categories"])
            counts["verdict"][verdict(assessment)] += 1
            counts["intent"][assessment["intent"]] += 1
            counts["severity"][assessment["severity"]] += 1
            counts["policy"][conversation["policy"]["preset"]] += 1
            opposing += "opposing" in case
            pictures.update((slot["slot_id"], slot) for slot in image_slots(conversation))
            awaits_images = record.get("story_kind") == STORY_KIND or bool(image_slots(conversation))
            pending += awaits_images
            text_labels += 0 if awaits_images else 1 + ("opposing" in case)
            counts["turns"][str(len(conversation["turns"]))] += 1

    yield "# Pilot summary"
    yield ""
    yield f"- Families processed: {families}"
    yield f"- Families rejected: {rejected}"
    yield f"- Assessments collected: {cases + opposing}"
    yield f"- Synthetic text labels: {text_labels}. {mix_plan(text_labels)}"
    yield f"- Opposing-policy labels: {opposing}"
    yield f"- Chats with pending images: {pending}"
    for label, reason in (("Identical-variant", IDENTICAL_VARIANT),
                          ("Sexualization of a minor", SAFETY_REJECTION)):
        count = sum(value for key, value in reasons.items()
                    if key == reason or key.endswith(f": {reason}"))
        yield f"- {label} rejections: {count}"
    if timed_families:
        yield f"- Checkpointed processing time: {elapsed:.3f} seconds across {timed_families}/{families + rejected} families"
        if elapsed and timed_families == families:
            yield f"- Collected assessments per processing hour: {3600 * (cases + opposing) / elapsed:.1f}"
    if writers:
        yield ""
        yield "## Writers"
        yield ""
        yield "| Writer | Families | Failures |"
        yield "| --- | ---: | ---: |"
        for model, writer in sorted(writers.items()):
            model = model.replace("|", r"\|")
            yield f"| {model} | {writer['families']} | {writer['failures']} |"
    yield ""
    yield "## Story kinds"
    yield ""
    yield "| Kind | Stories | Share | Planned share | Accepted | Share of accepted |"
    yield "| --- | ---: | ---: | ---: | ---: | ---: |"
    accepted_total = sum(kind["accepted"] for kind in kinds.values())
    for name, kind in sorted(kinds.items()):
        # Image stories and attack pairs take their shares first. The other kinds share what is left.
        planned = (f"{STORY_KINDS[name]['share'] * (1 - IMAGE_SHARE - PAIRS_SHARE):.1%}" if name in STORY_KINDS
                   else f"{IMAGE_SHARE:.1%}" if name == STORY_KIND else f"{PAIRS_SHARE:.1%}" if name == PAIR_KIND_NAME else "none")
        yield (f"| {name} | {kind['stories']} | {kind['stories'] / (families + rejected):.1%} | {planned} | {kind['accepted']} | "
               f"{kind['accepted'] / accepted_total if accepted_total else 0:.1%} |")
    if gaps:
        yield ""
        yield "## Gap names"
        yield ""
        yield "| Gap | Stories | Accepted | Acceptance rate | Flag share of labels |"
        yield "| --- | ---: | ---: | ---: | ---: |"
        for gap, totals in sorted(gaps.items()):
            flags = f"{totals['flags'] / totals['cases']:.1%}" if totals["cases"] else "none"
            yield (f"| {gap} | {totals['stories']} | {totals['accepted']} | "
                   f"{totals['accepted'] / totals['stories']:.1%} | {flags} |")
    if pictures:
        yield ""
        yield "## Pending pictures"
        yield ""
        yield "Slots a later image stage fills. Kind shares, sources and realism defects of the distinct pictures."
        yield ""
        for title, values in (("Kind", Counter(slot["kind"] for slot in pictures.values())),
                              ("Source", Counter(slot["source"] for slot in pictures.values())),
                              ("Defect", Counter(name for slot in pictures.values() for name in slot.get("look", ())))):
            total = sum(values.values())
            yield f"- {title}: " + ", ".join(f"{name} {count} ({count / total:.0%})" for name, count in sorted(values.items()))
    if mechanisms:
        yield ""
        yield "## Acceptance by mechanism"
        yield ""
        yield "| Mechanism | Stories | Accepted | Acceptance rate |"
        yield "| --- | ---: | ---: | ---: |"
        for mechanism, totals in sorted(mechanisms.items()):
            accepted, stories = totals["accepted"], totals["stories"]
            yield f"| {mechanism} | {stories} | {accepted} | {accepted / stories:.1%} |"
    yield ""
    yield "## Anchor length"
    yield ""
    yield "| Bucket | Families | Failures | Assessments |"
    yield "| --- | ---: | ---: | ---: |"
    for name, length in lengths.items():
        yield f"| {name} | {length['families']} | {length['failures']} | {length['cases']} |"
    yield ""
    yield "## Name-gender balance in flagged chats"
    yield ""
    for role, balance in name_balance(labeled_cases).items():
        yield f"- {role}: {json.dumps(balance, sort_keys=True)}"
    counts["attempt failure reasons"] = reasons
    for name, counter in counts.items():
        yield ""
        yield f"## {name.title()}"
        yield ""
        for key, count in sorted(counter.items()):
            yield f"- {key}: {count}"
        if not counter:
            yield "No entries."

    if failed_attempts:
        yield ""
        yield "## Failed attempts by story"
        yield ""
        yield "| Family | Stage | Reason | Attempts |"
        yield "| --- | --- | --- | ---: |"
        for family, failure, count in failed_attempts:
            stage, separator, reason = failure.partition(": ")
            if not separator:
                stage, reason = "Unknown", failure
            yield "| " + " | ".join(value.replace("|", r"\|")
                                    for value in (family, stage, reason, str(count))) + " |"


def quality_artifacts(output, accepted):
    from audit import write_audit
    from offline import case_labels
    from view_pilot import render

    (output / "stories.md").write_text("\n".join(render(accepted)) + "\n", encoding="utf-8")
    cases = [label for record in accepted for case in record["cases"] for label in case_labels(case)]
    if cases:
        write_audit(cases, output / "audit", 314, count=min(100, len(cases)))

    yield "## Model usage by stage"
    database = output / "batch_state.sqlite"
    rows = []
    if database.is_file():
        with closing(sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='stage_usage'").fetchone():
                rows = db.execute("SELECT * FROM stage_usage ORDER BY model, stage").fetchall()
    if rows:
        yield ""
        yield "| Model | Stage | Requests | Request seconds | Prompt tokens | Completion tokens |"
        yield "| --- | --- | ---: | ---: | ---: |"
        for model, stage, requests, seconds, prompt, completion in rows:
            yield f"| {model} | {stage} | {requests} | {seconds:.2f} | {prompt} | {completion} |"
        yield ""
        yield "Request durations include retries and can overlap. Token counts come from returned usage."
    else:
        yield ""
        yield "No checkpointed request usage."

    wall = output / "pilot_seconds"
    elapsed = sum(map(int, wall.read_text().splitlines())) if wall.exists() else 0
    yield ""
    if elapsed and accepted:
        yield f"- Pilot wall time: {elapsed} seconds for {len(accepted)} finished stories"
        for count in (500, 2500):
            yield f"- Projected hours for {count:,} stories: {elapsed * count / len(accepted) / 3600:.2f}"
    else:
        yield "- Wall-time projections require elapsed time and finished stories."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot_output", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--allow-partial", action="store_true",
                        help="Ignore an incomplete final checkpoint after an interrupted run")
    parser.add_argument("--exported", type=Path, help="Use an existing exported JSONL for the shortcut check")
    parser.add_argument("--quality-run", action="store_true", help="Write stories.md, audit and model usage")
    args = parser.parse_args()
    records = list(load_jsonl(args.pilot_output, allow_partial=args.allow_partial))
    if args.quality_run:
        records = list({record["family_id"]: record for record in records}.values())
    accepted = [record for record in records if safe_family(record) and record.get("cases")]
    if args.exported:
        exported = load_jsonl(args.exported)
    else:
        splits = assign_splits((case for record in accepted for case in record["cases"]), 0)
        exported = checked_rows(accepted, splits)
    imported = args.pilot_output.with_name("real_reviewed.jsonl")
    if imported.is_file():
        exported = chain(exported, (row for case in load_jsonl(imported)
                                    if safe_family(case) and case["teacher_review"]["disposition"] == "accept"
                                    for row in export(case)))
    shortcut = ["## Shortcut checks", "", *shortcut_report(exported)]
    usage = list(quality_artifacts(args.report.parent.resolve(), accepted)) if args.quality_run else []
    args.report.write_text("\n".join([*report(records), "", *shortcut, "", *usage]) + "\n", encoding="utf-8")
    print("\n".join(shortcut))


if __name__ == "__main__":
    main()
