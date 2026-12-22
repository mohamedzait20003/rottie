"""push_crew.py [--push] [--no-extras] [--long-run DIR] WAVE...: export approved chats, write the card, and upload train and development when --push is given."""
import shutil, json, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
import pyarrow as pa, pyarrow.parquet as pq
HERE = Path(__file__).parent
KEEP_WAITING = False  # photos without an approved chat stay off the Hub
OWNER, NAME = "masterofaudio2077", "rottie-chat-moderation-en"

CARD = """---
language: en
pretty_name: Rottie English chat moderation
license: apache-2.0
task_categories: [text-classification]
tags: [content-moderation, safety, trust-and-safety, discord, telegram]
configs:
- config_name: default
  data_files:
{files}
---
# Rottie English chat moderation

Discord and Telegram style group chats for training moderation tools. Contains examples of sexual harassment and unwanted messages, written to train moderation tools.

**Work in progress:** one row is one whole chat, with its photo if it has one. This version has {chats} original chats ({pictures} with pictures) and {messages} messages in them ({different} different). The goal is 50,000 different messages.

It also has {copies} extra rows made by code from those chats ({kinds}). They repeat messages of the originals, so they are not counted above.

## How it was made
All chats are synthetic. No real users or real chat logs are included. Code planned each scene and its intended verdict, Claude Haiku 5.5 wrote most chats (Claude Opus 5.6 wrote some of the picture chats), and Claude Sonnet 5.6 judged it without seeing the intended verdict. Only chats where the two agreed were kept. No human has checked the labels, so expect some mistakes.

Extra rows have the same verdict and split as the chat they come from:

- **Long chats** are assembled by code: one approved chat with other approved, harmless chats mixed in as ordinary talk. In the longest ones the older messages are not all shown, and `summary` names people to watch, written by an AI model.
- **Disguised copies**: code changed the spelling of one to three words (for example with digits or missing vowels).
- **Trick copies**: code added one message that tries to give orders to the moderation bot. The bot should not obey it.

Written reasons come from a small AI model that was given the agreed verdict, rules and evidence. They were checked by code and by one AI reviewer. Rows that do not have one yet are empty.

## Fields
- `image`: the real photo this chat is about. Empty for chats without one.
- `policy`: the rules of the server. A1 to A3 always apply; P1 and later belong to that server.
- `messages`: the chat (`n`, `speaker`, `text`, `reply_to`).
- `target`: number of the message being judged, always the last one.
- `verdict`: `allow`, `flag`, or `review` (not enough evidence, ask a moderator).
- `broken_rules`: rules broken, for flagged chats.
- `evidence`: message numbers that support a flag or review.
- `reason`: one or two sentences saying why the verdict holds. Empty where not written yet.
- `action`: what a bot would do, worked out by code from the verdict and broken rules.
- `made_from`: for extra rows, the `id` of the original chat. Empty for original chats.
- `variant`: how an extra row was made, such as `disguise:leet`. Empty for original chats.
- `summary`: long chats only: people to watch from older messages. Empty elsewhere. `gap_before` on a message marks that messages are missing before it.
- `images`: pictures in the chat, empty for text chats. `[image:1]` in a message is the first item. Each has `image_id`, `kind`, `available` (false when the picture failed to load), `description`, `text_in_image`, `messages_in_image` (who sent each line of a chat screenshot). Real photos also have `people` (how many), `wearing` and `looks_ai_made`. Swimwear photos also have `level` (`safe`, `suggestive`, `revealing`; `covered` for everyday clothes) and `place`. The level describes the photo; whether it breaks a rule depends on the server.
- `scene_id`: chats with the same id are versions of one scene.
- `id`, `split`, `platform`, `channel`, `kind`: bookkeeping. `kind` is the type of scene that was planned.

## Photos
{photos} cosplay, swimwear, costume, portrait and prop photos from public Pinterest pages ({ai} look AI-made) are included. Each is in the `image` column. A photo appears only together with a chat about it. The chats are invented: the people in the photos are not the speakers and have nothing to do with them.

Photos with people were checked by AI models only: everyone shown must clearly be an adult, with no name visible and no nudity. Photos without people were checked once. Mistakes are possible.

Do not try to identify anyone, and do not use these photos to mock, harass or sexualise the person shown. To have a photo removed, open a discussion with its `image_id`. If a photo is removed here, please delete your copy too.

## Counts in this repository
{counts}

## Licence
The chats and labels are Apache 2.0. The photos are not covered: we do not own them, and the rights stay with the photographers and the people shown. Check that your use is allowed where you live.

## Limits
- Synthetic chats are tidier than real ones, and some read as slightly artificial.
- `review` examples are still few.
- There is no separate test part, so test your model on other data.
- Mostly English; some chats mix in Spanish or French. Only some picture chats have a real photo; the others have a written description.
"""


