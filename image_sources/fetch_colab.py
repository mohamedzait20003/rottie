"""Fetch cosplay pictures from Pinterest on a Colab CPU runtime.

  pip install pinterest-dl
  python fetch_colab.py --dry-run     # first 30 searches and the request counts, no network
  python fetch_colab.py               # first 200, then stops
  python fetch_colab.py --approved    # the rest, after you looked
  python fetch_colab.py pack          # one zip of the pool, report and contact sheets; download it
  python fetch_colab.py --resume-zip rottie_cosplay_pool.zip [--approved]   # on a new runtime, after uploading it

The pool is a folder on the Colab machine, /content/rottie_DOMAIN_pool, and is gone when the runtime ends: pack and
download it. The zip holds private/ (source links, needed for removal and resume), so keep it private.

The first run takes a few pictures from many queries, writes report.txt and contact_sheet_001.jpg and stops. Look at
them, fix or delete bad queries in the query file, then run with --approved. Run the same command again to resume:
finished queries are remembered. It stops on a block or a rate limit and does not try to get around it.

pinterest-dl uses Pinterest's unofficial API with its own browser user agent; Pinterest's terms restrict scraping.
Nothing is uploaded.
"""

import argparse
import json
import random
import re
import tempfile
import time
import zipfile
from collections import Counter
from itertools import zip_longest
from math import ceil
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from pool import HERE, Pool, load_config, write_json
from providers import provider

BLOCKED = re.compile(r"\b(403|429)\b|forbidden|too many requests|rate.?limit|captcha", re.I)


def work_list(queries):
    """[(category, query)] taking one query from every category in turn."""
    columns = [[(name, q) for q in c["pinterest"]] for name, c in queries["categories"].items() if c.get("fetch", True)]
    return [pair for turn in zip_longest(*columns) for pair in turn if pair]


