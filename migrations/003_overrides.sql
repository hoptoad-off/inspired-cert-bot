-- Manual decisions that must survive re-imports of the registration sheet.
ALTER TABLE participants ADD COLUMN role_override TEXT
    CHECK (role_override IN ('attendee', 'speaker', 'volunteer'));

CREATE TABLE import_exclusions (
    import_key  TEXT PRIMARY KEY,
    full_name   TEXT,
    reason      TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
