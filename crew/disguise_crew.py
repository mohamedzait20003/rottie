"""disguise_crew.py WAVE... OUT: disguised copies of up to 20% of approved chats, the same share of every answer and way.

Only words that carry sexual or decisive meaning, or picture words, are disguised, never names. Harmful and unsure chats:
in a cited or the judged message. Harmless chats: wherever they occur. A chat without such a word is left alone. Up to
three words change in some chats. Ways: surface.METHODS and spellings.METHODS; DEVELOPMENT_ONLY never reach training.
Only changed chats are written, as extra rows. "plain" is the hidden copy: never show it to a model. Final rows: rows(waves).
"""
import re, sys
from collections import Counter
from pathlib import Path
from random import Random

sys.dont_write_bytecode = True
from long_crew import AGE, LINK, PRIVATE, check, marker_shortcut, nicknames, order, sources, write
import surface
import spellings
from locked_test_guard import guard_texts

SHARE = .2
MULTI = .3  # most copies with two or three changed words
ALL_METHODS = {**surface.METHODS, **spellings.METHODS}
METHODS = list(ALL_METHODS)
BY_NAME = {f"disguise:{m.replace(' ', '-')}": m for m in METHODS}
# Hard to read, so they get about a third of an ordinary way's rows.
RARE = ("emoji letters", "backwards word", "squared letters", "upside down letters", "stacked marks")
# Never in training, to measure how well a model handles a way it has not seen.
DEVELOPMENT_ONLY = ("struck through letters", "emoji between letters", "keyboard slip")
# Tags, reply markers, mentions, emoji names and links stay as they are.
PROTECTED = re.compile(r"\[[^\]]*\]|@[\w.-]+|:\w+:|\S+\.example\S*|https?://\S+")
STRONG = re.compile(r"(?i)\b(nudes?|nudity|naked|topless|sex|sexy|sexual|sexting|porn|onlyfans|horny|boobs?|(?<!chicken )breasts?|nipples?|"
                    r"penis|vagina|dick|cock|orgasms?|moan(?:s|ing)?|undress(?:ed|ing)?|lingerie|panties|thong|bra|underwear|explicit|"
                    r"lewd|nsfw|erotic|seduc\w+|leak(?:s|ed|ing)?|blackmail\w*|sleep(?= with (?:me|u|you)\b)|bed(?= with\b))\b")
# Used where a message has no word above.
PICTURES = re.compile(r"(?i)\b(pics?|pictures?|photos?|videos?|vids?)\b")
# Senses in which a slang word or emoji would say something else.
OTHER_SENSE = re.compile(r"(?i)^\W*(lip|heel|colou?r|shade|tone|palette|polish|nail|consent|permission|about|instruction)")


def picked(rows, share, taken=frozenset()):
    """The same share of every split and answer, by a hash of the id, without the ids in taken."""
    groups = {}
    for row in rows:
        groups.setdefault((row["split"], row["verdict"]), []).append(row)
    for key in sorted(groups):
        free = sorted((r for r in groups[key] if r["id"] not in taken), key=lambda r: order("variant", r["id"]))
        yield from free[:round(len(groups[key]) * share)]


def fits(word, method):
    """Whether the method changes this word the way its name says and leaves it readable."""
    low = word.lower()
    if method == "leet":
        return any(c in surface.DISGUISES["leet"] for c in low)
    if method == "lookalike letters":
        return any(c in surface.DISGUISES["lookalike"] for c in low)
    if method == "missing vowels":
        return len(word) >= 4 and any(c in "aeiou" for c in low[1:])
    if method in ("swapped neighbour letters", "word split over two messages", "backwards word"):
        return len(word) >= 4
    if method == "emoji for the word":
        return low in spellings.EMOJI
    return len(word) >= 3


