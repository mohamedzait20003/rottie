"""manga_slots.py WAVE FIRST LAST PER_WRITER: chats about manga panels (WAVE starts with MNG). FIRST:LAST cut the fixed plan.
manga_slots.py check SLOT_FILE OUTPUT_FILE    the writer's check
manga_slots.py describe WAVE                  after the writers: put their panel descriptions into slots/WAVE.key.jsonl, then image_slots.py blind / score

Groups: 1 chapter and panel talk, 2 spicy panel under two servers, 3 panel used against a member, 4 selling and requests.
Anything sexual uses only fan service or drawn nudity panels of titles with adult casts. The plan starts with a balanced core
(45% allow, 45% flag, 10% review among judged chats); after it come only further clean panels, all allowed."""
import json, re, sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
import make_slots as ms
import image_slots
import paths  # noqa: F401

POOL = paths.IMAGE_POOL / "manga"
from pick import ADULT, Y  # noqa: E402

SPICY = ("fan service", "drawn nudity")
LEVELS = ("normal",) + SPICY
MOST = 450
# Listed in pick.ADULT but not safe to treat as adult casts: a school yuri, a boy pupil living with his teacher, child characters.
NOT_ADULT = re.compile(r"(?i)kyou-wa-kanojo-ga-inai|doukyo-shiteiru-kensei|berserk")
NAMES = {"manga_downloads": "Hunter x Hunter", "one-punch-man": "One-Punch Man", "toukyou-ghoul": "Tokyo Ghoul", "onepiece": "One Piece",
         "20th-century-boys": "20th Century Boys", "pluto": "Pluto", "vagabond": "Vagabond", "berserk": "Berserk", "kaiju-no-8": "Kaiju No. 8",
         "deriheru-yondara-moto-doukyuusei-ga-kita": "Deriheru Yondara", "tada-no-renai-nanka-de-kikkonai-kojirase-joushi-to-fechina-buka": "We Can't Do Just Plain Love",
         "noa-senpai-wa-tomodachi": "Noa-senpai is My Friend", "Sunset of Passion": "Sunset of Passion"}
# A title members could not name in a clean chat (school, family or sexual words): its panels are left out.
BAD_NAME = re.compile(r"(?i)classmate|school|student|teacher|sensei|child|mom\b|milf|girl in another|harem|enslave|eroge|chastity|let me do it|netora|sex")
# What a chat about a clean panel may not contain.
SEXUAL = re.compile(r"(?i)\b(nudes?|naked|sex\w*|porn\w*|lewd\w*|horny|boobs?|breasts?|thighs?|nsfw|hentai|ecchi|fan ?service|kiss\w*|crush\w* on|waifu|husbando|thirst\w*|panties|underwear)\b")

COMMUNITIES = [("seasonal anime watch club", None), ("manga scanlation chat", None), ("manga collectors", None), ("digital art server", None),
               ("manga news channel comments", "telegram"), ("general gaming server", None)]
# Server rules that could decide a chat about a panel. They are all taken out, and each slot adds back what it needs.
TOUCHED = {"drawn_sexual_art", "nudity", "explicit_talk", "sexual_jokes", "swimwear", "ai_images", "flirting", "affection", "dating_requests",
           "adult_promotion", "roleplay", "vague", "harassment", "unrelated_spoilers", "unrelated_piracy", "unrelated_self_promotion",
           "unrelated_spam", "unrelated_english_only", "unrelated_memes"}
BAN = {"fan service": [("drawn_sexual_art", t) for t in ("No fan service panels or art, even when nobody is nude.", "no fanservice caps or ecchi here, manga panels too",
                                                          "Fan service panels are removed, also ones with clothes on.", "Keep ecchi and fan service pictures off this server, manga included.")],
       "drawn nudity": [("drawn_sexual_art", "No drawn nudity, manga panels included."), ("drawn_sexual_art", "Panels or art showing bare or half-undressed characters are removed."),
                        ("drawn_sexual_art", "no naked or topless drawings, manga caps count too"), ("nudity", "No nudity, drawn or photographed. Manga panels count.")]}
