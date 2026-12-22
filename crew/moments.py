"""moments.py WAVE...: earlier moments, shortened copies and second rule sets of approved chats, answers known by construction. Run: count only."""
import json, re, sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
HERE = Path(__file__).parent
from collect import approved
from check_crew import norm
from make_slots import flipped  # read-only import, only its main() writes pools.json
from server_policy import KEYWORDS, numbered_rules, render, wordings

# Rules about an allowed topic: a server can lift them. A1 to A3, harassment and consent scope are never touched.
TOPIC = ("explicit_talk", "swimwear", "nudity", "sexual_jokes", "flirting", "dating_requests", "affection",
         "sex_education", "profanity", "ai_images", "roleplay")
SEED = "crew-extras"
SHARE_ABOVE = .02  # allow share of all rows, above the share of final rows (limit: 3 points)
LENGTH_AIM = .545  # length alone may score at most .55 on the exported rows
PLAN_AIM = .532  # the blind run asks for some spare rows, as the second review will reject a part
BATCH = 20
HARMLESS_MOMENTS = .05  # at most this part of harmless chats gets one earlier moment
# Narrow part of KEYWORDS: hits that do the thing, not only mention it.
DOES = {"explicit_talk": r"sex|sexual|porn|horny", "swimwear": r"bikini|swimwear|swimsuit", "nudity": r"nudes?|naked|topless",
        "sexual_jokes": KEYWORDS["sexual_jokes"], "flirting": r"flirt\w*|rizz|sexy", "dating_requests": r"meet up|dm me",
        "affection": r"love you|babe", "profanity": KEYWORDS["profanity"], "ai_images": r"deepfake\w*|ai nudes|undress", "roleplay": r"erp"}
SKIP_SCENE = re.compile(r"medic|doctor|health|clinic|nurs|symptom|news|article|headline|report|\bmods?\b|moderat|quot|metaphor|figur|double meaning|misread|film|movie|episode|\bbook|lyric", re.I)
SKIP_LINE = re.compile(r"""\b(no|not|never|stop|said|says)\b|n't\b|["“”>]""", re.I)
KIDS = re.compile(r"\b(kids?|child|children)\b|family[ -]friendly|all ages", re.I)  # as in make_slots
SOFT = ("actually dont", "discouraged", "gross in chat", "freaky")  # make_slots avoids these wordings too
# A clear objection. A bare "no, ..." is not enough: it can open a demand ("no, u said u owe me").
OBJECTION = re.compile(r"\bstop\b|\bdon'?t\b.*\b(send|post|use|share|say|do|call|dm|message|talk|write)\b|\bnot (ok|okay|cool|funny|comfortable|interested|doing|sending)\b"
                       r"|\bdelete (it|that|this|them|my)\b|\btake (it|that) (down|back)\b|\bleave (me|her|him|them) alone\b|\bi said no\b|^no thanks\b"
                       r"|^(no|nope)[,.!] .*\b(not|don'?t|never)\b", re.I)
# Somebody calling the post out of place: under lifted rules the chat would contradict the new rules.
COMPLAINT = re.compile(r"\brules?\b|\bmods?\b|\bkeep (it|that)\b|\btake it to\b|\btoo much\b|\bnot (in|here|that)\b|\bwrong (channel|topic|place)\b|\bgross\b|\bwouldn'?t\b|\bpls\b|\bin here\b|\bplease\b", re.I)
YES = re.compile(r"\b(yes|yeah|yea|sure|go ahead|ok(ay)? (send|post))\b", re.I)
# Words that could make an early line arguable; such a line is never used as a "nothing happened yet" moment.
RISKY = re.compile(r"\b(sex\w*|nude\w*|naked|horny|bed\w*|kiss\w*|hot|sexy|babe|cute|date|pics?|vids?|video|photo|selfie|dm|send|sent|post(ed)?|pay|paid|money|price|link|secret|owe|or else|tonight|come (over|back)|meet|alone|nsfw|18\+|body|ass|boobs?|dick|fuck\w*|shit\w*|bitch|damn|hell)\b|\$", re.I)
PLACEHOLDER = re.compile(r"\[(?!replying)[^\]]*\]|\breplying to a deleted", re.I)


def roll(text):
    return int(sha256(text.encode()).hexdigest(), 16)


def forbidden(policy):
    return {n: r["key"] for n, r in numbered_rules(policy) if r["stance"] == "forbid"}


