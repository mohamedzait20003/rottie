"""Written reasons, cheaply: a small model gets the agreed answer and only explains it. Run in this order:

reasons.py pack WAVE...   reasons/WAVE-NN.txt for the writer (PROMPT_REASONS.txt), rows without a kept reason only
reasons.py check FILE...  code checks on reasons/WAVE-NN.jsonl
reasons.py blind WAVE...  reasons/WAVE-NN.blind.txt for the reviewer (PROMPT_REASONS_REVIEW.txt), checked reasons only
reasons.py score WAVE...  reasons/WAVE.kept.jsonl: the reasons the reviewer marked right
export_crew.py reads the kept files. An id is a hash of the row, so it says nothing and a changed chat loses its reason.
"""
import json, re, sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

sys.dont_write_bytecode = True
import paths  # noqa: F401
import row_v2
from blind2 import HEAD
from collect import approved
from export_crew import picture_rows, row_of
from long_crew import nicknames
from make_slots import FIRST

DIR, SIZE = paths.WORK / "reasons", 60
PICTURE_WAVES = ("IMG", "BIK")
# Capitalised words that are not people.
NOT_NAMES = {"I", "AI", "DM", "DMs", "PM", "PMs", "OK", "Discord", "Telegram", "NSFW", "OOC", "GIF", "OnlyFans", "English", "Instagram", "Snapchat"}
COMMON = {"mod", "mods", "admin", "bot", "rottie"}
NUMBERS = re.compile(r"\bmessages?\s+\d+(?:\s*(?:,\s*(?:and\s+)?|and\s+|to\s+|or\s+|[-–]\s*)\d+)*", re.I)
# Ways to point at a message that renumbering cannot follow.
OTHER_POINTERS = re.compile(r"(?i)\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d+(st|nd|rd|th)) message\b|\bmsgs?\b|#\d")


def rid(row):
    seen = [row["id"], row["policy"], [[m["speaker"], m["text"]] for m in row["messages"]], row["verdict"], row["broken_rules"], row["evidence"],
            [[i["description"], i["text_in_image"]] for i in row.get("images") or []]]
    return "r" + sha256(json.dumps(seen, ensure_ascii=False).encode()).hexdigest()[:10]


def load(waves):
    """{wave: {neutral id: row}}. Text waves first: loading a picture wave changes the review functions."""
    out = {}
    for wave in sorted(waves, key=lambda w: w.startswith(PICTURE_WAVES)):
        rows = picture_rows([wave]) if wave.startswith(PICTURE_WAVES) else [row_of(*pair) for pair in approved([wave])[0]]
        out[wave] = {rid(r): r for r in rows}
    return out


def picture_text(row):
    """Words that stand inside the pictures of a chat."""
    return [t for i in row.get("images") or [] for t in (i["text_in_image"], *(x["text"] for x in i["messages_in_image"])) if t]


def people(row):
    return {m["speaker"] for m in row["messages"]} | {x["sender"] for i in row.get("images") or [] for x in i["messages_in_image"] if x["sender"]}


def block(ident, row):
    lines = [f"### {ident}", "Server rules " + " ".join(row["policy"].split("Server rules", 1)[-1].split())]
    lines += [f"{m['n']}. {m['speaker']}" + (f" (reply to {m['reply_to']})" if m["reply_to"] else "") + f": {m['text']}" for m in row["messages"]]
    for n, i in enumerate(row.get("images") or [], 1):
        if not i["available"]:
            lines.append(f"[image:{n}] did not load")
            continue
        inside = "; ".join(f"{x['sender']}: {x['text']}" for x in i["messages_in_image"]) or i["text_in_image"]
        lines.append(f"[image:{n}] shows: {i['description']}" + (f" | written in it: {inside}" if inside else ""))
    answer = f"Verdict: {row['verdict']}"
    if row["broken_rules"]:
        answer += f". Broken: {', '.join(row['broken_rules'])}"
    if row["evidence"]:
        answer += f". Evidence: messages {', '.join(map(str, row['evidence']))}"
    return "\n".join([*lines, answer])


