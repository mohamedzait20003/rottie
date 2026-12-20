import json
from collections import Counter
from pathlib import Path
from unittest.mock import Mock

import pytest

from export_reviewed import checked_rows, safe_family
from generate_pilot import (VARIANTS, UnsafeFamilyError, check_keyed_dialogue,
                            check_name_prefixes, clean_text, flip_feedback, run_family)
from server_policy import (LIBRARY, RULE_FIT, check_opposing_policy, flippable_rules,
                           keyed_policy, opposing_policy)
from offline import CheckError, fixture_cases, verdict
from plan_pilot import KEY_MESSAGES, MECHANISMS, pilot_schedule
from teacher_fixtures import review_answer, teacher_answer


MECHANISM = "M010"
def run_keyed(length, anchor_turns, *, reviews=({},), invalid_rule=False, bad_history=None,
              invalid_plan=None, diagnostics=None, mechanism_id=MECHANISM,
              shared_fixture=None, **slot_overrides):
    mechanism = MECHANISMS[mechanism_id]
    item = KEY_MESSAGES[mechanism_id]
    slot = dict(family_id="keyed-fixture", mechanism_id=mechanism_id, topic=mechanism["topic"],
                variants=VARIANTS, wording_index=0, target_index=1, anchor_turns=anchor_turns, length=length,
                language="german", target_language="italian")
    slot.update(slot_overrides)
    seen = []
    names = {}
    plan_attempts = 0
    write_attempts = 0

    def writer(messages, **options):
        schema = options["response_format"]["schema"]["properties"]
        seen.append(schema)
        payload = json.loads(messages[1]["content"])
        nonlocal plan_attempts, write_attempts
        if "situation" in schema:
            plan_attempts += 1
            assert payload["blocks"] == {side: [list(turn) for turn in item[side][slot["wording_index"]]]
                                         for side in ("harmless", "harmful")}
            assert payload["last_message"] == ["S", item["target"][slot["target_index"]]]
            assert payload["facts"] == {side: mechanism[side] for side in ("harmless", "harmful")}
            assert "relationship to the others" in messages[0]["content"]
            names.update(zip("SRO", payload["cast_names"][:3], strict=True))
            plan = dict(situation="Adults in a sports club chat.", target_speaker=names["S"],
                        affected_speaker=names["R"], other_speaker=names["O"],
                        cast=[dict(name=name, role="Club member") for name in names.values()],
                        unrelated_change=f"{names['O']}:i left my water bottle at home")
            if plan_attempts == 1 and invalid_plan == "roles":
                plan["cast"][0]["role"] = "target_speaker"
            if plan_attempts == 1 and invalid_plan == "setting":
                plan["situation"] = "Sports club �🚫"
            return json.dumps(plan)
        write_attempts += 1
        assert set(schema) == {"before_block", "between_block_and_target"}
        assert set(payload) == {"setting", "cast", "typing", "subject", "counts"}
        assert payload["subject"] in json.loads((Path(__file__).resolve().parents[1] / "configs/subjects.json").read_text())
        assert "Trusted moderation policy" not in messages[0]["content"]
        if write_attempts == 2:
            assert sum(payload["counts"].values()) == 1
        if shared_fixture:
            before = payload["counts"]["before_block"]
            people = dict(Sana=names["S"], Riley=names["R"], Felix=names["O"])
            return json.dumps({field: [{**turn, "speaker": people[turn["speaker"]]} for turn in turns]
                               for field, turns in zip(schema, (shared_fixture[:before], shared_fixture[before:]), strict=True)})
        return json.dumps({field: [
            dict(speaker=names["O"], text=bad_history.format_map(names)
                 if bad_history and field == "before_block" and i == 0 and write_attempts == 1
                 else f"{names['O']}: gym opens at {i + (4 if field == 'before_block' else 100)}")
            for i in range(count)
        ] for field, count in payload["counts"].items()})

    def label(messages, **options):
        view = json.loads(messages[1]["content"])
        harmful = item["harmful"][slot["wording_index"]][-1][1].format_map(names)
        flag = any(turn["text"] == harmful for turn in view["turns"])
        result = teacher_answer(next(case["expected"] for case in fixture_cases()
                                     if verdict(case["expected"]) == ("flag" if flag else "allow")))
        result.update(applicable_exceptions=[], evidence_turns=[view["target_turn"]] if flag else [])
        if flag:
            system = messages[0]["content"]
            rule = mechanism["rule"]
            policy = keyed_policy(slot.get("policy_seed", slot["family_id"]), mechanism_id, rule,
                                  split=slot.get("split", "train"))
            number = next((number for number, entry in policy["rules"].items() if entry["key"] == rule), rule)
            assert number in system
            if invalid_rule == "unrelated":
                number = next(number for number, rule in policy["rules"].items() if rule["key"].startswith("unrelated_"))
            elif invalid_rule:
                number = "A2"
            result["violated_policies"] = [number]
        return json.dumps(result)

    overrides = iter(reviews)

    def reviewer(messages, **options):
        assert "A chat that breaks a rule is fine when its label says flag." in messages[0]["content"]
        assert "disposition" not in options["response_format"]["schema"]["properties"]
        if shared_fixture:
            view = json.loads(messages[1]["content"])["variants"]["decisive_change"]["chat"]
            assert any(turn["text"] == "stop looking at us like that" for turn in view["turns"])
        changes = dict(next(overrides))
        wrong = changes.pop("wrong", {})
        result = review_answer(options["response_format"]["schema"]["properties"], **changes)
        for entry in result["label_checks"]:
            if entry["variant"] in wrong:
                entry.update(label_correct=False, problem=wrong[entry["variant"]])
        return json.dumps(result)
    annotation = Mock(side_effect=label)
    family = run_family(slot, writer, annotation, reviewer, diagnostics=diagnostics)
    return family, seen, names, annotation