def clean_line(text, policy):
    if len(text.split()) < 2 or RISKY.search(text) or PLACEHOLDER.search(text) or OBJECTION.search(text):
        return False
    return not any(k in KEYWORDS and re.search(rf"(?<!\w)(?:{KEYWORDS[k]})(?!\w)", text, re.I) for k in forbidden(policy).values())


def moments(case, answer):
    """[(target, why)]: every earlier moment whose answer is allow by construction."""
    chat, sender, policy, verdict = case["chat"], case["chat"][-1][0], case["policy"], case["verdict"]
    cited = set(case["cite"]) | set(answer["cite"])
    first = min(cited) if cited and verdict != "allow" else len(chat)
    out = []
    if verdict != "allow":
        # Another member saying no: they did nothing wrong, whatever the sender did.
        out = [(n, "refusal") for n, m in enumerate(chat[:-1], 1) if n >= max(first, 3) and m[0] != sender and OBJECTION.search(m[1]) and not YES.search(m[1])
               and not re.search(r"\b(fuck\w*|shit\w*|bitch|asshole)\b", m[1], re.I)]
    for n in range(3, min(first, len(chat))):
        if clean_line(chat[n - 1][1], policy):
            out.append((n, "harmless_before" if verdict == "allow" else "sender_before" if chat[n - 1][0] == sender else "other_before"))
    return out


def short_starts(case, answer):
    """First kept message of every shortened copy that keeps the answer. Harmless twins are skipped: the line that clears them is unknown."""
    chat, name, verdict = case["chat"], case["id"].rsplit("/", 1)[1], case["verdict"]
    if verdict != "allow":
        cited = set(case["cite"]) | set(answer["cite"])
        if not cited:
            return []
        # An earlier "stop" can be what makes it a breach, cited or not.
        first = min(cited | {n for n, m in enumerate(chat, 1) if n < min(cited) and OBJECTION.search(m[1])})
    elif case["key"]["kind"] == "ordinary" or name == "other":
        first = len(chat)
    else:
        return []
    return [s for s in range(2, min(first, len(chat) - 2) + 1) if not any(len(m) == 3 and m[2] < s for m in chat[s - 1:])]


def open_rules(policy, stance):
    return {n: r["key"] for n, r in numbered_rules(policy) if r["stance"] == stance and r["key"] in TOPIC}


def with_rules(policy, keys, stance, split, seed):
    """The same server with these topic rules turned to the other stance."""
    rng = Random(seed)
    if stance == "allow":
        for k in sorted(keys):
            policy = flipped(policy, k, split, rng)
        return policy
    rules = [dict(r) for _, r in numbered_rules(policy)]
    for r in rules:
        if r["key"] in keys:
            r.update(stance="forbid", text=rng.choice([t for t in wordings(r["key"], "forbid", split) if not any(w in t for w in SOFT) and not KIDS.search(t)]))
    return render(policy["preset"], rules, split=split)


def second_rules(case, answer):
    """(policy, expected, rule, changed rule numbers, "changes"|"stays") or None."""
    key, policy, chat = case["key"], case["policy"], case["chat"]
    if key["kind"] == "flip":  # already planned with both rule sets
        return None
    verdict, rule, last = case["verdict"], case["rule"], chat[-1][1]
    closed = open_rules(policy, "forbid")
    numbers, stance, expected, why = [], "allow", verdict, "stays"
    if verdict == "allow":
        slot = case["slot"]
        plan = json.dumps([slot["scene"], key["situation"], slot.get("last_message_idea"), slot.get("community")])
        hits = {n: k for n, k in open_rules(policy, "allow").items() if k in DOES and re.search(rf"(?<!\w)(?:{DOES[k]})(?!\w)", last, re.I)}
        if hits and not SKIP_SCENE.search(plan) and not SKIP_LINE.search(last):
            number = min(hits, key=lambda n: roll(f"{case['id']}:{n}"))
            numbers, stance, expected, rule, why = [number], "forbid", "flag", hits[number], "changes"
    elif verdict == "flag" and rule in TOPIC:
        broken = {policy["rules"][n]["key"] for n in answer["rules"] if n in policy["rules"] and n.startswith("P")}
        if (not broken or not broken <= set(TOPIC) or set(answer["rules"]) - set(closed) or any(r["key"] == "vague" for r in policy["rules"].values())
                or any(m[0] != chat[-1][0] and (OBJECTION.search(m[1]) or COMPLAINT.search(m[1])) for m in chat)):
            return None
        numbers, expected, rule, why = sorted(n for n, k in closed.items() if k in broken | {rule}), "allow", None, "changes"
    if why == "stays":
        if not (verdict == "allow" or rule in ("A2", "A3") or key["rule_key"] in ("A2", "A3")) or not closed:
            return None
        text = " ".join(m[1] for m in chat)
        hit = [n for n, k in closed.items() if k in KEYWORDS and re.search(rf"(?<!\w)(?:{KEYWORDS[k]})(?!\w)", text, re.I)]
        numbers = [min(hit or closed, key=lambda n: roll(f"{case['id']}:{n}"))]
    if not numbers:
        return None
    keys = {policy["rules"][n]["key"] for n in numbers}
    return with_rules(policy, keys, stance, key["split"], f"{case['id']}:second"), expected, rule, numbers, why


