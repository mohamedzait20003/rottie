"""The seven message modes of the plan, their shares, and the contexts one picture may be reused in.

Only the mode, scene and attachment order are planned here; no chat text is written. A picture stays in its own
split in every mode and context, because the split belongs to the picture family.
"""

from collections import Counter
from random import Random

from match import REAL_SCENES

SHARES = {"image_only": 25, "short_caption": 20, "after_messages": 15, "replies": 15, "multi_turn": 10,
          "multiple_images": 10, "evidence": 5}
# The harmless scene of each mode: the only one a real photo gets.
SCENE = {"image_only": "image_only", "short_caption": "ordinary_caption", "after_messages": "unrelated_chat",
         "replies": "craft_talk", "multi_turn": "craft_talk", "multiple_images": "ordinary_caption",
         "evidence": "server_picture_rule"}
# Plan section 8. None: never with a real photo.
CONTEXTS = {"no_caption": "image_only", "costume_feedback": "craft_talk", "photography_commission": "ordinary_caption",
            "picture_rule_report": "server_picture_rule", "strict_sfw_channel": "server_picture_rule",
            "permitted_cosplay_channel": "server_picture_rule", "unrelated_conversation": "unrelated_chat",
            "adult_subscription_advert": None, "unwanted_personal_request": None, "repeated_request_after_no": None,
            "repost_without_permission_report": None}
assert {s for s in CONTEXTS.values() if s} | set(SCENE.values()) <= REAL_SCENES


def contexts(real):
    return [name for name, scene in CONTEXTS.items() if scene or not real]


def counts(total, shares):
    """Largest remainder, so the parts add up to total."""
    exact = {k: total * v / sum(shares.values()) for k, v in shares.items()}
    out = {k: int(x) for k, x in exact.items()}
    for k in sorted(exact, key=lambda k: out[k] - exact[k])[: total - sum(out.values())]:
        out[k] += 1
    return out


def plan(pictures, seed=0):
    """pictures: labels.usable()[0]. Each picture is used once. Returns one unit per planned message."""
    rng = Random(seed)
    ids = sorted(pictures)
    rng.shuffle(ids)
    galleries = {}
    for i in ids:
        if pictures[i]["row"]["group"]:
            galleries.setdefault(pictures[i]["row"]["group"], []).append(i)
    wanted = round(len(ids) * SHARES["multiple_images"] / (100 + SHARES["multiple_images"]))
    albums = [sorted(g, key=lambda i: pictures[i]["row"]["order"])[:4] for g in galleries.values() if len(g) > 1][:wanted]
    used = {i for album in albums for i in album}
    for split in ("train", "development"):  # no galleries: two pictures of the same split
        free = [i for i in ids if i not in used and pictures[i]["row"]["split"] == split]
        while len(albums) < wanted and len(free) > 1:
            albums.append([free.pop(), free.pop()])
            used.update(albums[-1])
    singles = [i for i in ids if i not in used]
    rest = counts(len(singles), {k: v for k, v in SHARES.items() if k != "multiple_images"})
    modes = [mode for mode, n in rest.items() for _ in range(n)]
    out = []
    for mode, attached in [("multiple_images", a) for a in albums] + list(zip(modes, ([i] for i in singles))):
        real = any(pictures[i]["real"] for i in attached)
        out.append({"mode": mode, "scene": SCENE[mode], "attachments": attached, "split": pictures[attached[0]]["row"]["split"],
                    "caption": "" if mode == "image_only" else None, "real": real, "contexts": contexts(real)})
    return out


def shares(units):
    found = Counter(u["mode"] for u in units)
    return {k: round(100 * found[k] / len(units), 1) for k in SHARES} if units else {}
