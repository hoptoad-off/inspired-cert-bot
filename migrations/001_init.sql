CREATE TABLE IF NOT EXISTS participants (
    id              SERIAL PRIMARY KEY,
    import_key      TEXT NOT NULL UNIQUE,          -- stable hash of the source row
    sheet_row       INT,
    registered_at   TIMESTAMPTZ,
    full_name       TEXT NOT NULL,
    cert_name       TEXT,                          -- name as printed on the certificate (manual override)
    organization    TEXT,
    position        TEXT,
    city            TEXT,
    status_raw      TEXT,
    role            TEXT NOT NULL CHECK (role IN ('attendee', 'speaker', 'volunteer')),
    contact_raw     TEXT,
    phones          TEXT[] NOT NULL DEFAULT '{}',  -- digits only, with country code
    tg_username     TEXT,                          -- lowercase, without @
    email           TEXT,
    days            TEXT,
    amount          INT,
    payment         TEXT,
    sessions        TEXT[] NOT NULL DEFAULT '{}',
    talk_title      TEXT,                          -- speakers: "[Session Title]" on the certificate
    notes           TEXT,
    tg_user_id      BIGINT,
    cert_sent_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS participants_phones_idx ON participants USING GIN (phones);
CREATE INDEX IF NOT EXISTS participants_tg_username_idx ON participants (tg_username);
CREATE INDEX IF NOT EXISTS participants_tg_user_id_idx ON participants (tg_user_id);

CREATE TABLE IF NOT EXISTS schema_migrations (
    name        TEXT PRIMARY KEY,
    applied_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
