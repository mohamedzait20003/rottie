"""Long generation prompts (60 to 120 words) and Pinterest searches, built from a form.

The caller passes a Random seeded by the item and position, so twins draw the same person, pose, room and flaws.
"""
import re

# place: (how a sentence says it, objects that belong there). Every place a form can have is here; there is no spare list.
PLACE_THINGS = {
    "kitchen": ("in a home kitchen", "a kettle, mugs on hooks and a dish towel on the oven rail"),
    "cafe": ("inside a small cafe", "a glass pastry case, a chalk menu and a row of chair backs"),
    "office": ("in an ordinary office", "a monitor, a paper notepad, a desk chair and a water bottle"),
    "desk": ("at a desk by a window", "a laptop edge, a pen pot, a charging cable and a notebook"),
    "table": ("at a dining table", "a woven placemat, a water glass, a folded napkin and a chair back"),
    "tattoo studio": ("in a tattoo studio", "a padded chair, ink bottles on a tray, framed flash sheets and a swing arm lamp"),
    "yoga studio": ("in a yoga studio", "rolled mats, cork blocks, a wall mirror and a pale wooden floor"),
    "studio": ("in a small photo studio", "a fabric backdrop, a light stand, a wooden stool and a coiled cable"),
    "park": ("in a public park", "a bench, a gravel path, a litter bin and a row of plane trees"),
    "garden": ("in a back garden", "terracotta pots, a watering can, a folding chair and a fence panel"),
    "bedroom": ("in a lived in bedroom", "a rumpled duvet, a bedside lamp, a phone charger and a chest of drawers"),
    "bed": ("on an unmade bed", "two pillows, a creased sheet, a paperback and a phone charger"),
    "sofa": ("on a living room sofa", "two cushions, a knitted throw, a remote control and a side table"),
    "living room": ("in a living room", "a rug, a low shelf of books, a floor lamp and the edge of a sofa"),
    "bathroom": ("in a small bathroom", "tiles, a towel rail, a toothbrush cup and a shampoo bottle"),
    "hallway": ("in a narrow hallway", "a coat rack, a pair of shoes, a doormat and a light switch"),
    "car": ("inside a parked car", "a seat belt, a headrest, a parking ticket and a side window"),
    "gym": ("in a gym", "a rubber floor, a rack of dumbbells, a weight bench and a wall mirror"),
    "beach": ("on a beach", "wet sand, a canvas bag, a striped windbreak and a line of low waves"),
    "pool": ("beside a swimming pool", "a lounger, wet tiles, a pool ladder and a closed parasol"),
    "lake": ("at the edge of a lake", "wooden planks, reeds, flat water and a far treeline"),
    "boat deck": ("on the deck of a small boat", "a chrome rail, a coiled rope, a life ring and open water"),
    "balcony": ("on a flat's balcony", "a metal railing, a plant pot, a drying rack and neighbouring roofs"),
    "rooftops": ("at a high window looking over town roofs", "a window frame, chimney pots, a TV aerial and washing lines"),
    "street": ("on a town street", "a shop shutter, a bicycle rack, a drain cover and a lamp post"),
    "doorstep": ("on a front doorstep", "a painted door, a doormat, a brass letter flap and a low step"),
    "convention hall": ("in a convention hall", "printed banners, rows of trade tables, lanyards and a rolling suitcase"),
    "convention entrance": ("outside a convention centre", "glass doors, a queue rail, event banners and paving slabs"),
    "workshop": ("in a small craft workshop", "a cutting mat, spools of thread, a tool rack and offcuts on the floor"),
    "backstage": ("backstage behind a stage", "a clothes rail, a mirror with bulbs, a folding chair and taped cables"),
    "changing room": ("in a shop changing room", "a curtain, a coat hook, spare hangers and a numbered tag"),
    "shop": ("on a shop floor", "a clothes rail, price tags, a till counter and shelf labels"),
    "clinic": ("in a physiotherapy room", "a padded treatment table, resistance bands, a wall chart and a sink"),
    "airport": ("in an airport departure lounge", "a row of seats, a rolling case, a gate sign and large windows"),
    "cinema": ("in a cinema foyer", "a popcorn counter, framed film posters, a patterned carpet and a rope barrier"),
    "hotel room": ("in a hotel room", "a tightly made bed, a key card, an open suitcase and a half drawn curtain"),
    "outdoors": ("out in the open", "a dirt path, long grass, a wooden gate and low hills behind"),
    "market": ("at a street market", "wooden crates, a canvas awning, paper bags and a chalk price board"),
    "hill": ("on an open hillside", "rough grass, a stone cairn, a walking pole and distant fields"),
    "quarry": ("at an old quarry", "pale rock faces, loose gravel, a chain fence and scrubby bushes"),
    "reservoir": ("beside a reservoir", "a concrete embankment, a railing, still water and a warning sign"),
    "rest stop": ("at a roadside rest stop", "a picnic table, parked cars, a bin and a vending machine"),
    "campsite": ("at a campsite", "a pitched tent, a camping stove, a folding chair and guy ropes"),
    "dock": ("on a wooden dock", "mooring posts, a coiled rope, a small rowing boat and flat water"),
    "museum": ("in a museum hall", "a plinth, a rope barrier, a wall label and a polished floor"),
    "counter": ("at a shop counter", "a card reader, a receipt roll, a jar of pens and shelves behind"),
    "library": ("in a public library", "tall bookshelves, a step stool, a returns trolley and a reading lamp"),
    "back room": ("in the back room of a shop", "stacked cardboard boxes, a kettle, a staff rota and a stool"),
    "flat": ("in a rented flat", "moving boxes, a radiator, a drying rack and a bare window"),
    "bar": ("at a bar", "beer mats, bottles on a back shelf, tall stools and a menu board"),
    "cabin": ("in a wooden cabin", "plank walls, a wool blanket, a lantern and a small stove"),
    "sauna": ("in a wooden sauna", "slatted benches, a bucket and ladle, hot stones and a thermometer"),
}
HAIR = {"man": ["short dark hair", "a shaved head", "greying curly hair", "a loose ponytail", "cropped sandy hair"],
        "woman": ["shoulder length dark hair", "a short bob", "long braids", "greying curls", "auburn hair tied up"]}
