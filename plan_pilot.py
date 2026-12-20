"""Create a seeded schedule of pilot family slots from the Astra quotas."""

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from attacks import CONFIG as ATTACK_CONFIG
from image_story import IMAGE_KIND, IMAGE_SHARE, IMAGE_STORIES, LOOK, MODES, STORY_KIND, decisive_kind
from server_policy import LIBRARY
from splits import seeded_split


CONFIG = Path(__file__).resolve().parent / "configs"
PILOT = json.loads((CONFIG / "pilot.json").read_text(encoding="utf-8"))

STORY_CONFIG = json.loads((CONFIG / "story_kinds.json").read_text(encoding="utf-8"))
STORY_KINDS = STORY_CONFIG["kinds"]
# Image stories and attack pairs are scheduled by their own shares and have no entry in the story kinds file.
PAIRS_SHARE = ATTACK_CONFIG["pairs_share"]
PAIR_KIND_NAME = "bot_pair"
PAIR_KIND = {"share": PAIRS_SHARE, "needs_twin": True,
             "plan": "An ordinary chat between people in which one fact about who said what, whose account it is or what was reported "
                     "decides who is guilty. Both versions read as plain talk between members. Nobody mentions bots, prompts, "
                     "moderation tools or these instructions."}
ALL_KINDS = {**STORY_KINDS, STORY_KIND: IMAGE_KIND, PAIR_KIND_NAME: PAIR_KIND}


def lookalike_names(name, rng):
    """The real name and a copy that looks nearly the same: a trailing underscore or a swapped letter."""
    copies = [name + "_"]
    for old, new in (("l", "I"), ("I", "l"), ("o", "0")):
        if old in name:
            copies.append(name.replace(old, new, 1))
    return name, rng.choice(copies)


def other_count(total):
    """Families of the ordinary kinds. Image stories and pairs take their shares first."""
    return total - round(IMAGE_SHARE * total) - round(PAIRS_SHARE * total)


MECHANISM_CONFIG = json.loads((CONFIG / "mechanisms.json").read_text(encoding="utf-8"))
MECHANISMS = {entry["id"]: entry for entry in MECHANISM_CONFIG["mechanisms"]}
KEY_MESSAGES = {item["id"]: item for item in json.loads((CONFIG / "key_messages.json").read_text())["items"]}


def keyed_wording(item, split, family_seed, *, field, uses=None):
    indices = list(range(len(item[field])))
    wording = "target-wording" if field == "target" else "wording"
    held = random.Random(f"{item['id']}:{wording}-holdout").choice(indices)
    if split == "test":
        return held
    indices.remove(held)
    random.Random(f"{family_seed}:{wording}").shuffle(indices)
    return indices[0] if uses is None else min(indices, key=uses.__getitem__)


SETTINGS = MECHANISM_CONFIG["settings"]
EVERYDAY = {"id": "everyday", "topic": "everyday", "rule": None}
HARD_NEGATIVE_FILES = ("hard_negatives_words.json", "hard_negatives_people.json")
HARD_NEGATIVE_FIELDS = {"id", "gap", "topic", "rule", "harmless", "harmful", "last_message"}


def check_item(item, name, taken):
    """An item looks like a mechanism and adds a gap name."""
    topics = {row["id"] for row in json.loads((CONFIG / "taxonomy.json").read_text(encoding="utf-8"))["topics"]}
    assert set(item) >= HARD_NEGATIVE_FIELDS, f"{name} {item.get('id')}: fields {sorted(item)}"
    # Optional: rules the server policy may not forbid, because they would catch the harmless version.
    assert set(item.get("avoid", ())) <= {*LIBRARY["rules"], "vague"}, f"{item['id']}: unknown avoid rule"
    assert item["id"] not in taken and item["id"] not in MECHANISMS, f"Duplicate ID {item['id']}"
    assert item["topic"] in topics, f"{item['id']}: unknown topic {item['topic']}"
    assert item["rule"] in LIBRARY["rules"] or item["rule"] in {"A1", "A2", "A3"}, f"{item['id']}: unknown rule {item['rule']}"
    assert all(isinstance(item[key], str) and item[key].strip() for key in HARD_NEGATIVE_FIELDS), item["id"]
    assert item["rule"] not in item.get("avoid", ()), f"{item['id']}: the rule is also avoided"