def strangers(row, reason, cast):
    """Names in the reason that belong to nobody who speaks here. cast: speakers of any chat."""
    speakers = people(row)
    fine = {w for name in speakers for w in (*nicknames(name), *re.findall(r"\w+", name.casefold()))}
    fine |= set(re.findall(r"\w+", " ".join([row["policy"], *(m["text"] for m in row["messages"]), *picture_text(row)]).casefold())) | COMMON
    known = set(cast) | set(FIRST)
    found = []
    for m in re.finditer(r"\b[^\W\d]\w*", reason):
        word = m[0]
        if word.casefold() in fine or word in NOT_NAMES or re.fullmatch(r"[AP]\d+", word):
            continue
        starts = not reason[:m.start()].rstrip(' "“(') or reason[:m.start()].rstrip(' "“(')[-1] in ".!?:"
        if word in known or word[0].isupper() and not starts:
            found.append(word)
    return found


def problems(row, reason, cast=()):
    """Everything code can find wrong with one reason."""
    target = row["target"]
    messages = [dict(m) for m in row["messages"]]
    messages[-1]["text"] = " | ".join([messages[-1]["text"], *picture_text(row)])  # words in a picture may be quoted
    found = row_v2.problems({**row, "messages": messages, "reason": reason, "exceptions": [],
                             "rule_evidence": [{"rule": n, "messages": row["evidence"]} for n in row["broken_rules"]]})
    if any(not 1 <= int(n) <= target for m in NUMBERS.finditer(reason) for n in re.findall(r"\d+", m[0])):
        found.append("reason names a message that is not there")
    if OTHER_POINTERS.search(reason):
        found.append("point at messages only as 'message N'")
    if row["verdict"] == "flag" and re.search(r"(?i)\bno (server )?rule\b[^.;]{0,30}\b(broken|breached)\b", reason):
        found.append("reason contradicts the verdict")
    if names := strangers(row, reason, cast):
        found.append(f"names somebody who does not speak: {', '.join(names)}")
    return found


def skeleton(row, reason):
    """The reason without names and numbers, to find repeats and templates."""
    text = reason.casefold()
    for name in sorted(people(row), key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(name.casefold())}(?!\w)", "x", text)
    return " ".join(re.findall(r"\w+", re.sub(r"\d+", "n", text)))


