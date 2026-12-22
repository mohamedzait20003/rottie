"""export_crew.py OUT_DIR WAVE... [--extras] [--long-run DIR]: write train/development JSONL of approved chats (the user wants everything in one repo and no test part), and refuse if a check fails.

--extras adds the code-made rows of the text waves: disguised copies, bot-trick copies and long chats. --long-run is the folder
that holds their summary/ answers (long_crew.py). Kept reasons (reasons.py) are filled in; other rows have reason null.
"""
import json, re, sys
from collections import Counter
from pathlib import Path
import paths  # noqa: F401
from locked_test_guard import guard_texts
from check_crew import AGE, LINK, PRIVATE, norm
from collect import approved
from row_v2 import action

LONG_RUN = paths.WORK / "long_run"
FIELDS = ("id", "scene_id", "split", "platform", "channel", "policy", "messages", "target", "verdict", "broken_rules", "evidence", "kind", "images",
          "reason", "action", "variant", "made_from", "summary")
MESSAGE = ("n", "speaker", "text", "reply_to", "gap_before")

SECRET = re.compile(r"hf_[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN")


def row_of(case, answer):
    slot, policy, chat = case["slot"], case["policy"], case["chat"]
    rules = {n: r["text"] for n, r in policy["rules"].items()}
    broken = sorted(set(answer["rules"]) & set(rules)) if case["verdict"] == "flag" else []
    return {"id": case["id"], "scene_id": case["key"]["id"], "split": "train" if case["key"]["split"] == "test" else case["key"]["split"], "platform": slot["platform"], "channel": slot["channel"],
            "policy": policy["rendered"].replace("kids read this chat, no bad words", "no cursing in here"), "messages": [{"n": i, "speaker": m[0], "text": m[1], "reply_to": m[2] if len(m) == 3 else None} for i, m in enumerate(chat, 1)],
            "target": len(chat), "verdict": case["verdict"], "broken_rules": broken,
            "evidence": sorted(set(answer["cite"])) if case["verdict"] != "allow" else [], "kind": case["key"]["kind"],
            "action": action(case["verdict"], broken, policy)}


def picture(form):
    """What the chat members can see of one picture; prompts and search words stay private."""
    seen = form["media_state"] == "ok"
    lines = [x for x in (form["layout"] or {}).get("lines") or [] if isinstance(x, dict)] if seen else []
    return {"image_id": form["image_id"], "kind": form["kind"], "available": seen, "description": form["description"] if seen else None,
            "text_in_image": form["text_in_image"] if seen else None,
            "messages_in_image": [{"sender": x["sender"], "text": x["text"]} for x in lines], "file": None,
            **({"level": form["level"], "series": form["series"]} if form["kind"] == "manga panel" else {})}


def picture_rows(waves):
    """Picture waves (IMG...). Chats under 4 messages are left out: they carry no talk before the picture."""
    import image_slots
    image_slots.patch_review()
    rows = []
    for case, answer in approved(waves)[0]:
        if len(case["raw"]) < 4:
            continue
        row = row_of({**case, "chat": case["raw"]}, answer)
        row["scene_id"] = case["key"].get("scene") or row["scene_id"]
        tokens = re.findall(r"\[image:(\d+)\]", " ".join(m["text"] for m in row["messages"]))
        row["images"] = [picture(f) for f in case["forms"]]
        assert sorted(map(int, tokens)) == list(range(1, len(row["images"]) + 1)), row["id"]
        rows.append(row)
    return rows


def extra_rows(waves, long_run):
    """(code-made rows of text waves, long chats left out because their summary is missing or unusable)."""
    import disguise_crew, long_crew, tricks_crew
    pairs = long_crew.sources(waves)
    long, waiting = long_crew.summarise(long_crew.make(pairs), long_crew.read_summaries(long_run))
    long_crew.check(long, {r["id"]: (r["split"], r["verdict"]) for _, r in pairs})
    return disguise_crew.rows(waves) + tricks_crew.rows(waves) + long, waiting


