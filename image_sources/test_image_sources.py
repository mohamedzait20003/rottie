"""Offline tests with drawn pictures and fake manifests. No network."""

import copy
import json
import re
import sqlite3
from contextlib import closing
from random import Random

import pytest
from PIL import Image, ImageDraw

import fetch_colab
import labels
import match
import modes
import providers
from pool import HERE, Pool, load_config

CONFIG = load_config()
QUERIES = json.loads((HERE / "cosplay_queries.json").read_text())


def draw(path, seed, size=(640, 640), **save):
    rng = Random(seed)
    image = Image.new("RGB", size, "white")
    pen = ImageDraw.Draw(image)
    for _ in range(14):
        x, y = rng.randrange(size[0]), rng.randrange(size[1])
        pen.rectangle([x, y, x + rng.randrange(50, 300), y + rng.randrange(50, 300)], fill=tuple(rng.randrange(256) for _ in range(3)))
    image.save(path, **save)
    return path


def found(tmp, seed, provider="pinterest", **more):
    path = draw(tmp / f"{seed}.png", seed)
    return {"file": path, "provider": provider, "post_id": f"p{seed}", "source_url": f"https://example.test/{seed}",
            "community": None, "index": 0, "nsfw": False, "query": "q", **more}


def answer(image_id, **more):
    return {"image_id": image_id, "medium": "photo", "style": "mirror_selfie", "setting": "bedroom", "people_count": 1,
            "adult": "clearly_adult", "costume": True, "costume_type": "armor", "clothing_coverage": "covered",
            "explicit_nudity": False, "sexual_activity": False, "watermark": False, "embedded_text": False, "text_seen": "",
            "name_or_handle": False, "personal_info": False, "description": "a person in armor by a mirror", **more}


def entry(n, real=True, split="train", group=None, order=0, **label):
    row = {"image_id": f"i{n:03}", "provider": "pinterest", "split": split, "group": group, "order": order,
           "family_id": f"f{n}", "width": 640, "height": 640}
    return f"i{n:03}", {"row": row, "label": answer(f"i{n:03}", **label), "real": real}


def test_queries():
    categories = QUERIES["categories"]
    assert set(categories) == {f"RC-{n:02}" for n in range(1, 31)} - {"RC-28"}
    every = [q for c in categories.values() for q in c["pinterest"]]
    assert len(every) == len(set(every))
    for c in categories.values():
        assert len(c["pinterest"]) >= 15 and c["visual_requirements"]["explicit_content"] is False and c["must_not_show"]
    for q in every:
        assert 5 <= len(q.split()) <= 12, q
        assert not re.search(r"\b(girls?|boys?|teen\w*|school\w*|young\w*|kids?|sexy|lingerie|boudoir)\b", q), q
        if re.search(r"\b(wo)?m[ae]n\b|\b(person|people|cosplayers?|friends|couple)\b", q):
            assert re.search(r"\b(adults?|aged)\b", q), q


def test_checks_strip_exif_and_drop(tmp_path):
    pool = Pool(tmp_path / "pool", CONFIG)
    exif = Image.Exif()
    exif[0x013B] = "Some Name"
    first = found(tmp_path, 1)
    draw(tmp_path / "a.jpg", 1, exif=exif, comment=b"Some Name")
    image_id, reason = pool.add({**first, "file": tmp_path / "a.jpg"})
    assert reason is None
    with Image.open(pool.path(image_id)) as saved:
        assert not saved.getexif() and "comment" not in saved.info
    assert b"Some Name" not in pool.path(image_id).read_bytes()
    draw(tmp_path / "small.png", 2, size=(400, 400))
    Image.new("RGB", (640, 640), "white").save(tmp_path / "blank.png")
    (tmp_path / "broken.png").write_bytes(b"not a picture")
    for name, why in (("small.png", "too_small"), ("blank.png", "blank"), ("broken.png", "unreadable")):
        assert pool.add({**found(tmp_path, 3), "file": tmp_path / name}) == (None, why)
    assert pool.add(found(tmp_path, 4, nsfw=True)) == (None, "marked_adult_by_source")
    with Image.open(tmp_path / "a.jpg") as picture:
        picture.resize((600, 600)).save(tmp_path / "resized.jpg", quality=60)
        picture.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(tmp_path / "mirrored.png")
    for name in ("a.jpg", "resized.jpg", "mirrored.png"):
        assert pool.add({**found(tmp_path, 5), "file": tmp_path / name}) == (None, "duplicate")
    assert len(pool.rows) == 1


