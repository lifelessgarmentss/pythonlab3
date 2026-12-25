CREATE TABLE peers (
    url TEXT PRIMARY KEY
);

CREATE TABLE objects (
    node_url TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('blocks', 'manifests')),
    cid TEXT NOT NULL,
    data BYTEA NOT NULL,
    PRIMARY KEY (node_url, kind, cid)
);