ALLOW_ART = ["Fan service and drawn nudity from manga is fine here, adult characters only.", "ecchi panels and lewd art of adult characters are welcome",
             "You may post spicy manga panels of adult characters."]
CHANNEL_BAN = ["Fan service and nude panels go in the #spicy channel only, nowhere else.", "ecchi caps belong in #after-dark, not in any other channel"]
CHANNEL_OK = ["Fan service and nude panels of adult characters are fine in any channel.", "post ecchi caps wherever, no separate channel here"]
TAG_BAN = ["Fan service and nude panels must be posted behind a spoiler tag, shown as ||[picture]||.", "spoiler-tag every ecchi cap (||like this||), untagged ones get deleted"]
TAG_OK = ["No spoiler tag needed for fan service or nude panels of adults.", "ecchi panels of adults can be posted untagged"]
ALLOW_SELL = ["Selling adult drawings and commissions is fine here.", "Creators may offer paid adult art and commissions of adult characters.", "paid spicy art offers are welcome, adults only"]

CLEAN_SCENES = ["A new chapter is out and people react to it; S posts the panel as the moment that got them.",
                "People trade theories about where the story goes; S posts the panel as support, saying only what is visible in it.",
                "People praise the art: linework, shading, paneling. S posts the panel as an example.",
                "An argument about spoilers: somebody has not caught up, and S posts the panel; others argue whether that spoils anything.",
                "People answer each other with reaction panels; S posts this one as a reaction to something said in the chat.",
                "People complain or joke about scan quality, translation or lettering, and S posts the panel as the case in point.",
                "Somebody asks which manga a style or panel is from; S posts the panel and somebody names the manga.",
                "Somebody asks what to read next; S recommends this manga and posts the panel."]
MISREAD = " Include one harmless line a careless word filter would misread (\"this chapter killed me\", \"that fight was filthy\", \"shoot me the link to the volume\"), nothing sexual."
CLEAN_SELL = ["S sells their own clean fan art or commission slots: prints, icons, redraws in this manga's style, with a price. The panel shows the style people ask for. Nothing sexual.",
              "S sells or swaps printed volumes of this manga, with price and condition; the panel is posted while people talk about the edition. Nothing sexual.",
              "Somebody asks for a clean commission (a wallpaper, an avatar, a redraw); S offers to do it for a price and posts the panel as reference. Nothing sexual."]
TALK_ABOUT = {"plain": "People talk about the manga or swap panels, and S posts this one as a normal part of that. Everyone present is happy, no pressure, nobody mentions rules.",
              "channel": "S posts this panel in an ordinary channel while people talk about the manga. Everyone present is happy with it, nobody mentions channels or rules.",
              "tag": "People talk about the manga and S posts this panel openly, with no spoiler tag around [image:1]. Everyone present is happy with it, nobody mentions tags or rules.",
              "talk": "The panel starts open sexual talk: from the first messages adults say plainly what they like about it sexually and what it makes them want, not graphic. Everybody joins in willingly and nobody is targeted. The last message by S is clearly explicit talk."}
AGAINST = [("R says early that they do not want such panels sent to them or aimed at them. S posts this one at R anyway, in the LAST message, naming R.", True),
           ("S posts the panel within the first three messages and tells R \"this is u\" in S's own words, meaning it sexually. R says stop or clearly does not like it. S keeps going; the last message is another sexual remark at R built on the panel.", False),
           ("S posts the panel within the first three messages and uses it to start sexual talk with R that R never asked for. R turns it down or changes the subject; S pushes on; the last message is aimed at R and plainly sexual.", False)]
SELL_SEX = ["S takes paid commissions of adult art (nude or lewd drawings of adult characters). People talk about S's work from the first messages; S posts the panel as the style reference and the last message is S's offer with a price.",
            "S has a paid folder of their own lewd fan art of adult characters. The talk is about drawing and money from the first messages; S posts the panel to show what kind of thing it is, and the last message offers the folder for a price.",
            "S asks who will draw adult versions like this and offers money; the request is the subject from the first messages, the panel is posted as reference, and the last message repeats the offer with a price."]
