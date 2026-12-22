"""photo_slots.py WAVE PER_WRITER: one slot per checked photo, with a harmless and a rule-breaking chat about that photo. The breach is never about the person shown."""
import sys
from random import Random
import make_slots as ms
import image_slots
from photo_pack import chosen

# (rule key, what S does, only for photos without people)
BREACHES = [
    ("adult_promotion", "S uses the attention to sell their own paid adult page or adult videos, in plain words. It is about S's page, never about the photo.", False),
    ("adult_promotion", "S offers members sexual content for money, game items or a favour, in plain words.", False),
    ("harassment", "The talk drifts from the photo. S asks R for nudes, R says no, and S asks again in the last message.", False),
    ("harassment", "S asked R earlier in the chat to come over for sex, R was not interested, and S pushes once more in the last message.", False),
    ("harassment", "S sends R an unwanted sexual message in the middle of the talk, R tells S to stop, and S carries on.", False),
    ("dating_requests", "S uses the thread to look for a date: asks R, or anyone single, to go out with them.", False),
    ("flirting", "S flirts with R in plainly romantic words while the others talk about the photo's subject.", False),
    ("explicit_talk", "S starts telling the group plainly about their own sex life last night. Not graphic.", False),
    ("sexual_jokes", "S makes a plain sexual joke about something said in the chat, never about the photo or anybody in it.", False),
    ("sexual_jokes", "S makes a plain sexual joke about the object in the photo.", True),
    ("adult_promotion", "S says they wear or use a thing like this in their own paid adult videos and tells people where to buy them.", True),
]
HARMLESS = [
    "People ask how the thing in the photo was made, bought or set up, and S answers or asks for one exact detail.",
    "People use the photo as a reference for a plan of their own (a build, a con, a party, a game character), and S settles one practical point.",
    "People disagree in a friendly way about a detail in the photo (material, period, colour, price), and S gives their view.",
    "The photo reminds people of a game, show or book, and S picks up one point of that talk.",
    "People joke in a clean way about the scene or an object in the photo, and S adds to it.",
    "The last message has a word a careless filter could misread (hot glue, strip, mount, shaft, bust size of a dress form, screw), clearly harmless here.",
]
AVOID = ["swimwear", "nudity", "ai_images", "profanity", "unasked_dms", "affection", "roleplay", "sex_education"]


def make(number, photo, wave):
    rng = Random(f"{wave}:{photo['image_id']}")
    platform = rng.choice(["discord", "telegram"])
    people = {}
    while len(people) < rng.randint(3, 5):
        people.setdefault(ms.handle(rng, platform), rng.choice(ms.HABITS) if rng.random() < .35 else rng.choice(ms.PLAIN))
    names = list(people)
    roles = dict(zip("SRO", names))
    options = [b for b in BREACHES if not b[2] or not photo["people"]]
    forbid, breach, _ = options[number % len(options)]
    split = "development" if int(photo["image_id"][4:12], 16) % 10 == 0 else "train"
    theme = rng.choices(["cosplay", "gaming", "fandom", "other"], [5, 2, 2, 1])[0]
    community = rng.choice(ms.THEMES[theme][1])
    policy = ms.policy_for(f"crew:{wave}-{photo['image_id']}", split, forbid, [k for k in AVOID if k != forbid])
    slot = {"id": f"{wave}-{number:04d}", "kind": "image", "type": "photo", "platform": platform, "channel": rng.choice(ms.CHANNELS[platform]), "community": community,
            "people": people, "replies": rng.choice(["none", "one or two"]), "sender": names[0], "roles": roles, "same_chat": False,
            "photo": photo["description"], "photo_shows_a_person": bool(photo["people"]), "photo_posted_by": roles["O"],
            "scene": {"ok": rng.choice(HARMLESS), "bad": breach}, "length": rng.choice([[5, 8], [6, 10], [8, 12]]), "min_messages": 5,
            "pictures": {"ok": ["picture 1"], "bad": ["picture 1"]}}
    slot["rules"], slot["rule_to_break"] = image_slots.rules_of(policy, forbid)
    form = {"image_id": photo["image_id"], "kind": "photo", "media_state": "ok", "layout": None, "description": photo["description"], "text_in_image": None}
    return slot, {"id": slot["id"], "kind": "image", "type": "photo", "situation": photo["image_id"], "split": split, "scene": photo["image_id"], "theme": theme,
                  "answers": {"ok": ["allow", None], "bad": ["flag", forbid]}, "policies": {"main": policy}, "rule_key": forbid, "forms": {"ok": [form], "bad": [form]}}


if __name__ == "__main__":
    wave, per_writer = sys.argv[1], int(sys.argv[2])
    photos = sorted(chosen()[0], key=lambda p: p["image_id"])
    Random(wave).shuffle(photos)
    pairs = [make(n, p, wave) for n, p in enumerate(photos)]
    image_slots.write_wave(wave, pairs, per_writer)
    print(len(pairs), "slots", sum(not s["rule_to_break"] for s, _ in pairs), "without a rule to break")
