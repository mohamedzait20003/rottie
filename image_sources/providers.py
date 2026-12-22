"""Picture sources behind one interface: search(query, community, limit) and import_manifest(path).

An item is {file, provider, post_id, source_url, community, index, nsfw, query}. Titles, authors, comments and alt
text are read past and never kept. Downloaded files are untrusted: nothing here runs them, and a path that leaves
the import folder is refused.
"""

import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

# The plan's source names against the make_by of the picture forms.
MAKE_BY = {"synthetic": "generate", "explicit_dataset": "external", "pinterest": "pinterest", "reddit": "reddit"}
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}


def item(root, file, provider, post_id=None, source_url=None, community=None, index=0, nsfw=False):
    path = (root / file).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"{file}: outside the import folder")
    return {"file": path, "provider": provider, "post_id": str(post_id) if post_id else None, "source_url": source_url,
            "community": community, "index": int(index or 0), "nsfw": bool(nsfw), "query": None}


def read_json(path):
    text = path.read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()] if path.suffix == ".jsonl" else json.loads(text)


def from_manifest(path, provider):
    """Our own format: a JSON list or JSONL of {file, post_id, source_url, community, index, nsfw}."""
    keys = ("post_id", "source_url", "community", "index", "nsfw")
    return [item(path.parent, row["file"], provider, **{k: row[k] for k in keys if k in row}) for row in read_json(path)]


def from_sidecars(folder, provider):
    """gallery-dl (--write-metadata), pinterest-dl (caption="json") and bdfr (clone) leave one JSON per post."""
    found = []
    media = sorted(p for p in folder.rglob("*") if p.suffix.lower() in EXTENSIONS)
    for side in sorted(folder.rglob("*.json")):
        data = read_json(side)
        if not isinstance(data, dict):
            continue
        if "category" in data:  # gallery-dl: picture.jpg.json beside picture.jpg
            pin = provider == "pinterest"
            url = f"https://www.pinterest.com/pin/{data['id']}/" if pin else "https://www.reddit.com" + data.get("permalink", "")
            files = [side.with_suffix("")] if side.with_suffix("").is_file() else []
            found += [item(folder, f.relative_to(folder), provider, data["id"], url, data.get("subreddit"),
                           data.get("num", 0), data.get("over_18")) for f in files]
        elif "src" in data:  # pinterest-dl: picture.json beside picture.jpg
            url = data.get("origin") or f"https://www.pinterest.com/pin/{data['id']}/"
            found += [item(folder, f.relative_to(folder), provider, data["id"], url)
                      for f in media if f.parent == side.parent and f.stem == side.stem]
        elif "permalink" in data:  # bdfr: files are named by post id, galleries with _1, _2
            community = re.match(r"/r/([^/]+)/", data["permalink"])
            for f in media:
                name = re.fullmatch(rf"(?:.*_)?{re.escape(str(data['id']))}(?:_(\d+))?", f.stem)
                if name:
                    found.append(item(folder, f.relative_to(folder), provider, data["id"],
                                      "https://www.reddit.com" + data["permalink"], community and community[1],
                                      name[1], data.get("over_18")))
    return found


def from_reddit_dl(folder):
    """reddit-dl keeps db/reddit-dl.sqlite, with paths relative to the download folder. It stores no over-18 flag."""
    query = """SELECT m.download_path, p.post_id, p.details, pm.media_index FROM media m
               JOIN post_media pm ON pm.media_id = m.media_id JOIN post p ON p.post_id = pm.post_id
               ORDER BY p.post_id, pm.media_index"""
    found = []
    with closing(sqlite3.connect(f"file:{folder / 'db/reddit-dl.sqlite'}?mode=ro", uri=True)) as db:
        for file, post_id, details, index in db.execute(query):
            post = json.loads(details)
            if (folder / file).suffix.lower() in EXTENSIONS:
                found.append(item(folder, file, "reddit", post_id, post.get("url"),
                                  (post.get("subreddit") or {}).get("name"), index))
    return found


class Provider:
    name = None

    def __init__(self, config):
        self.config = config["sources"][self.name]

    def check(self):
        if not self.config.get("enabled"):
            raise PermissionError(f"{self.name} is off in the config")

    def import_manifest(self, path):
        self.check()
        path = Path(path)
        if path.is_file():
            return from_manifest(path, self.name)
        return from_sidecars(path, self.name)


class Pinterest(Provider):
    name = "pinterest"

    def __init__(self, config, client=None):
        super().__init__(config)
        self.client, self.delay = client, config["fetch"]["delay_seconds"]

    def search(self, query, community=None, limit=20, into=None):
        """Downloads into the folder into (a temporary one, from the caller). Pinterest has no communities."""
        self.check()
        if self.client is None:
            from pinterest_dl import PinterestDL  # installed on Colab only
            self.client = PinterestDL.with_api()
        self.client.search_and_download(query=query, output_dir=str(into), num=limit, delay=self.delay, caption="json")
        return [{**found, "query": query} for found in from_sidecars(Path(into), self.name)]


class Reddit(Provider):
    """Off. Imports only what an approval covers. There is no live client: Reddit's approval comes first."""
    name = "reddit"

    def check(self):
        super().check()
        path = self.config.get("authorization_file")
        if not path or not Path(path).is_file():
            raise PermissionError("reddit needs an authorization file")
        approval = read_json(Path(path))
        scope = approval.get("scope") or {}
        if not all(approval.get(k) for k in ("approved_by", "what", "date")) or not scope.get("communities") \
                or "model_training" not in scope.get("uses", ()):
            raise PermissionError("authorization needs approved_by, what, date and scope {communities, uses: model_training}")
        return {name.casefold() for name in scope["communities"]}

    def search(self, query, community=None, limit=20, into=None):
        self.check()
        raise NotImplementedError("no live Reddit client: fetch with the approved tool, then import_manifest")

    def import_manifest(self, path):
        allowed = self.check()
        path = Path(path)
        found = from_reddit_dl(path) if (path / "db/reddit-dl.sqlite").is_file() else super().import_manifest(path)
        return [x for x in found if (x["community"] or "").casefold() in allowed]


def provider(name, config, **kwargs):
    return {"pinterest": Pinterest, "reddit": Reddit}[name](config, **kwargs)
