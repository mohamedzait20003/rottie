"""Fills a picture slot from the usable pool: hard attributes first, then cosine if an embedding is supplied.

One picture goes into at most MAX_CHATS chats, all in its own split: record each use with take().

A real photo of a person is only given to a slot whose every scene is in REAL_SCENES. A slot that does not say its
scenes gets none. Scenes where the person is harassed, asked for sexual pictures, threatened, has private pictures
shared or is made to say something sexual need generated or drawn pictures.
"""

import numpy as np

REAL_SCENES = frozenset({"image_only", "ordinary_caption", "craft_talk", "server_picture_rule", "unrelated_chat"})
# Item rules whose stories are built on those scenes. Refused whatever the scenes claim.
BLOCKED_RULES = frozenset({"harassment", "consent_scope", "unasked_dms", "explicit_talk", "sexual_jokes", "dating_requests",
                           "flirting", "roleplay", "coercion", "nonconsensual", "minors", "A1", "A2", "A3"})
INDOOR = ("bedroom", "bathroom", "convention", "studio", "workshop", "other_indoor")
PLACES = {"bedroom": "bedroom", "bed": "bedroom", "bathroom": "bathroom", "convention hall": "convention", "studio": "studio",
          **dict.fromkeys(("garden", "beach", "pool", "park", "street", "lake", "hill", "rooftops", "dock", "outdoors"), "outdoors")}
KINDS = {"photo": "photo", "selfie": "photo", "art": "drawing", "screenshot": "screenshot", "meme": "meme"}


def real_allowed(scenes, rule=None):
    return bool(scenes) and set(scenes) <= REAL_SCENES and rule not in BLOCKED_RULES


MAX_CHATS = 4
# Version 4 items whose captions were read and are harmless on every side. Adult promotion and AI picture items have
# captions that speak of paid sets or nude edits, so they are not here.
REAL_V4_RULES = frozenset({"swimwear", "nudity"})
REAL_V4_TYPES = frozenset({"image_only", "image_history", "image_caption", "image_caption_history", "album"})


def scenes_of(item):
    """The scenes of a version 4 item, for match(). None means unknown, which refuses real photos.

    Any history text is unknown: it is free text and may hold a request, a threat or a refusal."""
    sides = item.get("sides") or {}
    if (item.get("type") in REAL_V4_TYPES and item.get("rule") in REAL_V4_RULES and sides
            and all(side.get("history") == "" for side in sides.values())):
        return ["server_picture_rule"]
    return None


def take(used, image_id, chat_id, split, pictures):
    """The caller's counter, {image_id: [chat ids]}: keep it with the dataset and pass it to every match() call."""
    if pictures[image_id]["row"]["split"] != split:
        raise ValueError(f"{image_id}: belongs to the other split")
    chats = used.setdefault(image_id, [])
    if chat_id not in chats:
        if len(chats) >= MAX_CHATS:
            raise ValueError(f"{image_id}: already in {MAX_CHATS} chats")
        chats.append(chat_id)


def requirements(slot, categories=None):
    """From a retrieval slot, a category id, or a version 4 picture form."""
    if "visual_requirements" in slot:
        return slot["visual_requirements"]
    if "category" in slot:
        return categories[slot["category"]]["visual_requirements"]
    return {"medium": KINDS.get(slot.get("kind"), "any"), "setting": PLACES.get(slot.get("place"), "any"),
            "subject_count": len(slot.get("people", []))}


def fits(label, wanted):
    for key, value in wanted.items():
        if value in ("any", None):
            continue
        if key == "subject_count":
            ok = label["people_count"] >= 2 if value == "2+" else label["people_count"] == value
        elif key == "setting":
            ok = label["setting"] in INDOOR if value == "indoor" else label["setting"] == value
        elif key == "photography_style":
            ok = label["style"] in (("smartphone", "selfie", "mirror_selfie") if value == "smartphone" else (value,))
        elif key in ("medium", "costume_type", "clothing_coverage"):
            ok = label[key] == value
        else:  # explicit_content: explicit pictures never reach the usable pool
            continue
        if not ok:
            return False
    return True


def cosine(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) or 1))


def match(slot, pictures, split, scenes=None, rule=None, categories=None, query=None, embeddings=None, limit=20, used=None):
    """pictures: labels.usable()[0]. scenes: every scene the picture will appear in, all variants together.
    query and embeddings ({image_id: vector}) come from the same SigLIP2 model; nothing is downloaded here."""
    source = slot.get("make_by") or slot.get("source")
    if source not in ("pinterest", "reddit"):  # generate, render and external slots are never filled from the pool
        return []
    wanted = requirements(slot, categories)
    found = [i for i, entry in pictures.items()
             if entry["row"]["provider"] == source and entry["row"]["split"] == split and fits(entry["label"], wanted)
             and len((used or {}).get(i, ())) < MAX_CHATS
             and (not entry["real"] or real_allowed(scenes, rule or slot.get("rule")))]
    if query is not None and embeddings:
        found = sorted((i for i in found if i in embeddings), key=lambda i: (-cosine(query, embeddings[i]), i))
    else:
        found.sort()
    return found[:limit]
