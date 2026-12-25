import json
from contextlib import asynccontextmanager

import requests
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import Response

from . import database
from .storage import assemble_file, make_cid, make_manifest, split_chunks, valid_cid


@asynccontextmanager
async def lifespan(app):
    database.register()
    try:
        yield
    finally:
        database.unregister()


app = FastAPI(title="Mini IPFS", lifespan=lifespan)


@app.get("/health", summary="Проверить, что нода запущена")
def health():
    return {"url": database.NODE_URL}


@app.get("/peers", summary="Показать доступных соседей")
def peers():
    with database.connect() as db:
        addresses = database.get_peers(db)

    online = []
    for url in addresses:
        try:
            if requests.get(url + "/health", timeout=2).ok:
                online.append(url)
        except requests.RequestException:
            continue
    return {"node": database.NODE_URL, "peers": online}


def get_data(db, kind, cid, local_only=False):
    if not valid_cid(cid):
        raise HTTPException(400, "Неверный формат CID")

    data = database.load(db, kind, cid)
    if data is not None:
        return data

    if local_only:
        raise HTTPException(404, "На этой ноде данных нет")

    unavailable = False
    for url in database.get_peers(db):
        try:
            response = requests.get(f"{url}/{kind}/{cid}?local_only=true", timeout=5)
            if response.status_code == 404:
                continue
            response.raise_for_status()
        except requests.RequestException:
            unavailable = True
            continue

        data = response.content
        if make_cid(data) == cid:
            database.save(db, kind, cid, data)
            return data
        unavailable = True

    if unavailable:
        raise HTTPException(503, "Не удалось получить данные у соседей")
    raise HTTPException(404, "CID не найден")


@app.put("/files", summary="Сохранить файл и передать его соседям")
def upload_file(file: UploadFile):
    with database.connect() as db:
        chunk_ids = []
        for chunk in split_chunks(file.file):
            block_cid = make_cid(chunk)
            database.save(db, "blocks", block_cid, chunk)
            chunk_ids.append(block_cid)

        manifest = make_manifest(chunk_ids)
        cid = make_cid(manifest)
        database.save(db, "manifests", cid, manifest)
        addresses = database.get_peers(db)

    copies = []
    for url in addresses:
        try:
            response = requests.post(f"{url}/internal/replicate/{cid}", timeout=30)
            response.raise_for_status()
            copies.append(url)
        except requests.RequestException:
            continue

    if not copies:
        raise HTTPException(503, {"message": "Сохранено только локально", "cid": cid})
    return {"cid": cid, "replicas": copies}


@app.post("/internal/replicate/{cid}", summary="Получить манифест и все его блоки")
def replicate_file(cid: str):
    with database.connect() as db:
        manifest = get_data(db, "manifests", cid)
        for block_cid in json.loads(manifest)["chunks"]:
            get_data(db, "blocks", block_cid)
    return {"cid": cid}


@app.get("/files/{cid}", summary="Скачать файл", response_class=Response)
def download_file(cid: str):
    with database.connect() as db:
        manifest = get_data(db, "manifests", cid)

        def read_block(block_cid):
            return get_data(db, "blocks", block_cid)

        data = assemble_file(manifest, read_block)

    return Response(
        data,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{cid}.bin"'},
    )


@app.get("/manifests/{cid}", summary="Посмотреть манифест")
def get_manifest(cid: str, local_only: bool = False):
    with database.connect() as db:
        data = get_data(db, "manifests", cid, local_only)
    return Response(data, media_type="application/json")


@app.get("/blocks/{cid}", summary="Скачать один блок", response_class=Response)
def get_block(cid: str, local_only: bool = False):
    with database.connect() as db:
        data = get_data(db, "blocks", cid, local_only)
    return Response(data, media_type="application/octet-stream")