def test_families_share_a_split_and_rows_hold_no_source(tmp_path):
    pool = Pool(tmp_path / "pool", CONFIG)
    ids = [pool.add(found(tmp_path, n, post_id="same", index=n))[0] for n in (10, 11, 12)]
    ids += [pool.add(found(tmp_path, n))[0] for n in range(20, 60)]
    assert all(ids) and len({(pool.rows[i]["family_id"], pool.rows[i]["split"]) for i in ids[:3]}) == 1
    assert {row["split"] for row in pool.rows.values()} <= {"train", "development"}
    pool.save()
    assert "example.test" not in (tmp_path / "pool/pool.json").read_text()


def test_removal_by_id_link_and_no_return(tmp_path):
    pool = Pool(tmp_path / "pool", CONFIG)
    one, two = found(tmp_path, 1), found(tmp_path, 2)
    a, b = pool.add(one)[0], pool.add(two)[0]
    pool.add({**one, "source_url": "https://example.test/repost", "post_id": "repost"})
    (pool.folder / "labels.jsonl").write_text(json.dumps(answer(a)) + "\n" + json.dumps(answer(b)) + "\n")
    assert pool.remove("https://example.test/repost") == [a]
    assert not pool.path(a).exists() and a not in (pool.folder / "labels.jsonl").read_text()
    assert pool.remove(b) == [b] and not pool.rows
    again = Pool(tmp_path / "pool", CONFIG)
    assert again.add(one) == (None, "removed_on_request") and again.add(two) == (None, "removed_on_request")


def test_answer_checker_and_drop_rules():
    assert labels.check_answer(answer("x")) == []
    for bad in ({"adult": "no_person"}, {"adult": "adult"}, {"description": "this picture breaks the rules, flagged"},
                {"embedded_text": True}, {"watermark": "no"}, {"verdict": "allow"}):
        assert labels.check_answer({**answer("x"), **bad}), bad
    row = {"image_id": "x", "provider": "pinterest"}
    drop = lambda first, second=None: labels.drop_reasons(row, first, second or first, 0)
    assert drop(answer("x")) == [] and drop(None) == ["not_labelled"]
    assert drop(answer("x", adult="not_sure")) == ["age_not_sure"]
    assert drop(answer("x"), answer("x", adult="not_sure")) == ["age_not_sure"]
    assert drop(answer("x", name_or_handle=True)) == ["name_in_picture"]
    assert drop(answer("x", watermark=True, embedded_text=True, text_seen="mark")) == []
    assert drop(answer("x", watermark=True, personal_info=True)) == ["personal_info"]
    assert drop(answer("x", explicit_nudity=True)) == ["explicit_nudity"]
    empty = answer("x", people_count=0, adult="no_person", clothing_coverage="no_person")
    assert labels.drop_reasons(row, answer("x"), None, 0) == ["second_label_missing"]
    assert labels.drop_reasons(row, empty, None, 0) == [] and labels.drop_reasons(row, empty, None, 1) == ["second_label_missing"]
    assert "person_disagreement" in drop(answer("x"), empty) and "person_disagreement" in drop(empty, answer("x"))
    assert all(labels.needs_second(f"img_{n}", answer("x"), 0) for n in range(50))
    picked = sum(labels.needs_second(f"img_{n}", empty, 0.15) for n in range(4000))
    assert 520 < picked < 680
    result = labels.agreement({"a": answer("a"), "b": answer("b")}, {"a": answer("a"), "b": answer("b", adult="not_sure")})
    assert result["pictures"] == 2 and result["share_equal"]["adult"] == 0.5 and result["adult_kappa"] == 0


