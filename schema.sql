CREATE TABLE IF NOT EXISTS repos (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    stars INTEGER,
    owner TEXT,
    url TEXT UNIQUE
);