def contact_sheets(pool, log, out, per_sheet=200):
    """Thumbnails grouped by query number, so one bad query shows as one bad run of pictures."""
    number = {entry["query"]: n for n, entry in enumerate(log, 1)}
    tiles = sorted((number.get(pool.sources[i][0]["query"], 0), i) for i in pool.rows)
    for old in out.glob("contact_sheet_*.jpg"):
        old.unlink()
    for page in range(0, len(tiles), per_sheet):
        part = tiles[page:page + per_sheet]
        sheet = Image.new("RGB", (10 * 170, -(-len(part) // 10) * 190), "white")
        draw = ImageDraw.Draw(sheet)
        for position, (query_number, image_id) in enumerate(part):
            x, y = position % 10 * 170, position // 10 * 190
            with Image.open(pool.path(image_id)) as picture:
                sheet.paste(ImageOps.pad(picture, (160, 160), color="grey"), (x + 5, y + 5))
            draw.text((x + 5, y + 168), f"q{query_number} {image_id[4:12]}", fill="black")
        sheet.save(out / f"contact_sheet_{page // per_sheet + 1:03d}.jpg", quality=85)


def report(pool, state, out):
    drops = Counter()
    lines = []
    for n, e in enumerate(state["log"], 1):
        drops.update(e["dropped"])
        note = f"  ERROR {e['error']}" if e.get("error") else ""
        lines.append(f"q{n} {e['category']} fetched {e['fetched']} kept {e['kept']} {dict(e['dropped'])}{note}: {e['query']}")
    head = [f"queries run {len(state['log'])}, fetched {sum(e['fetched'] for e in state['log'])}, in pool {len(pool.rows)}",
            f"dropped {dict(drops)}", f"per category {dict(sorted(Counter(e['category'] for e in state['log'] for _ in range(e['kept'])).items()))}",
            "Not yet checked for age, names or content: label before any use (HAIKU_LABEL.md).", ""]
    (out / "report.txt").write_text("\n".join(head + lines) + "\n", encoding="utf-8")
    contact_sheets(pool, state["log"], out)
    print("\n".join(head))


def default_out(config):
    return Path(f"/content/rottie_{config['domain']}_pool")


def load_queries(config, path=None):
    return json.loads(Path(path or HERE / config["queries"]).read_text(encoding="utf-8"))


def dry_run(config):
    """What a fresh fetch would ask for. Touches no network and no folder."""
    settings, work = config["fetch"], work_list(load_queries(config))
    for n, (category, query) in enumerate(work[:30], 1):
        print(f"{n:2} {category} {query}")
    preview = min(len(work), ceil(settings["preview_cap"] / settings["preview_per_query"]))
    print(f"preview: {preview} searches, up to {min(settings['preview_cap'], preview * settings['preview_per_query'])} picture downloads")
    print(f"full run: {len(work)} searches, up to {len(work) * settings['per_query']} picture downloads "
          f"(stops at {settings['max_total']} pictures kept)")
    print("pinterest-dl also sends result-page requests per search; how many is up to the library.")


def pack(out, target=None):
    out = Path(out)
    if not (out / "pool.json").is_file():
        raise SystemExit(f"no pool in {out}")
    target = Path(target or out.with_name(out.name + ".zip"))
    with zipfile.ZipFile(target, "w") as archive:  # stored: the pictures are already compressed
        for path in sorted(out.rglob("*")):
            if path.is_file() and path.name != "incoming.jpg" and path.suffix != ".tmp":
                archive.write(path, path.relative_to(out))
    print(f"wrote {target}")
    return target


def unpack(source, out):
    out = Path(out)
    if (out / "pool.json").exists():
        raise SystemExit(f"{out} already holds a pool; run without --resume-zip")
    with zipfile.ZipFile(source) as archive:
        archive.extractall(out)  # zipfile drops absolute paths and ".." parts


def run(config, out, approved, client=None, sleep=time.sleep, queries_path=None):
    settings = config["fetch"]
    out = Path(out)
    pool = Pool(out, config)
    for path in (out / "images").glob("*.jpg"):  # left by a run that died before saving: nothing could remove them
        if path.stem not in pool.rows:
            path.unlink()
    queries = load_queries(config, queries_path)
    state_path = out / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {"done": {}, "log": [], "preview_done": False}
    if state["preview_done"] and not approved:
        print(f"The preview is done. Look at {out}/report.txt and the contact sheet, then run with --approved.")
        return state
    preview = not state["preview_done"]
    cap = settings["preview_cap"] if preview else settings["max_total"]
    per_query = settings["preview_per_query"] if preview else settings["per_query"]
    source = provider("pinterest", config, client=client)
    errors, stopped = 0, False
    for category, query in work_list(queries):
        fetched = sum(e["fetched"] for e in state["log"])
        # the preview is capped on downloads, the full run on pictures kept
        room = cap - (fetched if preview else len(pool.rows))
        if room <= 0:
            break
        limit = min(per_query, room) if preview else per_query
        if state["done"].get(query, 0) >= limit:
            continue
        entry = {"category": category, "query": query, "fetched": 0, "kept": 0, "dropped": Counter()}
        with tempfile.TemporaryDirectory() as raw:  # raw downloads, with their metadata, do not outlive the query
            try:
                found = source.search(query, limit=limit, into=raw)
            except ImportError:
                raise
            except Exception as error:  # the library raises its own types; any failure is logged and counted
                entry["error"] = f"{type(error).__name__}: {error}"[:200]
                errors += 1
                stopped = errors >= 3 or bool(BLOCKED.search(str(error)))
            else:
                errors = 0
                for one in found[:limit]:
                    entry["fetched"] += 1
                    image_id, reason = pool.add(one)
                    if image_id:
                        entry["kept"] += 1
                    else:
                        entry["dropped"][reason] += 1
                    if not preview and len(pool.rows) >= cap:
                        break
                state["done"][query] = limit
        state["log"].append(entry)
        pool.save()
        write_json(state_path, state)
        print(category, entry["kept"], "of", entry["fetched"], query, entry.get("error", ""), flush=True)
        if stopped:
            print("Stopped: Pinterest refused or failed repeatedly. Wait, and do not work around it.")
            break
        sleep(random.uniform(*settings["pause_seconds"]))
    if preview and not stopped:
        state["preview_done"] = True
        write_json(state_path, state)
    report(pool, state, out)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=["fetch", "pack"], default="fetch")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--zip", type=Path, help="where pack writes; default OUT.zip")
    parser.add_argument("--resume-zip", type=Path, help="unpack a packed pool into --out, then go on")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--config", default=HERE / "cosplay.yaml")
    parser.add_argument("--approved", action="store_true", help="you looked at the preview; fetch the rest")
    args = parser.parse_args()
    config = load_config(args.config)
    out = args.out or default_out(config)
    if args.dry_run:
        return dry_run(config)
    if args.command == "pack":
        return pack(out, args.zip)
    if args.resume_zip:
        unpack(args.resume_zip, out)
    run(config, out, args.approved)


if __name__ == "__main__":
    main()
