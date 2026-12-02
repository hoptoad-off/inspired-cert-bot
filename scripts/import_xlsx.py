"""Import the forum registration spreadsheet into Postgres.

Usage: uv run python -m scripts.import_xlsx data/participants.xlsx

Imports the registrations sheet ("Заявки (очищенные)", or "Заявки" in older files);
"Архив" holds cancelled/test registrations and is ignored.
The table mirrors the file: rows are upserted by a hash of time + name + contact, rows that
are no longer in the file are deleted (except manual "test:" rows and import_exclusions).
"""
import hashlib
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import openpyxl
import psycopg

from bot.config import DATABASE_URL
from bot.contacts import parse_contact
from bot.db import migrate_sync

TZ = ZoneInfo("Asia/Tashkent")
ROLE_BY_STATUS = {
    "Спикер": "speaker",
    "Участник": "attendee",
    "Сотрудник Oxbridge": "attendee",
    "Волонтёр": "volunteer",
    "Волонтер": "volunteer",
}


def clean(v):
    if v is None:
        return None
    v = " ".join(str(v).split())
    return v or None


NO_TOPIC = re.compile(r"тема уточняется|не указана", re.I)


def parse_topics(v) -> list[str]:
    """'[7 дек. 10:30-11:30, ауд. 471] Title | [8 дек. ...] Title 2' -> ['Title', 'Title 2']."""
    if not v or NO_TOPIC.search(str(v)):
        return []
    out = []
    for part in str(v).split(" | "):
        title = re.sub(r"^\s*\[[^\]]*\]\s*", "", part)  # "[7 дек. 10:30-11:30, ауд. 471] "
        title = clean(re.sub(r"\s*\(\d{1,2} дек[^)]*\)\s*$", "", title))  # trailing "(7 дек. 10:00–10:30)"
        title = title.strip('"«»“” ').replace('""', '"') if title else None
        if title:
            out.append(title)
    return out


def parse_time(v):
    if isinstance(v, datetime):
        return v.replace(tzinfo=TZ)
    if v:
        return datetime.strptime(str(v).strip(), "%d.%m.%Y, %H:%M").replace(tzinfo=TZ)
    return None


def main(path: str) -> list[str]:
    migrate_sync()
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb["Заявки (очищенные)"] if "Заявки (очищенные)" in wb.sheetnames else wb["Заявки"]
    header = [clean(c.value) for c in ws[1]]
    col = {name: i for i, name in enumerate(header)}
    session_cols = [i for name, i in col.items() if name and name.startswith("Выступление")]

    records, unknown_status = [], set()
    for row_no, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        get = lambda name: clean(row[col[name]]) if name in col else None  # noqa: E731
        name = get("Фамилия Имя")
        if not name:
            continue
        status = get("Статус участника")
        role = ROLE_BY_STATUS.get(status or "")
        if role is None:
            unknown_status.add(status)
            role = "attendee"
        contact = get("Контакт")
        parsed = parse_contact(contact)
        ts = get("Время (Ташкент)")
        amount = row[col["Сумма, сум"]]
        records.append({
            "import_key": hashlib.sha1(f"{ts}|{name}|{contact}".encode()).hexdigest(),
            "sheet_row": row_no,
            "registered_at": parse_time(row[col["Время (Ташкент)"]]),
            "full_name": name,
            "organization": get("Организация"),
            "position": get("Должность"),
            "city": get("Город"),
            "status_raw": status,
            "role": role,
            "contact_raw": contact,
            **parsed,
            "days": get("Дни"),
            "amount": int(amount) if amount not in (None, "") else None,
            "payment": get("Оплата"),
            "sessions": [s for i in session_cols if (s := clean(row[i]))],
            "notes": get("Заметки организаторов"),
            "sheet_talks": parse_topics(get("Тема презентации / выступления")),
        })

    cols = list(records[0].keys())
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in cols if c != "import_key")
    sql = (
        f"INSERT INTO participants ({', '.join(cols)}) "
        f"VALUES ({', '.join('%(' + c + ')s' for c in cols)}) "
        f"ON CONFLICT (import_key) DO UPDATE SET {updates}, updated_at = now()"
    )
    with psycopg.connect(DATABASE_URL) as conn:
        excluded = {r[0] for r in conn.execute("SELECT import_key FROM import_exclusions")}
        records = [r for r in records if r["import_key"] not in excluded]
        conn.cursor().executemany(sql, records)
        conn.execute(
            "UPDATE participants p SET role_override = o.role FROM role_overrides o WHERE o.full_name = p.full_name"
        )
        gone = conn.execute(
            "DELETE FROM participants WHERE import_key <> ALL(%s) AND import_key NOT LIKE 'test:%%' RETURNING full_name",
            ([r["import_key"] for r in records],),
        ).fetchall()
    report = [f"imported {len(records)} rows, skipped {len(excluded)} excluded, removed {len(gone)} rows no longer in the file"]
    if unknown_status:
        report.append(f"WARNING: unknown statuses mapped to attendee: {unknown_status}")
    return report


if __name__ == "__main__":
    print("\n".join(main(sys.argv[1] if len(sys.argv) > 1 else "data/participants_v3.xlsx")))
