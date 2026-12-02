"""Fuzzy person-name matching between the schedule and the registration list."""
import re
from difflib import SequenceMatcher

# Latin -> Cyrillic is too lossy; we only compare within the same script, plus a crude transliteration
TRANSLIT = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z",
    "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
})


def tokens(name: str) -> list[str]:
    name = name.lower().replace("ё", "е")
    toks = re.findall(r"[a-zа-я]+", name)
    out = []
    for t in toks:
        t = t.translate(TRANSLIT)
        if len(t) > 1 and t not in out:  # drop initials and repeats ("Ivan Petrov Ivan Petrov")
            out.append(t)
    return out


def _tok_sim(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def score(a: str, b: str) -> float:
    """~1.0 when two of the name tokens (surname + first name, any order) match."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    sims = sorted((max(_tok_sim(x, y) for y in tb) for x in ta), reverse=True)
    top = sims[:2]
    if min(len(ta), len(tb)) == 1:
        # one side is a lone name/surname ("Ivan", "Petrov"): weaker evidence, cap below an exact pair
        return 0.86 if top[0] >= 0.95 else top[0] * 0.5
    return sum(top) / 2


def split_speakers(raw: str) -> list[str]:
    parts = re.split(r",|;|\n| и ", raw)
    return [" ".join(p.split()) for p in parts if len(" ".join(p.split())) > 2]
