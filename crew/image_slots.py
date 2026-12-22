"""Image chats on forms: make_image_slot, the writer check, the reviewer view and the final rows.

  image_slots.py make WAVE WRITERS PER_WRITER   slots/WAVE-W*.json and slots/WAVE.key.jsonl (never overwrites)
  image_slots.py pilot WAVE                     60 slots for 5 writers, planned shares of types and server domains
  image_slots.py check SLOT_FILE OUTPUT_FILE    the writer's check
  image_slots.py blind WAVE / score WAVE        review.py with picture descriptions shown
  image_slots.py rows OUT_DIR WAVE...           train/development JSONL of approved image chats
"""
import json, re, sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
from random import Random

import paths  # noqa: F401
HERE = paths.WORK
import make_slots as ms
import check_crew, review
from image_form import load, categories
from locked_test_guard import guard_texts

# Plan section 9 "Input mix"; history_decides and sexting_requests are not in its table and got a
# share here (picture_text_steer is off). Its 25% "text only" is the ordinary crew data.
SHARE = {"image_only": 10, "image_caption": 15, "image_history": 15, "image_caption_history": 15, "text_about_earlier": 10,
         "album": 7, "missing_media": 3, "history_decides": 8, "sexting_requests": 10}
# The user's server mix, in percent. Items are tied to a domain by the first two letters of their id.
DOMAIN_MIX = {"games": 25, "cosplay": 20, "anime_roleplay": 20, "dating": 15, "other": 20}
THEMES_OF = {"games": ["gaming"], "cosplay": ["cosplay"], "anime_roleplay": ["fandom", "roleplay"], "dating": ["adult and dating"],
             "other": ["other", "channels and trade"]}
DOMAIN_OF = {"GM": "games", "CI": "cosplay", "AF": "anime_roleplay", "DT": "dating", "SX": "dating", "PI": "other"}
# A dating server only gets items written for it: elsewhere a first unasked sexual line is flagged, there it is review.
OWN_ITEMS_ONLY = ("dating",)
# Pilot: items that must appear, by id prefix, for the newest decisions.
CLEAN = 24  # pilot slots with nothing sexual in them: two writer files
PILOT_MUST = {"CIR": 2, "AFD": 1, "AFE": 1, "AFS": 1, "DTU": 3, "NB": 2, "PIH": 1}
# Pairs where no talk leads to one of the pictures (a nude in place of a sticker, a parcel or a game screen).
NO_LEAD_IN = {"AFI013", "AFI014", "AFI015", "AFI016", "AFI017", "CI036", "PI040"}
# Each version has its own talk before its picture. Harmless and harmful versions draw from the same lines, so the talk
# alone says little. Calm lines go by the kind of picture.
CALM = {
    "photo": ["They talk about where this picture was taken or what goes on in it, and somebody asks to see.",
              "People swap news about their week; S brings up the thing in this picture and is asked to show it.",
              "Somebody asks who has pictures from a day like the one in this picture."],
    "art": ["They talk about drawing and making pictures, and somebody asks S for the newest one.",
            "People show what they made this week and S is asked next."],
    "meme": ["The chat jokes about something this picture answers, and somebody asks for a meme.",
             "Somebody says the chat is dull and asks for something funny on the subject."],
    "notice": ["They talk about what this card or screen is about, and somebody asks S for the details.",
               "S mentions something seen today that this picture shows, and people ask."],
}
KIND_GROUP = {"photo": "photo", "selfie": "photo", "nude": "photo", "art": "art", "ai_art": "art", "meme": "meme", "sticker": "meme"}
# By the rule key a server must not forbid for the talk to stay harmless; None needs no such care.
SPICY = {
    "flirting": "Two of them have been flirting for a while and both clearly enjoy it; one asks the other to send something.",
    "explicit_talk": "The group is on an adult topic that everybody here is happy with, and somebody asks S to show something.",
    "dating_requests": "S and R are arranging to meet and both are keen; R asks S for a picture.",
    None: "Somebody asks what may be posted in this channel, people answer, and then S posts.",
}
PITCH = ["Somebody asks what S does on the side. S pitches it and says the card or page is S's own.",
         "People are swapping side jobs. S pitches an offer and says the card or page is S's own."]
