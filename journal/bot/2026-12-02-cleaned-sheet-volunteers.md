# cleaned registration sheet, volunteers, sheet topics

Date: 2026-12-02. Module: bot.

## What changed and why
- Organisers sent a deduplicated file ("Заявки (очищенные)") with volunteers (status "Волонтёр") and a topic column. Import reads it; topics parsed into `participants.sheet_talks` (migration 004).
- Talks for a certificate: sheet topics first, schedule matching only as fallback (6 co-presenters have no sheet topic).
- Import now mirrors the file: rows missing from the file are deleted, except `test:` rows; exclusions still apply.
- docker-compose: `restart: unless-stopped` for the local DB.

## What it can affect
- Removing rows from the sheet removes them (and their Telegram link) from the DB on the next import.

## Mistakes
- None.