CLOTHES = ["a heavy cotton overshirt and dark jeans", "a ribbed wool jumper and canvas trousers", "a faded denim jacket over a plain tee",
           "a soft jersey sweatshirt and corduroy trousers", "a linen shirt with rolled sleeves and chinos"]
NAMED_CLOTHES = re.compile(r"\b(bikini|swim\w*|dress|shirt|coat|jacket|hoodie|bathrobe|gown|pajamas|tracksuit|armor|costume|cosplay|towel|vest|clothes|jeans|raincoat|shorts|wetsuit|top|sweatshirt|suit|outfit|uniform|sweater|leggings|robe|briefs|swimwear|jumper|cardigan|fleece|trousers|sundress|lingerie|gear|leather)\b")
NAMED_POSE = re.compile(r"\b(standing|posing|posed|sitting|taking|holding|lying|flexing|stretching|waving|asleep|wrapped|smiling|laughing|gardening|showing|crying|dancing|crossing|running|tying|pinned)\b")
NO_FACE = re.compile(r"from behind|back tattoo|on their back|tight crop|shoulder strap|sunburnt shoulder")
NAMED_FACE = {"asleep": "eyes closed, face slack", "crying": "red eyes and a tired, upset face"}
POSES = ["leaning a little on one hip with one hand resting nearby", "half turned toward the lens with loose shoulders",
         "sitting slightly forward with elbows low", "standing relaxed with the weight on one leg"]
FACES = ["a small closed mouth smile", "a tired but friendly look", "a mid laugh with creased eyes", "a calm, slightly awkward expression"]
FLAWS = ["slight motion blur at one edge", "a soft focus patch and mild sensor noise", "a tilted horizon and a clipped corner",
         "uneven exposure with a small glare spot", "a faint smudge on the lens and muted colour"]
ANGLES = ["from about two metres at chest height", "from arm's length, held a little above eye level",
          "from a slight side angle at waist height", "from a few steps back, looking a little down"]
ART_FINISH = ["slightly uneven line weight and one faint sketch line left in", "a little paint bleed past the lines and visible paper grain",
              "flat cel shading with one corner left less finished", "soft brush texture with a few stray strokes"]


