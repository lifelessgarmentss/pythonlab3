import hashlib
import json
import re


CHUNK_SIZE = 64 * 1024


def split_chunks(file, size=CHUNK_SIZE):
    while True:
        chunk = file.read(size)
        if not chunk:
            break
        yield chunk


def make_cid(data):
    return hashlib.sha256(data).hexdigest()


def valid_cid(cid):
    return re.fullmatch(r"[0-9a-f]{64}", cid) is not None


def make_manifest(chunk_ids):
    return json.dumps({"chunks": chunk_ids}, separators=(",", ":")).encode("utf-8")


def assemble_file(manifest, read_block):
    chunks = []
    for cid in json.loads(manifest)["chunks"]:
        chunks.append(read_block(cid))
    return b"".join(chunks)
