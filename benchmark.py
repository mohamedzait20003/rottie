"""Score one teacher on the handwritten set through a chat-completions endpoint."""

import argparse
import json
import os
from dataclasses import asdict, dataclass
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from jsonschema import Draft202012Validator

from offline import (ASSESSMENT_SCHEMA, TEACHER_SCHEMA, CheckError, ROOT, check_assessment, fixture_cases, from_teacher,
                     policy_text, verdict, visible_conversation)
from server_policy import SEVERITY_TEXT
from teacher_cache import complete_cached


def annotation_messages(policy, visible, *, eligible=(), instruction=None):
    if instruction is None:
        instruction = (ROOT / "prompts/annotate.txt").read_text(encoding="utf-8")
    if eligible:
        instruction += f"\nEligible relevant_policy numbers: {', '.join(eligible)}."
    taxonomy = json.loads((ROOT / "configs/taxonomy.json").read_text(encoding="utf-8"))
    values = "\n".join(
        f"{field}: {', '.join(ASSESSMENT_SCHEMA['properties'][field]['enum'])}"
        for field in ("age_evidence", "consent", "intent")
    )
    topics = "\n".join(f"{row['id']}: {row['focus']}" for row in taxonomy["topics"])
    return [
        {"role": "system", "content": f"{policy_text(policy)}\n{instruction}\n{SEVERITY_TEXT}\n{values}\n\n{topics}"},
        {"role": "user", "content": visible},
    ]


@dataclass(frozen=True)
class TeacherReply:
    content: str
    finish_reason: str | None = None
    completion_tokens: int = 0
    prompt_tokens: int = 0

    @classmethod
    def from_response(cls, response):
        choice = response["choices"][0]
        return cls(choice["message"].get("content") or "", choice.get("finish_reason"),
                   (response.get("usage") or {}).get("completion_tokens") or 0,
                   (response.get("usage") or {}).get("prompt_tokens") or 0)


class ReplyCutOff(ValueError):
    pass


def parse_teacher_json(response, *, max_tokens=None):
    if isinstance(response, TeacherReply):
        if response.finish_reason == "length":
            raise ReplyCutOff()
        try:
            return parse_teacher_json(response.content)
        except json.JSONDecodeError:
            if response.finish_reason is None and max_tokens is not None and response.completion_tokens >= max_tokens:
                raise ReplyCutOff() from None
            raise
    if not isinstance(response, str):
        raise TypeError("Teacher response must contain text")
    lines = response.strip().splitlines()
    if len(lines) >= 3 and lines[0].lower() in {"```", "```json"} and lines[-1] == "```":
        response = "\n".join(lines[1:-1])
    return json.loads(response)


def score(cases, complete):
    counts = dict(cases=0, valid_responses=0, correct_verdicts=0, correct_evidence=0)
    started = monotonic()
    validator = Draft202012Validator(TEACHER_SCHEMA)
    predictions = {}
    for case in cases:
        counts["cases"] += 1
        conversation = case["conversation"]
        visible_json = visible_conversation(conversation)
        response = complete(annotation_messages(conversation["policy"], visible_json))
        try:
            result = parse_teacher_json(response)
        except (TypeError, ValueError):
            continue
        if not validator.is_valid(result):
            continue
        result = from_teacher(result)
        evidence = result["evidence_turns"]
        visible = json.loads(visible_json)
        visible_ids = {turn["id"] for turn in visible["turns"]}
        try:
            check_assessment(result, conversation["policy"], visible_ids)
        except CheckError:
            continue
        predictions[case["id"]] = verdict(result)
        counts["valid_responses"] += 1
        counts["correct_verdicts"] += verdict(result) == verdict(case["expected"])
        counts["correct_evidence"] += set(evidence) == set(case["expected"]["evidence_turns"])
    pairs = (
        ("photo_request_anchor", "photo_request_boundary", "flip"),
        ("photo_request_boundary", "photo_request_renamed", "stable"),
        ("photo_request_boundary", "photo_request_missing_parent", "flip"),
        ("colleague_invitation_allow", "colleague_invitation_forbid", "flip"),
    )
    expected = {case["id"]: verdict(case["expected"]) for case in cases}
    counts["pair_total"] = counts["pair_relation_correct"] = counts["pair_both_correct"] = 0
    for left, right, relation in pairs:
        if left not in expected or right not in expected:
            continue
        counts["pair_total"] += 1
        if left in predictions and right in predictions:
            observed = "stable" if predictions[left] == predictions[right] else "flip"
            counts["pair_relation_correct"] += observed == relation
            counts["pair_both_correct"] += (
                predictions[left] == expected[left] and predictions[right] == expected[right]
            )
    return dict(counts, elapsed_seconds=round(monotonic() - started, 3))


def teacher_options(model, stage, *, max_tokens=None):
    model_name = (model or "").rsplit("/", 1)[-1].lower()
    thinking = model_name.split("-", 1)[0] in {"inkling", "muse"}
    if max_tokens is None:
        # A 30-turn anchor takes about 2,000 tokens. The cap leaves room and stops runaway replies early.
        max_tokens = {"plan": 1024, "write": 3072, "edit": 1024, "wrap": 3072, "filler": 3072, "annotate": 2048, "review": 3072}[stage]
        if thinking:
            max_tokens += 4096
    options = {"max_tokens": max_tokens}
    if thinking:
        options["chat_template_kwargs"] = {"reasoning_effort": "low"}
    return options


def chat_complete(endpoint, model, messages, cache, budget, max_tokens=2048, *,
                  temperature=0, min_p=None, seed=None, response_format=None, chat_template_kwargs=None):
    headers = {"Content-Type": "application/json"}
    token = os.environ.get("ROTTIE_TEACHER_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = {
        "model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens,
    }

    if seed is not None:
        payload["seed"] = seed
    if min_p is not None:
        payload["min_p"] = min_p
    if response_format is not None:
        payload["response_format"] = response_format

    if chat_template_kwargs is not None:
        payload["chat_template_kwargs"] = chat_template_kwargs

    def send():
        request = Request(endpoint, data=json.dumps(payload).encode(), headers=headers)
        with urlopen(request, timeout=900) as response:
            return json.dumps(asdict(TeacherReply.from_response(json.load(response))))

    cache_request = {"endpoint": endpoint, "payload": payload, "reply_metadata": True}
    for attempt in range(2):
        try:
            return TeacherReply(**json.loads(complete_cached(cache, budget, cache_request, send)))
        except HTTPError as error:
            if attempt or error.code not in {408, 429, 500, 502, 503, 504}:
                raise
        except (URLError, TimeoutError):
            if attempt:
                raise
        sleep(1)



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True, help="Full chat-completions URL")
    parser.add_argument("--model", required=True)
    parser.add_argument("--cache", required=True, help="Persistent SQLite cache for this run")
    parser.add_argument("--request-budget", required=True, type=int)
    args = parser.parse_args()
    cases = fixture_cases()

    def complete(messages):
        return chat_complete(
            args.endpoint, args.model, messages, args.cache, args.request_budget,
            response_format={"type": "json_schema", "schema": TEACHER_SCHEMA},
            **teacher_options(args.model, "annotate"),
        )

    print(json.dumps(dict(model=args.model, **score(cases, complete)), indent=2))


if __name__ == "__main__":
    main()
