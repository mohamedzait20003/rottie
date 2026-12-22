"""Tests of the spellings and of the shares, on made-up rows. pytest test_spellings.py"""
import sys
import unicodedata
from collections import Counter
from random import Random

sys.dont_write_bytecode = True
import disguise_crew
import long_crew
import spellings
from disguise_crew import ALL_METHODS, BY_NAME, DEVELOPMENT_ONLY, METHODS

WORDS = ("nudes", "sexting", "pics", "porn", "naked", "horny", "lingerie", "video")


def row(i, verdict="allow", split="train", text=None):
    word = WORDS[i % len(WORDS)]
    speakers = ("ravi", "zofia", "hugo")
    messages = [{"n": k, "speaker": speakers[k % 3], "text": text or f"line {k} of {i}: about the {word} we saw, more {word} later",
                 "reply_to": k - 1 if k in (3, 5) else None} for k in range(1, 7)]
    return {"id": f"S-{i}/{verdict}", "scene_id": f"S-{i}", "split": split, "platform": "discord", "channel": "general", "policy": "rules",
            "messages": messages, "target": 6, "verdict": verdict, "broken_rules": [], "evidence": [] if verdict == "allow" else [2, 5, 6]}


def source():
    return [row(i, v, s) for i in range(600) for v, s in (("allow", "train"), ("flag", "train"), ("review", "train"))] + \
           [row(i, v, "development") for i in range(600, 800) for v in ("allow", "flag")]


def test_every_way_changes_a_word():
    for name, method in ALL_METHODS.items():
        results = [method(word, Random(n)) for word in WORDS for n in range(5)]
        assert any(r and r not in WORDS for r in results), name
    assert spellings.stand_in("tractor", Random(1)) is None and spellings.sound_alike("harvest", Random(1)) is None
    assert unicodedata.normalize("NFKC", spellings.METHODS["bold letters"]("Nudes", Random(1))) == "Nudes"


def test_shares_of_answers_and_ways():
    rows = source()
    changed = disguise_crew.make(rows)
    long_crew.check([disguise_crew.final(r) for r in changed], {r["id"]: (r["split"], r["verdict"]) for r in rows})
    count = Counter((r["split"], r["verdict"]) for r in changed)
    assert count["train", "allow"] == count["train", "flag"] == count["train", "review"] == 120
    assert count["development", "allow"] == count["development", "flag"] == 40
    ways = Counter((BY_NAME[r["variant"]], r["verdict"]) for r in changed if r["split"] == "train")
    assert all(abs(ways[m, "allow"] - ways[m, "flag"]) <= 1 for m in METHODS)
    assert not {BY_NAME[r["variant"]] for r in changed if r["split"] == "train"} & set(DEVELOPMENT_ONLY)
    assert set(DEVELOPMENT_ONLY) <= {BY_NAME[r["variant"]] for r in changed if r["split"] == "development"}
    by_id = {r["id"].split("#")[0]: r["variant"] for r in changed}
    assert abs(long_crew.marker_shortcut((r["scene_id"], r["verdict"], by_id.get(r["id"], "none")) for r in rows if r["verdict"] != "review") - .5) < .05
    assert any(r["words"] > 1 for r in changed)


def test_split_keeps_numbers():
    for method in spellings.SPLIT:
        for i in range(80):
            old = row(i * len(WORDS), "flag")
            new = disguise_crew.disguise(old, method)
            if not new:
                continue
            assert [m["n"] for m in new["messages"]] == list(range(1, 8)) and new["target"] == 7
            text = {m["n"]: m["text"] for m in old["messages"]}
            halves = [m for m in new["messages"] if m["text"] not in text.values()]
            assert len(halves) == 2 and halves[0]["speaker"] == halves[1]["speaker"]
            assert {m["n"] for m in halves} <= set(new["evidence"]) or not {m["n"] for m in halves} & set(new["evidence"])
            moved = {m["n"]: m["n"] + (m["n"] >= halves[0]["n"]) for m in old["messages"]}
            assert set(moved[n] for n in old["evidence"]) <= set(new["evidence"])
            for m in new["messages"]:
                assert m["reply_to"] is None or m["reply_to"] < m["n"]
            kept = {m["text"]: m for m in new["messages"]}
            for m in old["messages"]:
                if m["text"] in kept and m["reply_to"]:
                    assert new["messages"][kept[m["text"]]["reply_to"] - 1]["speaker"] == old["messages"][m["reply_to"] - 1]["speaker"]


def test_names_tags_links_and_mentions_stay():
    text = "@nudes [sticker: nudes] :nudes: nudes.example/nudes then nudes"
    for method in METHODS:
        new = disguise_crew.disguise(row(0, text=text), method, 3)
        if new:
            assert all(m["text"].startswith(text[:text.index(" then")]) or m["text"] in text or method in spellings.SPLIT for m in new["messages"])