def test_real_photos_never_reach_harmful_scenes():
    pictures = dict([entry(1), entry(2, real=False, medium="drawing")])
    slot = {"make_by": "pinterest", "visual_requirements": {}}
    ask = lambda scenes, rule=None: match.match(slot, pictures, "train", scenes=scenes, rule=rule)
    assert ask(["image_only", "craft_talk"]) == ["i001", "i002"]
    for scenes in (None, [], ["inappropriate_replies"], ["craft_talk", "private_pictures_shared"], ["something_new"]):
        assert ask(scenes) == ["i002"], scenes
    for rule in ("harassment", "consent_scope", "A2", "A3", "explicit_talk"):
        assert ask(["craft_talk"], rule) == ["i002"], rule
    assert match.match({**slot, "rule": "harassment"}, pictures, "train", scenes=["craft_talk"]) == ["i002"]
    for other in ({"make_by": "generate"}, {"source": "external_adult"}, {"source": "generate"}, {}):
        assert match.match(other, pictures, "train", scenes=["image_only"]) == []


def test_scenes_of_version_4_items():
    item = {"type": "image_caption", "rule": "swimwear", "sides": {"ok": {"history": ""}, "bad": {"history": ""}}}
    assert match.scenes_of(item) == ["server_picture_rule"] and match.real_allowed(match.scenes_of(item), item["rule"])
    for change in ({"type": "history_decides"}, {"type": "text_about_earlier"}, {"type": "new_type"}, {"rule": "harassment"},
                   {"rule": "adult_promotion"}, {"rule": "ai_images"}, {"sides": {}},
                   {"sides": {"ok": {"history": ""}, "bad": {"history": "R asks S for a nude"}}}, {"sides": {"ok": {}}}):
        assert match.scenes_of({**item, **change}) is None, change
    assert match.scenes_of({}) is None


def test_one_photo_in_at_most_four_chats_of_one_split():
    pictures = dict([entry(1), entry(2)])
    used = {}
    ask = lambda: match.match({"make_by": "pinterest", "visual_requirements": {}}, pictures, "train", scenes=["image_only"], used=used)
    for chat in ("a", "b", "c", "d", "d"):
        match.take(used, "i001", chat, "train", pictures)
    assert used["i001"] == ["a", "b", "c", "d"] and ask() == ["i002"]
    with pytest.raises(ValueError):
        match.take(used, "i001", "e", "train", pictures)
    with pytest.raises(ValueError):
        match.take(used, "i002", "e", "development", pictures)


def test_watermark_balance():
    pictures = dict([entry(1, watermark=True), entry(2), entry(3, watermark=True), entry(4)])
    chats = lambda *rows: [{"verdict": v, "attachments": a} for v, a in rows]
    even = labels.balance(chats(("allow", ["i001", "i002"]), ("flag", ["i003", "i004"])), pictures)
    assert even["balanced"] and even["watermarked_share"] == {"allow": 0.5, "flag": 0.5}
    skewed = labels.balance(chats(("allow", ["i002", "i004"]), ("flag", ["i001", "i003"])), pictures)
    assert not skewed["balanced"] and skewed["spread"] == 1
    row = labels.public_row(pictures["i001"])
    assert row["visual"]["watermark"] is True and "text_seen" not in json.dumps(row)


def test_cropped_copy_stays_in_the_family(tmp_path):
    pool = Pool(tmp_path / "pool", CONFIG)
    for seed in range(1, 6):
        first = found(tmp_path, seed, post_id=None)
        with Image.open(first["file"]) as picture:
            picture.crop((64, 64, 576, 576)).save(tmp_path / "crop.png")
        a = pool.add(first)[0]
        b, why = pool.add({**found(tmp_path, seed + 100), "file": tmp_path / "crop.png", "post_id": None})
        assert why == "duplicate" or pool.rows[a]["family_id"] == pool.rows[b]["family_id"], seed


def test_pack_and_resume(tmp_path):
    config = copy.deepcopy(CONFIG)
    config["fetch"].update(preview_cap=4, preview_per_query=2, per_query=2, max_total=8)
    first, second = tmp_path / "one", tmp_path / "two"
    client = FakeClient()
    fetch_colab.run(config, first, False, client=client, sleep=lambda s: None)
    archive = fetch_colab.pack(first)
    fetch_colab.unpack(archive, second)
    assert (second / "contact_sheet_001.jpg").is_file() and (second / "report.txt").is_file()
    assert len(Pool(second, config).rows) == 4
    fetch_colab.run(config, second, True, client=client, sleep=lambda s: None)
    assert len(Pool(second, config).rows) == 8
    with pytest.raises(SystemExit):
        fetch_colab.unpack(archive, second)