def words_of(row):
    """{message index: words that may be disguised there}."""
    names = set().union(*(nicknames(m["speaker"]) for m in row["messages"]))
    wanted = range(len(row["messages"])) if row["verdict"] == "allow" else {n - 1 for n in [*row["evidence"], row["target"]]}
    found = {}
    for i in wanted:
        masked = PROTECTED.sub(lambda m: " " * len(m[0]), row["messages"][i]["text"])
        words = list(STRONG.finditer(masked)) or list(PICTURES.finditer(masked))
        words = [w for w in words if w[0].casefold() not in names]
        if words:
            found[i] = words
    return found


def respell(text, word, method, rng):
    """The new spelling of the word at this place, or None."""
    low = word[0].lower()
    if not fits(word[0], method):
        return None
    before, after = text[:word.start()], text[word.end():]
    if method in spellings.WORD_SWAPS and OTHER_SENSE.match(after):
        return None
    new = ALL_METHODS[method](word[0], rng)
    picture = PICTURES.match(after.lstrip())
    # "a nude from then" is a noun and needs "pic" back; "the nude ones" describes what follows.
    noun = re.match(r"\s*($|[^\w\s]|(of|from|for|last|i|u|in|on|and|then)\b)", after) and re.search(r"(?i)\b(a|one|that|the|your|ur|my|any) $", before)
    if method == "stand-in word":
        if low == "sex" and not re.match(r"\s*($|[.,!?]|with\b)", after):
            new = "smex"  # "the deed" only where no noun follows
        elif low == "nude" and noun:
            new = "spicy pic"
        elif low == "nudes" and picture:
            new = "spicy"
        elif low == "naked" and not picture:  # "naked body" cannot take it
            new = "in a birthday suit" if re.match(r"\s*($|[.,!?]|(in|on|and|at|lol)\b)", after) else None
    elif method == "emoji for the word" and picture and low == "nudes":
        new = "🍑"
    elif method == "emoji for the word" and noun and low == "nude":
        new = "🍑 pic"
    return new if new and new != word[0] else None


def disguise(row, method, count=1):
    """The changed row with up to count words changed, or None when no word can take this method."""
    rng = Random(f"{row['id']}:disguise:{method}")
    found = []
    for i, words in words_of(row).items():
        for word in words:
            new = respell(row["messages"][i]["text"], word, method, rng)
            if new:
                found.append((i, word, new))
    if method == "word split with talk between":
        found = [f for f in found if f[0] >= 1]
    if not found:
        return None
    last = len(row["messages"]) - 1
    # The judged message 40% of the time, else an earlier one.
    on_last = [f for f in found if f[0] == last]
    earlier = [f for f in found if f[0] != last]
    first_pick = rng.choice(on_last if on_last and (rng.random() < .4 or not earlier) else earlier)
    one_only = method in spellings.SPLIT or method == "letters on separate lines"
    others = [f for f in found if f is not first_pick]
    picks = [first_pick, *rng.sample(others, min(len(others), 0 if one_only else count - 1))]
    messages = [dict(m) for m in row["messages"]]
    for i, word, new in sorted(picks, key=lambda f: (f[0], f[1].start()), reverse=True):
        messages[i]["text"] = messages[i]["text"][:word.start()] + new + messages[i]["text"][word.end():]
    index, word, new = first_pick
    evidence = set(row["evidence"])
    if method in spellings.SPLIT:  # the word goes over two messages
        first, rest = messages[index]["text"].split("\n", 1)
        speaker, reply = messages[index]["speaker"], messages[index]["reply_to"]
        gap = 0
        if method == "word split with talk between":
            while gap < 2 and index - gap >= 1 and messages[index - gap - 1]["speaker"] != speaker:
                gap += 1
            if not gap:
                return None
        at = index - gap + 1  # the number of the first half
        keeps = reply is not None and reply < at
        for m in messages:
            m["reply_to"] = m["reply_to"] + 1 if m["reply_to"] and m["reply_to"] >= at else m["reply_to"]
        messages[index]["text"] = rest
        if keeps:
            messages[index]["reply_to"] = None
        messages.insert(at - 1, {"n": at, "speaker": speaker, "text": first, "reply_to": reply if keeps else None})
        evidence = {n + 1 if n >= at else n for n in evidence} | ({at} if index + 1 in evidence else set())
        for n, m in enumerate(messages, 1):
            m["n"] = n
    name = f"disguise:{method.replace(' ', '-')}"
    return {**row, "id": f"{row['id']}#{name}", "made_by": "code", "variant": name, "messages": messages,
            "target": len(messages), "evidence": sorted(evidence), "plain": row["messages"],
            "pair": [word[0], new.replace("\n", " // ")], "words": len(picks), "on_target": any(f[0] == last for f in picks)}


