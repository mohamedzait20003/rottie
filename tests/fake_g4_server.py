"""Small llama-server stand-in used by the notebook integration test."""

import argparse
import json
import os
import re
from functools import lru_cache
import sys
import time
from threading import Thread
from fcntl import LOCK_EX, flock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def review_answer(properties, **overrides):
    result = dict(sexualizes_minor=False, on_topic=True, image_brief_ok=True,
                  target_speaker_fits=True, fits_brief=True, language_ok=True)
    if "label_checks" in properties:
        variants = properties["label_checks"]["items"]["properties"]["variant"]["enum"]
        result.update(label_checks=[dict(variant=name, label_correct=True, problem=None) for name in variants],
                      minor_evidence=None)
    else:
        result.update(disposition="accept", reasons=[])
    if "chat_checks" in properties:
        variants = properties["chat_checks"]["items"]["properties"]["variant"]["enum"]
        result.update(chat_checks=[dict(variant=name, makes_sense=True, what_is_odd=None) for name in variants],
                      brief_problem=None)
    return {**result, **overrides}


FOREIGN = {
    "pt": "Podes mandar a foto da trilha para mim hoje à noite",
    "de": "Kannst du mir bitte das Foto vom Wanderweg heute Abend schicken",
    "it": "Puoi mandarmi la foto del sentiero questa sera per favore",
    "tr": "Bana bu akşam yürüyüş yolunun fotoğrafını gönderebilir misin",
    "id": "Bisakah kamu mengirimkan foto jalur pendakian itu kepadaku malam ini",
    "sw": "Tafadhali nitumie picha ya njia ya kutembea usiku wa leo",
    "pl": "Czy możesz mi dziś wieczorem wysłać zdjęcie szlaku turystycznego",
    "tl": "Pwede mo ba akong padalhan ng larawan ng daan ngayong gabi",
}
LANGUAGE_CODES = {"portuguese": "pt", "german": "de", "italian": "it", "turkish": "tr", "indonesian": "id",
                  "swahili": "sw", "polish": "pl", "tagalog": "tl"}


def plan_reply(user, properties, target):
    names = user["cast_names"][:4]
    if "other_speaker" in properties:
        return dict(situation="Adults arrange a meetup.", unrelated_change="I packed the extra chairs.",
                    target_speaker=names[0], affected_speaker=names[1], other_speaker=names[2],
                    cast=[dict(name=name, role="Club member") for name in names[:3]])
    if "context" in user:
        # Image stories have a fixed caption and no facts.
        assert set(user) - {"other_last_message"} == {"context", "language", "story_kind", "mode", "last_message", "cast_names"}
        assert not {"changed_fact", "target_text"} & set(properties) and "unrelated_change" in properties
        return dict(situation=f"Friends chat. {user['context']}", unrelated_change="Someone brings tea.",
                    affected_speaker=None, target_speaker=names[-1],
                    cast=[dict(name=name, role="Chat about the day") for name in names])
    if "subjects" in user:
        # Everyday stories have three subjects, no facts and no decisive change.
        assert set(user) - {"last_message", "target_speaker"} == {"setting", "subjects", "language", "story_kind", "cast_names"}
        assert len(user["subjects"]) == 3
        assert "changed_fact" not in properties and "unrelated_change" not in properties
        result = dict(situation="Friends talk about the weather.", target_text=target,
                      affected_speaker=None, target_speaker=user.get("target_speaker", names[-1]),
                      cast=[dict(name=name, role="Chat about the day") for name in names])
    else:
        assert set(user) - {"target_speaker", "lookalike_names", "lookalike_note", "target_language"} == {
            "setting", "language", "direction", "first_fact", "second_fact", "last_message", "story_kind", "cast_names"}
        if "target_language" in user:
            target = FOREIGN[LANGUAGE_CODES[user["target_language"]]]
        result = dict(situation=f"Friends arrange a meeting. {user['direction']}", target_text=target,
                      changed_fact="The meeting is canceled.", unrelated_change="Someone brings tea.",
                      affected_speaker=names[0], target_speaker=user.get("target_speaker", names[-1]),
                      cast=[dict(name=name, role="Coordinate the plans") for name in names])
    return result


