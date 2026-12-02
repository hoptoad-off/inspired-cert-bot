# speaker talks from the schedule

Date: 2026-12-01. Module: bot.

## What changed and why
- Migration 002: `talks` + `talk_speakers`. `scripts/import_talks.py` parses the two day-grid sheets (title row with a time slot, speakers in the next row, rooms from the "Аудитория" row) and fuzzy-matches speaker names to participants (`bot/names.py`, transliteration + token similarity, threshold 0.85).
- Anyone with a talk gets the speaker certificate (`cert_role`), even if the sheet says "Сотрудник Oxbridge" (11 people).
- `/check` lists the person's talks.

## What it can affect
- 24 schedule speakers are not in the registration list, so they cannot get a certificate by phone until added.
- `talk_speakers.manual` rows survive re-import; use it for hand fixes.

## Mistakes
- First matcher ignored single-token names (single first name or surname) and repeated tokens; fixed.
- not tested: no test command; checked against the local DB.
