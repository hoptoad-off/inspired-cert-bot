"""Set participants.cert_name from a CSV of manual names (full_name,cert_name).

Usage: uv run python -m scripts.apply_cert_names data/cert_names.csv
Prints every Latin name still without a manual Cyrillic version.
"""
import csv
import sys

import psycopg

from bot.config import DATABASE_URL
from bot.translit import has_latin


def main(path: str) -> list[str]:
    with open(path, newline="", encoding="utf-8") as f:
        rows = [(r["cert_name"].strip(), r["full_name"]) for r in csv.DictReader(f)]
    with psycopg.connect(DATABASE_URL) as conn:
        cur = conn.cursor()
        cur.executemany("UPDATE participants SET cert_name = %s, updated_at = now() WHERE full_name = %s", rows)
        missing = conn.execute(
            "SELECT DISTINCT full_name FROM participants WHERE cert_name IS NULL ORDER BY 1"
        ).fetchall()
    missing = [n for (n,) in missing if has_latin(n)]
    return [f"applied {len(rows)} names"] + [f"NO CYRILLIC NAME: {n}" for n in missing]


if __name__ == "__main__":
    print("\n".join(main(sys.argv[1] if len(sys.argv) > 1 else "data/cert_names.csv")))
