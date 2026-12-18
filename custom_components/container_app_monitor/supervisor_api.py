"""Unix socket helper for calling the Home Assistant Supervisor API."""
from __future__ import annotations

import os
from typing import Any

import aiohttp

SUPERVISOR_SOCKET_ENV = "SUPERVISOR_SOCKET"


def has_supervisor_socket() -> bool:
    """Return True if Supervisor's Unix socket env var is available."""
    return bool(os.environ.get(SUPERVISOR_SOCKET_ENV))


def _create_socket_session() -> aiohttp.ClientSession:
    """Create an aiohttp session bound to Supervisor's Unix socket."""
    socket_path = os.environ.get(SUPERVISOR_SOCKET_ENV)
    if not socket_path:
        raise RuntimeError(f"{SUPERVISOR_SOCKET_ENV} environment variable is not set")

    connector = aiohttp.UnixConnector(path=socket_path)
    return aiohttp.ClientSession(
        connector=connector,
        cookie_jar=aiohttp.DummyCookieJar(),
    )


async def async_supervisor_get_json(
    path: str, timeout: int = 10
) -> tuple[int, dict[str, Any]]:
    """Send a GET request over the Supervisor Unix socket and return (status, json)."""
    client_timeout = aiohttp.ClientTimeout(total=timeout)
    async with _create_socket_session() as session:
        async with session.get(
            f"http://localhost{path}", timeout=client_timeout
        ) as response:
            if response.status == 200:
                return response.status, await response.json()
            return response.status, {}


async def async_supervisor_get_text(
    path: str, timeout: int = 10
) -> tuple[int, str]:
    """Send a GET request over the Supervisor Unix socket and return (status, text)."""
    client_timeout = aiohttp.ClientTimeout(total=timeout)
    async with _create_socket_session() as session:
        async with session.get(
            f"http://localhost{path}", timeout=client_timeout
        ) as response:
            return response.status, await response.text()


async def async_supervisor_post(
    path: str, timeout: int = 30
) -> tuple[int, str]:
    """Send a POST request over the Supervisor Unix socket and return (status, text)."""
    client_timeout = aiohttp.ClientTimeout(total=timeout)
    async with _create_socket_session() as session:
        async with session.post(
            f"http://localhost{path}", timeout=client_timeout
        ) as response:
            return response.status, await response.text()