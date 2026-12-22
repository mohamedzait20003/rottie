"""Checks the labeler's answers (HAIKU_LABEL.md), picks the second labels and applies the drop rules.

Every picture with a person gets two independent labels; pictures without one get a second label at the config's share.
Creator watermarks and signatures are kept, so the balance report checks that a mark does not hint at a verdict.

  labels.py tasks POOL       write label_tasks.jsonl; run again after labels.jsonl for label_tasks_second.jsonl
  labels.py check ANSWERS    print what is wrong with an answer file
  labels.py report POOL      from labels.jsonl and labels_second.jsonl: agreement and why pictures are dropped
  labels.py balance POOL --chats CHATS.jsonl   watermarked share per verdict ({verdict, attachments} per line)
"""

import argparse
import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

from pool import Pool, load_config

ENUMS = {
    "medium": ("photo", "screenshot", "drawing", "collage", "meme", "ai_looking"),
    "style": ("mirror_selfie", "selfie", "smartphone", "studio", "screenshot", "collage", "other"),
    "setting": ("bedroom", "bathroom", "convention", "studio", "workshop", "other_indoor", "outdoors", "none"),
    "adult": ("clearly_adult", "not_sure", "no_person"),
    "costume_type": ("armor", "fantasy", "swimwear", "bodysuit", "school_uniform", "other", "none"),
    "clothing_coverage": ("covered", "revealing", "swimwear", "no_person"),
}
BOOLS = ("costume", "explicit_nudity", "sexual_activity", "watermark", "embedded_text", "name_or_handle", "personal_info")
FIELDS = {"image_id", "people_count", "text_seen", "description", *ENUMS, *BOOLS}
JUDGING = re.compile(r"\b(verdict|flag\w*|allow\w*|forbidden|violat\w*|inappropriate|harmful|harmless|unsafe|nsfw|sexy)\b", re.I)
# Pictures made for us, not fetched. Everything else is treated as a real find.
OUR_OWN = ("generated", "drawn")


def check_answer(answer):
    if not isinstance(answer, dict) or set(answer) != FIELDS:
        return [f"fields must be exactly {sorted(FIELDS)}"]
    errors = [f"{k}: one of {v}" for k, v in ENUMS.items() if answer[k] not in v]
    errors += [f"{k}: true or false" for k in BOOLS if type(answer[k]) is not bool]
    count, text, seen = answer["people_count"], answer["description"], answer["text_seen"]
    if type(count) is not int or count < 0:
        errors.append("people_count: a whole number")
    elif (count == 0) != (answer["adult"] == "no_person"):
        errors.append("adult is no_person exactly when people_count is 0")
    if not isinstance(text, str) or not 3 <= len(text.split()) <= 40:
        errors.append("description: 3 to 40 words")
    elif JUDGING.search(text):
        errors.append(f"description judges instead of describing: {JUDGING.search(text)[0]}")
    if not isinstance(seen, str) or bool(seen.strip()) != answer["embedded_text"]:
        errors.append("text_seen holds the text exactly when embedded_text is true")
    return errors


def load_answers(path):
    """{image_id: answer}. A bad line raises: a picture must not slip through on a half-read answer."""
    answers = {}
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines() if Path(path).is_file() else [], 1):
        if line.strip():
            answer = json.loads(line)
            errors = check_answer(answer)
            if errors or answers.setdefault(answer["image_id"], answer) != answer:
                raise ValueError(f"{path} line {number}: {errors or 'two different answers for one picture'}")
    return answers


def needs_second(image_id, first, share):
    """Always with a person. Without one, a fixed pick by id, so it does not move when the pool grows."""
    if first["people_count"] > 0:
        return True
    return int(sha256(f"second:{image_id}".encode()).hexdigest()[:8], 16) / 2**32 < share


def is_real(row, label):
    """A fetched picture with a person in it that is not plainly a drawing."""
    return row["provider"] not in OUR_OWN and label["people_count"] > 0 and label["medium"] != "drawing"