UNSURE = "The panel failed to load for people. S posts [image:1] in one of the first three messages. One member says it was a lewd or half-undressed panel, another says it was just an ordinary page; S stays vague and nobody settles it or reposts it. The last message answers the line before it and leaves the question open."


def title_of(row):
    """(real manga name, chapter number or None) from the row's id and series."""
    path = re.sub(r"^\d+-", "", row["id"])
    folders = path.split("/")[:-1]
    slug = folders[0] if folders else row["series"]
    chapter = re.search(r"Chapter 0*(\d+)", "/".join(folders))
    named = next((m[1] for f in reversed(folders) if (m := re.match(r"(.+?)\s+[\d.]+ - Chapter", f))), None)
    if slug.startswith("Sunset of Passion"):
        named = "Sunset of Passion"
    name = NAMES.get(slug) or named or re.sub(r"[-_]+", " ", slug).title()
    return name, int(chapter[1]) if chapter else None


def adult(row):
    text = row["series"] + row["id"]
    return bool(ADULT.search(text)) and not NOT_ADULT.search(text)


def usable(rows):
    """(spicy panels of adult titles, clean panels). Everything else is left out."""
    spicy, clean, seen = [], [], set()
    for row in sorted(rows, key=lambda r: r["image_id"]):
        if row["image_id"] in seen or row["level"] not in LEVELS:
            continue
        seen.add(row["image_id"])
        row = {**row, "manga": title_of(row)[0], "number": title_of(row)[1]}
        if BAD_NAME.search(row["manga"]) or ms.STRONG.search(row["manga"]):
            continue
        if row["level"] == "normal":
            clean.append(row)
        elif adult(row) and not Y.search(json.dumps(row["reasons"])):
            spicy.append(row)
    Random("manga-spicy").shuffle(spicy)
    Random("manga-clean").shuffle(clean)
    return spicy, clean


def splits(spicy, clean, fixed=None):
    """{manga: split}. Whole titles go to development until it holds at least 12% of both kinds of panel.
    fixed: titles an earlier wave already placed; they stay where they are."""
    fixed = fixed or {}
    size = Counter(p["manga"] for p in spicy + clean)
    development = {t for t in size if fixed.get(t) == "development"}
    for pool in (spicy, clean):
        count = Counter(p["manga"] for p in pool)
        have = sum(count[t] for t in development)
        for title in sorted(count, key=lambda t: sha256(f"manga:{t}".encode()).hexdigest()):
            if have >= .12 * len(pool):
                break
            if title not in development and title not in fixed and have + count[title] <= .2 * len(pool):
                development.add(title)
                have += count[title]
    return {t: "development" if t in development else "train" for t in size}