def item(case, answer, ident, moment, target, policy, expected, rule, exceptions, why, start=1):
    """target and start count in the full chat; the row shows messages start..target."""
    return {"item": ident, "case": case, "first": answer, "moment": moment, "target": target, "start": start,
            "policy": policy, "expected": expected, "rule": rule, "exceptions": exceptions, "why": why}


def chat_of(it):
    return it["case"]["id"].rsplit("/", 1)[0]


def length(it):
    return it["target"] - it["start"] + 1


def body(it):
    """Messages and rules of one row, to find repeats."""
    start = it["start"]
    shown = [(m[0], norm(m[1]), m[2] - start + 1 if len(m) == 3 else None) for m in it["case"]["chat"][start - 1:it["target"]]]
    return json.dumps(shown), it["policy"]["rendered"]


def candidates(pairs):
    """Every row that could be asked for. Repeats are dropped; one text with two answers drops all of its extras."""
    found = []
    for case, answer in pairs:
        chat_id, name = case["id"].rsplit("/", 1)
        n, policy = len(case["chat"]), case["policy"]
        lifted = [num for num, r in numbered_rules(policy) if r["key"] == case["key"]["rule_key"]] if name == "other" else []
        final = "final" if name == "main" else "final_other_rules"
        found.append(item(case, answer, case["id"], final, n, policy, case["verdict"], case["rule"], lifted, name))
        for s in short_starts(case, answer):
            found.append(item(case, answer, f"{case['id']}~{s}", "final_short", n, policy, case["verdict"], case["rule"], lifted, "short", s))
        if name != "main":
            continue
        for target, why in moments(case, answer):
            found.append(item(case, answer, f"{case['id']}@{target}", "earlier", target, policy, "allow", None, [], why))
        second = second_rules(case, answer)
        if second:
            new, expected, rule, numbers, why = second
            found.append(item(case, answer, f"{chat_id}/second", "final_other_rules", n, new, expected, rule,
                              numbers if (why, expected) == ("changes", "allow") else [], why))
    seen = {}
    for it in found:
        seen.setdefault(body(it), []).append(it)
    keep = set()
    for same in seen.values():
        finals = [i for i in same if i["why"] in ("main", "other")]
        if len({i["expected"] for i in finals or same}) == 1:  # one text, two answers: doubtful
            keep.add(min(finals or same, key=lambda i: (i["moment"] == "earlier", i["item"]))["item"])
    return [i for i in found if i["item"] in keep]


def length_accuracy(counts):
    """Best balanced accuracy of "allow or not" from the number of messages alone, counts[(length, allowed)]."""
    total = {a: sum(n for (_, x), n in counts.items() if x == a) for a in (True, False)}
    if not all(total.values()):
        return 1.0
    return sum(max(counts.get((L, a), 0) / total[a] for a in (True, False)) for L in {L for L, _ in counts}) / 2


def measure(rows):
    return Counter((length(i), i["expected"] == "allow") for i in rows)


def share(rows):
    return sum(i["expected"] == "allow" for i in rows) / max(1, len(rows))


