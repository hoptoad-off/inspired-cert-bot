# Inspired Tashkent 2026 — certificate bot

Telegram bot that finds a forum participant in the registration list and sends them a certificate.

Most contacts in the list are phone numbers, and a bot cannot message by phone. So the flow is:
the person presses /start → shares their phone with the button → the bot looks the number up
(falls back to their @username for people who registered with one) → sends the certificate *(rendering: TODO, `bot/certificates.py`)*.

## Local setup

```bash
cp .env.example .env          # fill BOT_TOKEN
docker compose up -d          # Postgres on localhost:5433
uv sync
uv run python -m scripts.import_xlsx data/participants_v3.xlsx  # table mirrors the file; re-run after list updates
uv run python -m scripts.import_talks      # schedule grids, fallback for talks without a topic in the sheet
uv run python -m scripts.apply_cert_names  # Cyrillic names for certificates (data/cert_names.csv)
uv run python -m bot.main
```

`data/` and `*.xlsx` are git-ignored: the list contains personal data.

## Roles

| Sheet status        | role       |
|---------------------|------------|
| Спикер              | speaker    |
| Участник            | attendee   |
| Сотрудник Oxbridge  | attendee   |
| Волонтёр            | volunteer  |

## Railway

Deploys from the `Dockerfile`. Add a Postgres plugin and set `BOT_TOKEN`, `DATABASE_URL`
(`${{Postgres.DATABASE_URL}}`), `ADMIN_IDS`. Migrations run on start.