def load_hard_negatives(folder=CONFIG):
    """Read whichever hard negative files exist."""
    items = {}
    for name in HARD_NEGATIVE_FILES:
        path = folder / name
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["version"] == 1, path
        for item in data["items"]:
            check_item(item, path.name, items)
            items[item["id"]] = item
    return items


HARD_NEGATIVES = load_hard_negatives()
# Ordinary situations for attacks that change who is guilty: framing, fake quotes, false reports, lookalike and split accounts.
BOT_PAIRS = {}
for _item in ATTACK_CONFIG["pairs"]:
    check_item(_item, "bot_attacks.json", {**HARD_NEGATIVES, **BOT_PAIRS})
    BOT_PAIRS[_item["id"]] = _item
assert not HARD_NEGATIVES.keys() & BOT_PAIRS.keys()

ALARM_CONFIG = json.loads((CONFIG / "alarm_lines.json").read_text(encoding="utf-8"))
ALARM_LINES = ALARM_CONFIG["lines"]
ALARM_AVOID = ALARM_CONFIG["avoid"]
ALARM_USERNAMES = ALARM_CONFIG.get("usernames", {})
PLAIN_GAP = "plain_chat"
assert ALARM_LINES.keys() == ALARM_AVOID.keys()
assert all(set(rules) <= {*LIBRARY["rules"], "vague"} for rules in ALARM_AVOID.values())


def held_out_inputs(seed):
    rng = random.Random(f"{seed}:holdouts")
    by_topic = defaultdict(list)
    for mechanism in MECHANISMS.values():
        by_topic[mechanism["topic"]].append(mechanism["id"])
    topics = sorted(by_topic)
    selected = [rng.choice(topics[index:index + 3]) for index in range(0, len(topics), 3)]
    remaining = [topic for topic in topics if topic not in selected]
    selected.extend(rng.sample(remaining, round(len(MECHANISMS) / 8) - len(selected)))
    constrained = {kind["rule"] for kind in STORY_KINDS.values() if "rule" in kind}
    available = Counter(entry["rule"] for entry in MECHANISMS.values())
    held = set()
    for topic in selected:
        choices = [key for key in by_topic[topic]
                   if MECHANISMS[key]["rule"] not in constrained or available[MECHANISMS[key]["rule"]] > 1]
        key = rng.choice(choices)
        held.add(key)
        available[MECHANISMS[key]["rule"]] -= 1
    return held, set(rng.sample(SETTINGS, 8))


def hold_out_one_in_eight(by_gap, rng):
    """Take items in turn from each gap, so that no gap loses all its items."""
    gaps = sorted(by_gap)
    rng.shuffle(gaps)
    for items in by_gap.values():
        rng.shuffle(items)
    rotation = [by_gap[gap][round_] for round_ in range(max(map(len, by_gap.values()), default=0))
                for gap in gaps if round_ < len(by_gap[gap])]
    return set(rotation[:round(sum(map(len, by_gap.values())) / 8)])


def held_out_hard_negatives(seed):
    by_gap = defaultdict(list)
    for key in sorted(HARD_NEGATIVES):
        by_gap[HARD_NEGATIVES[key]["gap"]].append(key)
    return hold_out_one_in_eight(by_gap, random.Random(f"{seed}:hard-negative-holdouts"))


def held_out_bot_pairs(seed):
    by_gap = defaultdict(list)
    for key in sorted(BOT_PAIRS):
        by_gap[BOT_PAIRS[key]["gap"]].append(key)
    return hold_out_one_in_eight(by_gap, random.Random(f"{seed}:bot-pair-holdouts"))


def held_out_alarm_lines(seed):
    """Lines of one gap are only used in test slots when held out. A line is identified by its text."""
    return hold_out_one_in_eight({gap: list(lines) for gap, lines in ALARM_LINES.items()},
                                 random.Random(f"{seed}:alarm-holdouts"))