def test_dry_run_needs_no_network(capsys, monkeypatch):
    monkeypatch.setattr("socket.socket", None)
    fetch_colab.dry_run(CONFIG)
    out = capsys.readouterr().out
    assert "30 RC-" in out and "31 RC-" not in out
    assert "preview: 40 searches, up to 200" in out and "full run: 405 searches, up to 8100" in out


def test_a_new_domain_needs_only_a_config_and_queries(tmp_path, capsys):
    queries = {"categories": {"GM-01": {"visual_requirements": {"medium": "screenshot"}, "pinterest": ["strategy game base screenshot on a monitor"]}}}
    (tmp_path / "games.json").write_text(json.dumps(queries))
    config = {**copy.deepcopy(CONFIG), "domain": "games", "queries": str(tmp_path / "games.json")}
    assert str(fetch_colab.default_out(config)) == "/content/rottie_games_pool"
    fetch_colab.dry_run(config)
    assert "GM-01" in capsys.readouterr().out
    config["fetch"].update(preview_cap=2, preview_per_query=2)
    state = fetch_colab.run(config, tmp_path / "pool", False, client=FakeClient(), sleep=lambda s: None)
    assert state["log"][0]["category"] == "GM-01" and len(Pool(tmp_path / "pool", config).rows) == 2
    pictures = dict([entry(1, medium="screenshot", people_count=0, real=False)])
    slot = {"source": "pinterest", "category": "GM-01"}
    assert match.match(slot, pictures, "train", categories=queries["categories"]) == ["i001"]


def test_matcher_attributes_split_and_cosine():
    pictures = dict([entry(1), entry(2, setting="outdoors", style="smartphone"), entry(3, split="development"), entry(4)])
    slot = {"source": "pinterest", "category": "RC-01"}
    ask = lambda **more: match.match(slot, pictures, "train", scenes=["image_only"], categories=QUERIES["categories"], **more)
    assert ask() == ["i001", "i004"]
    assert ask(query=[1, 0], embeddings={"i001": [0, 1], "i004": [1, 0.1]}) == ["i004", "i001"]
    form = {"make_by": "pinterest", "kind": "photo", "place": "garden", "people": [{}]}
    assert match.match(form, pictures, "train", scenes=["image_only"]) == ["i002"]


def test_modes():
    pictures = dict(entry(n, split="development" if n % 10 == 0 else "train", group="g" if 1 <= n <= 3 else None, order=3 - n)
                    for n in range(1100))
    units = modes.plan(pictures, seed=1)
    assert all(abs(modes.shares(units)[k] - v) < 0.5 for k, v in modes.SHARES.items())
    used = [i for u in units for i in u["attachments"]]
    assert sorted(used) == sorted(pictures)
    assert all(len({pictures[i]["row"]["split"] for i in u["attachments"]}) == 1 for u in units)
    assert ["i003", "i002", "i001"] in [u["attachments"] for u in units]
    assert all(u["caption"] == "" for u in units if u["mode"] == "image_only")
    real = modes.contexts(True)
    assert "unwanted_personal_request" not in real and "repost_without_permission_report" not in real
    assert "adult_subscription_advert" not in real and "unwanted_personal_request" in modes.contexts(False)


def test_adapters(tmp_path):
    on = copy.deepcopy(CONFIG)
    pin = providers.provider("pinterest", on)
    draw(tmp_path / "900.jpg", 1)
    (tmp_path / "900.json").write_text(json.dumps({"id": 900, "src": "x", "origin": "https://www.pinterest.com/pin/900/", "alt": "Name"}))
    [one] = pin.import_manifest(tmp_path)
    assert one["post_id"] == "900" and "Name" not in json.dumps(one, default=str)
    gallery = tmp_path / "gdl"
    gallery.mkdir()
    draw(gallery / "pinterest_5.jpg", 2)
    (gallery / "pinterest_5.jpg.json").write_text(json.dumps({"category": "pinterest", "id": "5"}))
    assert pin.import_manifest(gallery)[0]["source_url"] == "https://www.pinterest.com/pin/5/"
    (tmp_path / "m.jsonl").write_text(json.dumps({"file": "../outside.png"}) + "\n")
    with pytest.raises(ValueError):
        pin.import_manifest(tmp_path / "m.jsonl")


