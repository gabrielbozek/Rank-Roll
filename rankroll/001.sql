CREATE TABLE IF NOT EXISTS rankings (
    id TEXT PRIMARY KEY,
    original_csv BLOB NOT NULL,
    clips_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS active (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    ranking_id TEXT REFERENCES rankings(id),
    revision TEXT NOT NULL
);
PRAGMA user_version = 1;