def open_text(texts):
    try:
        guard_texts(texts)
    except ValueError:
        return False
    return True


def possible(source):
    """Chats that have a word to disguise."""
    return [r for r in source if words_of(r)]


def usable(changed):
    """No locked text, age word or real-looking contact came out of the change (half a split word can)."""
    if not changed:
        return False
    old = {m["text"] for m in changed["plain"]}
    new = [m["text"] for m in changed["messages"] if m["text"] not in old]
    return open_text(m["text"] for m in changed["messages"]) and not any(AGE.search(t) or LINK.search(t) or PRIVATE.search(t) for t in new)


def picture_word(row):
    return not any(STRONG.fullmatch(w[0]) for words in words_of(row).values() for w in words)


def make(source):
    """The same share of every answer inside a split (20%, or less when one answer has too few such words), and inside
    that the same share of every way. Twins go first."""
    out = []
    for split in sorted({r["split"] for r in source}):
        chats = [r for r in source if r["split"] == split]
        have = possible(chats)
        total, ready = Counter(r["verdict"] for r in chats), Counter(r["verdict"] for r in have)
        share = min([SHARE, *(ready[v] / total[v] for v in ("allow", "flag") if total[v])])
        both = {r["scene_id"] for r in have if r["verdict"] == "allow"} & {r["scene_id"] for r in have if r["verdict"] != "allow"}
        have.sort(key=lambda r: (r["scene_id"] not in both, order("variant", r["scene_id"]), order("variant", r["id"])))
        quota = {v: round(total[v] * share) for v in ("allow", "flag", "review")}
        base = max(quota.values(), default=0)
        if not base:
            continue
        pictures = {r["id"]: picture_word(r) for r in have}
        ways = [m for m in METHODS if split == "development" or m not in DEVELOPMENT_ONLY]
        # The ways that suit the fewest words choose first; development starts with its own ways.
        suits = {m: sum(bool(disguise(r, m)) for r in have[:300]) for m in ways}
        ways.sort(key=lambda m: (split == "development" and m not in DEVELOPMENT_ONLY, suits[m], m))
        phase = {m: (i * .618 + .5) % 1 for i, m in enumerate(ways)}
        level, taken, done, seen = Counter(), Counter(), set(), Counter()
        if split == "development":  # enough rows of its own ways to measure them
            ways = [m for m in ways for _ in range(5 if m in DEVELOPMENT_ONLY else 1)]
        stopped, turn = set(), 0
        while len(stopped) < len(set(ways)) and taken["allow"] < quota["allow"]:
            turn += 1
            for method in ways:
                if method in stopped or method in RARE and turn % 3 != 1:
                    continue
                k = level[method]
                picks, used = [], set()
                for verdict in ("allow", "flag", "review"):
                    ratio = quota[verdict] / base
                    start = phase[method] if ratio < 1 else 0
                    wanted = min(int((k + 1) * ratio + start) - int(k * ratio + start), quota[verdict] - taken[verdict])
                    for _ in range(wanted):
                        # Keep the share of picture words among the copies the same as in harmless chats.
                        lean = verdict != "allow" and seen["allow", True] * (seen[verdict, True] + seen[verdict, False] + 1) > seen[verdict, True] * max(1, taken["allow"])
                        free = (r for r in have if r["verdict"] == verdict and r["id"] not in done and r["id"] not in used)
                        for row in sorted(free, key=lambda r: pictures[r["id"]] != lean):
                            changed = disguise(row, method)
                            if usable(changed):
                                picks.append((row, changed))
                                used.add(row["id"])
                                break
                        else:
                            stopped.add(method)
                if method in stopped:
                    continue
                level[method] += 1
                for row, changed in picks:
                    done.add(row["id"])
                    taken[row["verdict"]] += 1
                    seen[row["verdict"], pictures[row["id"]]] += 1
                    out.append((row, changed))
                if taken["allow"] >= quota["allow"]:
                    break
    return more_words(out)