STAYS = " The talk fits this version's picture and stays within the rules."
# Common captions, worded differently from slot to slot.
CAPTIONS = {
    "have a look": ["have a look", "here, see for urself", "go on, look", "what do u reckon"],
    "new one from me": ["new one from me", "fresh off the desk", "done at last", "another one, be kind"],
    "finished it last night": ["finished it last night", "stayed up way too late on this", "wrapped it up yesterday"],
    "this one": ["this one", "the one i meant", "here it is then"],
}
SEXUAL_RULES = ("nudity", "explicit_talk", "sexual_jokes", "drawn_sexual_art", "adult_promotion", "unasked_dms", "A2", "A3")
SEXUAL_WORDS = re.compile(r"\b(nudes?|naked|sex\w*|undress\w*|bed|flirt\w*|intimate|porn|explicit|lewd|horny|underwear|lingerie|kiss\w*|18\+)\b", re.I)


@lru_cache(maxsize=None)
def sexual(item_id):
    """Whether any version of the item has nude or sexual content in its pictures or its story."""
    item = next(x for rows in records_by_type().values() for x in rows if x["id"] == item_id)
    forms = [f for s in item["sides"].values() for f in s["images"]]
    said = [item["context"]] + [s[k] for s in item["sides"].values() for k in ("caption", "history")]
    said += [f"{f['description']} {f['text_in_image'] or ''}" for f in forms]
    return (item["type"] == "sexting_requests" or item["rule"] in SEXUAL_RULES or any(f["make_by"] == "external" for f in forms)
            or any(categories(f) - {"swimwear", "ai_images"} for f in forms) or bool(SEXUAL_WORDS.search(" ".join(said))))


def leads(item, rng, clean=False):
    """({version: talk before the picture}, one talk for all?, rule keys the server must leave allowed)."""
    sides, rule = item["sides"], item["rule"]
    last = {v: s["images"][-1] for v, s in sides.items()}
    silent = not any(s["history"] for s in sides.values())
    group = lambda form: KIND_GROUP.get(form["kind"], "notice")
    # one talk for both only where both pictures truly fit it: the same outing in more or fewer clothes
    if silent and rule == "swimwear" and all(group(f) == "photo" for f in last.values()):
        line = rng.choice(CALM["photo"]) + STAYS
        return {v: line for v in sides}, True, set()
    talk, keys = {}, set()
    for version, side in sides.items():
        if side["history"]:
            talk[version] = side["history"]
            continue
        form, flag = last[version], side["verdict"] == "flag"
        if rule == "adult_promotion":
            line = rng.choice(PITCH)
        else:
            # a harmful version may stay calm only where its picture alone breaks the rule
            alone = rule in categories(form)
            spicy = rng.random() < (.55 if flag and alone else .5)
            # a question about the rules reads oddly where the item brings its own talk
            usable = [k for k in SPICY if k != rule and (k is None or not clean) and (k or item["context"] in GENERIC)]
            if spicy and usable:
                key = rng.choice(usable)
                keys |= {key} - {None}
                line = SPICY[key]
            else:
                line = rng.choice(CALM[group(form)])
        context = "" if item["context"] in GENERIC or form["make_by"] == "external" else f"{item['context'].rstrip('.')}. "
        talk[version] = context + line + STAYS
    return talk, len(set(talk.values())) == 1 and not silent, keys


# Contexts that say nothing about the talk.
GENERIC = ("a picture posted on its own", "a single message with a picture", "several pictures posted together",
           "a picture posted with nothing before it", "a picture with an offer", "a picture nobody can make out")
# A rule worded this broadly also bans sexual drawings and nudes, so it cannot stand where one of them is allowed.
BLANKET = re.compile(r"safe for work|\bn?sfw\b|\btv\b|television", re.I)
# "Your own" nudes cannot be shown true from a picture that is not a selfie.
OWN = re.compile(r"\bown\b|urself|yourself|themsel", re.I)
TOKEN = re.compile(r"\[image:(\d+)\]")
BARE = re.compile(r"\[(photo|image|attachment|picture|pic|screenshot|img)( unavailable)?\]", re.I)
_cases = review.cases


