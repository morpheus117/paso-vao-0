import asyncio, time, os
from fastapi import FastAPI, HTTPException, Response, Request
from fastapi.staticfiles import StaticFiles
from rules import Snapshot, now, decide, Result
from adapters import providers

import json
from pathlib import Path

inventory = {
    (a["route"], a["id"]): a for a in json.loads(Path("inventory.json").read_text())
}
app = FastAPI(title="¿Paso VAO 0?")
routes = {
    "A6-IN": "DGT",
    "A6-OUT": "DGT",
    "GR-UP": "DGT",
    "GR-DOWN": "DGT",
    "C58-IN": "SCT",
    "C58-OUT": "SCT",
}
locks = {k: asyncio.Lock() for k in routes}
cache = {}
hits = {}


async def load(key):
    async with locks[key]:
        start = time.monotonic()
        if key in cache and start - cache[key][0] < 60:
            return cache[key][1]
        try:
            snap = await asyncio.wait_for(
                providers[routes[key]].fetch(key),
                float(os.getenv("NAP_TIMEOUT_SECONDS", "4")),
            )
        except Exception:
            snap = Snapshot(updated=now(), error="Error de lectura o tiempo agotado")
        cache[key] = (start, snap)
        return snap


@app.get("/api/vao-status")
async def status(
    corridor: str, request: Request, response: Response, access: str | None = None
) -> Result:
    response.headers["Cache-Control"] = "no-store"
    minute = int(time.monotonic() / 60)
    ip = request.client.host
    if minute not in hits:
        hits.clear()
        hits[minute] = {}
    block = hits[minute]
    block[ip] = block.get(ip, 0) + 1
    if block[ip] > 60:
        raise HTTPException(429, "Demasiadas consultas")
    if corridor not in routes or (
        access is not None and (corridor, access) not in inventory
    ):
        raise HTTPException(422, "Ruta o acceso sin inventariar")
    entry = inventory.get((corridor, access), {})
    return decide(
        corridor,
        access,
        routes[corridor],
        await load(corridor),
        frozenset(entry.get("panels", [])),
        trusted=entry.get("validated") is True,
        policy=entry.get("revision"),
    )


if os.path.isdir("dist"):
    app.mount("/", StaticFiles(directory="dist", html=True))
