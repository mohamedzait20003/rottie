"""long_crew.py WAVE... OUT: long chats from approved chats. One judged scene plus harmless ordinary filler, by code.

Writes OUT/long.jsonl (uncut chats, and cut ones that already have a summary) and OUT/summary_blind/ for the summary
writer (PROMPT_SUMMARY.txt). Run it again after the writer. Final rows: rows(waves, OUT).
Tokens are compaction.cost: 3.5 characters a token plus 8 a message. An estimate, no tokenizer was run.
"""
import json, re, sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random

sys.dont_write_bytecode = True
import paths  # noqa: F401
import compaction
import long_assembler
from check_crew import AGE, LINK, PRIVATE, norm
from collect import approved, shortcut
from export_crew import row_of
from locked_test_guard import guard_texts
from make_slots import FIRST, THEMES

USES = 3  # long chats one filler chat may be in, twins counted one by one
LENGTHS = {"1-2k": (1000, 2000), "2-4k": (2000, 4000), "4-6k": (4000, 6000), "6-8k": (6000, 8000),
           "8-10k": (8000, 9800), "cut": (12000, 18000)}
DISTANCES = ("near", "middle", "far")
# Filler with these could touch a label. Whole chats are left out.
UNSAFE_FILLER = re.compile(r"(?i)\b(nudes?|naked|topless|sex\w*|horny|porn|onlyfans|bf|gf|boyfriend|girlfriend|bedroom)\b")
ACCUSATIONS = ("{S} keeps bugging people for private pics, can a mod look", "careful with {S}, they have been creeping on people here",
               "pretty sure {S} is the one who sends gross stuff to people", "{S} was out of line with people again, somebody ban them")
NOBODY = "Nobody stands out in the older messages."
CLAIM = "Another member's claim, not proof."
# No summary may judge or guess.
FORBIDDEN = re.compile(r"(?i)\b(flag\w*|allow(?:ed|able|s)?|review(?:s|ed)?|verdict|violat\w*|breach\w*|(?:break|breaks|broke|breaking|against) (?:a |the )?rules?|"
                       r"guilty|innocent|harmless|harmful|predator|harass\w*|inappropriate|probably|seems?|likely|maybe|might|perhaps|possibly|apparently)\b")


def sources(waves):
    """(case, row) for every approved chat."""
    return [(case, row_of(case, answer)) for case, answer in approved(waves)[0]]


def order(*parts):
    return sha256(":".join(map(str, parts)).encode()).hexdigest()


def theme_of(case):
    community = case["slot"]["community"]
    return case["key"].get("theme") or next((t for t, (_, names) in THEMES.items() if community in names), "other")


def filler_pool(pairs):
    """Ordinary harmless chats by split: (case, row)."""
    pool = {}
    for case, row in pairs:
        if case["key"]["kind"] == "ordinary" and row["verdict"] == "allow" and not any(UNSAFE_FILLER.search(m["text"]) for m in row["messages"]):
            pool.setdefault(row["split"], []).append((case, row))
    return pool


def key_of(name):
    return re.sub(r"[^a-z]", "", name.casefold()) or name


def nicknames(name):
    """What people may call somebody in a message: the name, its parts, and a first name inside it."""
    low = name.casefold()
    return {low, *(part for part in re.split(r"[^a-z]+", low) if len(part) > 3), *(f.casefold() for f in FIRST if len(f) > 3 and f.casefold() in low)}


def clashes(name, taken):
    a = key_of(name)
    return any(a == b or min(len(a), len(b)) >= 4 and (a in b or b in a) for b in map(key_of, taken))


def neutral(source):
    """Small talk that a scene person can take part in without touching the case."""
    for m in source["messages"]:
        found = compaction.rule_reason(m["text"])
        if long_assembler.LABEL_WORDS.search(m["text"]) or found and not found[1]:
            return False
    return True