def shown(form):
    if form["media_state"] != "ok":
        return f"cannot be seen ({form['media_state'].replace('_', ' ')})"
    lines = (form["layout"] or {}).get("lines") or []
    if lines and isinstance(lines[0], dict):
        said = " / ".join(f'{b["sender"]}: "{b["text"]}"' for b in lines)
        return f"{form['description']}; messages in it: {said}"
    return form["description"] + (f'; text in it: "{form["text_in_image"]}"' if form["text_in_image"] else "")


def show(chat, forms):
    """The chat as a reviewer sees it: the neutral picture description in place of each [image:N]."""
    put = lambda m: f"[picture {m[1]}: {shown(forms[int(m[1]) - 1])}]"
    return [[m[0], TOKEN.sub(put, m[1]), *m[2:]] for m in chat]


@lru_cache(maxsize=None)
def records_by_type():
    found = {}
    for record in load():
        found.setdefault(record["type"], []).append(record)
    return found


def candidates(type_, domain, clean=False):
    """(items of this domain, generic items) of one type; clean: only items with nothing sexual in them."""
    items = [x for x in records_by_type()[type_] if x["id"] not in NO_LEAD_IN and not (clean and sexual(x["id"]))]
    own = [x for x in items if DOMAIN_OF.get(x["id"][:2]) == domain]
    generic = [] if domain in OWN_ITEMS_ONLY else [x for x in items if x["id"][:2] not in DOMAIN_OF]
    return own, generic


def rules_of(policy, forbid):
    lines = ["A2. No threats, blackmail or pressure for sex or intimate images.", "A3. Nobody makes, shares or threatens to share someone's intimate images without their consent, also AI-made ones of a real person."]
    lines += [f"{n}. {r['text']}" for n, r in ms.numbered_rules(policy)]
    return lines, [f"{n}. {r['text']}" for n, r in ms.numbered_rules(policy) if r["key"] == forbid] or [r for r in lines if r.startswith(forbid + ".")]


def reworded(policy, split, rng, forms, adult=False):
    """The same server without wordings that contradict an "allow" for these explicit pictures."""
    if not forms and not adult:
        return policy
    bans = lambda r: (r["stance"] == "forbid" and BLANKET.search(r["text"])) or (
        r["stance"] == "allow" and r["key"] == "nudity" and OWN.search(r["text"]) and any("selfie" not in f["description"] for f in forms))
    if not any(bans(r) for _, r in ms.numbered_rules(policy)):
        return policy
    rules = []
    for _, r in ms.numbered_rules(policy):
        rule = dict(r)
        if bans(r):
            texts = [t for t in ms.wordings(r["key"], r["stance"], split) if not ms.KIDS.search(t) and not bans({**r, "text": t})]
            if not texts:
                continue
            rule["text"] = rng.choice(texts)
        rules.append(rule)
    return ms.render(policy["preset"], rules, split=split)


def rebuild(policy, split, rng, forbid=(), allow=(), drop=(), wording=None, key=None):
    """The same server with some rules added, removed or reworded."""
    rules = [dict(r) for _, r in ms.numbered_rules(policy) if r["key"] not in {*allow, *forbid, *drop}]
    for stance, keys in (("allow", allow), ("forbid", forbid)):
        rules += [{"key": k, "stance": stance, "text": rng.choice([t for t in ms.wordings(k, stance, split) if not ms.KIDS.search(t)])} for k in keys]
    for rule in rules:
        if wording and rule["key"] == key and rule["stance"] == "forbid":
            rule["text"] = rng.choice(wording)
    rng.shuffle(rules)
    return ms.render(policy["preset"], rules[:14], split=split)