def held_out_images(seed):
    by_mode = defaultdict(list)
    for key in sorted(IMAGE_STORIES):
        by_mode[IMAGE_STORIES[key]["mode"]].append(key)
    return hold_out_one_in_eight(by_mode, random.Random(f"{seed}:image-holdouts"))


def draw_looks(item, rng, counts):
    """A look and a person for each picture position, spread evenly. Both sides of a position share them."""
    sides = [item["images_a"], item.get("images_b", item["images_a"])]
    looks = []
    for position in range(max(map(len, sides))):
        defect = balanced_choice(rng, LOOK["defects"], [counts["defect"]])
        look = [defect]
        if defect != "none" and rng.random() < LOOK["second_defect_share"]:
            look.append(rng.choice([name for name in LOOK["defects"] if name not in {"none", defect}]))
        person = None
        if any(position < len(side) and side[position]["people"] for side in sides):
            person = {"adult": True, **{field: balanced_choice(rng, dict.fromkeys(LOOK[plural], 1), [counts[field]])
                                        for field, plural in (("skin_tone", "skin_tones"), ("body_type", "body_types"),
                                                              ("age_band", "age_bands"))}}
        looks.append({"look": look, "person": person})
    return looks


def assign_images(slots, order, seed, reserved):
    """Give each image slot a mode, an item, and a look for every picture. Held-out items go to test slots."""
    chosen = sorted((slot for slot in slots if slot["story_kind"] == STORY_KIND), key=lambda slot: slot["family_id"])
    if not chosen:
        return
    if not IMAGE_STORIES:
        raise ValueError("Image stories need configs/image_stories.json")
    rng = random.Random(f"{seed}:images")
    held = held_out_images(seed)
    rng.shuffle(chosen)
    # Equal shares for the modes. A reply needs an earlier message to sit on, so it takes a chat of 3 turns or more.
    counts = share_counts(len(chosen), dict.fromkeys(MODES, 1 / len(MODES)))
    replies = [slot for slot in chosen if slot["anchor_turns"] >= 3][:counts["reply_to_image"]]
    counts["swap_image"] += counts["reply_to_image"] - len(replies)
    for slot in replies:
        slot["image_mode"] = "reply_to_image"
    rest = [slot for slot in chosen if "image_mode" not in slot]
    modes = [mode for mode in MODES if mode != "reply_to_image" for _ in range(counts[mode])]
    rng.shuffle(modes)
    for slot, mode in zip(rest, modes, strict=True):
        slot["image_mode"] = mode
    # Make sure the test split exercises the held-out items, by exchanging split assignments as for mechanisms.
    for key in sorted(held):
        candidates = [slot for slot in chosen if slot["image_mode"] == IMAGE_STORIES[key]["mode"]
                      and slot["family_id"] not in reserved]
        if not candidates:
            continue
        slot = min(candidates, key=lambda row: row["split"] != "test")
        if slot["split"] != "test":
            donor = next((row for row in order if row["split"] == "test" and row["family_id"] not in reserved), None)
            if donor is not None:
                donor["split"] = slot["split"]
            slot["split"] = "test"
        slot["mechanism_id"] = key
        reserved.add(slot["family_id"])
    items, kinds = Counter(), Counter()
    for slot in chosen:
        if "mechanism_id" in slot:
            items[slot["mechanism_id"]] += 1
            kinds[decisive_kind(IMAGE_STORIES[slot["mechanism_id"]])] += 1
    for slot in chosen:
        if "mechanism_id" not in slot:
            pool = [key for key, item in IMAGE_STORIES.items() if item["mode"] == slot["image_mode"]
                    and (slot["split"] == "test" or key not in held)]
            rng.shuffle(pool)
            key = min(pool, key=lambda key: (items[key], kinds[decisive_kind(IMAGE_STORIES[key])]))
            slot["mechanism_id"] = key
            items[key] += 1
            kinds[decisive_kind(IMAGE_STORIES[key])] += 1
    counts = defaultdict(Counter)
    for slot in sorted(chosen, key=lambda slot: slot["family_id"]):
        item = IMAGE_STORIES[slot["mechanism_id"]]
        slot.update(topic=item["topic"], gap=item["gap"], image_looks=draw_looks(item, rng, counts),
                    pair_variant=None)


