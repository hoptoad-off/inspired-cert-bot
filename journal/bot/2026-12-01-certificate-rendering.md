# certificate rendering

Date: 2026-12-01. Module: bot.

## What changed and why
- Approved "Diagonal" design (`bot/assets/design_source.html`) turned into a one-certificate template `bot/assets/certificate.html`; `bot/render.py` renders it to PDF + PNG with headless Chromium (Playwright, one shared browser). Fonts are bundled locally (`bot/assets/fonts`), no Google Fonts at render time.
- Names on certificates are always Cyrillic: `participants.cert_name` from `data/cert_names.csv` (`scripts/apply_cert_names.py`), fallback `bot/translit.py`.
- Speakers get one certificate per talk. The bot sends a PNG preview plus the PDF.
- Migration 003: `role_override` and `import_exclusions` so manual decisions survive re-import.
- Dockerfile installs Chromium headless shell + libatomic1.

## Considered and rejected
- Pillow/ReportLab redraw: would drift from the designer's HTML.

## What it can affect
- Image is ~1.4 GB; Railway build takes a few minutes.
- `data/cert_names.csv` is not in git (personal data): apply it to the Railway DB from a local machine.

## What did not work
- Docker build failed: playwright's node needs libatomic1 on python:3.12-slim.

## Mistakes
- Rule-based Latin->Cyrillic gave wrong names (Ирына, Эгор); all 62 current Latin names are set by hand instead.
- not tested: no test command; rendered samples locally and inside the container.

## Update: Instagram story
- `render.render_story()` renders the design's story variant "s1" (1080x1920, certificate as a tilted card); the bot sends it after the PDF.
- The design's `.story .field*` rules leaked into the nested certificate card (huge talk title over the stamp); overridden in the template.