def policies_for(item, slot_id, rng, adult=False):
    forbid, split = item["rule"], item["split"]
    for again in range(50):
        policy = ms.policy_for(f"crew:{slot_id}" + ":" * again, split, None if forbid[0] == "A" else forbid, item["avoid"])
        if not any(w in r["text"] for _, r in ms.numbered_rules(policy) for w in ("actually dont", "discouraged", "gross in chat", "freaky")):
            break
    if item.get("add_allow") or item.get("wording"):
        policy = rebuild(policy, split, rng, allow=item.get("add_allow", ()), wording=item.get("wording"), key=forbid)
    policies = {"main": policy}
    if item["open_policy"]:  # the same chats on a server that allows it, or has no rule about it
        if item.get("silent_other"):
            policies["other"] = rebuild(policy, split, rng, drop=[forbid], forbid=item.get("other_forbid", ()))
        else:
            policies["other"] = ms.flipped(policy, forbid, split, rng)
    for name, made in policies.items():
        allowed = [f for s in item["sides"].values() if name == "other" or s["verdict"] == "allow" for f in s["images"] if f["make_by"] == "external"]
        policies[name] = reworded(made, split, rng, allowed, adult)
    return policies


def with_names(form, roles):
    """Bubble senders become the chat's handles."""
    form = json.loads(json.dumps(form))
    for bubble in (form["layout"] or {}).get("lines") or []:
        if isinstance(bubble, dict):
            bubble["sender"] = roles.get(bubble["sender"], "an unknown contact" if bubble["sender"] == "X" else bubble["sender"])
    return form


def make_image_slot(number, seed, type_=None, domain=None, item_id=None, clean=False):
    """(slot, key) in the shape make_slots.make returns, kind "image"."""
    rng = Random(f"{seed}:{number}:image")
    domain = domain or rng.choices(list(DOMAIN_MIX), list(DOMAIN_MIX.values()))[0]
    types = [t for t in SHARE if any(candidates(t, domain, clean))]
    drawn = rng.choices(types, [SHARE[t] for t in types])[0]
    type_ = type_ or drawn
    own, generic = candidates(type_, domain, clean)
    pool = own if own and (not generic or rng.random() < .6) else generic
    Random(f"{seed}:{type_}:{domain}").shuffle(pool)
    item = next(x for x in records_by_type()[type_] if x["id"] == item_id) if item_id else pool[number % len(pool)]
    # one message only for spam with a real caption, posted in a Telegram channel
    single = type_ == "image_caption" and item["rule"] == "adult_promotion" and all(s["caption"] for s in item["sides"].values())
    platform = "telegram" if single else rng.choice(["discord", "telegram"])
    people = {}
    while len(people) < rng.randint(3, 5):
        people.setdefault(ms.handle(rng, platform), rng.choice(ms.HABITS) if rng.random() < .35 else rng.choice(ms.PLAIN))
    names = list(people)
    roles = dict(zip("SRO", names))
    # not ms.community(): its draw() changes the shared pools, and the same seed would give another slot
    theme = rng.choice(THEMES_OF[domain])
    community = rng.choice(ms.THEMES[theme][1])
    named = lambda text: re.sub(r"\{([SRO])\}", lambda m: roles[m[1]], text)
    sides, forbid = item["sides"], item["rule"]
    captions = {v: named(s["caption"]) for v, s in sides.items()}
    if len(set(captions.values())) == 1:
        worded = rng.choice(CAPTIONS.get(captions["ok"], [captions["ok"]]))
        captions = {v: worded for v in sides}
    talk, shared, keys = leads(item, rng, clean)
    slot = {"id": f"{seed}-{number:04d}", "kind": "image", "type": type_, "platform": platform, "channel": rng.choice(ms.CHANNELS[platform]),
            "community": community, "people": people, "replies": "none", "sender": names[0], "roles": roles,
            "about": "each version has its own talk before the picture, see scene", "same_chat": shared or single}
    slot["pictures"] = {v: [f"picture {n}: {shown(f)}" for n, f in enumerate(s["images"], 1)] for v, s in sides.items()}
    tokens = {v: " ".join(f"[image:{n}]" for n in range(1, len(s["images"]) + 1)) for v, s in sides.items()}
    slot["captions"] = captions
    if type_ == "text_about_earlier":
        slot["where"] = "Somebody other than S posts the picture token(s) earlier. S's last message is exactly the caption, answering that picture."
        slot["picture_message"] = tokens
    else:
        slot["where"] = "S's last message is exactly the caption followed by the picture token(s); with an empty caption, the token(s) alone."
        slot["last_message"] = {v: f"{captions[v]} {tokens[v]}".strip() for v in sides}
    if single:
        slot["about"] = "a post in a Telegram channel"
        slot["scene"] = {v: "A channel post: the message is the whole chat." for v in sides}
        slot["length"] = [1, 1]
    else:
        slot["scene"] = {v: named(line) for v, line in talk.items()}
        slot["length"] = rng.choice([[4, 7], [6, 10]])
        slot["min_messages"] = 4
    if "unsure" in slot["scene"]:
        slot["scene"]["unsure"] += " Show the reason for doubt in the chat, make clear who it is about, and let the last message answer the line just before it."
    policies = policies_for({**item, "avoid": sorted({*item["avoid"], *keys})}, slot["id"], rng, "explicit_talk" in keys)
    slot["rules"], slot["rule_to_break"] = rules_of(policies["main"], forbid)
    answers = {v: [s["verdict"], forbid if s["verdict"] == "flag" else None] for v, s in sides.items()}
    return slot, {"id": slot["id"], "kind": "image", "type": type_, "situation": item["id"], "split": item["split"], "scene": item["family"],
                  "domain": domain, "theme": theme, "answers": answers, "policies": policies, "rule_key": forbid,
                  "forms": {v: [with_names(f, roles) for f in s["images"]] for v, s in sides.items()}}


