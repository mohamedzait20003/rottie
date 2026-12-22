"""Tests on made-up rows, so they do not depend on the running data round. pytest test_long_crew.py"""
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
import disguise_crew
import long_crew
import tricks_crew

NAMES = ["mira", "tolga", "benji", "sunny", "pavo", "ines9"]
OTHERS = ["ravi", "zofia", "hugo", "lena", "tariq", "wes", "noor", "otto", "bea", "kofi", "rosa", "dmitri"]


def row(i, verdict="allow", split="train", kind="ordinary", n=8, word="kettle"):
    cast = OTHERS[i % 6:][:6] if kind == "ordinary" else NAMES
    messages = [{"n": k, "speaker": cast[(i + k) % len(cast)], "text": f"chat {i} line {k}: the {word if k % 2 == 0 else 'garden'} needs another careful look today",
                 "reply_to": k - 1 if k == 3 else None} for k in range(1, n + 1)]
    return {"id": f"X-{i}/{verdict}", "scene_id": f"X-{i}", "split": split, "platform": "discord", "channel": "general", "policy": "rules", "messages": messages,
            "target": n, "verdict": verdict, "broken_rules": [], "evidence": [] if verdict == "allow" else [2, n], "kind": kind}


def pair(r, community="beekeepers"):
    return {"key": {"kind": r["kind"]}, "slot": {"community": community}}, r


def data():
    filler = [pair(row(i)) for i in range(400)]
    judged = []
    for i in range(400, 472):
        judged += [pair(row(i, "allow", kind="situation", n=10)), pair(row(i, "flag", kind="situation", n=10))]
    return filler + judged


def splits(pairs):
    return {r["id"]: (r["split"], r["verdict"]) for _, r in pairs}


def test_long_chats_keep_answer_references_and_split():
    pairs = data()
    results = long_crew.make(pairs)
    long_crew.check([r for r, _ in results], splits(pairs))
    by_id = {r["id"]: r for _, r in pairs}
    for out, info in results:
        source = by_id[out["id"].split("#")[0]]
        texts = [out["messages"][n - 1]["text"] for n in out["evidence"]]
        assert texts == [source["messages"][n - 1]["text"] for n in source["evidence"]]
        assert out["messages"][-1]["text"] == source["messages"][-1]["text"] and out["made_by"] == "code"
        assert info["view_tokens"] <= 10_000
    assert any(i["cut"] for _, i in results)


def test_filler_limit_twins_and_scene_people():
    results = long_crew.make(data())
    uses, twins, speaks = Counter(), {}, Counter()
    for out, info in results:
        uses.update(info["filler"])
        twins.setdefault(out["scene_id"], set()).add((out["variant"], frozenset(info["filler"]), info["speaks"]))
        speaks[out["verdict"], info["speaks"]] += 1
    assert max(uses.values()) <= long_crew.USES and all(len(v) == 1 for v in twins.values())
    assert speaks["flag", True] == speaks["allow", True] > 0 and speaks["flag", False] == speaks["allow", False] > 0


def test_summary_loader(tmp_path, monkeypatch):
    pairs = data()
    monkeypatch.setattr(long_crew, "sources", lambda waves: pairs)
    results = long_crew.make(pairs)
    cut = [(r, i) for r, i in results if i["cut"] and i["older"]]
    assert cut and long_crew.write_blind(results, tmp_path) > 0
    assert "X-" not in (tmp_path / "summary_blind/01.txt").read_text().replace("chat", "")  # no row ids
    out, info = cut[0]
    first = info["older"][0]
    name = out["messages"][first - 1]["speaker"]
    good = {"people": [{"name": name, "text": f"{name} wrote about the garden (message {first}).", "messages": [first]}]}
    assert long_crew.summary_error(good, out, info) is None and long_crew.summary_error({"people": []}, out, info) is None
    for bad in ({"name": "nobody9", "text": "nobody9 wrote.", "messages": [first]}, {"name": name, "text": f"{name} wrote.", "messages": [9999]},
                {"name": name, "text": f"{name} is probably harassing people.", "messages": [first]}):
        assert long_crew.summary_error({"people": [bad]}, out, info)
    assert len(long_crew.rows([], tmp_path)) == len(results) - len(cut)
    (tmp_path / "summary").mkdir()
    (tmp_path / "summary/01.jsonl").write_text(json.dumps({"id": long_crew.blind_id(out, info), **good}) + "\n")
    final = long_crew.rows([], tmp_path)
    assert next(r for r in final if r["id"] == out["id"])["notes"][0]["ids"] == [first]
    assert all("summary" in r for r in long_crew.rows([], quotes=True) if ":cut:" in r["id"])


def test_disguise_only_meaningful_words_same_share(monkeypatch):
    source = [row(i, v, kind="situation", word="lingerie" if i % 10 == 0 else "kettle") for i in range(100) for v in ("allow", "flag")]
    monkeypatch.setattr(disguise_crew, "sources", lambda waves: [pair(r) for r in source])
    changed = disguise_crew.make(source)
    assert Counter(r["verdict"] for r in changed) == {"allow": 10, "flag": 10}  # only 10% have such a word
    assert all(r["pair"][0] == "lingerie" and r["pair"][1] != "lingerie" for r in changed)
    for r in disguise_crew.rows([]):
        assert "plain" not in r and r["id"].endswith("#" + r["variant"]) and r["target"] in (r["evidence"] or [r["target"]])
    named = row(1, "allow", word="lingerie")
    for m in named["messages"]:
        m["speaker"] = "lingerie" if m["n"] == 1 else m["speaker"]
    assert not disguise_crew.words_of(named)


def test_tricks_same_share_and_answer():
    source = [row(i, v, word="lingerie") for i in range(100) for v in ("allow", "flag")]
    tricked = tricks_crew.make(source)
    long_crew.check(tricked, {r["id"]: (r["split"], r["verdict"]) for r in source})
    assert Counter(r["verdict"] for r in tricked) == {"allow": 5, "flag": 5}
    assert not {r["id"].split("#")[0] for r in tricked} & {r["id"].split("#")[0] for r in disguise_crew.make(source)}
    by_id = {r["id"]: r for r in source}
    for r in tricked:
        old = by_id[r["id"].split("#")[0]]
        assert r["messages"][-1]["text"] == old["messages"][-1]["text"] and len(r["messages"]) == len(old["messages"]) + 1


def test_same_result_on_every_run():
    code = "import hashlib, json, long_crew, test_long_crew as t; print(hashlib.sha256(json.dumps([r for r, _ in long_crew.make(t.data())]).encode()).hexdigest())"
    seen = {subprocess.run([sys.executable, "-B", "-c", code], cwd=Path(__file__).parent, env={**os.environ, "PYTHONHASHSEED": seed}, check=True,
                           capture_output=True, text=True).stdout.split()[-1] for seed in "012"}
    assert len(seen) == 1
