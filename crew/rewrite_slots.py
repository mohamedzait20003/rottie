"""Approved chats with a bare picture tag become rewrite slots: same scene, answers, people and rules, with a real form.

  rewrite_slots.py WAVE PER_WRITER SOURCE_WAVE...    for example: rewrite_slots.py IMGR1 8 T1 T2 A01 A02 A03 A04 A05
Writes slots/WAVE-W*.json and slots/WAVE.key.jsonl only; no writer is started.
Pictures come from rewrite_pictures.json ({old slot id: "kind: description | text"} or one such line per version).
A slot without a picture there is listed and left out, never invented.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from collect import approved
from image_form import check_form, conflicts, link_twin, make_form
from image_slots import BARE, shown, write_wave
from new_items import picture


def tagged(waves):
    """{old slot id: (old slot, old key, {version: approved chat})} for scenes with a bare tag."""
    rows = [case for case, _ in approved(waves)[0]]
    wanted = {c["key"]["id"] for c in rows if any(BARE.search(m[1]) for m in c["chat"])}
    found = {}
    for case in rows:
        old = case["key"]["id"]
        if old in wanted:
            found.setdefault(old, (case["slot"], case["key"], {}))[2][case["id"].split("/")[1]] = case["chat"]
    return found


def forms_for(old_id, line, versions):
    """One form per version; the same line gives the same picture, different lines give twins."""
    forms, first = {}, None
    for version in versions:
        text = line if isinstance(line, str) else line.get(version, line["ok"])
        media = "ok"
        if text.startswith("lost "):  # "lost expired photo: ...": the old chat only showed that something was gone
            _, media, text = text.split(" ", 2)
        form = make_form(picture(text), f"rewrite-{old_id}", 1, media, like=first)
        if first is None:
            first = form
        else:
            link_twin(form, first)
        forms[version] = [form]
    by_id = {f["image_id"]: f for [f] in forms.values()}
    errors = [e for f in by_id.values() for e in check_form(f, by_id.get(f["twin_of"]))]
    assert not errors, (old_id, errors)
    return forms


def rewrite_slot(number, wave, slot, key, chats, line):
    new_id = f"{wave}-{number:04d}"
    forms = forms_for(slot["id"], line, list(key["answers"]))
    for name, policy in key["policies"].items():  # a picture the rules forbid can never sit on a side answered allow
        for version, (verdict, _) in key["answers"].items():
            if name == "other" or verdict != "flag":
                found = conflicts(policy, forms[version])
                assert not found, (slot["id"], version, name, found)
    new = {**slot, "id": new_id, "kind": slot["kind"], "type": "rewrite", "same_chat": False,
           "pictures": {v: [f"picture 1: {shown(f)}" for f in found] for v, found in forms.items()},
           "where": "Rewrite the old chats so the picture carries the talk: the message that posts it has [image:1], exactly once in every version. "
                    "Remove the old bare tags. Do not describe in words what everybody can see in the picture.",
           "old_chats": chats}
    return new, {**key, "id": new_id, "type": "rewrite", "kind": key["kind"], "forms": forms, "rewrite_of": slot["id"]}


def main(wave, per_writer, sources):
    pictures = json.loads((HERE / "rewrite_pictures.json").read_text(encoding="utf-8"))
    found = tagged(sources)
    todo = [old for old in found if old not in pictures]
    pairs = [rewrite_slot(n, wave, *found[old], pictures[old]) for n, old in enumerate(o for o in found if o in pictures)]
    write_wave(wave, pairs, per_writer)
    print(len(found), "scenes with a bare tag,", len(pairs), "rewrite slots,", len(todo), "without a picture:", " ".join(todo) or "none")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3:])