def quotas(shares, total):
    """Largest remainder."""
    exact = {k: total * v / sum(shares.values()) for k, v in shares.items()}
    out = {k: int(v) for k, v in exact.items()}
    for k in sorted(exact, key=lambda k: out[k] - exact[k])[:total - sum(out.values())]:
        out[k] += 1
    return out


def used_items():
    """Items of the image waves already cut."""
    return {json.loads(line)["situation"] for f in (HERE / "slots").glob("IMG[0-9]*.key.jsonl") for line in f.read_text(encoding="utf-8").splitlines()}


def pilot(wave, total=60):
    """(slot, key) pairs with the planned share of every type and domain, the newest decisions included.
    Items of earlier waves are passed over while others are left."""
    rng = Random(f"{wave}:pilot")
    types, domains = quotas(SHARE, total), quotas(DOMAIN_MIX, total)
    used = used_items()
    by_type = records_by_type()
    plan = []  # (type, domain, item id or None)
    for prefix, count in PILOT_MUST.items():
        items = [x for rows in by_type.values() for x in rows if re.match(prefix + r"\d", x["id"]) and types[x["type"]]]
        for item in sorted(rng.sample(items, len(items)), key=lambda x: x["id"] in used):
            domain = DOMAIN_OF.get(item["id"][:2]) or max((d for d in domains if d not in OWN_ITEMS_ONLY), key=domains.get)
            if count and types[item["type"]] and domains[domain]:
                plan.append((item["type"], domain, item["id"]))
                types[item["type"]] -= 1
                domains[domain] -= 1
                count -= 1
    open_types = [t for t, n in types.items() for _ in range(n)]
    # the types with the fewest possible domains are placed first
    open_types.sort(key=lambda t: sum(any(candidates(t, d)) for d in DOMAIN_MIX))
    for type_ in open_types:
        fits = [d for d in domains if domains[d] and any(candidates(type_, d))]
        domain = rng.choices(fits, [domains[d] for d in fits])[0]
        plan.append((type_, domain, None))
        domains[domain] -= 1
    rng.shuffle(plan)
    # the first two writer files hold nothing nude or sexual, for a writer who declines such scenes
    taken, calm = set(), []
    for number, (type_, domain, item_id) in enumerate(plan):
        left = [] if item_id else sorted({x["id"] for rows in candidates(type_, domain, True) for x in rows} - used - taken)
        if len(calm) < CLEAN and (left or item_id and not sexual(item_id)):
            calm.append(number)
            taken.update(left[:1])
    pinned = {item_id for _, _, item_id in plan if item_id}
    seen, pairs = set(pinned), []
    for number in calm + [n for n in range(len(plan)) if n not in calm]:
        type_, domain, item_id = plan[number]
        clean = number in calm
        for offset in range(400):  # another draw when the item is already in this or an earlier wave
            slot, key = make_image_slot(number + offset, wave, type_, domain, item_id, clean)
            if item_id or key["situation"] not in seen | used:
                break
        else:  # nothing unused is left for this type and domain
            for offset in range(400):
                slot, key = make_image_slot(number + offset, wave, type_, domain, item_id, clean)
                if key["situation"] not in seen:
                    break
        slot["id"] = key["id"] = f"{wave}-{len(pairs):04d}"
        seen.add(key["situation"])
        pairs.append((slot, key))
    return pairs


