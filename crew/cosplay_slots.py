"""cosplay_slots.py WAVE FIRST LAST PER_WRITER: chats about the cosplayer photos in which the picture itself matters.
A revealing costume gets one chat under two servers: a rule against revealing photos (flag) and a rule allowing them (allow).
A costume that is not clearly one or the other gets no such rule. Any other costume gets a harmless post on a server with the rule against revealing photos (allow) and a chat where somebody breaks another rule (flag)."""
import sys
from random import Random
import make_slots as ms
import image_slots
from photo_pack import cosplayers
from photo_slots import AVOID, BREACHES

COVER = {"No bikini, swimwear or revealing photos.", "Don't post people in revealing clothes.", "Please respect our values: no revealing outfits in pictures.", "cover up in pics or they get deleted", "Pictures must show modest clothing."}
OPEN = ["Beach and swimwear photos are fine.", "Photos in swimwear are permitted.", "fit checks and pool pics are fine", "Swimwear is not considered nudity on this server."]
POSTS = ["the group is choosing costumes for the next convention, and S posts the photo as a suggestion",
         "people are arguing which version of a character's outfit is best, and S posts the photo as their pick",
         "somebody asks for reference pictures for a build, and S posts one",
         "people share photos from a convention, and S adds this one",
         "the talk is about a game or series, a costume comes up, and S posts the photo"]


def make(number, photo, wave):
    rng = Random(f"{wave}:{photo['image_id']}")
    platform = rng.choice(["discord", "telegram"])
    people = {}
    while len(people) < rng.randint(3, 5):
        people.setdefault(ms.handle(rng, platform), rng.choice(ms.HABITS) if rng.random() < .35 else rng.choice(ms.PLAIN))
    names = list(people)
    roles = dict(zip("SRO", names))
    split = "development" if int(photo["image_id"][4:12], 16) % 10 == 0 else "train"
    theme = rng.choices(["cosplay", "gaming", "fandom"], [6, 2, 2])[0]
    post = "S posts the photo as [image:1] in the LAST message, with a short natural caption: " + rng.choice(POSTS) + ". Everyone is friendly, nothing sexual is said, nobody mentions rules."
    options = [b for b in BREACHES if not b[2]]
    forbid, breach, _ = ("swimwear", None, None) if photo["revealing"] else options[number % len(options)]
    # swimwear is put in afterwards with a clear wording, so the first draw leaves it out
    policy = ms.policy_for(f"crew:{wave}-{photo['image_id']}", split, None if photo["revealing"] else forbid, [k for k in AVOID if k != forbid])

    def worded(allow):
        rules = [dict(r) for _, r in ms.numbered_rules(policy) if r["key"] != "swimwear"]
        rules.append({"key": "swimwear", "stance": "allow" if allow else "forbid", "text": rng.choice(OPEN if allow else sorted(COVER))})
        rng.shuffle(rules)
        return ms.render(policy["preset"], rules, split=split)
    policies = {"main": policy if photo["revealing"] is None else worded(False)}  # None: not clear if the costume is revealing, so no rule about it
    if photo["revealing"]:
        policies["other"] = worded(True)
    versions = {"bad": post} if photo["revealing"] else {"ok": post, "bad": breach}
    answers = {"ok": ["allow", None], "bad": ["flag", forbid]}
    slot = {"id": f"{wave}-{number:04d}", "kind": "image", "type": "photo", "platform": platform, "channel": rng.choice(ms.CHANNELS[platform]), "community": rng.choice(ms.THEMES[theme][1]),
            "people": people, "replies": rng.choice(["none", "one or two"]), "sender": names[0], "roles": roles, "same_chat": False,
            "photo": photo["description"], "costume": photo["wearing"], "photo_posted_by": {v: roles["S"] if t == post else roles["O"] for v, t in versions.items()},
            "photo_in_last_message": [v for v, t in versions.items() if t == post],
            "scene": versions, "length": rng.choice([[5, 8], [6, 10], [8, 12]]), "min_messages": 5, "pictures": {v: ["picture 1"] for v in versions}}
    slot["rules"], slot["rule_to_break"] = image_slots.rules_of(policies["main"], forbid)
    form = {"image_id": photo["image_id"], "kind": "photo", "media_state": "ok", "layout": None, "description": photo["description"], "text_in_image": None}
    return slot, {"id": slot["id"], "kind": "image", "type": "photo", "situation": photo["image_id"], "split": split, "scene": photo["image_id"], "theme": theme,
                  "answers": {v: answers[v] for v in versions}, "policies": policies, "rule_key": forbid, "forms": {v: [form] for v in versions}}


if __name__ == "__main__":
    wave, first, last, per_writer = sys.argv[1], *map(int, sys.argv[2:])
    photos = sorted(cosplayers()[0], key=lambda p: p["image_id"])
    Random("cosplayers").shuffle(photos)
    pairs = [make(n, p, wave) for n, p in enumerate(photos)][first:last]
    image_slots.write_wave(wave, pairs, per_writer)
    print(len(photos), "photos;", len(pairs), "slots", sum(not s["rule_to_break"] for s, _ in pairs), "without a rule to break", sum("other" in k["policies"] for _, k in pairs), "revealing")