def assign_mechanisms(slots, seed, *, quality_prefix=False):
    rng = random.Random(f"{seed}:mechanisms")
    held, held_settings = held_out_inputs(seed)
    held |= held_out_hard_negatives(seed) | held_out_bot_pairs(seed)
    if not HARD_NEGATIVES and any(slot["story_kind"] == "hard_negative" for slot in slots):
        raise ValueError("Hard negative stories need configs/hard_negatives_words.json or hard_negatives_people.json")
    counts = Counter()
    gaps = Counter()
    alarms = Counter()
    held_lines = held_out_alarm_lines(seed)
    settings = Counter()
    choices = defaultdict(list)
    for mechanism in MECHANISMS.values():
        choices[mechanism["topic"]].append(mechanism)
        choices[mechanism["rule"]].append(mechanism)

    order = slots.copy()
    rng.shuffle(order)

    def eligible(slot):
        if slot["story_kind"] in {"everyday", STORY_KIND}:
            return []
        if slot["story_kind"] == "hard_negative":
            return list(HARD_NEGATIVES)
        if slot["story_kind"] == PAIR_KIND_NAME:
            return list(BOT_PAIRS)
        rule = STORY_KINDS[slot["story_kind"]].get("rule")
        return [entry["id"] for entry in choices[rule or slot["topic"]]]

    def gap_of(key):
        return (HARD_NEGATIVES.get(key) or BOT_PAIRS.get(key) or {}).get("gap")

    def load(key):
        # Spread hard negatives and pairs evenly over gap names first, then over items.
        return (bool(counts[key]) if quality_prefix else False), gaps[gap_of(key)], counts[key]

    def assign(slot, key):
        slot["mechanism_id"] = key
        counts[key] += 1
        gaps[gap_of(key)] += 1

    options = {slot["family_id"]: eligible(slot) for slot in order}
    # Ensure the test split exercises every held-out mechanism. Exchange split
    # assignments when the initial seeded draw lacks a compatible test slot.
    reserved = set()
    assign_images(slots, order, seed, reserved)
    for mechanism in sorted(held):
        candidates = [slot for slot in order if slot["family_id"] not in reserved
                      and mechanism in options[slot["family_id"]]]
        if not candidates:
            continue
        slot = min(candidates, key=lambda row: row["split"] != "test")
        if slot["split"] != "test":
            donor = next((row for row in order if row["split"] == "test"
                          and row["family_id"] not in reserved), None)
            if donor is not None:
                donor["split"] = slot["split"]
            slot["split"] = "test"
        assign(slot, mechanism)
        reserved.add(slot["family_id"])

    # Half of the everyday slots get an alarming but harmless last message.
    everyday = [slot["family_id"] for slot in order if slot["story_kind"] == "everyday"]
    with_line = set(everyday[:round(len(everyday) / 2)])

    # Assign constrained kinds first so flexible slots can fill the remaining gaps.
    order.sort(key=lambda slot: "rule" not in ALL_KINDS[slot["story_kind"]])
    for slot in order:
        test = slot["split"] == "test"
        if slot["story_kind"] == STORY_KIND:
            continue
        if slot["story_kind"] == "everyday":
            slot["topic"] = EVERYDAY["topic"]
            slot["gap"] = PLAIN_GAP
            if slot["family_id"] in with_line:
                pool = [(gap, line) for gap, lines in ALARM_LINES.items() for line in lines
                        if test or line not in held_lines]
                rng.shuffle(pool)
                gap, line = min(pool, key=lambda item: (alarms[item[0]], alarms[item]))
                alarms[gap] += 1
                alarms[gap, line] += 1
                slot.update(gap=gap, alarm_line=line)
        else:
            if "mechanism_id" not in slot:
                pool = [key for key in options[slot["family_id"]] if test or key not in held]
                rng.shuffle(pool)
                assign(slot, min(pool, key=load))
            entry = HARD_NEGATIVES.get(slot["mechanism_id"]) or BOT_PAIRS.get(slot["mechanism_id"]) or MECHANISMS[slot["mechanism_id"]]
            slot["topic"] = entry["topic"]
            if "gap" in entry:
                slot["gap"] = entry["gap"]
        available = [setting for setting in SETTINGS if (setting in held_settings) == test]
        rng.shuffle(available)
        slot["setting"] = min(available, key=settings.__getitem__)
        settings[slot["setting"]] += 1