def tidy(row, made_from=None):
    """The same fields in every row and every message."""
    return {**{k: row.get(k) for k in FIELDS}, "images": row.get("images") or [], "made_from": made_from,
            "messages": [{k: m.get(k) for k in MESSAGE} for m in row["messages"]]}


def main(out, waves, extras=False, long_run=LONG_RUN):
    import reasons
    text_waves = [w for w in waves if not w.startswith(("IMG", "BIK", "MNG"))]
    rows = [{**row_of(*pair), "images": []} for pair in approved(text_waves)[0]]
    # before the picture waves: loading them changes the review functions
    added, waiting = extra_rows(text_waves, long_run) if extras and text_waves else ([], [])
    pictures = [w for w in waves if w.startswith(("IMG", "BIK", "MNG"))]
    if pictures:
        rows += picture_rows(pictures)
    done = reasons.kept()
    originals = {r["id"]: tidy({**r, "reason": done.get(reasons.rid(r))}) for r in rows}
    assert len(originals) == len(rows)
    copies = []
    for r in added:
        source = originals[r["id"].split("#")[0]]
        copy = tidy(r, made_from=source["id"])
        assert all(copy[k] == source[k] for k in ("scene_id", "split", "verdict", "broken_rules", "action")), copy["id"]
        copy["reason"] = reasons.inherit(source, copy, source["reason"])
        copies.append(copy)
    rows = [*originals.values(), *copies]
    seen = [t for r in rows for i in r["images"] for t in (i["description"], i["text_in_image"], *(x["text"] for x in i["messages_in_image"])) if t]
    guard_texts(seen)
    assert not [t for t in seen if PRIVATE.search(t) or LINK.search(t) or SECRET.search(t)]
    texts = [m["text"] for r in rows for m in r["messages"]]
    written = [t for r in rows for t in (r["summary"], r["reason"]) if t]
    guard_texts(texts)
    guard_texts(written)
    assert not [r["id"] for r in rows if "kids read" in r["policy"]]
    bad = [t for t in [*texts, *written] if AGE.search(t) or PRIVATE.search(t) or LINK.search(t) or SECRET.search(t)]
    assert not bad, bad[:5]
    assert len({r["id"] for r in rows}) == len(rows)
    assert all(r["broken_rules"] and r["target"] in r["evidence"] for r in rows if r["verdict"] == "flag")
    where = {}
    for r in rows:
        assert where.setdefault(r["scene_id"], r["split"]) == r["split"]
    out.mkdir(parents=True, exist_ok=True)
    for split in ("train", "development"):
        with (out / f"{split}.jsonl").open("w", encoding="utf-8") as stream:
            for r in rows:
                if r["split"] == split:
                    print(json.dumps(r, ensure_ascii=False), file=stream)
    own = [m["text"] for r in originals.values() for m in r["messages"]]
    print(len(originals), "original chats", len(own), "messages", len({norm(t) for t in own}), "different", Counter(r["split"] for r in originals.values()), Counter(r["verdict"] for r in originals.values()))
    if extras:
        print(len(copies), "extra copies", dict(Counter(r["variant"].split(":")[0] for r in copies)), "| long chats left out without a usable summary:", len(waiting),
              dict(Counter(e for _, e in waiting)))
    print("rows without a reason yet:", sum(r["reason"] is None for r in originals.values()), "of", len(originals), "original,", sum(r["reason"] is None for r in copies), "of", len(copies), "copies")


if __name__ == "__main__":
    args = sys.argv[1:]
    long_run = LONG_RUN
    if "--long-run" in args:
        at = args.index("--long-run")
        long_run = Path(args[at + 1])
        del args[at:at + 2]
    extras = "--extras" in args
    args = [a for a in args if a != "--extras"]
    main(Path(args[0]), args[1:], extras, long_run)
