-- Talk titles from the organisers' "Тема презентации / выступления" column (preferred over schedule matching).
ALTER TABLE participants ADD COLUMN sheet_talks TEXT[] NOT NULL DEFAULT '{}';