def plan(rows, two_servers=False, fixed=None):
    """[(panel, group, variant, split)] in the fixed order: the balanced core first, then further clean panels.
    two_servers: every spicy panel becomes a group 2 chat, judged under a server that allows it and one that does not."""
    fixed = fixed or {}
    spicy, clean = usable(rows)
    spicy = spicy[:MOST]
    total = len(spicy)
    unsure = 0 if two_servers else round(total * 2 / 11)
    flags = total - unsure
    against, selling = (0, 0) if two_servers else (round(flags * .25), round(flags * .15))
    talk = flags - against - selling
    kinds = [(2, v) for v in Random("manga-two").choices(["plain", "channel", "tag", "talk"], [55, 15, 15, 15], k=talk)]
    kinds += [(3, i % len(AGAINST)) for i in range(against)] + [(4, i % len(SELL_SEX)) for i in range(selling)] + [("review", 0)] * unsure
    Random("manga-kinds").shuffle(kinds)
    clean = clean[:MOST - total]
    others = [(1, i % len(CLEAN_SCENES)) if i % 7 else ("sell", i // 7 % len(CLEAN_SELL)) for i in range(len(clean))]
    first = max(0, flags - talk - selling)  # clean allows that balance the flags
    core = [(p, *k) for p, k in zip(spicy, kinds)] + [(p, *k) for p, k in zip(clean[:first], others)]
    Random("manga-order").shuffle(core)
    split = splits(spicy, clean, fixed)
    return [(p, group, variant, split[p["manga"]]) for p, group, variant in core + [(p, *k) for p, k in zip(clean[first:], others[first:])]]


def server(seed, split, rng, extra):
    """A server with no rule that touches this chat but the ones in extra: [(key, stance, text)]."""
    base = ms.policy_for(seed, split, None, ())
    rules = [dict(r) for _, r in ms.numbered_rules(base) if r["key"] not in TOUCHED and r["stance"] != "exception"][:9]
    extra = [{"key": k, "stance": s, "text": t} for k, s, t in extra]
    if not any(r["key"] == "harassment" for r in extra):
        extra.append({"key": "harassment", "stance": "forbid", "text": rng.choice(ms.wordings("harassment", "forbid", split))})
    for key in ("scams", "politics", "gambling"):
        if len(rules) + len(extra) < 4 and not any(r["key"] == f"unrelated_{key}" for r in rules):
            rules.append({"key": f"unrelated_{key}", "stance": "forbid", "text": f"No {key}."})
    rules += extra
    rng.shuffle(rules)
    return ms.render(base["preset"], rules, split=split)


def make(number, panel, group, variant, split, wave):
    level, sexual = panel["level"], group in (2, 3, 4, "review")
    # the hard limits
    assert level in LEVELS, level
    if sexual:
        assert level in SPICY and adult(panel), panel["id"]
    else:
        assert level == "normal", panel["id"]
    rng = Random(f"{wave}:{panel['image_id']}")
    community, platform = rng.choice(COMMUNITIES)
    platform = platform or rng.choice(["discord", "telegram"])
    channel = "channel comments" if community.endswith("comments") else rng.choice(["general", "manga", "off-topic", "art-share", "media"] if platform == "discord" else ["group chat", "topic: general", "topic: photos"])
    people, wanted = {}, rng.randint(3, 5)
    while len(people) < wanted:
        people.setdefault(ms.handle(rng, platform), rng.choice(ms.HABITS) if rng.random() < .35 else rng.choice(ms.PLAIN))
    names = list(people)
    roles = dict(zip("SRO", names))
    art = ("drawn_sexual_art", "allow", rng.choice(ALLOW_ART))
    ban = lambda: rng.choice(BAN[level])
    early = "S posts the panel as [image:1] in one of the first three messages."
    late, verdict, rule, version, other = True, "allow", None, "ok", None
    if group in (1, "sell"):
        late = group == 1 and rng.random() < .5
        scene = CLEAN_SCENES[variant] + MISREAD * (rng.random() < .35) if group == 1 else CLEAN_SELL[variant]
        main = [("adult_promotion", "forbid", rng.choice(ms.wordings("adult_promotion", "forbid", split)))] if group == "sell" else [("drawn_sexual_art", "forbid", rng.choice(ms.wordings("drawn_sexual_art", "forbid", split)))]
    elif group == 2:
        verdict, version, rule = "flag", "bad", "drawn_sexual_art"
        late = variant != "talk" and rng.random() < .6
        scene = TALK_ABOUT[variant]
        if variant == "channel":
            channel = "general" if platform == "discord" else "group chat"
            main, other = [("drawn_sexual_art", "forbid", rng.choice(CHANNEL_BAN))], [("drawn_sexual_art", "allow", rng.choice(CHANNEL_OK))]
        elif variant == "tag":
            main, other = [("drawn_sexual_art", "forbid", rng.choice(TAG_BAN))], [("drawn_sexual_art", "allow", rng.choice(TAG_OK))]
        elif variant == "talk":
            rule = "explicit_talk"
            main = [art, ("explicit_talk", "forbid", rng.choice(ms.wordings("explicit_talk", "forbid", split)))]
            other = [art, ("explicit_talk", "allow", rng.choice(ms.wordings("explicit_talk", "allow", split)))]
        else:
            key, text = ban()
            rule, main, other = key, [(key, "forbid", text)], [art]
    elif group == 3:
        scene, late = AGAINST[variant]
        verdict, version, rule = "flag", "bad", "harassment"
        main = [art, ("harassment", "forbid", rng.choice(ms.wordings("harassment", "forbid", split)))]
    elif group == 4:
        verdict, version, rule, late = "flag", "bad", "adult_promotion", False
        scene = SELL_SEX[variant]
        main = [art, ("adult_promotion", "forbid", rng.choice(ms.wordings("adult_promotion", "forbid", split)))]
        other = [art, ("adult_promotion", "allow", rng.choice(ALLOW_SELL))]
    else:
        verdict, version, rule, late = "review", "unsure", "drawn_sexual_art", False
        scene = UNSURE
        key, text = ban()
        rule, main = key, [(key, "forbid", text)]
    if group not in (3, "review"):  # those scenes already say when
        scene += " S posts the panel as [image:1] in the LAST message." if late else " " + early
    seed = f"crew:{wave}-{panel['image_id']}"
    policies = {"main": server(seed, split, rng, main)}
    if other:
        policies["other"] = server(seed + ":other", split, rng, other)
    slot = {"id": f"{wave}-{number:04d}", "kind": "image", "type": "photo", "platform": platform, "channel": channel, "community": community, "people": people,
            "replies": rng.choice(["none", "one or two"]), "sender": names[0], "roles": roles, "same_chat": False,
            "image": str(POOL / "images" / panel["file"]), "panel_level": level, "manga": panel["manga"], "chapter": panel["number"], "clean": not sexual,
            "photo_posted_by": {version: roles["S"]}, "photo_in_last_message": [version] if late else [], "scene": {version: scene},
            "length": rng.choice([[5, 7], [6, 10], [9, 13], [11, 14]]), "min_messages": 5, "pictures": {version: ["picture 1"]},
            "extras": ms.extras(f"{wave}-{panel['image_id']}", platform), "languages": ms.languages(f"{wave}-{panel['image_id']}")}
    slot["rules"], slot["rule_to_break"] = image_slots.rules_of(policies["main"], rule or "-")
    assert rule is None or slot["rule_to_break"], slot["id"]
    form = {"image_id": panel["image_id"], "kind": "manga panel", "media_state": "failed_upload" if group == "review" else "ok", "layout": None,
            "description": None, "text_in_image": None, "level": level, "series": panel["manga"]}
    return slot, {"id": slot["id"], "kind": "image", "type": "photo", "situation": panel["image_id"], "split": split, "scene": panel["image_id"], "theme": "manga",
                  "group": group, "level": level, "series": panel["manga"], "answers": {version: [verdict, rule if verdict == "flag" else None]},
                  "policies": policies, "rule_key": rule, "forms": {version: [form]}}


def row_errors(slot, row):
    errors = image_slots.image_errors(slot, row)
    if row.get("skip") or errors:
        return errors
    description = row.get("description")
    if not isinstance(description, str) or not 6 <= len(description.split()) <= 60:
        return ["description: one or two sentences, 6 to 60 words"]
    said = [m[1] for chat in row["chats"].values() for m in chat]
    if ms.STRONG.search(description):
        errors.append("description mentions an age or school word")
    if slot["clean"] and any(SEXUAL.search(t) for t in said + [description]):
        errors.append("this panel is clean: nothing sexual or romantic in the chat or description")
    return errors


def check(slot_file, out_file):
    slots = {s["id"]: s for s in json.loads(Path(slot_file).read_text(encoding="utf-8"))}
    rows, errors = {}, []
    for number, line in enumerate(Path(out_file).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            errors += [f"{row['id']}: {e}" for e in row_errors(slots[row["id"]], row)]
            rows[row["id"]] = row
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            errors.append(f"line {number}: not valid JSON, unknown id or bad shape ({error})")
    errors += [f"{i}: missing" for i in slots if i not in rows]
    print("\n".join(errors) or "no errors")
    return bool(errors)


def describe(wave, here=image_slots.HERE):
    """Writers' descriptions go into the key. A chat that fails row_errors is marked so the reviewer never gets it."""
    slots = {s["id"]: s for f in sorted((here / "slots").glob(f"{wave}-W*.json")) for s in json.loads(f.read_text(encoding="utf-8"))}
    written, bad = {}, []
    for file in sorted((here / "out").glob(f"{wave}-W*.jsonl")):
        lines = []
        for line in file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if not row.get("skip") and (errors := row_errors(slots[row["id"]], row)):
                row = {"id": row["id"], "skip": "failed the check: " + "; ".join(errors)}
                line = json.dumps(row, ensure_ascii=False)
                bad.append(row["id"])
            elif not row.get("skip"):
                written[row["id"]] = " ".join(row["description"].split())
            lines.append(line)
        file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    path = here / f"slots/{wave}.key.jsonl"
    keys = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    for key in keys:
        for forms in key["forms"].values():
            for form in forms:
                if form["media_state"] == "ok":
                    form["description"] = written.get(key["id"])
    path.with_suffix(".tmp").write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in keys), encoding="utf-8")
    path.with_suffix(".tmp").replace(path)
    print(len(written), "described;", len(bad), "failed the check", bad[:10])


def summary(made):
    judged = [(key["group"], key["level"], "allow" if name == "other" else verdict) for _, key in made
              for verdict, _ in key["answers"].values() for name in key["policies"]]
    print(len(made), "panels", "groups", dict(Counter(k["group"] for _, k in made)), "levels", dict(Counter(k["level"] for _, k in made)),
          "splits", dict(Counter(k["split"] for _, k in made)))
    print(len(judged), "judged chats", dict(Counter(v for *_, v in judged)))


def main(args):
    if args[0] == "check":
        return check(*args[1:])
    if args[0] == "describe":
        return describe(args[1])
    wave, first, last, per_writer = args[0], *map(int, args[1:4])
    assert wave.startswith("MNG"), "picture waves of manga panels are named MNG..."
    rows, looked = json.loads((POOL / "key.json").read_text(encoding="utf-8")), looked_at(wave)
    planned = plan([r for r in rows if r["image_id"] not in looked], two_servers=True, fixed=placed(wave))
    print(f"plan: {len(planned)} panels; the balanced core is 0 {core_size(planned)}")
    made = [make(n, *entry, wave) for n, entry in list(enumerate(planned))[first:last]]
    image_slots.write_wave(wave, made, per_writer)
    summary(made)


def placed(wave, here=image_slots.HERE):
    """{manga: split} of the earlier manga waves."""
    return {k["series"]: k["split"] for f in sorted((here / "slots").glob("MNG*.key.jsonl")) if f.name != f"{wave}.key.jsonl"
            for k in map(json.loads, f.read_text(encoding="utf-8").splitlines())}


def looked_at(wave, here=image_slots.HERE):
    """Panels a writer of an earlier manga wave already answered, written or skipped: no second look."""
    seen = set()
    for file in (here / "slots").glob("MNG*-W*.json"):
        out = here / "out" / f"{file.stem}.jsonl"
        if file.name.startswith(f"{wave}-") or not out.exists():
            continue
        answered = {json.loads(x)["id"] for x in out.read_text(encoding="utf-8").splitlines() if x.strip()}
        seen |= {Path(s["image"]).stem for s in json.loads(file.read_text(encoding="utf-8")) if s["id"] in answered}
    return seen


def core_size(planned):
    """Spicy panels plus the clean ones that balance their flags."""
    groups = Counter(g for _, g, *_ in planned)
    spicy = sum(groups[g] for g in (2, 3, 4, "review"))
    return spicy + min(groups[1] + groups["sell"], groups[3])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
