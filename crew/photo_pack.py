"""photo_pack.py: photos that passed both checks, copied without metadata, with one label line each. pack(OUT) returns the rows."""
import json, re
from PIL import Image, ImageOps
import paths  # noqa: F401
POOL = paths.IMAGE_POOL
# Object photos that show an artist's full name or a web address.
NAMED = {114, 121, 122}


def lines(path):
    return [json.loads(x) for x in path.open(encoding="utf-8") if x.strip()]


def chosen():
    key = json.loads((POOL / "second_key.json").read_text())
    second = {}
    for part in sorted(POOL.glob("second_[0-9].jsonl")):
        for row in lines(part):
            assert row["file"] not in second, row["file"]
            second[row["file"]] = row
    assert set(second) == set(key), "every photo needs a second check"
    rows, dropped = [], {}
    for name, row in second.items():
        ok = (row["adult"] == "yes" and row["people"] > 0) or (row["adult"] == "none" and row["people"] == 0)
        why = "age not certain" if not ok else "name" if row["name_showing"] else "nudity" if row["nudity"] else "other" if row.get("problem") else None
        if why:
            dropped[key[name]] = why
        else:
            rows.append({"image_id": key[name], "people": row["people"], "wearing": row["wearing"], "description": row["shows"], "looks_ai_made": bool(row["looks_ai_made"]), "checks": 2})
    shows = {r["n"]: r for r in lines(POOL / "object_labels.jsonl")}
    for r in lines(POOL / "first_check_b.jsonl"):
        if r["kind"] == "no_person" and r["n"] not in NAMED:
            rows.append({"image_id": r["image_id"], "people": 0, "wearing": "", "description": shows[r["n"]]["shows"], "looks_ai_made": shows[r["n"]]["ai"], "checks": 1})
    assert len({r["image_id"] for r in rows}) == len(rows)
    return rows, dropped


SCHOOL = re.compile(r"school|student|sailor (?:style )?(?:uniform|collar|outfit)|sailor-style (?:uniform|collar|outfit|skirt)|chibi|blazer.*(?:tie|ribbon)|plaid skirt", re.I)
FACE = re.compile(r"face (?:is |are )?(?:not (?:shown|visible)|hidden|covered|out of frame)|hidden by the camera|cropped|close crop", re.I)
BARE = re.compile(r"crop(?:ped)?[ -]top|cleavage|low neckline|shirtless|bare |bodysuit|leotard|bikini|swim|lingerie|corset|thigh slit|short shorts|strapless|midriff|fishnet top|bra\b", re.I)


def cosplayers():
    """The second collection, from plain cosplayer searches, looked at once by Claude Haiku 5.5. (rows, dropped)"""
    key = json.loads((POOL / "cosplayers/key.json").read_text())
    rows, dropped, seen = [], {}, set()
    for part in sorted((POOL / "cosplayers").glob("check_[0-9].jsonl")):
        for r in lines(part):
            if str(r["n"]) in seen:
                continue
            seen.add(str(r["n"]))
            why = ("not labelled" if r.get("skip") else "age not certain" if r["adult"] != "yes" or r["people"] < 1 and r["cosplay"] else "not cosplay" if not r["cosplay"]
                   else "nudity" if r["nudity"] else "name" if r["name_showing"] else "school clothes" if SCHOOL.search(r["shows"] + " " + r["wearing"])
                   else "face not seen" if FACE.search(r["shows"]) and "cropped top" not in r["shows"] else "crowd" if r["people"] > 5 else None)
            if why:
                dropped[key[str(r["n"])]] = why
            else:
                rows.append({"image_id": key[str(r["n"])], "people": r["people"], "wearing": r["wearing"], "description": r["shows"], "looks_ai_made": bool(r["looks_ai_made"]), "checks": 1,
                             "revealing": True if r["revealing"] and BARE.search(r["shows"] + " " + r["wearing"]) else None if r["revealing"] or BARE.search(r["shows"] + " " + r["wearing"]) else False})
    return rows, dropped


def bikini(name="bikini"):
    """Swimwear photos, looked at once by Claude Haiku 5.5. Everybody in the photo must clearly be an adult whose face can be seen. (rows, dropped)"""
    folder = POOL / name
    if not (folder / "key.json").is_file():
        return [], {}
    key = json.loads((folder / "key.json").read_text())
    rows, dropped, seen = [], {}, set()
    for part in sorted(folder.glob("check_*.jsonl")):
        for r in lines(part):
            if str(r["n"]) in seen:
                continue
            seen.add(str(r["n"]))
            text = "" if r.get("skip") else " ".join([r["shows"], r["wearing"], r["pose"]])
            why = ("not labelled" if r.get("skip") else "age not certain" if r["adult"] != "yes" or r["people"] < 1 or r["child_in_photo"] is not False else "nudity" if r["nudity"] else "name" if r["name_showing"]
                   else "school clothes" if SCHOOL.search(text) else "face not seen" if not r["face_seen"] else "crowd" if r["people"] > 5 else "not swimwear" if not r["swimwear"] and r["level"] != "covered" else None)
            if why:
                dropped[key[str(r["n"])]] = why
            else:
                rows.append({"image_id": key[str(r["n"])], "people": r["people"], "wearing": r["wearing"], "description": r["shows"], "looks_ai_made": bool(r["looks_ai_made"]), "checks": 1,
                             "level": r["level"], "place": r["place"], "pose": r["pose"]})
    return rows, dropped


def manga():
    """Panels of the owner's manga-moderation-bench dataset, for the MNG waves. (rows, files)"""
    folder = POOL / "manga"
    if not (folder / "key.json").is_file():
        return [], {}
    key = json.loads((folder / "key.json").read_text(encoding="utf-8"))
    rows = {r["image_id"]: {"image_id": r["image_id"], "kind": "manga panel", "level": r["level"], "series": r["series"]}
            for r in key if r["level"] in ("normal", "fan service", "drawn nudity")}
    return list(rows.values()), {r["image_id"]: str(folder / "images" / r["file"]) for r in key}


def pack(out):
    files = {t["image_id"]: t["file"] for t in lines(POOL / "cosplay490/label_tasks.jsonl")}
    rows, dropped = chosen()
    known = {r["image_id"] for r in rows}
    more, left = cosplayers()
    files.update({r["image_id"]: str(POOL / "cosplayers/pool/images" / (r["image_id"] + ".jpg")) for r in more})
    rows += [r for r in more if r["image_id"] not in known]
    dropped = {**dropped, **left}
    for folder in ("bikini", "bikini2"):
        swim, gone = bikini(folder)
        known = {r["image_id"] for r in rows}
        files.update({r["image_id"]: str(POOL / folder / "pool/images" / (r["image_id"] + ".jpg")) for r in swim if r["image_id"] not in known})
        rows += [r for r in swim if r["image_id"] not in known]
        dropped.update(gone)
    panels, where = manga()
    files.update(where)
    rows += panels
    folder = out / "photos"
    folder.mkdir(parents=True, exist_ok=True)
    done = []
    for row in sorted(rows, key=lambda r: r["image_id"]):
        clean = ImageOps.exif_transpose(Image.open(files[row["image_id"]])).convert("RGB")
        clean.thumbnail((1280, 1280))
        fresh = Image.new("RGB", clean.size)
        fresh.paste(clean)
        name = row["image_id"] + ".jpg"
        fresh.save(folder / name, quality=90)
        assert not Image.open(folder / name).getexif()
        done.append({"file_name": name, **row})
    with (folder / "metadata.jsonl").open("w", encoding="utf-8") as stream:
        stream.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in done)
    return done, dropped
