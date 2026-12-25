import os

import requests
from fastapi import FastAPI, HTTPException


app = FastAPI(title="Mini IPFS Uploader")
NODE_URL = os.environ.get("IPFS_NODE_URL", "http://127.0.0.1:8001").rstrip("/")


def generate_image() -> bytes:
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="320" height="160">']
    for index in range(8):
        x = index * 40
        blue = 100 + index * 20
        lines.append(
            f'<rect x="{x}" y="0" width="40" height="160" fill="rgb(32,90,{blue})"/>'
        )
    lines.append("</svg>")
    return "\n".join(lines).encode("utf-8")


@app.post("/upload", summary="Нарисовать картинку и загрузить её на первую ноду")
def upload_generated_image() -> dict[str, str]:
    filename = "stripes.svg"
    try:
        response = requests.put(
            f"{NODE_URL}/files",
            files={"file": (filename, generate_image(), "image/svg+xml")},
            timeout=70,
        )
    except requests.RequestException as error:
        raise HTTPException(503, "Первая нода недоступна") from error

    if not response.ok:
        if response.status_code == 503:
            raise HTTPException(503, response.json()["detail"])
        raise HTTPException(502, "Ошибка при загрузке картинки")

    return {"filename": filename, "cid": response.json()["cid"]}
