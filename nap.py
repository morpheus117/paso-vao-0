"""Transporte exclusivo del servidor. Ningún dato de la consulta determina el origen."""

import asyncio, os, re
from urllib.parse import urlsplit
import httpx

FEEDS = ("STATUS", "LOCATIONS", "INCIDENTS")
ALLOWED_HOSTS = frozenset({"nap.dgt.es"})


class Failure(Exception):
    pass


async def download(name, transport=None):
    if name not in FEEDS:
        raise Failure("Recurso desconocido")
    url = os.environ.get(f"NAP_{name}_URL", "")
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or parts.netloc not in ALLOWED_HOSTS
        or not parts.path.startswith("/")
        or parts.fragment
        or parts.query
        or "\\" in url
        or any(c.isspace() for c in url)
    ):
        raise Failure("Origen o ruta no admitidos")
    limit = int(os.getenv("NAP_MAX_BYTES", "4000000"))
    timeout = float(os.getenv("NAP_TIMEOUT_SECONDS", "4"))
    if not 1 <= limit <= 4000000 or not 0.1 <= timeout <= 30:
        raise Failure("Límites inválidos")
    headers = {"Accept-Encoding": "identity"}
    token = os.getenv("NAP_BEARER_TOKEN", "")
    if token:
        if not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", token):
            raise Failure("Credencial inválida")
        headers["Authorization"] = "Bearer " + token
    async with asyncio.timeout(timeout):
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        ) as client:
            async with client.stream("GET", url, headers=headers) as r:
                if r.status_code != 200:
                    raise Failure(f"HTTP {r.status_code}")
                if r.headers.get("content-encoding", "identity") != "identity":
                    raise Failure("Codificación no admitida")
                if int(r.headers.get("content-length", "0")) > limit:
                    raise Failure("Tamaño excedido")
                data = bytearray()
                async for chunk in r.aiter_bytes():
                    if len(data) + len(chunk) > limit:
                        raise Failure("Tamaño excedido")
                    data.extend(chunk)
                return bytes(data)
