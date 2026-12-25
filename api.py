import asyncio, time, os
from fastapi import FastAPI, HTTPException, Response, Request
from fastapi.staticfiles import StaticFiles
from rules import Snapshot, now, decide, Result
from adapters import providers

from inventory import load_inventory

import logging

inventory = load_inventory()
CACHE_TTL = 30
logger = logging.getLogger("uvicorn.error")


def minute_bucket():
    return int(time.monotonic() / 60)


def reason_code(result):
    if result.status != "UNKNOWN":
        return result.status.lower()
    if result.evidence.error:
        return (
            "unmapped"
            if result.evidence.error.startswith("Panel sin")
            else "source_unavailable"
        )
    if not result.access:
        return "no_access"
    if not result.fresh:
        return "stale_or_missing"
    if not result.evidence.complete or result.evidence.incidents:
        return "partial_or_incident"
    if result.reason.startswith("Falta"):
        return "unverified_policy"
    return "ambiguous_signal"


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
        if key in cache and start - cache[key][0] < CACHE_TTL:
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


def scope(snapshot: Snapshot, corridor: str, access: str | None) -> Snapshot:
    """Solo excluir observaciones inequívocamente inventariadas en otra entrada."""
    if not access or snapshot.error:
        return snapshot
    chosen = []
    for panel in snapshot.panels:
        origin = inventory.get((corridor, panel.access), {})
        if (
            panel.corridor != corridor
            or origin.get("validated") is not True
            or panel.id not in origin.get("panels", [])
        ):
            return snapshot.model_copy(
                update={
                    "complete": False,
                    "error": "Panel sin correspondencia verificada",
                    "panels": [],
                }
            )
        if panel.access == access:
            chosen.append(panel)
    # Las incidencias globales siguen bloqueando todas las entradas.
    return snapshot.model_copy(update={"panels": chosen})


@app.get("/api/vao-status")
async def status(
    corridor: str, request: Request, response: Response, access: str | None = None
) -> Result:
    response.headers["Cache-Control"] = "no-store"
    minute = minute_bucket()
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
    result = decide(
        corridor,
        access,
        routes[corridor],
        scope(await load(corridor), corridor, access),
        frozenset(entry.get("panels", [])),
        trusted=entry.get("validated") is True,
        policy=entry.get("revision"),
    )

    code = reason_code(result)
    response.headers["X-VAO-Reason"] = code
    if result.status == "UNKNOWN":
        logger.info("vao unknown corridor=%s cause=%s", corridor, code)
    return result


if os.path.isdir("dist"):
    app.mount("/", StaticFiles(directory="dist", html=True))
