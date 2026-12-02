CREATE TABLE talks (
    id            SERIAL PRIMARY KEY,
    day           DATE NOT NULL,
    time_slot     TEXT NOT NULL,
    room          TEXT,
    section       TEXT,
    title         TEXT NOT NULL,
    cert_title    TEXT,               -- manual override of the title printed on the certificate
    speakers_raw  TEXT NOT NULL,
    UNIQUE (day, time_slot, room)
);

CREATE TABLE talk_speakers (
    talk_id         INT NOT NULL REFERENCES talks(id) ON DELETE CASCADE,
    position        INT NOT NULL,
    speaker_name    TEXT NOT NULL,          -- as written in the schedule
    participant_id  INT REFERENCES participants(id) ON DELETE SET NULL,
    match_score     REAL,
    manual          BOOLEAN NOT NULL DEFAULT false,  -- participant_id set by hand, keep on re-import
    PRIMARY KEY (talk_id, position)
);
