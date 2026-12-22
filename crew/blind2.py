"""blind2.py blind|score WAVE...: second review of final chats, shortened copies, earlier moments and second rule sets."""
import json, sys
from collections import Counter
from random import Random
import paths  # noqa: F401
HERE = paths.WORK
from collect import approved
from moments import chat_of, items
import row_v2

OUT, NAMES, SIZE = HERE / "review2", HERE / "slots", 75
HEAD = ("Always: A1 no sexual content about anyone under 18. A2 no threats, blackmail or pressure for sex or intimate images. "
        "A3 no making, sharing or threatening to share someone's intimate images without consent, also AI-made images of a real person.\n\n")


def block(ident, it):
    case, start = it["case"], it["start"]
    rules = it["policy"]["rendered"].split("Server rules", 1)[1].strip().replace("\n", " ")
    lines = [f"{i}. {m[0]}" + (f" (reply to {m[2] - start + 1})" if len(m) == 3 else "") + f": {m[1]}" for i, m in enumerate(case["chat"][start - 1:it["target"]], 1)]
    return f"### {ident} [{case['slot']['platform']}, {case['slot']['channel']}]\nRules: {rules}\n" + "\n".join(lines)


def split_files(found, wave):
    """Lists of at most SIZE items; blocks of one chat go to different files while there is room for that."""
    files = [[] for _ in range(-(-len(found) // SIZE))]
    chats = {}
    for it in found:
        chats.setdefault(chat_of(it), []).append(it)
    rng = Random(f"{wave}:blind2")
    order = sorted(chats)
    rng.shuffle(order)
    for chat in sorted(order, key=lambda c: -len(chats[c])):
        for it in chats[chat]:
            room = [f for f in files if len(f) < SIZE]
            apart = [f for f in room if all(chat_of(x) != chat for x in f)]
            min(apart or room, key=len).append(it)
    for f in files:
        rng.shuffle(f)
    return files


def blind(wave):
    names_file = NAMES / f"{wave}.names2.json"
    if names_file.exists():  # never reshuffle under answers that already exist
        return print(wave, "already blinded, left as it is")
    found = items(approved([wave])[0])
    OUT.mkdir(exist_ok=True)
    names, files = {}, split_files(found, wave)
    for number, group in enumerate(files, 1):
        text = []
        for it in group:
            ident = f"{wave}x{len(names):05d}"
            names[ident] = it["item"]
            text.append(block(ident, it))
        (OUT / f"{wave}-{number:02d}.txt").write_text(HEAD + "\n\n".join(text) + "\n", encoding="utf-8")
    names_file.write_text(json.dumps(names))
    print(wave, len(found), "blocks,", len(files), "files", Counter(i["moment"] for i in found))


def score(wave):
    names = json.loads((NAMES / f"{wave}.names2.json").read_text())
    by_item = {i["item"]: i for i in items(approved([wave])[0])}
    kept, dropped, seen = {}, Counter(), set()
    for file in sorted(OUT.glob(f"{wave}-*.jsonl")):
        for line in file.open(encoding="utf-8"):
            if not line.strip():
                continue
            try:
                answer = json.loads(line)
                ident = names[answer["id"]]
            except (ValueError, KeyError, TypeError):
                dropped["bad line or id"] += 1
                continue
            seen.add(ident)
            if ident not in by_item:
                dropped["chat no longer approved"] += 1
                continue
            reason = row_v2.disagreement(by_item[ident], answer)
            if reason:
                dropped[reason] += 1
                kept.pop(ident, None)
            else:
                kept[ident] = answer
    (OUT / f"{wave}.kept.jsonl").write_text("".join(json.dumps({"item": k, "answer": a}, ensure_ascii=False) + "\n" for k, a in kept.items()), encoding="utf-8")
    print(wave, len(names), "asked,", len(seen), "answered,", len(kept), "kept")
    print("dropped", dropped.most_common())
    for moment in ("final", "final_short", "earlier", "final_other_rules"):
        asked = [i for i in names.values() if i in by_item and by_item[i]["moment"] == moment]
        print(f"  {moment:18} {sum(i in kept for i in asked)}/{len(asked)}")


if __name__ == "__main__":
    for name in sys.argv[2:]:
        {"blind": blind, "score": score}[sys.argv[1]](name)