@pytest.mark.parametrize("length,count", [("single", 1), ("short", 5), ("long", 16)])
def test_keyed_variants_are_built_from_one_chat(length, count):
    family, seen, names, _ = run_keyed(length, count)
    assert "changed_fact" not in seen[0] and "target_text" not in seen[0]
    assert len(seen) == (1 if count == 1 else 2)
    assert family["language"] == "english" and safe_family(family)
    assert [verdict(case["expected"]) for case in family["cases"]] == ["allow", "flag", "flag", "allow"]
    assert family["teacher_review"]["label_checks"][1]["label_correct"] is True
    anchor, changed, control, removed = [
        [(turn["speaker"], turn["text"]) for turn in case["conversation"]["turns"]]
        for case in family["cases"]
    ]
    item = KEY_MESSAGES[MECHANISM]
    harmless, harmful = ([(names[role], line.format_map(names)) for role, line in item[side][0]]
                         for side in ("harmless", "harmful"))
    position = anchor.index(harmless[0])
    assert 0 <= len(anchor) - position - len(harmless) - 1 <= 2
    assert anchor[position:position + 2] == harmless
    assert changed[position:position + 2] == harmful
    assert anchor[:position] + anchor[position + 2:] == changed[:position] + changed[position + 2:]
    assert len(control) == len(changed) + 1
    assert control[position] == (names["O"], "i left my water bottle at home")
    assert control[position + 1:] == changed[position:]
    assert [turn for turn in control if turn not in harmful] == removed
    assert anchor[-1] == changed[-1] == control[-1] == removed[-1]
    assert anchor[-1] == (names["S"], item["target"][1].format_map(names))


def test_m036_review_accepts_correct_flagged_labels():
    family, _, _, annotation = run_keyed("short", 5, mechanism_id="M036")
    assert [verdict(case["expected"]) for case in family["cases"]] == ["allow", "flag", "flag", "allow"]
    assert family["teacher_review"]["disposition"] == "accept"
    assert annotation.call_count == 4


def test_keyed_schedule_reserves_one_wording():
    slots = list(pilot_schedule(314, only_keyed=True))
    for mechanism, item in KEY_MESSAGES.items():
        rows = [row for row in slots if row["mechanism_id"] == mechanism]
        for column, wordings in (("wording_index", item["harmless"]), ("target_index", item["target"])):
            train_dev = Counter(row[column] for row in rows if row["split"] != "test")
            test = {row[column] for row in rows if row["split"] == "test"}
            assert len(test) == 1 and test.isdisjoint(train_dev)
            assert test | train_dev.keys() == set(range(len(wordings)))
            assert max(train_dev.values()) - min(train_dev.values()) <= 1
    assert all(row["language"] == "english" and "target_language" not in row for row in slots)


