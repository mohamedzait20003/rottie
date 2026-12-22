"""bikini_again.py WAVE FROM...: chats whose photo did not plainly break a partial ban get a full swimwear ban and a new review. The text stays."""
import json, sys
from random import Random
import image_slots, review, make_slots as ms
from bikini_slots import BAN
image_slots.patch_review()
wave, pairs, rows = sys.argv[1], [], []
for old in sys.argv[2:]:
    slots = image_slots.image_slot_file(old)
    keys = {k["id"]: k for k in map(json.loads, (image_slots.HERE / f"slots/{old}.key.jsonl").open(encoding="utf-8"))}
    texts = {r["id"]: r for f in sorted(image_slots.HERE.glob(f"out/{old}-W*.jsonl")) for r in map(json.loads, filter(str.strip, f.open(encoding="utf-8")))}
    for case, answer in review.judged(old):
        ident = case["id"].split("/")[0]
        if case["rule"] != "swimwear" or review.problem(case, answer) not in ("flag->allow", "flag->review") or ident in rows:
            continue
        key, rng = keys[ident], Random(f"{wave}:{ident}")
        rules = [dict(r) for _, r in ms.numbered_rules(key["policies"]["main"]) if r["key"] != "swimwear"]
        # two of the usual wordings name only bikinis, which a one-piece does not plainly break
        rules.append({"key": "swimwear", "stance": "forbid", "text": rng.choice([BAN[1], BAN[3], BAN[4]])})
        rng.shuffle(rules)
        policy = ms.render(key["policies"]["main"]["preset"], rules, split=key["split"])
        new = f"{wave}-{len(pairs):04d}"
        slot = {**slots[ident], "id": new}
        slot["rules"], slot["rule_to_break"] = image_slots.rules_of(policy, "swimwear")
        pairs.append((slot, {**key, "id": new, "policies": {"main": policy}}))
        rows.append({**texts[ident], "id": new})
image_slots.write_wave(wave, pairs, 1000)
with (image_slots.HERE / f"out/{wave}-W01.jsonl").open("x", encoding="utf-8") as out:
    out.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
print(len(pairs), "chats again")