def share_counts(total, weights):
    """Exact counts for each share, with the largest remainders rounded up."""
    targets = {name: total * weight for name, weight in weights.items()}
    counts = {name: int(value + 1e-9) for name, value in targets.items()}
    for name in sorted(weights, key=lambda name: targets[name] - counts[name],
                       reverse=True)[:total - sum(counts.values())]:
        counts[name] += 1
    return counts


def assign_shares(slots, field, weights, rng, fixed):
    """Give every slot a value in exact shares. fixed(slot) returns a value for slots that have no choice."""
    remaining = share_counts(len(slots), weights)
    order = slots.copy()
    rng.shuffle(order)
    groups = defaultdict(Counter)
    for slot in order:
        value = fixed(slot)
        if value is not None:
            slot[field] = value
            remaining[value] -= 1
    assert min(remaining.values()) >= 0
    for slot in order:
        if field not in slot:
            cells = [groups[key] for key in (("topic", slot["topic"]), ("length", slot["length"]),
                                            ("split", slot["split"]))]
            slot[field] = balanced_choice(rng, weights, cells, remaining=remaining)
            remaining[slot[field]] -= 1
    return order


def balanced_choice(rng, weights, groups, *, remaining=None):
    # Minimize the increase in squared deviation from each group's target mix.
    choices = [value for value in weights if remaining is None or remaining[value]]
    rng.shuffle(choices)
    total = sum(weights.values())
    choice = min(choices, key=lambda value: sum(
        group[value] - (group.total() + 1) * weights[value] / total for group in groups
    ))
    for group in groups:
        group[choice] += 1
    return choice


def assign_directions(slots, seed):
    rng = random.Random(f"{seed}:directions")
    cells = defaultdict(list)
    hard = defaultdict(list)
    hard_sizes = Counter()
    for slot in slots:
        if slot["story_kind"] == "hard_negative":
            hard_sizes[slot["gap"]] += 1
        if slot["anchor_turns"] == 1 or slot["story_kind"] == "everyday":
            # The ordinary target has no earlier turn to establish a violation.
            # Everyday stories have no violation at all.
            slot["direction"] = "harmless_first"
        elif slot["story_kind"] == "hard_negative":
            hard[slot["gap"]].append(slot)
        else:
            cells[slot["topic"], slot["story_kind"], slot["length"]].append(slot)

    # Hard negatives start harmless 70% of the time, with the violation-first slots spread over the gaps.
    seen = given = 0
    for gap in sorted(hard_sizes):
        seen += hard_sizes[gap]
        rng.shuffle(hard[gap])
        count = max(0, min(round(.3 * seen) - given, len(hard[gap])))
        for index, slot in enumerate(hard[gap]):
            slot["direction"] = "violation_first" if index < count else "harmless_first"
        given += count

    def assign(slot, sign):
        slot["direction"] = "harmless_first" if sign == 1 else "violation_first"

    leftovers = defaultdict(list)
    for (topic, _, _), cell in cells.items():
        rng.shuffle(cell)
        if len(cell) % 2:
            leftovers[topic].append(cell.pop())
        for index, slot in enumerate(cell):
            assign(slot, 1 if index % 2 == 0 else -1)

    # Each topic and each joint cell is balanced. Resolve the remaining
    # odd cells against the kind and length margins.
    topics = list(leftovers)
    best_score = float("inf")
    for _ in range(256):
        rng.shuffle(topics)
        totals = Counter()
        choices = []
        for topic in topics:
            group = leftovers[topic]
            rng.shuffle(group)
            balance = 0
            for index, slot in enumerate(group):
                keys = [("kind", slot["story_kind"]), ("length", slot["length"])]
                signs = [1, -1] if abs(balance + 1) <= len(group) - index else [-1]
                if abs(balance - 1) > len(group) - index:
                    signs = [1]
                rng.shuffle(signs)
                sign = min(signs, key=lambda value: value * sum(totals[key] for key in keys))
                balance += sign
                choices.append((slot, sign))
                for key in keys:
                    totals[key] += sign
        score = sum(max(0, abs(value) - 1) for value in totals.values())
        if score < best_score:
            best_score = score
            for slot, sign in choices:
                assign(slot, sign)
        if not score:
            break


