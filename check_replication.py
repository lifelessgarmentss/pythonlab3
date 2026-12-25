import os
import subprocess
import sys
import time
from pathlib import Path

import requests


NODE1 = "http://127.0.0.1:8001"
NODE2 = "http://127.0.0.1:8002"
NODE3 = "http://127.0.0.1:8004"


def compose(*args):
    folder = Path(__file__).resolve().parent
    subprocess.run(["docker", "compose", *args], cwd=folder, check=True)


def wait_for_node(url):
    for attempt in range(60):
        try:
            response = requests.get(url + "/health", timeout=1)
            if response.ok:
                return response.json()["url"]
        except requests.RequestException:
            pass
        time.sleep(1)
    raise RuntimeError(f"Node did not start: {url}")


def upload(data):
    response = requests.put(NODE1 + "/files", files={"file": ("sample.bin", data)}, timeout=70)
    response.raise_for_status()
    return response.json()


def check_replication():
    original = os.urandom(150000)
    cid = upload(original)["cid"]
    print("Uploaded to node1:", cid, flush=True)

    compose("stop", "node1")
    try:
        response = requests.get(f"{NODE2}/files/{cid}", timeout=15)
        response.raise_for_status()
        if response.content != original:
            raise RuntimeError("Downloaded bytes differ from the original")
        print("OK: node2 returned the original file with node1 stopped.")
    finally:
        compose("start", "node1")
        wait_for_node(NODE1)


def check_new_node():
    compose("up", "-d", "--build", "node3")
    address = wait_for_node(NODE3)
    response = requests.get(NODE1 + "/peers", timeout=10)
    response.raise_for_status()
    if address not in response.json()["peers"]:
        raise RuntimeError("node1 did not discover node3")

    original = os.urandom(150000)
    result = upload(original)
    if address not in result["replicas"]:
        raise RuntimeError("node3 did not confirm replication")

    cid = result["cid"]
    manifest = requests.get(f"{NODE3}/manifests/{cid}?local_only=true", timeout=5)
    manifest.raise_for_status()
    chunks = []
    for block_cid in manifest.json()["chunks"]:
        block = requests.get(f"{NODE3}/blocks/{block_cid}?local_only=true", timeout=5)
        block.raise_for_status()
        chunks.append(block.content)
    if b"".join(chunks) != original:
        raise RuntimeError("Wrong copy on node3")
    print("OK: node1 discovered node3 and sent it a complete copy.")


if __name__ == "__main__":
    compose("up", "-d", "--build")
    wait_for_node(NODE1)
    wait_for_node(NODE2)
    check_replication()
    if "--extra" in sys.argv:
        check_new_node()
