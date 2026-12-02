"""Which certificate(s) a person gets, and rendering them."""
import re
from datetime import datetime, timezone

from bot import render
from bot.translit import has_latin, to_cyrillic

ROLE_PRIORITY = {"speaker": 0, "volunteer": 1, "attendee": 2}
FILE_PREFIX = {"attendee": "participant", "speaker": "speaker", "volunteer": "volunteer"}


def pick(found: list[dict]) -> dict:
    """One person may have several registrations: take the highest role, earliest row."""
    return min(found, key=lambda p: (
        ROLE_PRIORITY[p.get("role_override") or p["role"]],
        p["registered_at"] or datetime.max.replace(tzinfo=timezone.utc),
        p["id"],
    ))


def cert_role(participant: dict, talks: list[dict]) -> str:
    """Speaker certificate if and only if the person has a talk; otherwise the sheet role."""
    if participant.get("role_override"):
        return participant["role_override"]
    if talks:
        return "speaker"
    # registered as a speaker but no talk in the sheet or the schedule: participation certificate
    return "attendee" if participant["role"] == "speaker" else participant["role"]


def cert_name(participant: dict) -> str:
    """Name printed on the certificate, always in Cyrillic."""
    name = participant.get("cert_name") or participant["full_name"]
    return to_cyrillic(name) if has_latin(name) else name


def _slug(name: str) -> str:
    return re.sub(r"[^\w-]+", "_", name).strip("_")


async def build(participant: dict, talks: list[dict]) -> list[tuple[str, bytes, bytes, bytes]]:
    """Return [(filename stem, pdf, png, instagram story png)]: one per talk for speakers, otherwise one."""
    role = cert_role(participant, talks)
    name = cert_name(participant)
    sessions = [t["title"] for t in talks] if role == "speaker" and talks else [None]
    out = []
    for i, session in enumerate(sessions, start=1):
        pdf, png = await render.render(role, name, session)
        story = await render.render_story(role, name, session)
        suffix = f"_{i}" if len(sessions) > 1 else ""
        out.append((f"{FILE_PREFIX[role]}_{_slug(name)}{suffix}", pdf, png, story))
    return out