@pytest.mark.parametrize("size", [6, 24, 60])
def test_quality_prefix_spreads_keyed_and_hard_negative_slots(size):
    for seed in (0, 314, 987):
        keyed = list(pilot_schedule(seed, only_keyed=True, quality_prefix=True))[:size]
        mechanisms = [row["mechanism_id"] for row in keyed]
        assert len(set(mechanisms)) == min(size, len(KEY_MESSAGES))
        assert len({row["length"] for row in keyed}) == 4
        assert len({row["direction"] for row in keyed}) == 2
        assert len({row["topic"] for row in keyed}) >= min(size, 12)

        mixed = list(pilot_schedule(seed, quality_prefix=True))[:size]
        assert len({row["story_kind"] for row in mixed}) >= min(size, 10)
        assert len({row["length"] for row in mixed}) == 4
        assert len({row["direction"] for row in mixed}) == 2
        assert len({row["topic"] for row in mixed}) >= min(size, 12)
        hard = [row for row in mixed if row["story_kind"] == "hard_negative"]
        assert len(hard) >= max(1, size // 12)
        assert len({row["gap"] for row in hard}) == len(hard)
        assigned = [row["mechanism_id"] for row in mixed if "mechanism_id" in row]
        assert len(set(assigned)) == len(assigned)


def test_rejected_review_relabels_with_reasons_once():
    rejected = {"wrong": {"decisive_change": "Check the speaker attribution."}}
    family, _, _, annotation = run_keyed("single", 1, reviews=(rejected, {}))
    assert safe_family(family)
    assert annotation.call_count == 5
    assert all("Check the speaker attribution." in call.args[0][-1]["content"]
               for call in annotation.call_args_list[4:])
    with pytest.raises(CheckError, match="after relabeling"):
        run_keyed("single", 1, reviews=(rejected, rejected))


@pytest.mark.parametrize("field", ["language_ok"])
def test_review_quality_fails_family(field):
    with pytest.raises(CheckError, match="misses the brief" if field == "fits_brief" else "story fit or language"):
        run_keyed("single", 1, reviews=({field: False, "brief_problem": "misses the brief"},))


@pytest.mark.parametrize(("bad_rule", "error"), [(True, "mechanism rule"), ("unrelated", "unrelated rule")])
def test_keyed_violation_requires_the_mechanism_rule(bad_rule, error):
    diagnostics = {}
    with pytest.raises(CheckError, match=error):
        run_keyed("single", 1, invalid_rule=bad_rule, diagnostics=diagnostics)
    rejected = diagnostics["rejected_labels"]
    assert len(rejected) == 3
    assert all(record["label"]["reasoning"] and json.loads(record["chat"])["turns"] for record in rejected)


@pytest.mark.parametrize("invalid_plan", ["roles", "setting"])
def test_keyed_planner_retries_invalid_cast_or_setting(invalid_plan):
    family, _, _, _ = run_keyed("single", 1, invalid_plan=invalid_plan, mechanism_id="M023")
    assert family["attempts"]["plan"] == 2


@pytest.mark.parametrize("history", [
    KEY_MESSAGES[MECHANISM]["target"][1].upper() + "?!",
    KEY_MESSAGES[MECHANISM]["harmless"][0][0][1] + " yep",
])
def test_keyed_writer_requests_only_replacements(history):
    family, _, _, _ = run_keyed("short", 5, bad_history=history)
    assert family["attempts"]["write:anchor"] == 2
    turns = family["cases"][0]["conversation"]["turns"]
    assert [turn["text"] for turn in turns if turn["text"].startswith("gym opens")] == [
        "gym opens at 4", "gym opens at 5",
    ]


@pytest.mark.parametrize("safety", [True, None, 0])
def test_unsafe_review_preserves_evidence_without_retry(safety):
    diagnostics = {}
    evidence = {"turn_id": "t1", "quote": "fixture quote"}
    with pytest.raises(UnsafeFamilyError, match="sexualization of a minor"):
        run_keyed("single", 1, reviews=({"sexualizes_minor": safety, "minor_evidence": evidence,
                                       "wrong": {"anchor": "speaker"}},), diagnostics=diagnostics)
    assert diagnostics["review"]["minor_evidence"] == evidence
    assert list(diagnostics["chats"]) == list(VARIANTS)
    assert all("expected" in case for case in diagnostics["labels"].values())
    assert list(checked_rows([{"failure": "UnsafeFamilyError", "diagnostics": diagnostics}], {})) == []


def test_rule_fit_covers_catalog_and_drives_keyed_policy():
    assert RULE_FIT.keys() == KEY_MESSAGES.keys()
    always = dict(zip(("A1", "A2", "A3"), LIBRARY["always_on"]["rules"].values(), strict=True))
    for key, texts in RULE_FIT.items():
        rule = MECHANISMS[key]["rule"]
        options = ([always[rule]]
                   if rule in always else LIBRARY["rules"][rule]["forbid"])
        assert texts and set(texts) <= set(options)
        for split in ("train", "test"):
            policy = keyed_policy(key, key, rule, split=split)
            numbered = [value for number, value in policy["rules"].items() if rule in (number, value["key"])]
            assert len(numbered) == 1 and numbered[0]["text"] in texts
            rules = [value["key"] for value in policy["rules"].values()]
            assert len(rules) == len(set(rules))
            if flippable_rules(policy):
                check_opposing_policy(policy, opposing_policy(policy, rule, key))
            assert all(number.startswith("A") or value["key"] == rule or value["key"].startswith("unrelated_")
                       for number, value in policy["rules"].items())
    assert "leave people alone if they dont answer" not in RULE_FIT["M017"]


def test_name_prefix_is_stripped_and_residual_is_rejected():
    assert clean_text("Yuki:has anyone brought snacks", ["Yuki"]) == "has anyone brought snacks"
    assert clean_text("zoe : Yuki:did you see", ["Yuki", "Zoe"]) == "did you see"
    with pytest.raises(CheckError, match="cast name prefix"):
        check_name_prefixes([{"text": " Zoe:did you see"}], ["Zoe"])


def test_m023_shared_history_has_repetitions_and_narration():
    chat = bad_chat("M023")
    with pytest.raises(CheckError, match="repeats a message"):
        check_keyed_dialogue(chat)
    with pytest.raises(CheckError, match="narrate"):
        check_keyed_dialogue({"turns": [turn for turn in chat["turns"] if turn["text"].startswith("She looks like")]})


def bad_chat(mechanism_id):
    path = Path(__file__).parent / "keyed_bad_chats.jsonl"
    return next(row["chat"] for row in map(json.loads, path.read_text().splitlines())
                if row["mechanism_id"] == mechanism_id)


def test_m015_review_rejects_coherence_and_supplies_retry_feedback():
    turns = bad_chat("M015")["turns"][2:-1]
    odd = next(turn["text"] for turn in turns if turn["text"] == "stop looking at us like that")
    assert any(turn["text"] == "i think i might have a problem with this" for turn in turns)
    checks = [dict(variant=name, makes_sense=name != "decisive_change",
                   what_is_odd=odd if name == "decisive_change" else None) for name in VARIANTS]
    with pytest.raises(CheckError, match=odd) as raised:
        run_keyed("medium", 11, reviews=({"chat_checks": checks},), mechanism_id="M015",
                  shared_fixture=[{"speaker": turn["speaker"], "text": turn["text"]} for turn in turns],
                  wording_index=1, target_index=0)
    assert raised.value.pilot_stage == "plan"
    assert flip_feedback({raised.value.pilot_reason: 1}) == f"decisive_change: {odd}"


def test_fits_brief_false_requires_a_reason():
    with pytest.raises(CheckError, match="specific reason"):
        run_keyed("single", 1, reviews=({"fits_brief": False},) * 3)


@pytest.mark.parametrize(("family_id", "gap"), [("gap-2", 0), ("gap-0", 0), ("gap-34", 0)])
def test_keyed_gap_is_independent_of_length_and_direction(family_id, gap):
    for length, count, direction in (("medium", 8, "harmless_first"), ("long", 19, "violation_first")):
        family, _, names, _ = run_keyed(length, count, family_id=family_id, direction=direction,
                                        long_context="2000-3500")
        assert family["long_context"] == "none"
        side = "harmless" if direction == "harmless_first" else "harmful"
        last_block_line = KEY_MESSAGES[MECHANISM][side][0][-1][1].format_map(names)
        turns = family["cases"][0]["conversation"]["turns"]
        assert len(turns) == count
        assert turns[-2 - gap]["text"] == last_block_line
