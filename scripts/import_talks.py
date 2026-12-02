"""Import the two schedule sheets (day 1 / day 2) and match speakers to participants.

Usage: uv run python -m scripts.import_talks data/schedule_day1.xlsx data/schedule_day2.xlsx

Grid layout: a row with a time slot in column A holds talk titles per room; the next
non-empty row with an empty column A holds speaker names. Room numbers come from the
nearest "Аудитория" row above.
"""
import re
import sys
from datetime import date

import openpyxl
import psycopg
from psycopg.rows import dict_row

from bot.config import DATABASE_URL
from bot.db import migrate_sync
from bot.names import score, split_speakers

DAYS = [date(2026, 12, 7), date(2026, 12, 8)]
TIME = re.compile(r"^\d{1,2}[:.]\d{2}\s*-\s*\d{1,2}[:.]\d{2}$")
MATCH_THRESHOLD = 0.85


def clean(v) -> str:
    return " ".join(str(v).split()) if v is not None else ""


def room_label(v) -> str:
    s = clean(v)
    return s[:-2] if s.endswith(".0") else s


def parse_sheet(path: str, day: date) -> list[dict]:
    rows = [list(r) for r in openpyxl.load_workbook(path, data_only=True).active.iter_rows(values_only=True)]
    talks, rooms, sections = [], [], []
    for i, row in enumerate(rows):
        head = clean(row[0])
        if head == "Аудитория":
            rooms = [room_label(v) for v in row]
        elif head.startswith("Секция"):
            sections = [clean(v) for v in row]
        elif TIME.match(head) and any(clean(v) for v in row[2:]):
            speakers_row = next(
                (r for r in rows[i + 1:i + 4] if not clean(r[0]) and any(clean(v) for v in r)), None
            )
            for c in range(1, len(row)):
                title = clean(row[c])
                if not title:
                    continue
                speakers = clean(speakers_row[c]) if speakers_row and c < len(speakers_row) else ""
                talks.append({
                    "day": day, "time_slot": head,
                    "room": rooms[c] if c < len(rooms) else None,
                    "section": (sections[c] if c < len(sections) else "") or None,
                    "title": title.strip('"«»“” '), "speakers_raw": speakers,
                })
    return talks


def sheet_day(path: str) -> date | None:
    """Day from the sheet title ("day 1" / "day 2"), None if this is not a schedule file."""
    m = re.search(r"day\s*(\d)", openpyxl.load_workbook(path, read_only=True).sheetnames[0], re.I)
    return DAYS[int(m.group(1)) - 1] if m and 0 < int(m.group(1)) <= len(DAYS) else None


def main(paths: list[str]) -> list[str]:
    migrate_sync()
    talks = [t for i, path in enumerate(paths) for t in parse_sheet(path, sheet_day(path) or DAYS[i])]
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        speakers = conn.execute(
            "SELECT id, full_name FROM participants WHERE role = 'speaker'"
        ).fetchall()
        everyone = conn.execute("SELECT id, full_name, role FROM participants").fetchall()
        unmatched = []
        for t in talks:
            talk_id = conn.execute(
                """
                INSERT INTO talks (day, time_slot, room, section, title, speakers_raw)
                VALUES (%(day)s, %(time_slot)s, %(room)s, %(section)s, %(title)s, %(speakers_raw)s)
                ON CONFLICT (day, time_slot, room) DO UPDATE SET
                    section = EXCLUDED.section, title = EXCLUDED.title, speakers_raw = EXCLUDED.speakers_raw
                RETURNING id
                """, t,
            ).fetchone()["id"]
            names = split_speakers(t["speakers_raw"])
            conn.execute("DELETE FROM talk_speakers WHERE talk_id = %s AND position >= %s AND NOT manual",
                         (talk_id, len(names)))
            for pos, name in enumerate(names):
                # prefer people registered as speakers; fall back to anyone on the list
                best = max(speakers, key=lambda p: score(name, p["full_name"]), default=None)
                s = score(name, best["full_name"]) if best else 0
                if s < MATCH_THRESHOLD:
                    alt = max(everyone, key=lambda p: score(name, p["full_name"]))
                    if score(name, alt["full_name"]) > s:
                        best, s = alt, score(name, alt["full_name"])
                pid = best["id"] if s >= MATCH_THRESHOLD else None
                if pid is None:
                    unmatched.append((name, t["title"][:60], best["full_name"] if best else None, round(s, 2)))
                conn.execute(
                    """
                    INSERT INTO talk_speakers (talk_id, position, speaker_name, participant_id, match_score)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (talk_id, position) DO UPDATE SET
                        speaker_name = EXCLUDED.speaker_name,
                        participant_id = CASE WHEN talk_speakers.manual THEN talk_speakers.participant_id
                                              ELSE EXCLUDED.participant_id END,
                        match_score = EXCLUDED.match_score
                    """,
                    (talk_id, pos, name, pid, s),
                )
    return [f"imported {len(talks)} talks"] + [f"UNMATCHED {u[0]} — {u[1]}" for u in unmatched]


if __name__ == "__main__":
    print("\n".join(main(sys.argv[1:] or ["data/schedule_day1.xlsx", "data/schedule_day2.xlsx"])))
