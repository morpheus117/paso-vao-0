"""Extractor exploratorio. Ningún registro bruto puede otorgar permiso."""

import json, asyncio, re
from defusedxml.ElementTree import fromstring
from typing import Protocol
from rules import Snapshot, now


def inspect_feed(data: bytes):
    if len(data) > 4_000_000:
        raise ValueError("Tamaño")
    if data.lstrip().startswith(b"{"):
        obj = json.loads(data)
        if obj.get("profile") != "demo-3.x":
            raise ValueError("Perfil")
        return obj["records"]
    root = fromstring(data, forbid_dtd=True)
    for e in root.iter():
        e.tag = e.tag.split("}")[-1]
    version = root.get("modelBaseVersion", "")
    if version == "2.3" and root.tag == "d2LogicalModel":
        kinds = {"vms", "situationRecord", "vmsUnitRecord"}
    elif re.fullmatch(r"3(?:\.[0-9]+)?", version) and root.tag in {
        "payload",
        "payloadPublication",
        "d2LogicalModel",
        "messageContainer",
    }:
        kinds = {"vmsStatus", "situationRecord", "vmsUnitRecord"}
    else:
        raise ValueError("Perfil desconocido")
    boundaries = kinds | {"vms", "vmsStatus"}

    def owned(node):
        for child in node:
            if child.tag not in boundaries:
                yield child
                yield from owned(child)

    fields = {
        "lines": ["vmsTextLine", "textLine"],
        "icons": ["pictogramCode", "pictogramType"],
        "direction": ["directionBound", "direction"],
        "pk": ["kilometrePoint", "distanceAlong"],
        "restriction": ["roadOrCarriagewayOrLaneManagementType", "restrictionType"],
        "incident": ["accidentType", "generalPublicComment"],
        "times": ["timeLastSet", "situationRecordVersionTime"],
        "road": ["roadNumber"],
        "state": ["vmsWorking", "vmsFault"],
    }
    for_record = []
    for e in root.iter():
        if e.tag not in kinds:
            continue
        record = {"kind": e.tag, "id": e.get("id"), "index": e.get("vmsIndex")}
        nodes = list(owned(e))
        for k, names in fields.items():
            record[k] = [
                "".join(x.itertext())
                for x in nodes
                if x.tag in names and not any(y.tag in boundaries for y in x.iter())
            ]
        for_record.append(record)
    return for_record


class Provider(Protocol):
    async def fetch(self, corridor: str) -> Snapshot: ...


class Disabled:
    async def fetch(self, corridor):
        return Snapshot(updated=now(), error="Proveedor sin configurar")


class SCT(Disabled):
    pass


class Euskadi(Disabled):
    pass


import os, httpx
from nap import download, Failure, FEEDS


class DGT(Disabled):
    def __init__(self, transport=None):
        self.transport = transport

    async def diagnose(self, name):
        try:
            data = await download(name, self.transport)
            if data.lstrip().startswith(b"{"):
                raise Failure("JSON solo de prueba")
            records = await asyncio.to_thread(inspect_feed, data)
            return f'{len(records)} candidatos, {sum(bool(r.get("lines")) for r in records)} con texto'
        except Failure as err:
            return str(err)
        except (TimeoutError, httpx.TimeoutException):
            return "Tiempo agotado"
        except Exception:
            return "Error de configuración, conexión o formato"

    async def fetch(self, corridor):
        names = [n for n in FEEDS if os.getenv(f"NAP_{n}_URL")]
        if not names:
            return await super().fetch(corridor)
        results = await asyncio.gather(*(self.diagnose(n) for n in names))
        summary = " · ".join(f"{n} {r}" for n, r in zip(names, results))
        return Snapshot(
            updated=now(), error="Diagnóstico global sin validar · " + summary
        )


providers = {"DGT": DGT(), "SCT": SCT(), "Gobierno Vasco": Euskadi()}