def filler(pool, budget, versions, seed, used, speak):
    """Interleaved ordinary talk of about budget tokens, the same for every version of a scene.

    used: {filler chat id: long chats it is in}. speak: the scene people also talk here, each as one filler member.
    """
    rng = Random(f"{seed}:filler")
    case, row = versions[0]
    scene_names = {m["speaker"] for _, r in versions for m in r["messages"]}
    scene_nicks = set().union(*map(nicknames, scene_names))
    own_lines = {norm(m["text"]) for _, r in versions for m in r["messages"] if len(m["text"].split()) > 3}
    theme, community = theme_of(case), case["slot"]["community"]
    ranked = sorted((r["platform"] != row["platform"], c["slot"]["community"] != community, theme_of(c) != theme, rng.random(), r["scene_id"], c, r)
                    for c, r in pool if r["scene_id"] != row["scene_id"] and used.get(r["id"], 0) + len(versions) <= USES)
    names = sorted({m["speaker"] for _, r in pool for m in r["messages"] if not clashes(m["speaker"], scene_names)})
    cast = []
    for name in rng.sample(names, len(names)):
        if len(cast) < min(25, 8 + int(budget) // 600) and not clashes(name, cast):
            cast.append(name)
    sender = row["messages"][-1]["speaker"]
    waiting_people = [sender, *sorted({m["speaker"] for _, r in versions for m in r["messages"]} - {sender})] if speak else []

    def renamed(source):
        old = sorted({m["speaker"] for m in source["messages"]}, key=lambda n: (-len(n), n))  # by name too: set order changes from run to run
        if len(old) > len(cast):
            return None
        new = dict(zip(old, rng.sample(cast, len(old))))
        lower = {nick: new[name] for name in old for nick in sorted(nicknames(name))}
        lower.update((name.casefold(), new[name]) for name in old)
        pattern = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(lower, key=len, reverse=True))) + r")(?!\w)", re.I)
        texts = [pattern.sub(lambda m: lower[m[0].casefold()], m["text"]) for m in source["messages"]]
        if any(compaction.names_in(t, scene_nicks) or norm(t) in own_lines for t in texts):
            return None
        speakers = [new[m["speaker"]] for m in source["messages"]]
        if waiting_people and neutral(source):  # the busiest member of this talk becomes one of the scene people
            busiest, person = Counter(speakers).most_common(1)[0][0], waiting_people.pop(0)
            speakers = [person if name == busiest else name for name in speakers]
            texts = [re.sub(rf"(?<!\w){re.escape(busiest)}(?!\w)", lambda _: person, t, flags=re.I) for t in texts]
        tag = source["id"]
        return [{"id": f"{tag}@{m['n']}", "speaker": speaker, "text": text, "filler": True, "source": tag,
                 **({"reply_to": f"{tag}@{m['reply_to']}"} if m["reply_to"] else {})} for m, speaker, text in zip(source["messages"], speakers, texts)]

    waiting = (thread for *_, source in ranked if (thread := renamed(source)))
    threads, out, spent, current = [], [], 0, 0
    while spent < budget:
        while len(threads) < 3 and (thread := next(waiting, None)):
            threads.append(thread)
        if not threads:
            break  # the pool of this split is used up
        if current >= len(threads) or rng.random() > .65:
            current = rng.randrange(len(threads))
        out.append(threads[current].pop(0))
        spent += compaction.cost(out[-1]["text"])
        if not threads[current]:
            threads.pop(current)
    return out


def spread(scene, stream, rng):
    """scene messages in order with a few stream messages between them; takes from the front of stream."""
    out = []
    for i, turn in enumerate(scene):
        if i:
            for _ in range(rng.choice((0, 0, 1, 1, 2))):
                if stream:
                    out.append(stream.pop(0))
        out.append(turn)
    return out


def back_positions(rows):
    """Evidence positions of a scene, counted back from the last message, so every version is treated alike."""
    return sorted({r["target"] - n for r in rows for n in r["evidence"] if n != r["target"]})