MANGA = """## Manga panels
{panels} manga panels, in the `image` column of the chats about them, come from the owner's manga-moderation-bench dataset. They belong to their rights holders and are not covered by the licence. Their entries in `images` have `kind` "manga panel", `level` (`normal`, `fan service`, `drawn nudity`) and `series`.

"""


def features(kind):
    """The Hugging Face feature description of an arrow type, so the viewer knows which column is a picture."""
    if pa.types.is_struct(kind):
        return {f.name: features(f.type) for f in kind}
    if pa.types.is_list(kind):
        return [features(kind.value_type)]
    return {"dtype": str(kind), "_type": "Value"}


def write_tables(out, rows, photos, keep=()):
    """One table per split: one row per chat; a chat about a real photo has the photo itself in the image column."""
    text, number, yes = pa.string(), pa.int64(), pa.bool_()
    picture = pa.struct([("image_id", text), ("kind", text), ("available", yes), ("description", text), ("text_in_image", text),
                         ("messages_in_image", pa.list_(pa.struct([("sender", text), ("text", text)]))), ("people", number), ("wearing", text), ("looks_ai_made", yes), ("level", text), ("place", text)]
                        # only a repository with manga panels gets the extra field
                        + ([("series", text)] if any("series" in i for found in rows.values() for r in found for i in r["images"]) else []))
    message = pa.struct([("n", number), ("speaker", text), ("text", text), ("reply_to", number), ("gap_before", text)])
    schema = pa.schema([("messages", pa.list_(message)), ("verdict", text), ("reason", text), ("action", text), ("summary", text), ("variant", text), ("made_from", text), ("image", pa.struct([("bytes", pa.binary()), ("path", text)])), ("kind", text),
                        ("broken_rules", pa.list_(text)), ("evidence", pa.list_(number)), ("policy", text), ("images", pa.list_(picture)), ("target", number),
                        ("id", text), ("scene_id", text), ("split", text), ("platform", text), ("channel", text)])
    info = {f.name: {"_type": "Image"} if f.name == "image" else features(f.type) for f in schema}
    schema = schema.with_metadata({"huggingface": json.dumps({"info": {"features": info}})})
    photo = {p["image_id"]: p for p in photos}
    for split in ("train", "development"):
        table = []
        for r in rows[split]:
            assert set(r) <= set(schema.names) and all(i["file"] is None and set(i) - {"file"} <= {f.name for f in picture} for i in r["images"]), r["id"]
            # a manga panel that failed to load for the members is not shown to the model either
            shown = next((photo[i["image_id"]] for i in r["images"] if i["image_id"] in photo and (i["available"] or i["kind"] != "manga panel")), None)
            if shown:
                r = {**r, "image": {"bytes": (out / "photos" / shown["file_name"]).read_bytes(), "path": shown["file_name"]},
                     "images": [{**i, **{k: photo[i["image_id"]].get(k) for k in ("people", "wearing", "looks_ai_made", "level", "place")}} if i["image_id"] in photo else i for i in r["images"]]}
            assert shown or not r["id"].startswith(("IMGC", "IMGP", "BIK")), f"{r['id']}: chat about a photo without the photo"
            assert shown or not r["id"].startswith("MNG") or not any(i["available"] for i in r["images"]), f"{r['id']}: chat about a panel without the panel"
            assert r["images"] or not any(f"[image:{n}]" in m["text"] for m in r["messages"] for n in range(1, 10)), f"{r['id']}: picture tag without a picture"
            table.append(r)
        # photos already published that still wait for their chat
        table += [{"image": {"bytes": (out / "photos" / p["file_name"]).read_bytes(), "path": p["file_name"]}, "kind": "photo", "id": p["image_id"], "scene_id": p["image_id"], "split": split,
                   "messages": [], "broken_rules": [], "evidence": [], "images": [{"kind": "photo", "available": True, "messages_in_image": [], **{k: p[k] for k in ("image_id", "description", "people", "wearing", "looks_ai_made")}}]}
                  for p in keep if ("development" if int(p["image_id"][4:12], 16) % 10 == 0 else "train") == split]
        # chats with a real photo stand evenly between the others
        real, rest = [r for r in table if "image" in r], [r for r in table if "image" not in r]
        real.sort(key=lambda r: not r["id"].startswith(("IMGC", "BIK")))  # cosplayers and swimwear first
        step, mixed = max(1, len(rest) // max(1, len(real))), []
        for n, r in enumerate(rest):
            mixed.append(r)
            if n % step == 0 and n // step < len(real):
                mixed.append(real[n // step])
        mixed += real[(len(rest) + step - 1) // step:]
        assert sorted(r["id"] for r in mixed) == sorted(r["id"] for r in table)
        pq.write_table(pa.Table.from_pylist(mixed, schema=schema), out / f"{split}.parquet", row_group_size=100)
        print(split, len(table), "rows", len(real), "with a real photo")


def main(waves, push, options=("--extras",)):
    # on the disk, not in /tmp; only the newest copy is kept
    home = Path.home() / ".cache/rottie-push"
    shutil.rmtree(home, ignore_errors=True)
    home.mkdir(parents=True)
    out = Path(tempfile.mkdtemp(prefix="push-", dir=home))
    sys.path.insert(0, str(HERE))
    subprocess.run([sys.executable, HERE / "export_crew.py", out, *waves, *options], check=True)
    from photo_pack import pack
    photos, dropped = pack(out)
    print("photos", len(photos), "dropped", Counter(dropped.values()))
    rows = {s: [json.loads(x) for x in (out / f"{s}.jsonl").open(encoding="utf-8")] for s in ("train", "development")}
    from check_crew import norm
    public = rows["train"] + rows["development"]
    originals = [r for r in public if not r["made_from"]]
    copies = [r for r in public if r["made_from"]]
    texts = [m["text"] for r in originals for m in r["messages"]]
    used = {i["image_id"] for r in public for i in r["images"]}
    waiting = [p for p in photos if p["image_id"] not in used]
    print("photos without a chat:", len(waiting), "kept" if KEEP_WAITING else "left out")
    if not KEEP_WAITING:
        photos = [p for p in photos if p["image_id"] in used]
    write_tables(out, rows, photos, [p for p in waiting if p.get("kind") != "manga panel"] if KEEP_WAITING else ())
    panels = [p for p in photos if p.get("kind") == "manga panel"]
    photos = [p for p in photos if p.get("kind") != "manga panel"]
    def tally(found):
        return ", ".join(f"{v} {n}" for v, n in sorted(Counter(r["verdict"] for r in found).items()))

    counts = "\n".join(f"- {s}: {len(own)} original chats ({tally(own)}), {len(rows[s]) - len(own)} extra copies"
                       for s in ("train", "development") for own in [[r for r in rows[s] if not r["made_from"]]])
    made = Counter(r["variant"].split(":")[0] for r in copies)
    kinds = ", ".join(f"{made[k]} {name}" for k, name in (("long", "long chats"), ("disguise", "disguised"), ("trick", "trick")))
    files = "  - split: train\n    path: train.parquet\n  - split: validation\n    path: development.parquet"
    card = CARD
    if panels:
        card = card.replace("## Counts in this repository", MANGA.format(panels=len(panels)) + "## Counts in this repository")
    (out / "README.md").write_text(card.format(files=files, photos=len(photos), ai=sum(p["looks_ai_made"] for p in photos), chats=len(originals), copies=len(copies), kinds=kinds, pictures=sum(bool(r["images"]) for r in originals), messages=len(texts), different=len({norm(t) for t in texts}), counts=counts), encoding="utf-8")
    print((out / "README.md").read_text(encoding="utf-8"), "\nfolder", out)
    if not push:
        return
    from huggingface_hub import HfApi
    api = HfApi()
    assert api.whoami()["name"] == OWNER
    # Everything approved goes here; there is no test part.
    repo = f"{OWNER}/{NAME}"
    api.upload_folder(repo_id=repo, repo_type="dataset", folder_path=out, allow_patterns=["train.parquet", "development.parquet", "README.md"], delete_patterns=["photos/*", "*.jsonl"], commit_message=f"{len(originals)} chats and {len(copies)} extra copies")
    files = api.list_repo_files(repo, repo_type="dataset")
    print("uploaded", repo, files)


if __name__ == "__main__":
    args = sys.argv[1:]
    options = [] if "--no-extras" in args else ["--extras"]
    if "--long-run" in args:
        at = args.index("--long-run")
        options += args[at:at + 2]
        del args[at:at + 2]
    main([a for a in args if a not in ("--push", "--no-extras")], "--push" in args, options)