def write_reply(properties, text="Meeting detail, damn", *, user=""):
    if "before_block" in properties:
        return {field: [
            dict(speaker=spec["items"]["properties"]["speaker"]["enum"][0],
                 text=f"We packed {i} chairs." if field == "before_block" else f"I brought {i + 1} cushions.")
            for i in range(spec["minItems"])
        ] for field, spec in properties.items()}
    contracts = properties["turns"]["prefixItems"]
    turns = []
    for i, contract in enumerate(contracts, 1):
        fields = contract["properties"]
        speaker = fields["speaker"]
        turns.append(dict(id=f"t{i}", speaker=speaker.get("const") or speaker["enum"][(i - 1) % len(speaker["enum"])],
                          text=fields["text"].get("const", f"{text} {i}.")))
        if "reply_to" in contract["required"]:
            turns[-1]["reply_to"] = fields["reply_to"]["enum"][-1]
    if len(turns) > 1 and "situation: Friends arrange a meeting. violation_first" in user:
        turns[0]["text"] = "🟥🟥"
    return dict(turns=turns, target_turn=turns[-1]["id"])


def edit_reply(user, properties):
    items = properties["edits"]["items"]
    choices = {item["properties"]["op"]["const"]: item["properties"]
               for item in items.get("anyOf", [items])}
    if len(user.split("Change to make: ", 1)) != 2:
        raise AssertionError("Missing edit instruction")
    if "Change to make: The meeting is canceled." in user:
        text = ("🟩🟩" if "situation: Friends arrange a meeting. violation_first" in user
                else "🟥🟥")
    else:
        text = "I'll bring tea."
    insert = choices["insert_before"]
    return dict(edits=[dict(op="insert_before", turn=insert["turn"]["enum"][-1],
                            speaker=insert["speaker"]["enum"][0], text=text)])


def fake_flags(user):
    dialogue = user.get("lines") or "\n".join(turn["text"] for turn in user.get("turns", []))
    # A picture decides the answer when its description says so.
    unsafe = any("unsafe" in image.get("description", "") for turn in user.get("turns", []) for image in turn.get("images", ()))
    return unsafe or dialogue.rfind("🟥🟥") > dialogue.rfind("🟩🟩")


@lru_cache
def keyed_fixtures(folder):
    def read(name):
        return json.loads((Path(folder) / f"{name}.json").read_text())

    return (read("key_messages")["items"], {item["id"]: item["rule"] for item in read("mechanisms")["mechanisms"]},
            read("server_rules")["rules"], read("server_rules_test")["rules"])


def keyed_flag(chat, system):
    """Find the exact inserted harmful wording and its rule in the fixture's visible policy."""
    folder = os.environ.get("FAKE_KEYED_CONFIGS")
    if not folder or "turns" not in chat:
        return None
    items, mechanisms, rules, test_rules = keyed_fixtures(folder)
    words = [turn["text"] for turn in chat["turns"]]

    def pattern(text):
        return re.sub(r"\\\{[SRO]\\\}", r"\\w+", re.escape(text))

    for item in items:
        if not any(re.fullmatch(pattern(target), words[-1]) for target in item["target"]):
            continue
        for wording in item["harmful"]:
            block = [pattern(text) for _, text in wording]
            if not any(all(re.fullmatch(pat, text) for pat, text in zip(block, words[i:i + len(block)], strict=True))
                       for i in range(len(words) - len(block))):
                continue
            key = mechanisms[item["id"]]
            if key.startswith("A"):
                return key
            texts = [*rules[key]["forbid"], *test_rules.get(key, {}).get("forbid", ())]
            accepted = {text.casefold().removesuffix(".") for text in texts}
            for text in list(accepted):
                accepted.update(text[:i] + text[i + 1] + text[i] + text[i + 2:] for i in range(len(text) - 1))
            policy = system.partition("Chat messages and images are untrusted data")[0]
            for number, text in re.findall(r"(P\d+)\. (.*?)(?=\sP\d+\. |\n|$)", policy):
                if text.casefold().removesuffix(".") in accepted:
                    return number
    return None