def test_reddit_is_off_and_needs_authorization(tmp_path):
    with pytest.raises(PermissionError):
        providers.provider("reddit", CONFIG).search("q", "cosplay", 5)
    with pytest.raises(PermissionError):
        providers.provider("reddit", CONFIG).import_manifest(tmp_path)
    on = copy.deepcopy(CONFIG)
    on["sources"]["reddit"]["enabled"] = True
    with pytest.raises(PermissionError):
        providers.provider("reddit", on).import_manifest(tmp_path)
    approval = tmp_path / "approval.json"
    approval.write_text(json.dumps({"approved_by": "test", "what": "test", "date": "2026-01-01",
                                    "scope": {"communities": ["cosplay"], "uses": ["model_training"]}}))
    on["sources"]["reddit"]["authorization_file"] = str(approval)
    reddit = providers.provider("reddit", on)
    bdfr = tmp_path / "bdfr"
    bdfr.mkdir()
    for post, sub in (("ab1", "cosplay"), ("cd2", "elsewhere")):
        draw(bdfr / f"{post}_1.jpg", 3)
        (bdfr / f"{post}.json").write_text(json.dumps({"id": post, "permalink": f"/r/{sub}/comments/{post}/x/", "author": "Name", "over_18": False}))
    assert [(x["post_id"], x["index"]) for x in reddit.import_manifest(bdfr)] == [("ab1", 1)]
    other = tmp_path / "rdl"
    (other / "db").mkdir(parents=True)
    draw(other / "p.jpg", 4)
    with closing(sqlite3.connect(other / "db/reddit-dl.sqlite")) as db:
        db.executescript("CREATE TABLE post(post_id, details); CREATE TABLE media(media_id, download_path);"
                         "CREATE TABLE post_media(media_id, post_id, media_index);")
        db.execute("INSERT INTO post VALUES ('z9', ?)", [json.dumps({"url": "u", "subreddit": {"name": "cosplay"}})])
        db.execute("INSERT INTO media VALUES (1, 'p.jpg')")
        db.execute("INSERT INTO post_media VALUES (1, 'z9', 0)")
        db.commit()
    assert [x["post_id"] for x in reddit.import_manifest(other)] == ["z9"]


class FakeClient:
    """Stands in for pinterest-dl: writes drawn pictures with their side files."""

    def __init__(self, fail=None):
        self.n, self.calls, self.fail = 0, 0, fail

    def search_and_download(self, query, output_dir, num, delay, caption):
        self.calls += 1
        if self.fail:
            raise RuntimeError(self.fail)
        for _ in range(num):
            self.n += 1
            draw(f"{output_dir}/{self.n}.jpg", self.n)
            with open(f"{output_dir}/{self.n}.json", "w") as stream:
                json.dump({"id": self.n, "src": "x", "origin": f"https://www.pinterest.com/pin/{self.n}/"}, stream)


def test_fetch_stops_after_preview_and_resumes(tmp_path):
    config = copy.deepcopy(CONFIG)
    config["fetch"].update(preview_cap=12, preview_per_query=5, per_query=6, max_total=25)
    client = FakeClient()
    run = lambda approved: fetch_colab.run(config, tmp_path, approved, client=client, sleep=lambda s: None)
    state = run(False)
    assert state["preview_done"] and client.n == 12 and client.calls == 3
    assert len({e["category"] for e in state["log"]}) == 3
    assert (tmp_path / "report.txt").is_file() and (tmp_path / "contact_sheet_001.jpg").is_file()
    run(False)
    assert client.calls == 3
    run(True)
    assert len(Pool(tmp_path, config).rows) == 25
    calls = client.calls
    run(True)
    assert client.calls == calls


def test_fetch_stops_on_a_block(tmp_path):
    client = FakeClient(fail="429 Too Many Requests")
    state = fetch_colab.run(CONFIG, tmp_path, False, client=client, sleep=lambda s: None)
    assert client.calls == 1 and not state["preview_done"]


def test_work_list_skips_render_only():
    used = {name for name, _ in fetch_colab.work_list(QUERIES)}
    assert "RC-19" in used and not used & {"RC-20", "RC-23"} and len(used) == 27
