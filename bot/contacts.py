"""Normalisation of the free-form "Контакт" column."""
import re

TG_LINK = re.compile(r"(?:https?://)?(?:t\.me|telegram\.me)/@?([A-Za-z0-9_]{4,32})", re.I)
TG_HANDLE = re.compile(r"@?([A-Za-z][A-Za-z0-9_]{3,31})")
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def normalize_phone(raw: str) -> str | None:
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 9:  # local Uzbek number without country code
        digits = "998" + digits
    elif len(digits) == 11 and digits.startswith("8"):  # Russian 8XXXXXXXXXX
        digits = "7" + digits[1:]
    return digits if 10 <= len(digits) <= 15 else None


def parse_contact(raw: str | None) -> dict:
    """Return {'phones': [...], 'tg_username': str|None, 'email': str|None}.

    Handles mixed values like "@nick / 79061234567" or "Telegram @nick".
    """
    out = {"phones": [], "tg_username": None, "email": None}
    if not raw:
        return out
    rest = str(raw).strip()
    if m := EMAIL.search(rest):
        out["email"] = m.group(0).lower()
        rest = rest.replace(m.group(0), " ")
    if m := TG_LINK.search(rest) or re.search(r"@([A-Za-z0-9_]{4,32})", rest):
        out["tg_username"] = m.group(1).lower()
        rest = rest.replace(m.group(0), " ")
    rest = re.sub(r"(?i)telegram|tg|телеграм", " ", rest).strip()
    if not out["tg_username"] and TG_HANDLE.fullmatch(rest) and not re.search(r"\d{5}", rest):
        out["tg_username"] = rest.lstrip("@").lower()
        return out
    for part in re.split(r"[,;/]", rest):
        if phone := normalize_phone(part):
            out["phones"].append(phone)
    return out
