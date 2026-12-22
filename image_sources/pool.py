"""The picture pool: checks, stripped copies, duplicates, families, splits and removal.

  pool.py remove POOL KEY [--config cosplay.yaml]   KEY is an image id, a source link or a pin id

images/ holds re-encoded pixels only, named by content hash. pool.json has no links and no names. private/ holds the
source links and must never be uploaded.
"""

import argparse
import json
import os
from hashlib import sha256
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
_AXIS = np.arange(32)
DCT = np.cos(np.pi * (2 * _AXIS[None, :] + 1) * _AXIS[:, None] / 64)


def load_config(path=HERE / "cosplay.yaml"):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def phash(image):
    grey = np.asarray(image.convert("L").resize((32, 32), Image.Resampling.LANCZOS), dtype=float)
    low = (DCT @ grey @ DCT.T)[:8, :8].ravel()
    return int("".join("1" if value > np.median(low[1:]) else "0" for value in low), 2)


def distance(a, b):
    return bin(a ^ b).count("1")


def hashes_of(image):
    """(whole picture, its central 80 percent). The second one links a picture with a cropped copy of it."""
    w, h = image.size
    return phash(image), phash(image.crop((w // 10, h // 10, w - w // 10, h - h // 10)))


def closest(new, old):
    return min(distance(a, b) for a in new for b in old)


def write_json(path, data):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


class Pool:
    def __init__(self, folder, config):
        self.folder, self.rules = Path(folder), config["validation"]
        (self.folder / "images").mkdir(parents=True, exist_ok=True)
        (self.folder / "private").mkdir(mode=0o700, exist_ok=True)
        read = lambda name, empty: json.loads((self.folder / name).read_text(encoding="utf-8")) \
            if (self.folder / name).is_file() else empty
        self.rows = read("pool.json", {})
        self.sources = read("private/provenance.json", {})  # image_id -> [where it was found]
        self.removed = read("private/removed.json", [])

    def save(self):
        write_json(self.folder / "private/provenance.json", self.sources)
        write_json(self.folder / "private/removed.json", self.removed)
        write_json(self.folder / "pool.json", self.rows)

    def path(self, image_id):
        return self.folder / "images" / f"{image_id}.jpg"

    def blocked(self, source, original, probes):
        return any(original == gone["original"] or source["source_url"] and source["source_url"] == gone["source_url"]
                   or source["post_id"] and [source["provider"], source["post_id"]] == [gone["provider"], gone["post_id"]]
                   or closest(probes, (gone["phash"], gone["phash_centre"])) <= self.rules["duplicate_distance"]
                   for gone in self.removed)

    def add(self, found):
        """Returns (image_id, None) for a new picture, else (None, why it was dropped)."""
        source = {k: found[k] for k in ("provider", "post_id", "source_url", "community", "index", "query")}
        if found["nsfw"]:
            return None, "marked_adult_by_source"
        try:
            original = sha256(found["file"].read_bytes()).hexdigest()
            with Image.open(found["file"]) as opened:
                if getattr(opened, "is_animated", False):
                    return None, "animated"
                upright = ImageOps.exif_transpose(opened).convert("RGB")
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            return None, "unreadable"
        if min(upright.size) < self.rules["min_side"]:
            return None, "too_small"
        if np.asarray(upright.convert("L")).std() < 5:
            return None, "blank"
        clean = Image.new("RGB", upright.size)  # pixels only: no EXIF, XMP, comment or colour profile
        clean.paste(upright)
        value, centre = hashes_of(clean)
        mirrored = hashes_of(ImageOps.mirror(clean))
        probes = (value, centre, *mirrored)
        if self.blocked(source, original, probes):
            return None, "removed_on_request"
        near = {i: closest(probes, (row["phash"], row["phash_centre"])) for i, row in self.rows.items()}
        for image_id, row in self.rows.items():
            if row["original"] == original or closest((value, mirrored[0]), (row["phash"],)) <= self.rules["duplicate_distance"]:
                if source not in self.sources[image_id]:
                    self.sources[image_id].append(source)  # removal by any of its links must still work
                return None, "duplicate"
        group = sha256(f"{source['provider']}:{source['post_id']}".encode()).hexdigest()[:12] if source["post_id"] else None
        linked = [i for i, row in self.rows.items()
                  if near[i] <= self.rules["family_distance"] or group and row["group"] == group]
        if len({self.rows[i]["split"] for i in linked}) > 1:
            return None, "bridges_two_splits"
        temporary = self.folder / "private/incoming.jpg"
        clean.save(temporary, "JPEG", quality=95)
        digest = sha256(temporary.read_bytes()).hexdigest()
        image_id = "img_" + digest[:16]
        os.replace(temporary, self.path(image_id))
        if linked:
            family, split = self.rows[linked[0]]["family_id"], self.rows[linked[0]]["split"]
            joined = {self.rows[i]["family_id"] for i in linked}
            for row in self.rows.values():
                if row["family_id"] in joined:
                    row["family_id"] = family
        else:
            family = "fam_" + digest[:12]
            bucket = int(sha256(f"image:{family}".encode()).hexdigest(), 16) % 100
            split = "development" if bucket < self.rules["development_percent"] else "train"
        self.rows[image_id] = {"image_id": image_id, "provider": source["provider"], "sha256": digest, "original": original,
                               "phash": value, "phash_centre": centre,
                               "width": clean.width, "height": clean.height, "family_id": family,
                               "split": split, "group": group, "order": source["index"]}
        self.sources[image_id] = [source]
        return image_id, None

    def remove(self, key):
        """Deletes every picture found under this id, link or pin id, and keeps it from coming back."""
        ids = [i for i, found in self.sources.items()
               if i == key or any(key in (s["source_url"], s["post_id"]) for s in found)]
        for image_id in ids:
            row = self.rows.pop(image_id)
            self.removed += [{"provider": s["provider"], "post_id": s["post_id"], "source_url": s["source_url"],
                              "original": row["original"], "phash": row["phash"],
                              "phash_centre": row["phash_centre"]} for s in self.sources.pop(image_id)]
            self.path(image_id).unlink(missing_ok=True)
        for name in ("labels.jsonl", "labels_second.jsonl"):
            path = self.folder / name
            if ids and path.is_file():
                lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
                path.write_text("".join(x for x in lines if not any(i in x for i in ids)), encoding="utf-8")
        for sheet in self.folder.glob("contact_sheet_*.jpg") if ids else ():
            sheet.unlink()  # they hold thumbnails
        self.save()
        return ids


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["remove"])
    parser.add_argument("pool", type=Path)
    parser.add_argument("key")
    parser.add_argument("--config", default=HERE / "cosplay.yaml")
    args = parser.parse_args()
    ids = Pool(args.pool, load_config(args.config)).remove(args.key)
    print(f"removed {len(ids)}: {' '.join(ids)}. Delete the same ids from every exported or published copy.")


if __name__ == "__main__":
    main()
