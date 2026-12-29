import re, unicodedata
from pydantic import BaseModel, AwareDatetime
from datetime import datetime, timezone
from typing import Literal


def now():
    return datetime.now(timezone.utc)


class Panel(BaseModel, strict=True):
    id: str
    corridor: str
    access: str
    observed: AwareDatetime
    text: str
    pk: str | None = None
    operational: bool = False
    pictograms: list[str] = []


class Snapshot(BaseModel, strict=True):
    panels: list[Panel] = []
    incidents: list[str] = []
    complete: bool = False
    error: str | None = None
    updated: AwareDatetime


class Result(BaseModel):
    corridor: str
    access: str | None
    source: str
    status: Literal["UNKNOWN", "SOLO", "TWO", "CLOSED", "REVERSE"]
    reason: str
    ageSeconds: float | None
    fresh: bool
    evidence: Snapshot


def parse(text):
    t = " ".join(
        unicodedata.normalize("NFKD", text.upper())
        .encode("ascii", "ignore")
        .decode()
        .split()
    )
    if any(ord(c) > 127 and c.upper() not in "ÁÉÍÓÚÜÑ" for c in text):
        return "UNKNOWN"
    t = re.sub(r"^BUS-VAO ABIERTO[ ,/]+", "", t)
    if t in ("CERRADO", "ACCESO CERRADO", "BUS-VAO CERRADO"):
        return "CLOSED"
    if t == "SENTIDO CONTRARIO":
        return "REVERSE"
    if re.fullmatch(r"SOLO VAO 2\+ OCUPANTES", t):
        return "TWO"
    if re.fullmatch(
        r"PERMITIDO (?:ETIQUETA )?0 (?:EMISIONES|EMIS\.?) (?:CON )?(?:1|UN SOLO) OCUPANTE",
        t,
    ):
        return "SOLO"
    if t in (
        "PERMITIDO 0 EMISIONES",
        "0 EMIS.",
        "VAO 2+",
        "BUS-VAO ABIERTO",
        "EXCEPTO ETIQUETA 0",
    ):
        return "INCOMPLETE"
    return "UNKNOWN"


def decide(
    corridor,
    access,
    source,
    snapshot,
    required: frozenset[str],
    trusted=False,
    policy=None,
):
    ps = snapshot.panels
    ages = [(now() - p.observed).total_seconds() for p in ps]
    fresh = (
        bool(ages)
        and all(0 <= a < 60 for a in ages)
        and 0 <= (now() - snapshot.updated).total_seconds() < 60
    )

    def result(reason, status="UNKNOWN"):
        return Result(
            corridor=corridor,
            access=access,
            source=source,
            status=status,
            reason=reason,
            ageSeconds=max(ages, default=None),
            fresh=fresh,
            evidence=snapshot,
        )

    # Solo el diagnóstico del proveedor configurado puede declarar un 503.
    if source == "DGT" and snapshot.error and "HTTP 503" in snapshot.error:
        return result(
            "Un recurso de la DGT no está disponible temporalmente (HTTP 503). "
            "No se puede confirmar el acceso."
        )
    if (
        not policy_valid(source, policy)
        or snapshot.error
        or not trusted
        or not access
        or not required
    ):
        return result("Falta una fuente validada o el inventario del acceso.")
    if not fresh:
        return result("Observación ausente o fuera de plazo.")
    if any(
        p.id not in required or p.corridor != corridor or p.access != access for p in ps
    ):
        return result("Acceso, panel o sentido dudoso.")
    states = {parse(p.text) for p in ps if p.operational and not p.pictograms}
    if "CLOSED" in states:
        return result("Cierre indicado en el acceso.", "CLOSED")
    if "REVERSE" in states:
        return result("Dirección incompatible.", "REVERSE")
    if (
        not snapshot.complete
        or snapshot.incidents
        or len(ps) != len(required)
        or {p.id for p in ps} != required
        or any(not p.operational or p.pictograms for p in ps)
    ):
        return result("Cobertura parcial, incidencia o señal sin interpretar.")
    if states == {"SOLO"}:
        return result("Todos los paneles indican 0 con un ocupante.", "SOLO")
    if states == {"TWO"}:
        return result("Ocupación mínima expresa.", "TWO")
    return result("Mensajes insuficientes o contradictorios.")


# Ausencia de revisión expresa bloquea la decisión. No hay renovación automática.
from datetime import date
from zoneinfo import ZoneInfo

POLICIES = {
    "DGT": ("BOE-A-2026-1255:C1", date(2026, 1, 30), None),
    "SCT": ("SCT-20260706", date(2026, 7, 6), None),
}


def policy_valid(source, policy):
    if source == "DEMO":
        return policy == "DEMO"
    if source not in POLICIES:
        return False
    revision, start, review_until = POLICIES[source]
    return (
        revision == policy
        and review_until is not None
        and start <= now().astimezone(ZoneInfo("Europe/Madrid")).date() <= review_until
    )
