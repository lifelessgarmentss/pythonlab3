import os

import psycopg


NODE_URL = os.environ["NODE_URL"].rstrip("/")
PEER = os.environ.get("IPFS_PEER", "").rstrip("/")


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5)


def register():
    with connect() as db:
        db.execute("INSERT INTO peers VALUES (%s) ON CONFLICT DO NOTHING", (NODE_URL,))


def unregister():
    with connect() as db:
        db.execute("DELETE FROM peers WHERE url = %s", (NODE_URL,))


def get_peers(db):
    rows = db.execute("SELECT url FROM peers WHERE url <> %s ORDER BY url", (NODE_URL,))
    urls = [row[0] for row in rows]
    if PEER in urls:
        urls.remove(PEER)
        urls.insert(0, PEER)
    return urls


def save(db, kind, cid, data):
    db.execute(
        """INSERT INTO objects (node_url, kind, cid, data)
           VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING""",
        (NODE_URL, kind, cid, data),
    )


def load(db, kind, cid):
    row = db.execute(
        "SELECT data FROM objects WHERE node_url = %s AND kind = %s AND cid = %s",
        (NODE_URL, kind, cid),
    ).fetchone()
    if row is not None:
        return row[0]
    return None
