# phone-first flow and admin /check

Date: 2026-12-01. Module: bot.

## What changed and why
- /start only shows the "share phone" button; lookup is by phone, with fallback to the sender's @username (≈45 people registered with a username).
- `send_certificate()` extracted; `certificates.pick()` picks one row per person (speaker > volunteer > attendee).
- Admin `/check <phone|@username>` previews what a person gets without linking or marking sent — needed to test real people whose phones the admin cannot share. `/id` shows the caller's Telegram ID for `ADMIN_IDS`.
- Contact lookups are logged.

## What it can affect
- `/check` is gated by `ADMIN_IDS`; empty `ADMIN_IDS` means nobody can use it.

## Mistakes
- `pick()` crashed on rows with NULL `registered_at` (compared datetime to 0); fixed.
- not tested: no test command; checked by importing the module and querying the local DB.
