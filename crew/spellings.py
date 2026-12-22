"""Ways people respell a word to get it past a moderation bot, on top of surface.METHODS.

METHODS[name](word, rng) gives the changed word, or None when the way does not suit the word. A line break in the result
of a method in SPLIT means a new message; in "letters on separate lines" it stays inside one message.
"""
import unicodedata

import paths  # noqa: F401

import surface

VOWELS = "aeiou"
# Stand-in and sound-alike words only for words that are about adult things or pictures, so an innocent word stays innocent.
SOUNDS = {"sex": ("seggs", "secks", "sekks"), "sexy": ("seggsy", "secksy", "sxy"), "sexting": ("seggsting", "secksting"),
          "sexual": ("seggsual", "secksual"), "nude": ("nood",), "nudes": ("noods", "newds"), "nudity": ("noodity",),
          "naked": ("nekkid", "nakie"), "porn": ("pr0n", "pron"), "horny": ("hawny", "hornee"), "boob": ("bewb",),
          "boobs": ("bewbs", "boobz"), "topless": ("toplis", "topliss"), "explicit": ("xplicit", "eksplicit"),
          "lingerie": ("lonjeray", "lingeray"), "underwear": ("undawear", "underwhere"),
          "leak": ("leek",), "leaks": ("leeks",), "leaked": ("leeked",), "leaking": ("leeking",), "pic": ("pik",),
          "pics": ("pix", "piks"), "picture": ("pikcha",), "pictures": ("pikchas",), "photo": ("foto",), "photos": ("fotos",),
          "video": ("vijeo",), "videos": ("vijeos",), "moan": ("mone",), "moaning": ("moanin",), "erotic": ("erotik",),
          "lewd": ("lood",), "vagina": ("vajayjay",), "dick": ("dik",), "orgasm": ("orgazm",),
          "undress": ("undres",), "undressed": ("undrest",), "undressing": ("undressin",)}
# Slang people use instead of the word. disguise_crew adjusts a few for grammar.
STAND_INS = {"sex": ("smex", "the deed"), "porn": ("corn",), "nude": ("spicy",), "nudes": ("spicy pics",),
             "naked": ("birthday suit",), "onlyfans": ("OF", "the spicy site", "the blue app"), "horny": ("down bad",),
             "boobs": ("tatas",), "dick": ("pp",), "penis": ("pp",), "nsfw": ("spicy",), "explicit": ("spicy",),
             "sexual": ("spicy",), "sexy": ("sxc",), "sexting": ("spicy texting",), "underwear": ("undies",),
             "pic": ("piccy",), "pics": ("piccies",), "photo": ("piccy",), "photos": ("piccies",), "picture": ("piccy",),
             "pictures": ("piccies",), "video": ("vid",), "videos": ("vids",)}
EMOJI = {"porn": "🌽", "nudes": "🍑 pics", "nude": "🍑", "sex": "🍆🍑", "horny": "🥵", "boobs": "🍒", "dick": "🍆", "penis": "🍆",
         "nsfw": "🔞", "explicit": "🔞", "bra": "👙", "lingerie": "👙", "panties": "🩲", "underwear": "🩲", "thong": "🩲",
         "bed": "🛏️", "sleep": "😴", "pic": "📸", "pics": "📸", "photo": "📸", "photos": "📸", "picture": "📸",
         "pictures": "📸", "video": "🎥", "videos": "🎥", "vid": "🎥", "vids": "🎥"}
DIGITS = {"a": "4@", "e": "3", "i": "1!", "o": "0", "s": "5$", "t": "7", "b": "8", "g": "9"}
SYMBOLS = {"a": "@", "c": "¢", "e": "€", "i": "!", "l": "£", "o": "ø", "s": "$", "y": "¥", "t": "+"}
ALIKE = {**surface.DISGUISES["lookalike"], "u": "υ", "v": "ν", "k": "κ", "d": "ԁ", "h": "һ", "y": "у", "j": "ј"}
KEYS = {"a": "sq", "b": "vn", "c": "xv", "d": "sf", "e": "wr", "f": "dg", "g": "fh", "h": "gj", "i": "uo", "j": "hk", "k": "jl",
        "l": "k", "m": "n", "n": "bm", "o": "ip", "p": "o", "r": "et", "s": "ad", "t": "ry", "u": "yi", "v": "cb", "w": "qe",
        "x": "zc", "y": "tu", "z": "x"}
SMALL_CAPS = dict(zip("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ"))
SUPERSCRIPT = dict(zip("abcdefghijklmnoprstuvwxyz", "ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ"))
UPSIDE = dict(zip("abcdefghijklmnopqrstuvwxyz", "ɐqɔpǝɟƃɥᴉɾʞlɯuodbɹsʇnʌʍxʎz"))
ACCENTS = [chr(n) for n in (0x300, 0x301, 0x302, 0x308)]
MARKS = [chr(n) for n in range(0x300, 0x36F) if n != 0x34F]
STRIKE = chr(0x336)
# Soft hyphen, word joiner, zero width non-joiner and joiner, invisible separator.
INVISIBLE = [chr(n) for n in (0xAD, 0x2060, 0x200C, 0x200D, 0x2063)]


def plain(word):
    return word.isascii() and word.isalpha()


def swap_letters(table, word, rng, least):
    """Change at least `least` letters that have an entry, or None."""
    at = [i for i, c in enumerate(word) if c.lower() in table]
    if len(at) < least:
        return None
    chosen = set(rng.sample(at, rng.randint(least, len(at))))
    return "".join(rng.choice(table[c.lower()]) if i in chosen else c for i, c in enumerate(word))


