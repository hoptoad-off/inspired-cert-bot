"""Latin -> Cyrillic for names on certificates (fallback when no manual cert_name is set).

Tuned for Uzbek Latin (sh, ch, o', g', q, x) and English/Russian-style spellings.
"""
import re

MULTI = [
    ("shch", "щ"), ("sch", "щ"), ("yo", "ё"), ("yu", "ю"), ("ya", "я"), ("ye", "е"), ("zh", "ж"),
    ("kh", "х"), ("ts", "ц"), ("ch", "ч"), ("sh", "ш"), ("o'", "у"), ("o’", "у"), ("oʻ", "у"),
    ("g'", "г"), ("g’", "г"), ("gʻ", "г"), ("ph", "ф"), ("ia", "ия"), ("iy", "ий"),
]
SINGLE = {
    "a": "а", "b": "б", "c": "к", "d": "д", "e": "е", "f": "ф", "g": "г", "h": "х", "i": "и",
    "j": "ж", "k": "к", "l": "л", "m": "м", "n": "н", "o": "о", "p": "п", "q": "к", "r": "р",
    "s": "с", "t": "т", "u": "у", "v": "в", "w": "в", "x": "х", "y": "й", "z": "з",
    "'": "ъ", "’": "ъ", "ʼ": "ъ",
}
VOWELS = set("aeiouy")


def _word(w: str) -> str:
    low, out, i = w.lower(), [], 0
    while i < len(low):
        # word-initial "e" sounds like "э" (Elvina -> Эльвина is too clever; Erkinova -> Эркинова)
        if i == 0 and low[i] == "e":
            out.append("э"); i += 1; continue
        for lat, cyr in MULTI:
            if low.startswith(lat, i):
                out.append(cyr); i += len(lat); break
        else:
            ch = low[i]
            # "y" between consonant and consonant/end reads as "ы" (Turdiyeva handled by "ye")
            if ch == "y" and 0 < i and low[i - 1] not in VOWELS and (i + 1 == len(low) or low[i + 1] not in VOWELS):
                out.append("ы")
            else:
                out.append(SINGLE.get(ch, ch))
            i += 1
    res = "".join(out)
    return res[:1].upper() + res[1:] if res else res


def to_cyrillic(name: str) -> str:
    return re.sub(r"[A-Za-z][A-Za-z'’ʻʼ]*", lambda m: _word(m.group(0)), name)


def has_latin(s: str) -> bool:
    return bool(re.search(r"[A-Za-z]", s))