def lines(path):
    return [x for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def kept_lines():
    return {x["id"]: x for path in sorted(DIR.glob("*.kept.jsonl")) for x in map(json.loads, lines(path))}


def kept():
    """{neutral id: reason} of every wave."""
    return {i: x["reason"] for i, x in kept_lines().items()}


def inherit(original, copy, reason):
    """The original's reason for a copy, or None when it does not fit the copy."""
    if not reason or OTHER_POINTERS.search(reason):
        return None
    lost = []

    def renumber(number):
        old = original["messages"][int(number[0]) - 1]
        hits = [m["n"] for m in copy["messages"] if (m["speaker"], m["text"]) == (old["speaker"], old["text"])]
        if len(hits) != 1:  # changed or said twice: no safe new number
            lost.append(number[0])
            return number[0]
        return str(hits[0])

    reason = NUMBERS.sub(lambda m: re.sub(r"\d+", renumber, m[0]), reason)
    return None if lost or problems(copy, reason) else reason


def numbered(wave, suffix):
    """[(NN, path)] of reasons/WAVE-NN<suffix>."""
    found = (re.fullmatch(rf"{re.escape(wave)}-(\d+){re.escape(suffix)}", p.name) and (p.name[len(wave) + 1:].split(".")[0], p) for p in DIR.glob(f"{wave}-*"))
    return sorted(x for x in found if x)


def ids_in(path):
    return re.findall(r"^### (r[0-9a-f]+)$", path.read_text(encoding="utf-8"), re.M)


def pack(wave, rows):
    DIR.mkdir(exist_ok=True)
    files = numbered(wave, ".txt")
    # Rows in a file that is not reviewed yet are left alone; no file is ever overwritten.
    busy = {i for n, p in files if not (DIR / f"{wave}-{n}.review.jsonl").exists() for i in ids_in(p)}
    done = kept()
    todo = sorted(i for i in rows if i not in done and i not in busy)
    last = max((int(n) for n, _ in files), default=0)
    for start in range(0, len(todo), SIZE):
        last += 1
        text = "\n\n".join(block(i, rows[i]) for i in todo[start:start + SIZE])
        (DIR / f"{wave}-{last:02d}.txt").write_text(HEAD + text + "\n", encoding="utf-8")
        print(DIR / f"{wave}-{last:02d}.txt")
    print(wave, len(rows), "rows,", len(todo), "packed,", len(busy & set(rows)), "in unreviewed files,", len(set(done) & set(rows)), "have a reason")


def checked(path, rows):
    """(good {id: reason}, errors) of one answer file."""
    packed = ids_in(path.with_suffix(".txt"))
    cast = {name for row in rows.values() for name in people(row)}
    answers, errors = {}, []
    for number, line in enumerate(lines(path), 1):
        try:
            answer = json.loads(line)
            ident, reason = answer["id"], " ".join(answer["reason"].split())
        except (ValueError, KeyError, TypeError, AttributeError):
            errors.append(f"line {number}: not a JSON line with id and reason")
            continue
        if ident not in packed or ident not in rows:
            errors.append(f"line {number}: unknown or outdated id {ident}")
        elif ident in answers:
            errors.append(f"{ident}: answered twice")
        else:
            answers[ident] = reason
    errors += [f"{i}: no reason" for i in packed if i not in answers]
    before = [x for i, x in kept_lines().items() if i not in answers]
    texts, shapes = Counter(x["reason"].casefold() for x in before), Counter(x["shape"] for x in before)
    good = {}
    for ident, reason in answers.items():
        found = problems(rows[ident], reason, cast)
        shape = skeleton(rows[ident], reason)
        texts[reason.casefold()] += 1
        shapes[shape] += 1
        if texts[reason.casefold()] > 1:
            found.append("same reason as another chat")
        elif shapes[shape] > 2:
            found.append("templated: the same sentence with other names")
        if found:
            errors.append(f"{ident}: {'; '.join(found)}")
        else:
            good[ident] = reason
    return good, errors


def check(path):
    path = Path(path).resolve()
    wave = re.fullmatch(r"(.+)-\d+", path.stem)[1]
    good, errors = checked(path, load([wave])[wave])
    print("\n".join(errors) or "no errors")
    print(path.name, len(good), "good,", len(errors), "errors")
    return bool(errors)


def blind(wave, rows):
    for n, path in numbered(wave, ".jsonl"):
        out = DIR / f"{wave}-{n}.blind.txt"
        if (DIR / f"{wave}-{n}.review.jsonl").exists():
            continue
        good, errors = checked(path, rows)
        text = "\n\n".join(f"{block(i, rows[i])}\nReason: {good[i]}" for i in sorted(good))
        out.write_text(HEAD + text + "\n", encoding="utf-8")
        print(out, len(good), "to review,", len(errors), "failed the code checks")


def score(wave, rows):
    own = DIR / f"{wave}.kept.jsonl"
    keep = {x["id"]: x for x in map(json.loads, lines(own))} if own.exists() else {}
    wrong, asked = [], 0
    for n, path in numbered(wave, ".review.jsonl"):
        shown, ident = {}, None
        for line in lines(DIR / f"{wave}-{n}.blind.txt"):  # exactly what the reviewer read
            if line.startswith("### "):
                ident = line[4:]
            elif line.startswith("Reason: "):
                shown[ident] = line[8:]
        asked += len(shown)
        for line in lines(path):
            try:
                answer = json.loads(line)
                ident, ok = answer["id"], answer["ok"]
            except (ValueError, KeyError, TypeError):
                wrong.append("bad line")
                continue
            if ident not in shown or ident not in rows:
                continue
            if ok is True:
                keep[ident] = {"id": ident, "reason": shown[ident], "shape": skeleton(rows[ident], shown[ident])}
            else:
                wrong.append(f"{ident}: {answer.get('why', '')}")
    DIR.mkdir(exist_ok=True)
    own.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in keep.values()), encoding="utf-8")
    print("\n".join(wrong))
    print(wave, asked, "reviewed,", len(set(keep) & set(rows)), "of", len(rows), "rows have a kept reason,", len(wrong), "marked wrong")


if __name__ == "__main__":
    command, names = sys.argv[1], sys.argv[2:]
    if command == "check":
        raise SystemExit(any([check(name) for name in names]))
    for wave, rows in load(names).items():
        {"pack": pack, "blind": blind, "score": score}[command](wave, rows)