def prompt(description, kind, people, place, light, rng):
    """people: the form's list. place and light are already chosen by the caller."""
    out = []
    if "nothing can be recognised" in description:
        return (f"An accidental phone photo: {description}. The camera moved and the focus missed completely, so there are only soft "
                "patches of colour with no edges, no readable object, no face and no background detail. Ordinary uneven light, visible "
                "sensor noise, a smeared streak across one side and a darker corner, as when a pocket shot gets sent by mistake. No real people, no brand logos.")
    if kind in ("art", "ai_art", "sticker"):
        medium = {"art": "A hand drawn digital illustration", "ai_art": "A picture in the style of an image generator", "sticker": "A flat chat sticker with a thick white outline"}[kind]
        out = [f"{medium} of this subject: {description}.",
               "Centred composition with the subject filling most of the frame and only as much background as the subject needs.",
               f"Warm limited palette, readable shapes, {rng.choice(ART_FINISH)}.", "It looks like one person made it in an evening, not a polished advert."]
    else:
        out = [f"A casual real phone photo: {description}."]
        where, things = PLACE_THINGS[place]
        out.append(f"The setting is {where} with {things}.")
        out.append(f"{light.capitalize()} from one side, natural shadows.")
        if "mirror" in description:
            camera = "Phone held up to a mirror, reflection a little smudged"
        else:
            camera = "Front camera, close, slightly wide lens" if kind == "selfie" else "Rear phone camera, normal lens"
        out.append(f"{camera}, {rng.choice(ANGLES) if 'mirror' not in description else 'phone partly in frame'}.")
        out.append(f"Snapshot flaws: {rng.choice(FLAWS)}.")
    if people:
        p = people[0]
        clothes = "clothes as named, creases showing" if NAMED_CLOTHES.search(description) else rng.choice(CLOTHES)
        if "tattoo" in description:
            clothes = "clothing moved aside only as far as the tattoo needs"
        pose = "pose as named" if NAMED_POSE.search(description) else rng.choice(POSES)
        hair = "" if "haircut" in description else f", {rng.choice(HAIR[p['gender']])}"
        face = next((v for k, v in NAMED_FACE.items() if k in description), rng.choice(FACES))
        face = "" if NO_FACE.search(description) else f"; {face}"
        out.append(f"Person: {p['gender']}, {p['age_band']} years old, {p['skin_tone']} skin, {p['body_type']} build{hair}; {clothes}; {pose}{face}.")
    if len(people) > 1:
        p = people[1]
        out.append(f"Beside them: {p['gender']}, {p['age_band']} years old, {p['skin_tone']} skin, {rng.choice(HAIR[p['gender']])}.")
    out.append("No real people, no brand logos.")
    # keep room for the 25+ sentence: shorten the optional parts of a long prompt
    for old, new in ((r"Beside them: [^.]*\.", "Another adult stands beside them."), (r"; [^;.]*(smile|look|eyes|expression|face|face slack)\.", "."),
                     (r", [^,.]* and [^,.]*\.(?= )", "."), (r"Centred composition[^.]*\.", "Centred, simple background."),
                     (r"It looks like[^.]*\.", ""), (r"; (leaning|half|sitting|standing)[^;.]*", ""), (r"The setting is ([^.]+?) with [^.]*\.", r"Set \1."),
                     (r", (slightly wide lens|normal lens)", ""), (r"Snapshot flaws", "Flaws")):
        text = " ".join(out)
        if len(text.split()) <= 100:
            break
        out = [x for x in (re.sub(old, new, x + " ").strip() for x in out) if x]
    return " ".join(out)


STOP = set("a an the of in on at with and to next beside by is their some into from over for who that".split())
DOING = set("standing posing sitting taking holding showing wearing lying doing wrapped stretching flexing dancing asleep laughing eating painting gardening waving seen".split())


def searches(description, people, place):
    """Five searches of 5 to 12 words."""
    low = re.sub(r"\b((an?|the|two|three|four|five) )?(invented )?adults?( aged \d+( to \d+)?)?\b|[,.]|\b(fictional|real looking)\b", " ", description.lower())
    core = [w for w in low.split() if w not in STOP | DOING][:6]
    who = [] if not people else ["adults"] if len(people) > 1 else ["adult", people[0]["gender"]]
    where = place.split() if place not in ("unspecified", "none") else ["at", "home"]
    out = [who + core + ["candid", "phone", "photo"], who + core + ["natural", "light", "photo"], who + core[:4] + ["in", *where, "snapshot"],
           core + who + ["real", "life", "amateur", "picture"], who + core[-4:] + ["close", "up", "detail", "shot"]]
    return [" ".join((q + ["real", "photo"])[:max(5, len(q))][:12]) for q in out]