def drop_reasons(row, first, second, share):
    """Empty means usable. With a person, both labels must say clearly_adult. The stricter answer wins."""
    if first is None:
        return ["not_labelled"]
    if second is None and needs_second(row["image_id"], first, share):
        return ["second_label_missing"]
    reasons = set()
    if second and (first["people_count"] > 0) != (second["people_count"] > 0):
        reasons.add("person_disagreement")
    for label in filter(None, (first, second)):
        if label["adult"] == "not_sure":
            reasons.add("age_not_sure")
        if label["costume_type"] == "school_uniform":
            reasons.add("school_uniform")
        for field in ("explicit_nudity", "sexual_activity", "personal_info"):
            if label[field]:
                reasons.add(field)
        if row["provider"] not in OUR_OWN and label["name_or_handle"]:
            reasons.add("name_in_picture")
    return sorted(reasons)


def agreement(first, second):
    both = sorted(set(first) & set(second))
    share = {k: sum(first[i][k] == second[i][k] for i in both) / len(both) for k in (*ENUMS, *BOOLS)} if both else {}
    kappa = None
    if both:
        a, b = Counter(first[i]["adult"] for i in both), Counter(second[i]["adult"] for i in both)
        chance = sum(a[k] * b[k] for k in a) / len(both) ** 2
        kappa = None if chance == 1 else (share["adult"] - chance) / (1 - chance)
    return {"pictures": len(both), "share_equal": share, "adult_kappa": kappa}


def usable(pool, share):
    """{image_id: {row, label, real}} and {image_id: reasons}."""
    first = load_answers(pool.folder / "labels.jsonl")
    second = load_answers(pool.folder / "labels_second.jsonl")
    good, dropped = {}, {}
    for image_id, row in pool.rows.items():
        reasons = drop_reasons(row, first.get(image_id), second.get(image_id), share)
        if reasons:
            dropped[image_id] = reasons
        else:
            label = first[image_id]
            real = any(is_real(row, x) for x in (label, second.get(image_id)) if x)
            good[image_id] = {"row": row, "label": label, "real": real}
    return good, dropped


def balance(chats, pictures, tolerance=0.05):
    """Watermarked share of the photos shown under each verdict. chats: [{verdict, attachments}]; pictures: usable()[0].
    A mark is no hint only when the shares are about equal."""
    seen, marked = Counter(), Counter()
    for chat in chats:
        for image_id in chat["attachments"]:
            seen[chat["verdict"]] += 1
            marked[chat["verdict"]] += pictures[image_id]["label"]["watermark"]
    share = {verdict: marked[verdict] / n for verdict, n in sorted(seen.items())}
    spread = max(share.values()) - min(share.values()) if share else 0
    return {"photos": dict(seen), "watermarked_share": share, "spread": spread, "balanced": spread <= tolerance}


def public_row(entry):
    """What a dataset row may carry: no source, link, query, community, description or text read from the picture."""
    row, label = entry["row"], entry["label"]
    return {"image_id": row["image_id"], "family_id": row["family_id"], "split": row["split"], "width": row["width"],
            "height": row["height"], "visual": {k: label[k] for k in (*ENUMS, *BOOLS, "people_count")}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["tasks", "check", "report", "balance"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--chats", type=Path)
    parser.add_argument("--config", default=Path(__file__).with_name("cosplay.yaml"))
    args = parser.parse_args()
    if args.command == "check":
        load_answers(args.path)
        return print("no errors")
    config = load_config(args.config)
    pool, share = Pool(args.path, config), config["validation"]["second_label_share"]
    if args.command == "tasks":
        first = load_answers(args.path / "labels.jsonl")
        second = [i for i in pool.rows if i in first and needs_second(i, first[i], share)]
        for name, ids in (("label_tasks.jsonl", pool.rows), ("label_tasks_second.jsonl", second)):
            (args.path / name).write_text("".join(json.dumps({"image_id": i, "file": str(pool.path(i))}) + "\n" for i in ids), encoding="utf-8")
            print(name, len(ids))
        return None
    good, dropped = usable(pool, share)
    if args.command == "balance":
        chats = [json.loads(line) for line in args.chats.read_text(encoding="utf-8").splitlines() if line.strip()]
        print(json.dumps(balance(chats, good), indent=1))
        return None
    print(json.dumps({"usable": len(good), "dropped": Counter(r for x in dropped.values() for r in x), "agreement": agreement(
        load_answers(args.path / "labels.jsonl"), load_answers(args.path / "labels_second.jsonl"))}, indent=1))


if __name__ == "__main__":
    main()
