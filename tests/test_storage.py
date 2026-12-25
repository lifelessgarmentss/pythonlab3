from io import BytesIO

from ipfs_node.storage import assemble_file, make_cid, make_manifest, split_chunks


def test_split_chunks():
    file = BytesIO(b"abcdefgh")
    assert list(split_chunks(file, size=3)) == [b"abc", b"def", b"gh"]


def test_exact_chunk_size():
    assert list(split_chunks(BytesIO(b"abc"), size=3)) == [b"abc"]


def test_cid():
    expected = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert make_cid(b"abc") == expected


def test_assemble_file():
    first = make_cid(b"abc")
    second = make_cid(b"def")
    blocks = {first: b"abc", second: b"def"}
    manifest = make_manifest([second, first, second])

    def read_block(cid):
        return blocks[cid]

    assert assemble_file(manifest, read_block) == b"defabcdef"


def test_empty_file():
    assert list(split_chunks(BytesIO(b""))) == []
    assert assemble_file(make_manifest([]), {}.get) == b""