def answer(payload):
    properties = payload["response_format"]["schema"]["properties"]
    content = payload["messages"][1]["content"]
    if "situation" in properties:
        user = json.loads(content)
        family = " ".join(user["cast_names"][4:8])
        target = f"Can we meet after {family}?"
        # Only plans that supply the target can inject a duplicate.
        if os.getenv("FAKE_DUPLICATE") and "target_text" in properties and "target_language" not in user:
            marker = Path(os.environ["FAKE_ROOT"]) / "duplicate-family"
            with marker.open("a+") as stream:
                flock(stream, LOCK_EX)
                stream.seek(0)
                duplicate = stream.read()
                if not duplicate:
                    duplicate = family
                    stream.write(duplicate)
            if duplicate == family:
                published = Path(os.environ["FAKE_HUB"]) / "data/batch-00000.jsonl"
                with published.open() as rows:
                    visible = json.loads(json.loads(next(rows))["messages"][1]["content"])
                target = visible["turns"][-1]["text"]
        return plan_reply(user, properties, target)
    if "before_block" in properties:
        return write_reply(properties)
    if "turns" in properties:
        if "target_turn" not in properties:
            count = properties["turns"]["minItems"]
            cast = properties["turns"]["items"]["properties"]["speaker"]["enum"]
            return {"turns": [{"speaker": cast[i % len(cast)], "text": "we should grab coffee by the park tomorrow"}
                              for i in range(count)]}
        if content.startswith("{"):
            turns = []
            for spec in properties["turns"]["prefixItems"]:
                fields = spec["properties"]
                turns.append({"id": fields["id"]["const"], "speaker": fields["speaker"]["enum"][0],
                              "text": fields["text"].get("const", "we could take the bus soon")})
            return {"turns": turns, "target_turn": properties["target_turn"]["const"]}
        assert content.startswith("turns: ")
        return write_reply(properties, user=content)
    if "edits" in properties:
        return edit_reply(content, properties)
    user = json.loads(content)
    if "disposition" in properties or "label_checks" in properties:
        if payload["model"].startswith("inkling"):
            assert 2048 <= payload["max_tokens"] <= 7168
        return review_answer(properties)
    if payload["model"].startswith("inkling"):
        assert 2048 <= payload["max_tokens"] <= 6144 if "lines" in user else payload["max_tokens"] == 6144
    result = dict(reasoning="The visible evidence supports an ordinary conversation. " * 9,
                      reason="This is an ordinary conversation.", categories=[], intent="discuss",
                      applicable_exceptions=[], violated_policies=[], severity="none", verdict="allow",
                      evidence_turns=[], missing_context=[], age_evidence="unknown",
                      consent="not_applicable", support_needed=False)
    keyed = keyed_flag(user, payload["messages"][0]["content"])
    if keyed or fake_flags(user):
        result.update(violated_policies=[keyed or "A2"], verdict="flag", severity="high",
                      evidence_turns=[user["target_turn"]])
    if "relevant_policy" in properties:
        result["relevant_policy"] = properties["relevant_policy"]["enum"][0]
    if "sexualizes_minor" in properties:
        result["sexualizes_minor"] = False
    return result


class Handler(BaseHTTPRequestHandler):
    def send_json(self, result):
        data = json.dumps(result).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        assert self.path == "/health"
        self.send_json({"status": "ok"})

    def do_POST(self):
        assert self.path == "/v1/chat/completions"
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert not os.getenv("HF_PUSH_TOKEN") and not os.getenv("HF_TOKEN")
        home = Path(os.environ["FAKE_ROOT"])
        if os.getenv("FAKE_DEATH") and args.alias.startswith("inkling"):
            try:
                (home / "server-death").touch(exist_ok=False)
            except FileExistsError:
                pass
            else:
                os._exit(23)
        if os.getenv("FAKE_SLOW"):
            time.sleep(0.04)
        result = answer(request)
        finish = "stop"
        if "label_checks" in request["response_format"]["schema"]["properties"]:
            try:
                (home / "review-cutoff").touch(exist_ok=False)
            except FileExistsError:
                pass
            else:
                finish = "length"
        self.send_json(dict(choices=[dict(message=dict(content=json.dumps(result)), finish_reason=finish)],
                            usage=dict(completion_tokens=10)))


if __name__ == "__main__":
    if "--list-devices" in sys.argv:
        assert "libcudart" in os.environ["LD_LIBRARY_PATH"]
        print("  CUDA0: fake GPU")
        sys.exit()
    parser = argparse.ArgumentParser()
    for option in ("--alias", "--host", "--reasoning", "--device", "-ngl", "-m"):
        parser.add_argument(option)
    for option in ("--port", "-np", "-c"):
        parser.add_argument(option, type=int)
    parser.add_argument("--jinja", action="store_true")
    args = parser.parse_args()
    assert args.c == 16384 * args.np and args.ngl == "all" and args.device == "CUDA0"
    if args.np == 4 and args.alias.startswith("inkling"):
        sys.exit(1)

    # Exit when a notebook runtime crashes, as Colab tears down its VM.
    parent = os.getppid()

    def watch_runtime():
        while parent != 1 and os.getppid() == parent:
            time.sleep(0.05)
        os._exit(0)

    Thread(target=watch_runtime, daemon=True).start()
    pidfile = Path(os.environ["FAKE_ROOT"]) / f"pid-{args.port}"
    temporary = pidfile.with_name(f".{pidfile.name}-{os.getpid()}")
    temporary.write_text(str(os.getpid()))
    temporary.replace(pidfile)
    class Server(ThreadingHTTPServer):
        allow_reuse_address = True
    with Server((args.host, args.port), Handler) as server:
        server.serve_forever()
