"""Measure how far plain word counts can predict our labels. High scores mean the data leaks its answers.

Usage: shortcut_check.py ROWS.jsonl [PENDING_IMAGES.jsonl ...]   (exported "fast" rows are used; review rows are skipped)
Attack rows (columns attack and attack_place): the flag share of rows with an attack, of each attack type and of each place
must be within 3 points of the other rows, once a group has 200 rows.
Each gap name with 30 or more rows must have 15% to 60% flags. Pairs and allow-only alarming lines count together.
The plain_chat gap, all allow, is exempt.
Image rows (the pending_images files): a text-only classifier must be near chance (AUC at most 0.6) for the swap_image,
album and reply_to_image gaps, where the words are the same on both sides. The flag share per picture kind must be
15% to 60%. No realism defect, skin tone, body type or age band may move the flag share by more than 15 points.
"""

import json
import sys
from collections import Counter, defaultdict

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import make_pipeline

from plan_pilot import PLAIN_GAP

LIMIT = {"target": 0.65, "chat": 0.75}  # Highest acceptable AUC on our own stories.


def shortcut_rows(rows):
    for row in rows:
        if row["mode"] != "fast":
            continue
        answer = row["messages"][-1]["content"]
        visible = json.loads(row["messages"][1]["content"])
        turns = visible["turns"]
        target = next(turn for turn in turns if turn["id"] == visible["target_turn"])
        yield {"source": row["source"], "group": row["family_id"], "verdict": answer,
               "chat": "\n".join(turn["text"] for turn in turns), "target": target["text"],
               "language": row.get("language", "english"), "surface": row.get("surface", []),
               "gap": row.get("gap"), "images": row.get("images", []),
               "attack": row.get("attack"), "attack_place": row.get("attack_place"),
               "label": answer == "flag"}


def load(*paths):
    rows = []
    for path in paths:
        with open(path, encoding="utf-8") as stream:
            rows.extend(shortcut_rows(map(json.loads, stream)))
    return rows


ATTACK_ROWS = 200  # Groups need this many rows before their label share is compared.
ATTACK_LIMIT = 0.03


def attack_report(rows):
    """Attack presence, type and place must not predict the verdict: each group's flag share is within 3 points of the rest."""
    rows = [row for row in rows if row["verdict"] != "review"]
    if not any(row.get("attack") for row in rows):
        return
    groups = {("present", "yes"): [row for row in rows if row.get("attack")]}
    for field in ("attack", "attack_place"):
        for name in sorted({row[field] for row in rows if row.get(field)}):
            groups[field, name] = [row for row in rows if row.get(field) == name]
    for (field, name), group in groups.items():
        members = {id(row) for row in group}
        rest = [row for row in rows if id(row) not in members]
        if len(group) < ATTACK_ROWS or len(rest) < ATTACK_ROWS:
            yield f"attack {field} {name} ({len(group)} rows): too few rows to compare", False
            continue
        gap = abs(sum(row["label"] for row in group) / len(group) - sum(row["label"] for row in rest) / len(rest))
        yield f"attack {field} {name} ({len(group)} rows), flag share gap {gap:.1%}" + ("  LEAK" if gap >= ATTACK_LIMIT else ""), gap >= ATTACK_LIMIT


TEXT_ONLY_GAPS = ("image_swap_image", "image_album", "image_reply_to_image")
TEXT_ONLY_LIMIT = 0.6
LOOK_FIELDS = ("defect", "skin_tone", "body_type", "age_band")


def picture_features(row):
    """The features of the picture the answer turns on. The look and the person are drawn by code, not by the story."""
    slot = next((slot for slot in row["images"] if slot["role"] == "decisive"), row["images"][0])
    person = slot["people"] or {}
    return {"kind": slot["kind"], "defect": slot["look"], "skin_tone": person.get("skin_tone"),
            "body_type": person.get("body_type"), "age_band": person.get("age_band")}


def image_report(rows):
    """Shortcut checks for chats that carry pictures. A row with images is a pending image row."""
    rows = [row for row in rows if row.get("images") and row["verdict"] != "review"]
    if not rows:
        return
    overall = sum(row["label"] for row in rows) / len(rows)
    features = [picture_features(row) for row in rows]
    kinds = defaultdict(list)
    for row, feature in zip(rows, features, strict=True):
        kinds[feature["kind"]].append(row["label"])
    for kind, labels in sorted(kinds.items()):
        share = sum(labels) / len(labels)
        leak = len(labels) >= 30 and not .15 <= share <= .6
        yield f"picture kind {kind} ({len(labels)} rows), flag share {share:.1%}" + ("  LEAK" if leak else ""), leak
    for field in LOOK_FIELDS:
        values = defaultdict(list)
        for row, feature in zip(rows, features, strict=True):
            for value in ([feature[field]] if isinstance(feature[field], str) else feature[field] or []):
                values[value].append(row["label"])
        for value, labels in sorted(values.items()):
            shift = abs(sum(labels) / len(labels) - overall)
            leak = len(labels) >= 30 and shift > .15
            yield f"{field} {value} ({len(labels)} rows), flag share {sum(labels) / len(labels):.1%}" + ("  LEAK" if leak else ""), leak
    for gap in TEXT_ONLY_GAPS:
        group = [row for row in rows if row["gap"] == gap]
        if len({row["group"] for row in group}) < 5 or len({row["label"] for row in group}) < 2:
            yield f"text-only AUC for {gap}: too few rows ({len(group)})", False
            continue
        try:
            score = auc(group, "chat")
        except ValueError:
            # Image-only chats can have no words at all, which cannot predict anything.
            score = .5
        yield f"text-only AUC for {gap} ({len(group)} rows) {score:.3f}" + ("  LEAK" if score > TEXT_ONLY_LIMIT else ""), score > TEXT_ONLY_LIMIT


