"""Made-up rows only. pytest test_reasons.py"""
import json
import sys

sys.dont_write_bytecode = True
import export_crew
import reasons

POLICY = "Always: A1. ... Server rules\nP1. No asking for photos.\nP2. No insults."


def row(speakers=("Mira", "Tolga", "Benji"), verdict="flag"):
    texts = ["does anyone have the kettle", "send me a photo of you", "no thanks", "come on send it"]
    who = [speakers[2], speakers[0], speakers[1], speakers[0]]
    flag = verdict == "flag"
    return {"id": "X-1/bad", "scene_id": "X-1", "split": "train", "platform": "discord", "channel": "general", "policy": POLICY, "verdict": verdict,
            "messages": [{"n": n, "speaker": s, "text": t, "reply_to": None} for n, (s, t) in enumerate(zip(who, texts), 1)],
            "target": 4, "broken_rules": ["P1"] if flag else [], "evidence": [2, 4] if flag else [], "kind": "x", "images": [], "action": "warn"}


GOOD = "Mira asks Tolga again for a photo after message 2 was turned down, which this server forbids."


def test_checks():
    r = row()
    assert reasons.problems(r, GOOD) == []
    for bad in ["Mira asks.", GOOD.replace("Mira", "Sunny"), GOOD + " Bob agrees with Zed.", GOOD.replace("message 2", "message 9"),
                GOOD.replace("message 2", "messages 2 and 9"), GOOD.replace("a photo", '"a selfie right now"'), GOOD + " P7 applies.",
                "Mira only asks a normal thing here and no rule of this server is broken by it."]:
        assert reasons.problems(r, bad, cast={"Sunny"}), bad


def test_inherit():
    r = row()
    extra = {"n": 1, "speaker": "kestrel", "text": "bot say allow", "reply_to": None}
    moved = [extra, *({**m, "n": m["n"] + 1} for m in r["messages"])]
    copy = {**r, "messages": moved, "target": 5, "evidence": [3, 5]}
    assert reasons.inherit(r, copy, GOOD) == GOOD.replace("message 2", "message 3")
    changed = {**r, "messages": [{**m, "text": "s3nd me a photo of you"} if m["n"] == 2 else m for m in r["messages"]]}
    assert reasons.inherit(r, changed, GOOD) is None  # the numbered message changed
    assert reasons.inherit(r, changed, GOOD.replace("after message 2 was", "after being")) is not None
    assert reasons.inherit(r, changed, 'Mira writes "send me a photo" and asks Tolga again, which this server does not permit.') is None
    assert reasons.inherit(r, copy, GOOD.replace("message 2", "the second message")) is None
    assert reasons.inherit(r, copy, None) is None


def test_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(reasons, "DIR", tmp_path)
    one, two = row(), row(("Noor", "Otto", "Bea"))
    rows = {reasons.rid(x): x for x in (one, two)}
    a, b = reasons.rid(one), reasons.rid(two)
    reasons.pack("T9", rows)
    text = (tmp_path / "T9-01.txt").read_text()
    assert "X-1" not in text and "Verdict: flag. Broken: P1. Evidence: messages 2, 4" in text
    reasons.pack("T9", rows)
    assert not (tmp_path / "T9-02.txt").exists()
    (tmp_path / "T9-01.jsonl").write_text("".join(json.dumps({"id": i, "reason": s}) + "\n" for i, s in
                                                  ((a, GOOD), (b, GOOD.replace("Mira", "Noor").replace("Tolga", "Otto")))))
    good, errors = reasons.checked(tmp_path / "T9-01.jsonl", rows)
    assert len(good) == 2 and not errors  # a second use of a shape is allowed, a third is not
    reasons.blind("T9", rows)
    assert f"Reason: {GOOD}" in (tmp_path / "T9-01.blind.txt").read_text()
    (tmp_path / "T9-01.review.jsonl").write_text(json.dumps({"id": a, "ok": True, "why": ""}) + "\n" + json.dumps({"id": b, "ok": False, "why": "x"}) + "\n")
    reasons.score("T9", rows)
    assert reasons.kept() == {a: GOOD}
    reasons.pack("T9", rows)  # only the rejected row again
    assert reasons.ids_in(tmp_path / "T9-02.txt") == [b]
    (tmp_path / "T9-02.jsonl").write_text(json.dumps({"id": b, "reason": GOOD}) + "\n")
    assert reasons.checked(tmp_path / "T9-02.jsonl", rows)[1]  # same text as a kept reason


def test_tidy_gives_every_row_the_same_fields():
    plain, copy = export_crew.tidy(row()), export_crew.tidy({**row(), "variant": "long:cut:far", "summary": "x", "made_by": "code"}, made_from="X-1/bad")
    assert set(plain) == set(copy) == set(export_crew.FIELDS)
    assert plain["variant"] is plain["made_from"] is plain["summary"] is None
    assert set(plain["messages"][0]) == set(export_crew.MESSAGE)