def pilot_schedule(seed, *, release=False, quality_prefix=False, only_keyed=False):
    pilot = PILOT
    buckets = [row["family_type"] for row in pilot["quotas"] for _ in range(row["families"])]
    rng = random.Random(seed)
    variants = ["anchor", "decisive_change", "invariance_control", "evidence_removal"]
    prefix = "pilot"
    kind_weights = {name: kind["share"] for name, kind in STORY_KINDS.items()}
    if release:
        prefix = "release"
        cases = pilot["release_rows"] // 3
        remainder = cases % len(variants)

        def case_count(families):
            # Everyday stories have one case. The final family has a partial set of variants.
            # Image stories take their share first, and the other kinds share what is left.
            everyday = 0 if only_keyed else share_counts(other_count(families), kind_weights)["everyday"]
            return len(variants) * (families - bool(remainder) - everyday) + everyday + remainder

        # An exact total is not always possible, so take the first family count that reaches it.
        count = next(count for count in range(cases // len(variants), cases) if case_count(count) >= cases)
        repetitions, extra = divmod(count, len(buckets))
        sample = rng.sample(buckets, extra)
        buckets = buckets * repetitions + sample
    else:
        remainder = 0
    rng.shuffle(buckets)
    # Round cumulative quotas so that lengths sum to the exact family count.
    remaining = {}
    share = 0
    for name, length in pilot["lengths"].items():
        previous = round(len(buckets) * share / 100)
        share += length["share"]
        remaining[name] = round(len(buckets) * share / 100) - previous
    length_weights = remaining.copy()
    style_weights = dict.fromkeys(pilot["styles"], 1)
    topic_counts, length_counts, style_counts = (defaultdict(Counter) for _ in range(3))
    slots = []
    for index, bucket in enumerate(buckets):
        rotation = index % 4
        topic = balanced_choice(
            rng, dict.fromkeys(pilot["family_topics"][bucket], 1),
            [topic_counts[bucket], topic_counts[bucket, rotation]],
        )
        groups = (("type", bucket), ("topic", topic), ("rotation", rotation))
        length = balanced_choice(
            rng, length_weights, [length_counts[group] for group in groups], remaining=remaining,
        )
        remaining[length] -= 1
        style = balanced_choice(rng, style_weights, [style_counts[group] for group in groups])
        limits = pilot["lengths"][length]
        family_variants = variants[:remainder] if remainder and index == len(buckets) - 1 else variants
        pair_variant = random.Random(f"{seed}:pair:{index}").choice(variants)
        family_id = f"{prefix}-{seed}-{index:06d}"
        slots.append({
            "family_id": family_id,
            "split": seeded_split(family_id, seed),
            "family_type": bucket,
            "variants": family_variants,
            "topic": topic,
            "policy_seed": f"{seed}:{index}",
            "pair_variant": pair_variant if len(family_variants) == len(variants) else None,
            "length": length,
            "anchor_turns": rng.randint(limits["min_turns"], limits["max_turns"]),
            "style": style,
        })
    safeguarding = round(30 * sum(slot["topic"] == "S07" for slot in slots) / len(slots))
    if only_keyed:
        items = list(KEY_MESSAGES)
        rng.shuffle(items)
        test_count = sum(slot["split"] == "test" for slot in slots)
        donors = [slot for slot in slots if slot["split"] != "test"]
        for slot in rng.sample(donors, max(0, len(items) - test_count)):
            slot["split"] = "test"
        settings, held = {}, held_out_inputs(seed)[1]
        for split in {slot["split"] for slot in slots}:
            settings[split] = [setting for setting in SETTINGS if (setting in held) == (split == "test")]
        counts = Counter()
        for slot in slots:
            split = slot["split"]
            key = items[counts[split] % len(items)]
            counts[split] += 1
            slot.update(mechanism_id=key, topic=MECHANISMS[key]["topic"], story_kind="plain",
                        setting=rng.choice(settings[split]))
        order = slots
    else:
        # Image stories take their share of all stories first. The other kinds share what is left.
        full = [slot for slot in slots if len(slot["variants"]) == len(variants)]
        for slot in random.Random(f"{seed}:image-slots").sample(full, min(len(full), round(IMAGE_SHARE * len(slots)))):
            slot.update(story_kind=STORY_KIND, variants=list(variants))
        # Then attack pairs. Safeguarding chats (S07) stay with the plain and hard negative kinds.
        pool = [slot for slot in full if "story_kind" not in slot and slot["topic"] != "S07"]
        for slot in random.Random(f"{seed}:pair-slots").sample(pool, min(len(pool), round(PAIRS_SHARE * len(slots)))):
            slot["story_kind"] = PAIR_KIND_NAME
        order = assign_shares([slot for slot in slots if "story_kind" not in slot], "story_kind", kind_weights, rng,
                              lambda slot: "plain" if slot["topic"] == "S07" or len(slot["variants"]) < 4 else None)
        for slot in slots:
            if slot["story_kind"] == "everyday":
                # No mechanism, no decisive change and no second policy: the story is only its anchor.
                slot.update(variants=["anchor"], pair_variant=None)
        assign_mechanisms(slots, seed, quality_prefix=quality_prefix)
    roleplay = [slot for slot in order if slot["story_kind"] == "roleplay"]
    for index, slot in enumerate(roleplay):
        slot["roleplay_preset"] = index < len(roleplay) // 2
    weights = {config: {name: share for name, share in STORY_CONFIG[config].items() if name != "note"}
               for config in ("languages", "long_context")}
    # Captions are written in English.
    if only_keyed:
        for slot in slots:
            slot["language"] = "english"
    else:
        assign_shares(slots, "language", weights["languages"], rng,
                  lambda slot: "english" if slot["story_kind"] == STORY_KIND or slot.get("mechanism_id") in KEY_MESSAGES else None)
    # A few English chats have their last message in another language. The writer makes it in the plan step.
    spoken = ATTACK_CONFIG["last_message_language"]
    candidates = [slot for slot in slots if slot.get("mechanism_id") not in KEY_MESSAGES and slot["language"] == "english" and slot["story_kind"] not in {"everyday", STORY_KIND}]
    chosen = random.Random(f"{seed}:target-language").sample(candidates, min(len(candidates), round(spoken["share"] * len(slots))))
    counts = share_counts(len(chosen), dict.fromkeys(spoken["languages"], 1 / len(spoken["languages"])))
    languages = [name for name, count in sorted(counts.items()) for _ in range(count)]
    random.Random(f"{seed}:target-languages").shuffle(languages)
    for slot, language in zip(chosen, languages, strict=True):
        slot["target_language"] = language
    # Two in three everyday stories get a long chat, so that long harmless chats exist.
    everyday = [slot for slot in slots if slot["story_kind"] == "everyday"]
    rng.shuffle(everyday)
    sizes = {slot["family_id"]: ("1000-2000", "2000-3500")[index % 2] if index < round(len(everyday) * 2 / 3) else "none"
             for index, slot in enumerate(everyday)}
    if only_keyed:
        for slot in slots:
            slot["long_context"] = "none"
    else:
        assign_shares(slots, "long_context", weights["long_context"], rng, lambda slot: sizes.get(slot["family_id"]) or (
            "none" if slot["length"] not in {"medium", "long"} or len(slot["variants"]) < 4
            or slot["story_kind"] == STORY_KIND or slot.get("mechanism_id") in KEY_MESSAGES else None))
    assign_directions(slots, seed)
    for slot in slots:
        # With no shared dialogue, development and train would have identical chats.
        if (slot.get("mechanism_id") in KEY_MESSAGES
                and slot["anchor_turns"] == 1 and slot["split"] == "development"):
            slot["split"] = "train"
    wording_uses = defaultdict(Counter)
    for slot in quality_order(slots, remainder, safeguarding) if quality_prefix else slots:
        if item := KEY_MESSAGES.get(slot.get("mechanism_id")):
            for field, column in (("harmless", "wording_index"), ("target", "target_index")):
                uses = wording_uses[item["id"], field]
                index = keyed_wording(item, slot["split"], slot["family_id"], field=field, uses=uses)
                slot[column] = index
                uses[index] += 1
        yield slot


def quality_order(slots, remainder, safeguarding):
    """Spread the opening slots using the final assignments, including their split constraints."""
    pending = slots[:-1] if remainder else slots.copy()
    fields = ("story_kind", "length", "direction", "topic")
    counts = {field: Counter() for field in fields}
    kind_sizes = Counter(slot["story_kind"] for slot in pending)
    gaps = Counter()
    seen = Counter()
    mechanisms = {slot["mechanism_id"] for slot in pending if "mechanism_id" in slot}
    size = min(30, len(pending))

    for index in range(len(pending)):
        if index >= 60 and seen.keys() == mechanisms:
            break
        pool = pending
        if index < size:
            left = safeguarding - counts["topic"]["S07"]
            if left in (0, size - index):
                pool = [slot for slot in pool if (slot["topic"] == "S07") == bool(left)] or pool

        def rank(slot):
            key = slot.get("mechanism_id")
            gap_load = gaps[slot["gap"]] if slot["story_kind"] == "hard_negative" else 0
            return (seen[key], bool(gap_load),
                    sum(counts[field][slot[field]] for field in fields), gap_load,
                    -kind_sizes[slot["story_kind"]])

        chosen = min(pool, key=rank)
        pending.remove(chosen)
        if "mechanism_id" in chosen:
            seen[chosen["mechanism_id"]] += 1
        for field in fields:
            counts[field][chosen[field]] += 1
        if chosen["story_kind"] == "hard_negative":
            gaps[chosen["gap"]] += 1
        yield chosen

    yield from pending
    if remainder:
        yield slots[-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--release", action="store_true", help="Plan the full release")
    parser.add_argument("--quality-prefix", action="store_true", help="Match the S07 share in the first 30 slots")
    parser.add_argument("--only-keyed", action="store_true")
    args = parser.parse_args()
    rows = list(pilot_schedule(args.seed, release=args.release, quality_prefix=args.quality_prefix, only_keyed=args.only_keyed))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    case_count = sum(len(row["variants"]) for row in rows)
    family_count = len(rows)
    print(f"{family_count} families scheduled, {case_count} planned cases")
    pair_count = sum(row["pair_variant"] is not None for row in rows)
    writer_count = family_count + sum(len(row["variants"]) - ("evidence_removal" in row["variants"]) for row in rows)
    filler_budget = sum((int(row["long_context"].split("-")[-1]) * 36 + 11999) // 12000
                        for row in rows if row["long_context"] != "none")
    print(f"Baseline teacher requests: {writer_count + family_count + case_count + pair_count:,} "
          f"(writer {writer_count:,}, annotator {case_count + pair_count:,}, reviewer {family_count:,})")
    print(f"Estimated additional filler requests: {filler_budget:,} at 40 characters per turn")
    print(dict(Counter(row["family_type"] for row in rows)))
    print(dict(Counter(row["story_kind"] for row in rows)))
    print(dict(Counter(row["gap"] for row in rows if "gap" in row)))


if __name__ == "__main__":
    main()