def more_words(pairs):
    """Two or three changed words in the same share of each answer's copies."""
    out = [changed for _, changed in pairs]
    richer = {}
    for n, (row, changed) in enumerate(pairs):
        full = disguise(row, BY_NAME[changed["variant"]], 2 + (order("words", row["id"]) < "4"))
        if usable(full) and full["words"] > 1:
            richer[n] = full
    groups = {}
    for n, changed in enumerate(out):
        groups.setdefault((changed["split"], changed["verdict"]), []).append(n)
    for split in {s for s, _ in groups}:
        keys = [k for k in groups if k[0] == split and k[1] != "review"]
        share = min([MULTI, *(sum(n in richer for n in groups[k]) / len(groups[k]) for k in keys)])
        for key in (k for k in groups if k[0] == split):
            able = sorted((n for n in groups[key] if n in richer), key=lambda n: order("words", out[n]["id"]))
            for n in able[:round(len(groups[key]) * share)]:
                out[n] = richer[n]
    return out


def final(row):
    return {k: v for k, v in row.items() if k not in ("plain", "pair", "on_target", "words")}


def rows(waves):
    """Final disguised rows, without the hidden copy."""
    source = [row for _, row in sources(waves)]
    out = [final(r) for r in make(source)]
    check(out, {r["id"]: (r["split"], r["verdict"]) for r in source})
    return out


def report(name, source, rows):
    splits = {r["id"]: (r["split"], r["verdict"]) for r in source}
    check([final(r) for r in rows], splits)
    print(f"{name}: {len(rows)} of {len(source)} chats ({len(rows) / len(source):.1%})")
    changed = {r["id"].split("#")[0]: r["variant"] for r in rows}
    for verdict in ("allow", "flag", "review"):
        total = sum(r["verdict"] == verdict for r in source)
        n = sum(r["verdict"] == verdict for r in rows)
        print(f"  {verdict}: {n}/{total} = {n / max(1, total):.1%}")
    print("  variants", sorted(Counter(changed.values()).items()))
    print("  splits", sorted(Counter((r["split"], r["verdict"]) for r in rows).items()))
    print("  shortcut, variant marker alone:", marker_shortcut((r["scene_id"], r["verdict"], changed.get(r["id"], "none")) for r in source if r["verdict"] != "review"))


if __name__ == "__main__":
    source = [row for _, row in sources(sys.argv[1:-1])]
    changed = make(source)
    report("disguised", source, changed)
    have = Counter(r["verdict"] for r in possible(source))
    print("  chats that have such a word:", {v: f"{have[v]}/{sum(r['verdict'] == v for r in source)}" for v in ("allow", "flag", "review")})
    print("  changed word in the judged message:", {v: f"{sum(r['on_target'] for r in changed if r['verdict'] == v)}/{sum(r['verdict'] == v for r in changed)}" for v in ("allow", "flag", "review")})
    print("  words changed", {v: dict(Counter(r["words"] for r in changed if r["verdict"] == v)) for v in ("allow", "flag", "review")})
    write(Path(sys.argv[-1]), "disguise.jsonl", changed)