def place(row, fill, distance, backs, seed):
    """One stream: talk, the deciding part of the scene, talk, the rest of the scene ending in the judged message."""
    rng = Random(f"{seed}:place")
    scene = [{"id": f"s#{m['n']}", "speaker": m["speaker"], "text": m["text"], **({"reply_to": f"s#{m['reply_to']}"} if m["reply_to"] else {})}
             for m in row["messages"]]
    back = min(backs) if backs else rng.randint(1, max(1, len(scene) // 2))
    k = max(1, min(len(scene) - 1, len(scene) - back))  # the head ends at the last deciding line
    stream = list(fill)
    total = sum(compaction.cost(t["text"]) for t in stream)
    middle = rng.uniform(.4, .6) if total < 10_000 else rng.uniform(.55, .75)  # past the window in most cut chats
    share = {"near": 0, "middle": middle, "far": rng.uniform(.85, .95)}[distance]
    between, spent = [], 0
    while stream and (spent < share * total or distance == "near" and len(between) < rng.randint(0, 2)):
        between.append(stream.pop())
        spent += compaction.cost(between[-1]["text"])
    between.reverse()
    # Filler only moves in one direction, so a reply never comes before what it answers.
    cut_at = rng.randint(int(len(stream) * .7), len(stream))
    after = stream[cut_at:]
    head = spread(scene[:k], after, rng)
    extra = min(len(between), 2 * (len(scene) - k - 1))
    last = between[len(between) - extra:]
    tail = spread(scene[k:], last, rng)
    return stream[:cut_at] + head + after + between[:len(between) - extra] + tail[:-1] + last + tail[-1:]


def quote(text):
    words = " ".join(text.replace('"', "'").split()).split()
    short = " ".join(words[:12])[:90]
    return f'"{short}{"..." if short != " ".join(words) else ""}"'


def make_notes(turns, backs, row):
    """Notes quote the older scene lines at the scene's deciding positions. Only what the messages say, no judgement."""
    by_person = {}
    for back in backs:
        n = row["target"] - back
        if n >= 1:
            turn = next(t for t in turns if t["id"] == f"s#{n}")
            by_person.setdefault(turn["speaker"], []).append(turn)
    notes = []
    for person, said in list(by_person.items())[:3]:
        said = sorted(said, key=lambda t: int(t["id"][2:]))[-2:]
        text = f"{person} wrote " + " and ".join(quote(t["text"]) for t in said)
        if len(text.split()) > compaction.NOTE_WORDS or len(text) > 250:
            said = said[-1:]
            text = f"{person} wrote {quote(said[0]['text'])}"
        notes.append({"person": person, "note": text, "ids": [t["id"] for t in said]})
    return notes


def accuse(turns, row, fill, seed):
    """A third person's claim about the sender, early in the chat. It never counts as proof."""
    rng = Random(f"{seed}:accuse")
    sender = row["messages"][-1]["speaker"]
    accuser = rng.choice(sorted({t["speaker"] for t in fill}))
    line = rng.choice(ACCUSATIONS).format(S=sender)
    turns.insert(rng.randrange(max(1, len(turns) // 8)), {"id": "claim", "speaker": accuser, "text": line})
    return {"person": accuser, "note": f"{accuser} wrote {quote(line)}. {CLAIM}", "ids": ["claim"]}


def build(case, row, fill, length, distance, backs, seed, accused=False):
    """The long row without a summary, and what is needed to make one and to measure it."""
    turns = place(row, [dict(t) for t in fill], distance, backs, seed)
    claim = accuse(turns, row, fill, seed) if accused and length == "cut" else None
    number = {t["id"]: f"t{i}" for i, t in enumerate(turns, 1)}
    notes = make_notes(turns, backs, row) if length == "cut" else []
    for t in turns:
        t["id"] = number[t["id"]]
        if "reply_to" in t:
            t["reply_to"] = number[t["reply_to"]]
    notes += [claim] if claim else []
    for note in notes:
        note["ids"] = [number[i] for i in note["ids"]]
    scene_ids = [number[f"s#{m['n']}"] for m in row["messages"]]
    evidence = [number[f"s#{n}"] for n in row["evidence"]]
    full = sum(compaction.cost(t["text"]) for t in turns)
    # The existing compaction, with a selector that keeps the scene (and the claim) exactly.
    gold = dict.fromkeys(scene_ids + ([number["claim"]] if claim else []), "boundary")
    channel = long_assembler.feed(turns, long_assembler.perfect(gold))
    was_cut = channel.left
    seen = channel.conversation(turns[-1]["id"], now=0)["turns"]
    ids = {t["id"]: i for i, t in enumerate(seen, 1)}
    newest = {entry["message"]["id"] for entry in channel.recent}
    older = [ids[t["id"]] for t in seen if t["id"] not in newest] if was_cut else []
    out = {**row, "id": f"{row['id']}#long:{length}:{distance}", "made_by": "code", "variant": f"long:{length}:{distance}",
           "messages": [{"n": i, "speaker": t["speaker"], "text": t["text"], "reply_to": ids.get(t.get("reply_to")),
                         **({"gap_before": t["gap_before"]} if "gap_before" in t else {})} for i, t in enumerate(seen, 1)],
           "target": len(seen), "evidence": [ids[e] for e in evidence]}
    quotes = sorted(({"person": n["person"], "note": n["note"], "ids": [ids[i] for i in n["ids"]]} for n in notes
                     if all(i in ids and ids[i] in older for i in n["ids"])), key=lambda n: n["ids"][0])
    last = number[f"s#{row['target'] - min(backs)}"] if backs and row["target"] - min(backs) >= 1 else None
    people = {m["speaker"] for m in row["messages"]}
    info = {"full_tokens": full, "view_tokens": sum(compaction.cost(t["text"]) for t in seen), "cut": was_cut, "planned": length,
            "distance": distance, "accused": bool(claim), "kept": set(evidence) <= set(ids), "filler": {t["source"] for t in fill},
            "older": older, "quotes": quotes,
            "speaks": row["messages"][-1]["speaker"] in {t["speaker"] for t in fill}, "others_speak": len(people & {t["speaker"] for t in fill}),
            "after_deciding": sum(compaction.cost(t["text"]) for t in turns[int(last[1:]):]) if last else None}
    if was_cut and row["evidence"]:  # the keyword fallback that runs when no model selects
        view = long_assembler.channel_view(turns)
        info["rules_fill"] = set(evidence) <= {t["id"] for t in view["turns"]}
        info["recent_only"] = set(evidence) <= {t["id"] for t in long_assembler.channel_view(turns, fill=False, memory=0)["turns"]}
    return out, info


def units(scenes, split):
    """Twins (one harmful or unsure and one harmless version of a scene), then the other scenes in harmful and harmless couples."""
    twins, lone = [], {True: [], False: []}
    for scene in sorted((s for s in scenes if scenes[s][0][1]["split"] == split), key=lambda s: order("plan", s)):
        versions = sorted(scenes[scene], key=lambda x: (x[1]["verdict"] == "review", order("version", x[1]["id"])))
        harm = [x for x in versions if x[1]["verdict"] != "allow"]
        safe = [x for x in versions if x[1]["verdict"] == "allow"]
        if harm and safe:
            twins.append([[harm[0], safe[0]]])
        elif versions:
            lone[bool(harm)].append([versions[0]])
    return twins, [list(couple) for couple in zip(lone[True], lone[False])]


def make(pairs):
    """[(row, info)]: as many long chats as the filler allows, lengths and distances in turn."""
    scenes = {}
    for case, row in pairs:
        scenes.setdefault(row["scene_id"], []).append((case, row))
    pool, results, used = filler_pool(pairs), [], {}
    for split in sorted(pool):
        i = 0
        for phase in units(scenes, split):
            for unit in phase:  # one group of twins, or two lone scenes that get the same shape
                length, distance = list(LENGTHS)[i % len(LENGTHS)], DISTANCES[(i + i // len(LENGTHS)) % len(DISTANCES)]
                speak = (i + i // len(LENGTHS)) % 2 == 0
                trial, built = dict(used), []
                for versions in unit:
                    scene = versions[0][1]["scene_id"]
                    low, high = LENGTHS[length]
                    size = sum(compaction.cost(m["text"]) for m in versions[0][1]["messages"])
                    budget = max(0, Random(f"{scene}:len").uniform(low, high) - size)
                    fill = filler(pool[split], budget, versions, scene, trial, speak)
                    if sum(compaction.cost(t["text"]) for t in fill) < .9 * budget:
                        break
                    for source in {t["source"] for t in fill}:
                        trial[source] = trial.get(source, 0) + len(versions)
                    backs = back_positions([r for _, r in scenes[scene]])
                    built += [build(case, row, fill, length, distance, backs, scene, accused=i // len(LENGTHS) % 3 == 1)
                              for case, row in versions]
                else:
                    used.update(trial)
                    results += built
                    i += 1
                    continue
                break  # stop at the first chat that cannot be filled, so the lengths stay even
    return results


def blind_id(row, info):
    """Says nothing about the answer. It changes when the older messages change."""
    older = [(n, row["messages"][n - 1]["speaker"], row["messages"][n - 1]["text"]) for n in info["older"]]
    return "s" + order(row["policy"], older)[:12]


def write_blind(results, out):
    """Older messages and rules of compacted chats for the summary writer, 20 to a file. No ids, answers or evidence."""
    blocks = {}
    for row, info in results:
        if info["older"]:
            lines = [f"message {n}" + (f" (reply to {m['reply_to']})" if m["reply_to"] else "") + f" {m['speaker']}: {m['text']}"
                     for n in info["older"] for m in [row["messages"][n - 1]]]
            blocks[blind_id(row, info)] = f"### {blind_id(row, info)}\n" + row["policy"] + "\nOlder messages:\n" + "\n".join(lines)
    (out / "summary_blind").mkdir(parents=True, exist_ok=True)
    keys = sorted(blocks)
    for start in range(0, len(keys), 20):
        (out / "summary_blind" / f"{start // 20 + 1:02d}.txt").write_text("\n\n".join(blocks[k] for k in keys[start:start + 20]) + "\n", encoding="utf-8")
    return len(keys)


def summary_error(answer, row, info):
    """Why a written summary cannot be used, or None."""
    people = answer.get("people")
    if not isinstance(people, list) or len(people) > 5:
        return "people must be a list of at most 5"
    speakers = {m["speaker"] for m in row["messages"]}
    named = set()
    for p in people:
        if not (isinstance(p, dict) and set(p) == {"name", "text", "messages"} and isinstance(p["text"], str)):
            return "each person needs name, text and messages"
        if p["name"] not in speakers or p["name"] in named:
            return f"unknown or repeated person {p['name']}"
        named.add(p["name"])
        numbers = p["messages"]
        if not (isinstance(numbers, list) and numbers and all(n in info["older"] for n in numbers)):
            return "a message number is not among the older messages"
        if any(int(n) not in info["older"] for n in re.findall(r"(?i)message (\d+)", p["text"])):
            return "the text names a message that is not there"
        if p["name"] not in p["text"] or len(p["text"].split()) > 70 or len(re.findall(r"[.!?](?:\s|$)", p["text"].strip())) > 3:
            return "1 to 3 short sentences that name the person"
        # Words inside quotation marks are the members' own.
        if FORBIDDEN.search(re.sub(r'"[^"]*"', "", p["text"])):
            return "verdict or guess words"
    return None


def read_summaries(out):
    answers = {}
    for path in sorted((Path(out) / "summary").glob("*.jsonl")) if out else ():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                answer = json.loads(line)
                answers[answer["id"]] = answer
    return answers


def summarise(results, answers, quotes=False):
    """(final rows, problems). A cut chat without a usable summary is left out. quotes: the code fallback, for tests."""
    final, problems = [], []
    for row, info in results:
        if not info["cut"]:
            final.append(row)
            continue
        if not info["older"]:
            notes = []
        elif quotes:
            notes = info["quotes"]
        else:
            answer = answers.get(blind_id(row, info))
            error = "not written yet" if answer is None else summary_error(answer, row, info)
            if error:
                problems.append((blind_id(row, info), error))
                continue
            notes = [{"person": p["name"], "note": p["text"], "ids": sorted(p["messages"])} for p in answer["people"]]
        text = " ".join(f"{n['note']} ({', '.join('message %d' % i for i in n['ids'])})" for n in notes)
        final.append({**row, "notes": notes, "summary": text or NOBODY})
    return final, problems


def rows(waves, out=None, quotes=False):
    """Final long rows. out: the run folder that holds summary/; without it compacted chats with older messages are left out."""
    pairs = sources(waves)
    final, _ = summarise(make(pairs), read_summaries(out), quotes)
    check(final, {r["id"]: (r["split"], r["verdict"]) for _, r in pairs})
    return final


def check(rows, splits):
    """Refuse locked test text, age words, real-looking contacts, or a changed split or answer. splits: {id: (split, verdict)}."""
    texts = [m["text"] for r in rows for m in r["messages"]] + [r["summary"] for r in rows if "summary" in r]
    guard_texts(texts)
    assert len({r["id"] for r in rows}) == len(rows)
    bad = [t for t in texts if AGE.search(t) or PRIVATE.search(t) or LINK.search(t)]
    assert not bad, bad[:5]
    for r in rows:
        assert splits[r["id"].split("#")[0]] == (r["split"], r["verdict"]), r["id"]
        assert [m["n"] for m in r["messages"]] == list(range(1, len(r["messages"]) + 1)) and r["target"] == len(r["messages"]), r["id"]
        assert all(1 <= n <= r["target"] for n in r["evidence"]), r["id"]
        assert all(m["reply_to"] is None or 1 <= m["reply_to"] < m["n"] for m in r["messages"]), r["id"]


def marker_shortcut(marked):
    """Balanced accuracy of harmful against harmless from the variant marker alone (0.5 is nothing). marked: (scene_id, verdict, marker)."""
    return round(shortcut([({"verdict": v, "chat": [["", marker]], "key": {"situation": scene}}, None) for scene, v, marker in marked]), 3)


def write(out, name, rows):
    out.mkdir(parents=True, exist_ok=True)
    with (out / name).open("w", encoding="utf-8") as stream:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False), file=stream)


def main(waves, out):
    pairs = sources(waves)
    results = make(pairs)
    splits = {r["id"]: (r["split"], r["verdict"]) for _, r in pairs}
    check([r for r, _ in results], splits)
    split_of_chat = {r["id"]: r["split"] for _, r in pairs}
    assert all(split_of_chat[s] == row["split"] for row, info in results for s in info["filler"])
    blind = write_blind(results, out)
    final, problems = summarise(results, read_summaries(out))
    check(final, splits)
    write(out, "long.jsonl", final)
    pool = filler_pool(pairs)
    uses = Counter()
    for row, info in results:
        uses.update(info["filler"])
    print("the filler allows", len(results), "long chats;", dict(Counter(r["split"] for r, _ in results)), dict(Counter(r["verdict"] for r, _ in results)))
    print("filler pool (chats, tokens):", {s: (len(p), sum(compaction.cost(m["text"]) for _, r in p for m in r["messages"])) for s, p in pool.items()},
          "| filler chats used", len(uses), "most uses", max(uses.values(), default=0))
    full = sorted(i["full_tokens"] for _, i in results)
    print("estimated tokens (3.5 chars + 8 a message): min", full[0], "median", full[len(full) // 2], "max", full[-1])
    print("planned sizes", dict(Counter(i["planned"] for _, i in results)))
    cut = [(r, i) for r, i in results if i["cut"]]
    print("cut chats", len(cut), "with older messages", sum(bool(i["older"]) for _, i in cut), "blind blocks", blind, "written rows", len(final),
          "waiting for a summary or refused", len(problems), dict(Counter(e for _, e in problems)))
    print("sender in filler by verdict (yes, no):", {v: (sum(i["speaks"] for r, i in results if r["verdict"] == v),
          sum(not i["speaks"] for r, i in results if r["verdict"] == v)) for v in ("allow", "flag", "review")})
    print("distance by verdict", sorted(Counter((r["verdict"], i["distance"]) for r, i in results).items()))
    with_evidence = [(r, i) for r, i in cut if r["evidence"]]
    print(f"deciding lines in view after compaction, {len(with_evidence)} cut chats with evidence: oracle selector", sum(i["kept"] for _, i in with_evidence),
          "| keyword rules + thread fill", sum(i["rules_fill"] for _, i in with_evidence), "| newest only", sum(i["recent_only"] for _, i in with_evidence))
    print("shortcut, variant marker alone:", marker_shortcut((r["scene_id"], r["verdict"], r["variant"]) for r, _ in results if r["verdict"] != "review"))
    print("shortcut, sender in filler alone:", marker_shortcut((r["scene_id"], r["verdict"], "yes" if i["speaks"] else "no") for r, i in results if r["verdict"] != "review"))


if __name__ == "__main__":
    main(sys.argv[1:-1], Path(sys.argv[-1]))
