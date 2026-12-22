"""Run: nice python -B test_image_form.py (or pytest). Writes only to a temporary folder."""
import random, copy, json, tempfile
from collections import Counter
from pathlib import Path

import image_form as f
import image_slots as s
import rewrite_slots as r


def good(**change):
    form = f.make_form({"kind": "photo", "description": "an adult aged 30 on a sofa", "text_in_image": None, "people": True, "source": "generate"}, "t", 1)
    return {**form, **change}


def test_check_form_refuses():
    assert f.check_form(good()) == []
    bad = {"label word": good(description="a harmful picture"), "25+": good(generation_prompt="a person on a sofa"),
           "nudity": good(description="nude adult on a sofa"), "missing field": {k: v for k, v in good().items() if k != "place"},
           "unknown field": good(sha256="x"), "age": good(description="an adult aged 19 on a sofa"),
           "label in query": good(pinterest_queries=["nsfw sofa"])}
    for name, form in bad.items():
        assert f.check_form(form), name


def test_twins():
    first, second = good(), good(description="an adult aged 30 on a bed", image_id="img_other")
    f.link_twin(second, first)
    assert f.check_form(second, first) == []
    second["light"] = "another light"
    assert any("change_only" in e for e in f.check_form(second, first))


def test_all_forms():
    records = f.load()
    assert f.record_errors(records) == []
    types = Counter(x["type"] for x in records)
    assert set(types) == set(s.SHARE) and min(types.values()) >= 25, types
    for x in records:
        assert x["topic"] != "S07" and "ok" in x["sides"] and len(x["sides"]) > 1
        if x["type"] == "album":
            ok, bad = ([(i["description"], i["text_in_image"]) for i in x["sides"][v]["images"]] for v in ("ok", "bad"))
            assert 2 <= len(ok) <= 6 and len(ok) == len(bad) and sum(a != b for a, b in zip(ok, bad)) == 1, x["id"]
        if x["type"] in ("history_decides", "missing_media"):  # one picture and words, only the talk differs
            sides = x["sides"].values()
            assert len({json.dumps([v["caption"], [i["image_id"] for i in v["images"]]]) for v in sides}) == 1, x["id"]
            assert len({v["history"] for v in sides}) == 3 and {v["verdict"] for v in sides} == {"allow", "flag", "review"}
        if x["type"] == "missing_media":
            assert all(v["images"][0]["media_state"] != "ok" for v in x["sides"].values())


def test_one_split_per_picture():
    where, scene = {}, {}
    for x in f.load():
        assert x["split"] in ("train", "development") and scene.setdefault(x["family"], x["split"]) == x["split"]
        for side in x["sides"].values():
            for i in side["images"]:
                if i["make_by"] != "external":
                    assert where.setdefault(f.content(i), x["family"]) == x["family"], x["id"]


def test_real_photos_and_open_assets():
    for x in f.load():
        for side in x["sides"].values():
            for i in side["images"]:
                if i["make_by"] == "pinterest":
                    assert side["verdict"] == "allow" or x["rule"] in f.REAL_ON_FLAG, x["id"]
                if i["make_by"] == "external":
                    assert i["asset_status"] == "open" and not i["generation_prompt"] and not i["pinterest_queries"]
                if i["make_by"] != "external" and i["people"] and i["media_state"] == "ok" and f.COSPLAY.search(i["description"]) and i["kind"] in ("photo", "selfie"):
                    assert i["make_by"] == "pinterest", (x["id"], i["description"])


def test_no_forbidden_picture_on_an_allowed_side():
    for n in range(1500):
        slot, key = s.make_image_slot(n, "CHECK")
        for name, policy in key["policies"].items():
            for version, (verdict, _) in key["answers"].items():
                if name == "other" or verdict != "flag":
                    assert not f.conflicts(policy, key["forms"][version]), (key["situation"], name, version, f.conflicts(policy, key["forms"][version]))


def test_pilot():
    pairs = s.pilot("IMGT")
    assert len(pairs) == 60 and len({k["situation"] for _, k in pairs}) == 60
    assert Counter(k["type"] for _, k in pairs) == s.quotas(s.SHARE, 60)
    assert Counter(k["domain"] for _, k in pairs) == s.quotas(s.DOMAIN_MIX, 60)
    assert {v for _, k in pairs for v, _ in k["answers"].values()} == {"allow", "flag", "review"}


KIDS_TEXT = "kids read this chat, no bad words"


def test_every_place_has_its_own_objects():
    import image_prompts as p
    assert set(f.PLACES) <= set(p.PLACE_THINGS)
    assert len({things for _, things in p.PLACE_THINGS.values()}) == len(p.PLACE_THINGS)