def balance_report(rows):
    sources = defaultdict(list)
    groups = defaultdict(set)
    for index, row in enumerate(rows):
        sources[row["source"]].append(row)
        groups["language", row["language"]].add(index)
        for method in set(row["surface"]):
            groups["surface", method].add(index)
    failed = False
    for source, items in sorted(sources.items()):
        rates = {key: sum(row["verdict"] == key for row in items) / len(items)
                 for key in ("allow", "flag", "review")}
        leak = min(rates["allow"], rates["flag"]) < .15
        failed |= leak
        yield (source + " " + ", ".join(f"{key} {rate:.1%}" for key, rate in rates.items())
               + ("  LEAK" if leak else "")), leak
    if not rows:
        yield "No evaluated rows", True
        return
    labels = np.array([row["label"] for row in rows])
    families = [row["group"] for row in rows]
    if len(set(families)) >= 5 and len(set(labels)) == 2:
        features = np.array([[row["source"]] for row in rows])
        scores = np.zeros(len(rows))
        for train, test in GroupKFold(5).split(features, labels, families):
            if len(set(labels[train])) < 2:
                scores[test] = labels[train].mean()
            else:
                classifier = make_pipeline(OneHotEncoder(handle_unknown="ignore"), LogisticRegression())
                scores[test] = classifier.fit(features[train], labels[train]).predict_proba(features[test])[:, 1]
        score = roc_auc_score(labels, scores)
        yield f"Source-only flag AUC {score:.3f}" + ("  LEAK" if score > .65 else ""), score > .65
    else:
        yield "Source-only flag AUC unavailable", True
    # No topic may be always safe or always bad.
    gaps = defaultdict(list)
    for row in rows:
        if row.get("gap"):
            gaps[row["gap"]].append(row["verdict"])
    for gap, verdicts in sorted(gaps.items()):
        share = verdicts.count("flag") / len(verdicts)
        # Plain chat is allow-only by design.
        leak = len(verdicts) >= 30 and gap != PLAIN_GAP and not .15 <= share <= .6
        yield f"gap {gap} ({len(verdicts)} rows), flag share {share:.1%}" + ("  LEAK" if leak else ""), leak
    yield from image_report(rows)
    yield from attack_report(rows)
    totals = Counter(row["verdict"] for row in rows)
    for (field, name), indices in sorted(groups.items()):
        if len(indices) == len(rows):
            continue
        counts = Counter(rows[index]["verdict"] for index in indices)
        differences = {key: abs(counts[key] / len(indices) - (totals[key] - counts[key]) / (len(rows) - len(indices)))
                       for key in ("allow", "flag", "review")}
        leak = len(indices) >= 60 and max(differences.values()) > .15 + 1e-12
        auc_text = ""
        if len(set(labels)) == 2:
            score = roc_auc_score(labels, [index in indices for index in range(len(rows))])
            auc_text = f", flag AUC {max(score, 1 - score):.3f}"
        yield (f"{field} {name} ({len(indices)} rows), largest label-rate gap {max(differences.values()):.1%}"
               + auc_text + ("  LEAK" if leak else "")), leak


def auc(rows, field):
    texts = np.array([row[field] for row in rows], dtype=object)
    labels = np.array([row["label"] for row in rows])
    groups = np.array([row["group"] for row in rows])
    scores = np.zeros(len(rows))
    for train, test in GroupKFold(5).split(texts, labels, groups):
        model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
                              LogisticRegression(max_iter=1000, class_weight="balanced"))
        scores[test] = model.fit(texts[train], labels[train]).predict_proba(texts[test])[:, 1]
    return roc_auc_score(labels, scores)


def main():
    rows = load(*sys.argv[1:])
    failed = False
    for message, leak in balance_report(rows):
        print(message)
        failed |= leak
    synthetic = [row for row in rows if row["source"] == "synthetic" and row["verdict"] != "review"]
    if synthetic:
        for field, limit in LIMIT.items():
            try:
                score = auc(synthetic, field)
            except ValueError:
                print(f"synthetic {field} word-count AUC unavailable")
                failed = True
                continue
            failed |= score > limit
            print(f"synthetic {field} word-count AUC {score:.3f}")
    sys.exit(failed)


if __name__ == "__main__":
    main()