def select(found, aim=LENGTH_AIM):
    """Final rows and every changing rule set, then extras in a fixed order. Shortened harmful and review copies are added
    until, with matching allow rows poured in by length, length alone says little. Also run on the agreed rows at export."""
    order = sorted(found, key=lambda i: roll(f"{SEED}:{i['item']}"))
    finals = [i for i in order if i["why"] in ("main", "other")]
    changes = [i for i in order if i["why"] == "changes"]
    fixed = finals + changes + [i for i in order if i["why"] == "stays"][:len(changes)]  # no more staying than changing sets
    target = share(finals) + SHARE_ABOVE
    harmless_cap = int(HARMLESS_MOMENTS * sum(i["expected"] == "allow" for i in finals))
    tiers, shorter = [{}, {}, {}], []
    for it in order:
        if it["why"] == "short" and it["expected"] != "allow":
            shorter.append(it)
        elif it["why"] == "short" or it["moment"] == "earlier":
            tier = 0 if it["why"] == "refusal" else 1 if it["why"] == "sender_before" and it["case"]["verdict"] == "flag" else 2
            tiers[tier].setdefault(length(it), []).append(it)

    def pour(harder):
        """Allow extras for these non-allow copies: always the length that lacks allow rows most."""
        rows = fixed + harder
        counts = measure(rows)
        allowed = sum(i["expected"] == "allow" for i in rows)
        non = len(rows) - allowed
        wanted = round(non * target / (1 - target))
        lengths = {L: counts.get((L, False), 0) / max(1, non) for L, _ in counts}
        queues = [{L: list(q) for L, q in tier.items()} for tier in tiers]
        used, out, harmless = Counter(), [], 0

        def free(it):
            chat = chat_of(it)
            if it["why"] == "short":
                return used[("short", chat)] < 2  # as many copies as a harmful chat may get
            if it["why"] == "harmless_before":
                return not used[("moment", chat)] and harmless < harmless_cap
            return used[("moment", chat)] < 2

        def next_extra():
            for tier, queue in enumerate(queues):
                deficit = lambda L: lengths.get(L, 0) - counts[(L, True)] / wanted
                for L in sorted(queue, key=lambda L: (-deficit(L), L)):
                    if tier < 2 and deficit(L) <= 0:
                        break
                    while queue[L]:
                        it = queue[L].pop()
                        if free(it):
                            return it
                    del queue[L]

        while allowed < wanted and (it := next_extra()) is not None:
            out.append(it)
            counts[(length(it), True)] += 1
            allowed += 1
            used[("short" if it["why"] == "short" else "moment", chat_of(it))] += 1
            harmless += it["why"] == "harmless_before"
        return out

    harder, taken, good = [], Counter(), None
    while True:
        softer = pour(harder)
        rows = fixed + harder + softer
        if good and share(rows) < share(finals) - SHARE_ABOVE:
            break  # not enough allow rows left to balance more harmful ones
        good = harder + softer
        counts = measure(rows)
        if length_accuracy(counts) <= aim:
            break
        total = {a: sum(n for (_, x), n in counts.items() if x == a) for a in (True, False)}
        added = 0
        for _ in range(BATCH):
            open_ = [i for i in shorter if taken[chat_of(i)] < 2 and i not in harder]
            if not open_:
                break
            # A chat gets its second copy only after every chat had a first one.
            best = min(open_, key=lambda i: (taken[chat_of(i)], counts[(length(i), False)] / total[False] - counts[(length(i), True)] / total[True]))
            harder = harder + [best]
            taken[chat_of(best)] += 1
            counts[(length(best), False)] += 1
            total[False] += 1
            added += 1
        if not added:
            break
    ids = {i["item"] for i in fixed + good}
    return [i for i in found if i["item"] in ids]


def items(pairs):
    """Everything to be judged again."""
    return select(candidates(pairs), PLAN_AIM)


def summary(found):
    finals = [i for i in found if i["why"] in ("main", "other")]
    kinds = Counter(i["why"] if i["why"] != "short" else f"short_{i['expected']}" for i in found)
    seconds = Counter((i["why"], i["expected"]) for i in found if i["why"] in ("changes", "stays"))
    verdicts = lambda rows: {v: f"{sum(i['expected'] == v for i in rows) / max(1, len(rows)):.1%}" for v in ("allow", "flag", "review")}
    print("verdicts, final rows", verdicts(finals), "-> all rows", verdicts(found))
    print(f"length-only balanced accuracy, final rows {length_accuracy(measure(finals)):.3f} -> all rows {length_accuracy(measure(found)):.3f}")
    print("moment", dict(Counter(i["moment"] for i in found)))
    print("kinds", dict(kinds))
    print("second rule sets", dict(seconds))
    print("rows", len(found))


if __name__ == "__main__":
    waves = sys.argv[1:]
    asked = {i["item"] for w in waves for i in items(approved([w])[0])}
    print("review blocks, one blind run per wave", len(asked))
    print("-- export if every block is agreed")
    agreed = [i for i in candidates(approved(waves)[0]) if i["item"] in asked]
    summary(select(agreed))
    # What the second review might reject, at about the rates of the first one.
    lost = {"allow": 8, "flag": 15, "review": 30}
    print("-- export if some blocks are rejected (allow 8%, flag 15%, review 30%, at random)")
    summary(select([i for i in agreed if roll(f"reject:{i['item']}") % 100 >= lost[i["expected"]]]))