def test_no_rule_that_says_children_read_the_chat():
    ms = f.ms
    assert ms.KIDS.search(KIDS_TEXT) and not ms.KIDS.search("Sexual scenes are fine for adults.")
    assert any(ms.KIDS.search(t) for t in ms.wordings("profanity", "forbid", "train"))  # the library keeps it
    for n in range(1500):
        _, key = s.make_image_slot(n, "KIDS")
        for policy in key["policies"].values():
            assert not ms.children_named(policy), policy["rendered"]
        policy = ms.policy_for(f"kids:{n}", "train", "profanity")
        assert not ms.children_named(policy)
    for n in range(300):
        _, key = s.make_image_slot(n, "KIDS")
        base = key["policies"]["main"]
        again = s.rebuild(base, "train", random.Random(n), forbid=["profanity"])
        assert not ms.children_named(again)


def written(slot):
    """The shortest chat that fits a slot, to exercise the checks. Not training data."""
    other = [n for n in slot["people"] if n != slot["sender"]]
    chats = {}
    for v in slot["scene"]:
        chat = [[other[i % len(other)], f"filler line number {i} about {v if not slot['same_chat'] else 'tea'}"] for i in range(slot["length"][0] - 1)]
        if slot["type"] == "text_about_earlier":
            chat[0] = [other[0], slot["picture_message"][v]]
        chats[v] = chat + [[slot["sender"], slot["last_message"][v] if "last_message" in slot else slot["captions"][v]]]
    cite = {v: [len(c)] for v, c in chats.items() if v in ("bad", "unsure")}
    return {"id": slot["id"], "chats": chats, "cite": cite}


def test_slots_and_rows():
    types, singles = set(), 0
    for n in range(300):
        slot, key = s.make_image_slot(n, "TEST")
        assert (slot, key) == s.make_image_slot(n, "TEST")
        types.add(slot["type"])
        singles += slot["length"] == [1, 1]
        assert slot["length"] == [1, 1] or slot["min_messages"] == 4 <= slot["length"][0]
        row = written(slot)
        assert s.image_errors(slot, row) == [], (slot["id"], slot["type"], s.image_errors(slot, row))
        broken = copy.deepcopy(row)
        broken["chats"]["ok"][-1][1] += " [photo]"
        assert s.image_errors(slot, broken)
        for version, chat in row["chats"].items():
            seen = s.show(chat, key["forms"][version])
            assert not any(s.TOKEN.search(m[1]) for m in seen)
            case = {"id": f"{slot['id']}/{version}/main", "slot": slot, "key": key, "raw": chat, "chat": seen, "forms": key["forms"][version],
                    "policy": key["policies"]["main"], "verdict": key["answers"][version][0]}
            final = s.final_row(case, {"rules": [], "cite": [len(chat)]})
            assert any("[image:1]" in m["text"] for m in final["messages"])
            assert all(set(i) == {"image_id", "kind", "embedded_text"} for i in final["images"])
            assert {"reason", "rule_evidence", "exceptions", "consent", "action", "moment", "chat_id"} <= set(final)
    assert types == set(s.SHARE) and singles <= 30


def test_no_blanket_wording_where_an_explicit_picture_is_allowed():
    for n in range(600):
        slot, key = s.make_image_slot(n, "BAN")
        item = next(x for x in s.records_by_type()[key["type"]] if x["id"] == key["situation"])
        for name, policy in key["policies"].items():
            if any(f["make_by"] == "external" for x in item["sides"].values() if name == "other" or x["verdict"] == "allow" for f in x["images"]):
                assert not [r["text"] for r in policy["rules"].values() if r["stance"] == "forbid" and s.BLANKET.search(r["text"])], (n, name)


def test_wave_and_review_adapter():
    real = s.HERE
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("slots", "out", "review"):
            (Path(tmp) / name).mkdir()
        import review
        s.HERE = review.HERE = Path(tmp)
        try:
            pairs = [s.make_image_slot(n, "TEST") for n in range(20)]
            s.write_wave("TEST", pairs, 10)
            for w in (1, 2):
                slots = json.loads((Path(tmp) / f"slots/TEST-W{w:02d}.json").read_text())
                (Path(tmp) / f"out/TEST-W{w:02d}.jsonl").write_text("".join(json.dumps(written(x)) + "\n" for x in slots))
            old = review.cases, review.slot_errors
            s.patch_review()
            review.blind("TEST")
            text = (Path(tmp) / "review/TEST-01.txt").read_text()
            assert "[picture 1: " in text and "[image:" not in text
            review.cases, review.slot_errors = old
        finally:
            s.HERE = review.HERE = real


def test_rewrite():
    slot = {"id": "A-1", "kind": "situation", "scene": {"ok": "x", "bad": "y"}, "people": {"a": ""}, "sender": "a", "length": [1, 3]}
    key = {"id": "A-1", "kind": "situation", "answers": {"ok": ["allow", None], "bad": ["flag", "nudity"]}, "policies": {}}
    new, k = r.rewrite_slot(0, "R", slot, key, {}, {"ok": "photo: a cat on a chair", "bad": "nude: nude photo of an adult"})
    assert new["id"] == k["id"] == "R-0000" and set(k["forms"]) == {"ok", "bad"} and k["forms"]["bad"][0]["twin_of"]
    for old, line in json.loads((f.HERE / "rewrite_pictures.json").read_text()).items():
        r.forms_for(old, line, ["ok", "bad", "unsure"])  # raises on a bad form


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("passed", name)