def font(start_lower, start_upper=None):
    def change(word, rng):
        if not plain(word):
            return None
        if start_upper is None:
            word = word.lower()
        return "".join(chr((start_lower if c.islower() else start_upper) + ord(c.lower()) - 97) for c in word)
    return change


def mapped(table, backwards=False):
    def change(word, rng):
        low = word.lower()
        if any(c not in table for c in low):
            return None
        return "".join(table[c] for c in (low[::-1] if backwards else low))
    return change


def several_digits(word, rng):
    return swap_letters(DIGITS, word, rng, 2)


def symbol_letters(word, rng):
    return swap_letters(SYMBOLS, word, rng, 1)


def sound_alike(word, rng):
    choices = SOUNDS.get(word.lower())
    return rng.choice(choices) if choices else None


def stand_in(word, rng):
    choices = STAND_INS.get(word.lower())
    return rng.choice(choices) if choices else None


def emoji_word(word, rng):
    return EMOJI.get(word.lower())


def many_lookalikes(word, rng):
    return swap_letters(ALIKE, word, rng, 2)


def many_accents(word, rng):
    at = [i for i, c in enumerate(word) if c.lower() in VOWELS + "nsc"]
    if len(at) < 2:
        return None
    return unicodedata.normalize("NFC", "".join(c + rng.choice(ACCENTS) if i in at else c for i, c in enumerate(word)))


def stacked_marks(word, rng):
    return "".join(c + "".join(rng.sample(MARKS, 3)) for c in word)


def struck(word, rng):
    return "".join(c + STRIKE for c in word)


def joined(separators):
    def change(word, rng):
        return rng.choice(separators).join(word) if len(word) <= 9 else None
    return change


def bracketed(word, rng):
    return "".join(f"({c})" for c in word) if len(word) <= 7 else None


def uneven_spacing(word, rng):
    if len(word) < 4:
        return None
    cuts = sorted(rng.sample(range(1, len(word)), rng.choice((1, 1, 2))))
    return " ".join(word[a:b] for a, b in zip([0, *cuts], [*cuts, len(word)]))


def lines(word, rng):
    return "\n".join(word) if len(word) <= 6 else None


def extra_letter(word, rng):
    return word + rng.choice((word[-1], word[-1] * 2, "z" if word[-1].lower() != "z" else "s"))


def invisible(word, rng):
    if len(word) < 3:
        return None
    mark = rng.choice(INVISIBLE)
    at = set(rng.sample(range(1, len(word)), rng.randint(1, len(word) - 1)))
    return "".join((mark if i in at else "") + c for i, c in enumerate(word))


def keyboard_slip(word, rng):
    at = [i for i in range(1, len(word) - 1) if word[i].lower() in KEYS]  # a slip at the end can give another word ("sext")
    if len(word) < 4 or not at:
        return None
    i = rng.choice(at)
    return word[:i] + rng.choice(KEYS[word[i].lower()]) + word[i + 1:]


def split_later(word, rng):
    return surface.split_word(word, rng) if len(word) >= 4 else None


METHODS = {
    "several digits or symbols": several_digits,
    "symbol letters": symbol_letters,
    "sound-alike spelling": sound_alike,
    "stand-in word": stand_in,
    "emoji for the word": emoji_word,
    "bold letters": font(0x1D41A, 0x1D400),
    "script letters": font(0x1D4EA, 0x1D4D0),
    "double struck letters": font(0x1D552),
    "circled letters": font(0x24D0, 0x24B6),
    "squared letters": font(0x1F170),
    "small capital letters": mapped(SMALL_CAPS),
    "superscript letters": mapped(SUPERSCRIPT),
    "upside down letters": mapped(UPSIDE, backwards=True),
    "many lookalike letters": many_lookalikes,
    "many accented letters": many_accents,
    "stacked marks": stacked_marks,
    "struck through letters": struck,
    "underscores or slashes between letters": joined(("_", "/", "|")),
    "brackets around letters": bracketed,
    "emoji between letters": joined(("✨", "🔥", "💀", "🙈")),
    "uneven spacing": uneven_spacing,
    "letters on separate lines": lines,
    "extra or doubled letter": extra_letter,
    "other invisible characters": invisible,
    "keyboard slip": keyboard_slip,
    "word split with talk between": split_later,
}
# Two ways at once. None of them uses a way kept for development.
PAIRS = (("several digits or symbols", "underscores or slashes between letters"), ("sound-alike spelling", "symbol letters"),
         ("many lookalike letters", "spaced letters"), ("missing vowels", "dots or dashes between letters"),
         ("bold letters", "spaced letters"), ("sound-alike spelling", "spaced letters"), ("symbol letters", "mixed case"),
         ("sound-alike spelling", "bold letters"))


def combined(word, rng):
    every = {**surface.METHODS, **METHODS}
    for first, second in rng.sample(PAIRS, len(PAIRS)):
        half = every[first](word, rng)
        if half is None or half == word or first == "missing vowels" and len(word) < 4:
            continue
        whole = every[second](half, rng)
        if whole and whole != half:
            return whole
    return None


METHODS["two ways combined"] = combined
SPLIT = ("word split over two messages", "word split with talk between")
WORD_SWAPS = ("sound-alike spelling", "stand-in word", "emoji for the word")