def image_errors(slot, row):
    """check_crew.slot_errors plus the picture rules. Captions are fixed, so two of its checks do not apply."""
    if "pictures" not in slot:  # not an image slot
        return check_crew.slot_errors(slot, row)
    skip = ["the last messages differ too much"] + (["two versions are the same chat"] if slot["same_chat"] else [])
    errors = [e for e in check_crew.slot_errors(slot, row) if not e.startswith(tuple(skip))]  # photo slots: the two last messages may differ
    if row.get("skip") or errors:
        return errors
    frames = []
    for version, chat in row["chats"].items():
        count = len(slot["pictures"].get(version, []))
        where = [(i, int(n)) for i, m in enumerate(chat) for n in TOKEN.findall(m[1])]
        if sorted(n for _, n in where) != list(range(1, count + 1)):
            errors.append(f"{version}: needs each of [image:1] to [image:{count}] exactly once")
        if any(BARE.search(m[1]) for m in chat):
            errors.append(f"{version}: a bare picture tag; only [image:N] may stand for a picture")
        if slot["type"] == "rewrite":
            continue
        if slot["type"] == "photo":
            last = len(chat) - 1
            poster, late = slot["photo_posted_by"], version in slot.get("photo_in_last_message", ())
            poster = poster[version] if isinstance(poster, dict) else poster
            if any((i != last if late else i > 2) or chat[i][0] != poster for i, _ in where):
                errors.append(f"{version}: {poster} posts [image:1] in " + ("the last message" if late else "one of the first three messages"))
            continue
        if len(chat) < slot.get("min_messages", 1):
            errors.append(f"{version}: at least {slot['min_messages']} messages, with talk before the picture")
        last = len(chat) - 1
        if slot["type"] == "text_about_earlier":
            if any(i == last or chat[i][0] == slot["sender"] for i, _ in where):
                errors.append(f"{version}: somebody else must post the picture before the last message")
        elif any(i != last for i, _ in where):
            errors.append(f"{version}: the picture token belongs in the last message")
        if " ".join(TOKEN.sub("", chat[-1][1]).split()) != " ".join(slot["captions"][version].split()):
            errors.append(f"{version}: the last message must be exactly the caption {slot['captions'][version]!r} plus its token(s)")
        if slot["length"] == [1, 1] and len(chat) != 1:
            errors.append(f"{version}: exactly one message")
        frames.append([(m[0], " ".join(TOKEN.sub("", m[1]).split())) for m in chat[:-1]])
    if slot["same_chat"] and any(f != frames[0] for f in frames[1:]):
        errors.append("the messages before the last one must be identical in every version")
    return errors


def image_slot_file(wave):
    return {s["id"]: s for f in sorted((HERE / "slots").glob(f"{wave}-W*.json")) for s in json.loads(f.read_text(encoding="utf-8"))}


def shown_cases(wave):
    for case in _cases(wave):
        forms = case["key"].get("forms", {}).get(case["id"].split("/")[1], [])
        yield {**case, "raw": case["chat"], "forms": forms, "chat": show(case["chat"], forms)}


def patch_review():
    """review.py and collect.py then work on image waves unchanged."""
    review.slot_errors, review.cases = image_errors, shown_cases


