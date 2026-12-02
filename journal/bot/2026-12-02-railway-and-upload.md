# Railway setup and admin file upload

Date: 2026-12-02. Module: bot.

## What changed and why
- Railway project `inspired-cert-bot` (Postgres + empty `bot` service, `DATABASE_URL`, `ADMIN_IDS` set). The Railway account cannot see the GitHub repo, and its Postgres has no public URL, so data cannot be imported from a laptop.
- Admins load data by sending files to the bot: registrations .xlsx, a day schedule .xlsx (detected by the "day N" sheet title) or `cert_names.csv`. The import scripts now return report lines instead of printing.
- Migration 005 `role_overrides` (by name), applied on every import. Registered speakers with no talk get the participation certificate.

## What it can affect
- Upload order on a fresh DB: registrations, then names, then both schedules (matching needs the participants).

## Mistakes
- None.
