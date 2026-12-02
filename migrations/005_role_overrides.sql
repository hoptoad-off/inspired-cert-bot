-- Role decisions by name, applied on every import (participants.role_override is reset with the row).
-- Rows are added by hand in the database, not here: names are personal data.
CREATE TABLE role_overrides (
    full_name   TEXT PRIMARY KEY,
    role        TEXT NOT NULL CHECK (role IN ('attendee', 'speaker', 'volunteer')),
    reason      TEXT
);