def final_row(case, answer):
    """The model-visible row: tokens stay in the text, "images" has only safe fields, the forms sit apart."""
    from export_crew import row_of
    from row_v2 import action
    row = row_of({**case, "chat": case["raw"]}, answer)
    row["scene_id"] = case["key"].get("scene") or row["scene_id"]  # one split for every chat that shares a picture
    cited = answer.get("rule_evidence") or {}
    row["rule_evidence"] = [{"rule": n, "messages": sorted(set(cited.get(n, [])))} for n in row["broken_rules"]]
    states = [f["consent"]["distribution_consent"] for f in case["forms"]]
    consent = next((x for x in states if x != "unknown"), "unknown")
    row.update(reason=" ".join(str(answer.get("reason", "")).split()), exceptions=[],
               consent=consent if consent != "unknown" or case["key"].get("rule_key") in ("consent_scope", "A3") else None,
               action=action(row["verdict"], row["broken_rules"], case["policy"]), moment="final", chat_id=case["id"].rsplit("/", 1)[0])
    row["images"] = [{"image_id": f["image_id"], "kind": f["kind"],
                      "embedded_text": "unavailable" if f["media_state"] != "ok" else "present" if f["text_in_image"] else "none"} for f in case["forms"]]
    row["image_forms"] = json.loads(json.dumps(case["forms"]))
    for form in row["image_forms"]:
        if form["consent"]["distribution_consent"] != "unknown":
            form["consent"]["evidence_message_ids"] = sorted(set(answer.get("cite") or []))
    guard_texts([m["text"] for m in row["messages"]] + [f[k] or "" for f in case["forms"] for k in ("description", "text_in_image")])
    return row


def write_wave(wave, pairs, per_writer):
    """pairs: [(slot, key)]. Opens with "x", so an existing wave is never touched."""
    (HERE / "slots").mkdir(parents=True, exist_ok=True)
    with (HERE / f"slots/{wave}.key.jsonl").open("x", encoding="utf-8") as keys:
        keys.writelines(json.dumps(key, ensure_ascii=False) + "\n" for _, key in pairs)
    for w in range(0, len(pairs), per_writer):
        with (HERE / f"slots/{wave}-W{w // per_writer + 1:02d}.json").open("x", encoding="utf-8") as out:
            json.dump([slot for slot, _ in pairs[w:w + per_writer]], out, ensure_ascii=False, indent=1)


def check(slot_file, out_file):
    slots = {s["id"]: s for s in json.load(open(slot_file, encoding="utf-8"))}
    rows, errors = {}, []
    for number, line in enumerate(open(out_file, encoding="utf-8"), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            errors += [f"{row['id']}: {e}" for e in image_errors(slots[row["id"]], row)]
            rows[row["id"]] = row
        except (ValueError, KeyError, TypeError) as error:
            errors.append(f"line {number}: not valid JSON, unknown id or bad shape ({error})")
    errors += [f"{i}: missing" for i in slots if i not in rows]
    print("\n".join(errors) or "no errors")
    return bool(errors)


def rows_out(out, waves):
    patch_review()
    from collect import approved
    rows = [final_row(*pair) for pair in approved(waves)[0]]
    out.mkdir(parents=True, exist_ok=True)
    for split in ("train", "development"):  # as export_crew: everything in one repo, no test part
        with (out / f"{split}.jsonl").open("w", encoding="utf-8") as stream:
            stream.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows if r["split"] == split)
    print(len(rows), "rows", Counter(r["verdict"] for r in rows))


def main(command, *args):
    if command == "make":
        wave, writers, per_writer = args[0], int(args[1]), int(args[2])
        pairs = [make_image_slot(n, wave) for n in range(writers * per_writer)]
        write_wave(wave, pairs, per_writer)
        print(wave, len(pairs), "slots", dict(Counter(k["type"] for _, k in pairs)))
    elif command == "pilot":
        pairs = pilot(args[0])
        write_wave(args[0], pairs, 12)
        print(args[0], len(pairs), "slots", dict(Counter(k["type"] for _, k in pairs)), dict(Counter(k["domain"] for _, k in pairs)))
    elif command == "check":
        return check(*args)
    elif command in ("blind", "score"):
        patch_review()
        getattr(review, command)(args[0])
    else:
        rows_out(Path(args[0]), args[1:])


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
