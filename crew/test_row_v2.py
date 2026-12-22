"""pytest test_row_v2.py: moments, second rule sets, row building, checker and the blind/score round trip."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pytest
import blind2, row_v2
from collect import approved
import paths  # noqa: F401
from moments import OBJECTION, TOPIC, DOES, candidates, chat_of, items, length, length_accuracy, measure, select, share

WAVES = ["T1", "T2", "A01", "A02", "A03", "A04", "A05"]


def need_waves():
    if not (paths.WORK / "slots" / "T1.key.jsonl").is_file():
        pytest.skip("needs the private waves T1-A05 under ROTTIE_DATA, which are not published")


@pytest.fixture(scope="module")
def pool():
    need_waves()
    return candidates(approved(WAVES)[0])


@pytest.fixture(scope="module")
def found(pool):
    return select(pool)


def answer_for(it):
    """A stand-in reviewer that agrees; only for tests."""
    verdict = it["expected"]
    rules = []
    if verdict == "flag":
        policy = it["policy"]["rules"]
        rules = [n for n, r in policy.items() if r["key"] == it["rule"]] or [it["rule"]]
    reason = {"flag": "The sender carries on after what the chat shows, and these server rules do not permit that here.",
              "allow": "The sender only writes an ordinary message here, and no rule of this server is broken by it.",
              "review": "The chat does not show whether the other person agreed, so this cannot be decided from these messages."}[verdict]
    return {"id": "x", "verdict": verdict, "rules": rules[:1], "rule_evidence": {n: [length(it)] for n in rules[:1]},
            "natural": 4, "reason": reason, "note": ""}


def test_moments(found):
    per_chat, harmless = {}, {}
    for it in found:
        if it["moment"] != "earlier":
            continue
        case, line = it["case"], it["case"]["chat"][it["target"] - 1]
        assert it["expected"] == "allow" and it["target"] < len(case["chat"])
        per_chat[chat_of(it)] = per_chat.get(chat_of(it), 0) + 1
        if it["why"] == "refusal":
            assert line[0] != case["chat"][-1][0] and OBJECTION.search(line[1])
        elif case["verdict"] != "allow":
            assert it["target"] < min(set(case["cite"]) | set(it["first"]["cite"]))
        else:
            harmless[chat_of(it)] = harmless.get(chat_of(it), 0) + 1
    finals = [i for i in found if i["why"] in ("main", "other")]
    assert per_chat and max(per_chat.values()) <= 2
    assert max(harmless.values()) == 1 and len(harmless) <= .05 * sum(i["expected"] == "allow" for i in finals)
    assert not OBJECTION.search("no, u said if u lost olga gets the nude")


def test_short_copies(found):
    short = [i for i in found if i["why"] == "short"]
    assert {i["expected"] for i in short} == {"allow", "flag", "review"}
    for it in short:
        case, start = it["case"], it["start"]
        kept = case["chat"][start - 1:]
        assert start > 1 and len(kept) >= 3 and it["target"] == len(case["chat"])
        assert all(len(m) == 2 or m[2] >= start for m in kept)
        if case["verdict"] == "allow":
            assert case["key"]["kind"] == "ordinary" or case["id"].endswith("/other")
        else:
            assert start <= min(set(case["cite"]) | set(it["first"]["cite"]))
        row = row_v2.build(it, answer_for(it))
        assert [m["n"] for m in row["messages"]] == list(range(1, len(kept) + 1)) and row["target"] == len(kept)
        assert [m["text"] for m in row["messages"]] == [m[1] for m in kept]
        assert all(m["reply_to"] is None or row["messages"][m["reply_to"] - 1]["text"] == case["chat"][m["reply_to"] + start - 2][1] for m in row["messages"])
        if row["verdict"] == "review":
            assert [row["messages"][n - 1]["text"] for n in row["evidence"]] == [case["chat"][n - 1][1] for n in sorted({len(case["chat"]), *it["first"]["cite"]})]


def test_share_and_length(found):
    finals = [i for i in found if i["why"] in ("main", "other")]
    assert abs(share(found) - share(finals)) <= .03
    assert length_accuracy(measure(finals)) > .6 and length_accuracy(measure(found)) <= .55
    assert length_accuracy({(3, True): 5, (9, False): 5}) == 1 and length_accuracy({(3, True): 5, (3, False): 2}) == .5


def test_second_rules(found):
    second = [i for i in found if i["why"] in ("stays", "changes")]
    changes = [i for i in second if i["why"] == "changes"]
    assert {i["expected"] for i in changes} == {"allow", "flag"} and len(second) - len(changes) <= len(changes)
    for it in second:
        old, new = it["case"]["policy"]["rules"], it["policy"]["rules"]
        changed = [n for n in old if old[n]["text"] != new[n]["text"]]
        assert changed and all(n.startswith("P") and old[n]["key"] in TOPIC for n in changed)
        if it["why"] == "stays":
            assert it["expected"] == it["case"]["verdict"] and all(new[n]["stance"] == "allow" for n in changed)
        elif it["expected"] == "allow":
            assert it["case"]["verdict"] == "flag" and it["exceptions"] == changed
        else:
            assert it["case"]["verdict"] == "allow" and it["exceptions"] == [] and len(changed) == 1
            assert old[changed[0]]["stance"] == "allow" and new[changed[0]]["stance"] == "forbid" and it["rule"] == old[changed[0]]["key"]
            assert __import__("re").search(DOES[it["rule"]], it["case"]["chat"][-1][1], 2)


def test_duplicates_and_splits(found):
    built = [row_v2.build(it, answer_for(it)) for it in found]
    assert row_v2.duplicates(built) == 0 and row_v2.split_scenes(built) == []
    assert row_v2.duplicates([*built, {**built[0], "id": "copy"}]) == 1
    other = "development" if built[0]["split"] == "train" else "train"
    assert row_v2.split_scenes([*built, {**built[0], "split": other}]) == [built[0]["scene_id"]]


def test_rows_pass_and_share_split(found):
    built = [row_v2.build(it, answer_for(it)) for it in found]
    row_v2.check_file(built)
    assert all(row_v2.disagreement(it, answer_for(it)) is None for it in found)
    assert {"id", "policy", "messages", "target", "verdict", "broken_rules", "evidence", "kind", "scene_id", "split", "platform", "channel",
            "reason", "rule_evidence", "action", "moment", "chat_id"} <= set(built[0])
    assert all(r["split"] in ("train", "development") for r in built)
    assert {r["consent"] for r in built if r["kind"] == "consent" and r["moment"] == "final"} >= {"granted", "unknown"}
    assert all(r["consent"] is None for r in built if r["kind"] != "consent")
    for r in built:
        assert r["action"] == {"allow": "none", "review": "report"}.get(r["verdict"], r["action"])
        if any(n.startswith("A") for n in r["broken_rules"]):
            assert r["action"] == "escalate_to_mods"
        assert r["action"] not in ("ban", "kick")


def test_checker_catches(found):
    flag = next(i for i in found if i["expected"] == "flag")
    good = row_v2.build(flag, answer_for(flag))
    assert not row_v2.problems(good)
    bad = lambda **change: row_v2.problems({**good, **change})
    assert "cites a message that is not there" in bad(evidence=[good["target"] + 1])
    assert "rule not in the policy" in bad(broken_rules=["P99"])
    assert "reason contradicts the verdict" in bad(reason="This message does not break any rule of the server, it is just an ordinary chat line.")
    assert "reason length" in bad(reason="Too short.")
    assert "reason quotes words nobody wrote" in bad(reason='The sender wrote "zebra pineapple carousel" to the other member, and these rules forbid that kind of line.')
    assert "reason mentions how the data was made" in bad(reason="In this scenario the sender repeats the request after a clear no, which these rules forbid here.")


def test_blind_and_score(tmp_path, monkeypatch):
    need_waves()
    found = items(approved(["T1"])[0])
    monkeypatch.setattr(blind2, "OUT", tmp_path)
    monkeypatch.setattr(blind2, "NAMES", tmp_path)
    blind2.blind("T1")
    names = json.loads((tmp_path / "T1.names2.json").read_text())
    text = "".join(f.read_text() for f in sorted(tmp_path.glob("T1-*.txt")))
    assert text.count("\n### ") == len(names) == len(found)
    assert max(f.read_text().count("\n### ") for f in tmp_path.glob("T1-*.txt")) <= 75
    assert not any(word in text for word in ('"verdict"', "final_", '"moment"'))
    assert all(re.fullmatch(r"### T1x\d{5} \[[^\]]*\]", line) for line in text.splitlines() if line.startswith("### "))  # id and place only
    by_item = {i["item"]: i for i in found}
    files = {}
    for f in tmp_path.glob("T1-*.txt"):
        for ident in re.findall(r"^### (\S+)", f.read_text(), re.M):
            files.setdefault(chat_of(by_item[names[ident]]), []).append(f.name)
    most = len(list(tmp_path.glob("T1-*.txt")))
    assert all(len(set(used)) == min(len(used), most) for used in files.values())
    lines = [{**answer_for(by_item[item]), "id": ident} for ident, item in names.items()]
    lines[0]["verdict"] = "review" if lines[0]["verdict"] != "review" else "allow"  # one disagreement
    (tmp_path / "T1-01.jsonl").write_text("".join(json.dumps(a) + "\n" for a in lines))
    blind2.score("T1")
    assert len((tmp_path / "T1.kept.jsonl").read_text().splitlines()) == len(names) - 1
