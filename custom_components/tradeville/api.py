"""Client minimal pentru API-ul WebSocket Tradeville (doar citire)."""
from __future__ import annotations

import asyncio
from typing import Any

import logging

import aiohttp

from .const import WS_PROTOCOL, WS_URL

_LOGGER = logging.getLogger(__name__)


class TradevilleError(Exception):
    """Eroare generală de comunicare."""


class TradevilleAuthError(TradevilleError):
    """Utilizator sau parolă greșită."""


def to_rows(data: Any) -> list[dict]:
    """API-ul trimite tabelele pe coloane: {"Col": [..], ...}. Le facem rânduri."""
    if isinstance(data, dict) and data and all(isinstance(v, list) for v in data.values()):
        n = max(len(v) for v in data.values())
        return [{k: (v[i] if i < len(v) else None) for k, v in data.items()} for i in range(n)]
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    return []


class TradevilleClient:
    """O conexiune scurtă: login, cereri, închidere."""

    def __init__(self, session: aiohttp.ClientSession, user: str, password: str) -> None:
        self._session = session
        self._user = user
        self._password = password

    async def _call(self, ws: aiohttp.ClientWebSocketResponse, cmd: str, prm: dict) -> dict:
        await ws.send_json({"cmd": cmd, "prm": prm})
        while True:
            msg = await ws.receive_json(timeout=20)
            if str(msg.get("cmd", "")).lower() == cmd.lower():
                return msg

    async def fetch(self, symbols: list[str] | None = None) -> dict[str, Any]:
        """Login + portofoliu (+ cotații pentru simbolurile cerute)."""
        try:
            async with self._session.ws_connect(
                WS_URL, protocols=[WS_PROTOCOL], timeout=aiohttp.ClientWSTimeout(ws_close=20)
            ) as ws:
                r = await self._call(ws, "login", {"coduser": self._user, "parola": self._password, "demo": False})
                if not (r.get("OK") or r.get("ok")):
                    _LOGGER.warning("Tradeville login refuzat, răspuns: %s", r)
                    raise TradevilleAuthError(r.get("err") or r.get("error") or str(r)[:300])
                r = await self._call(ws, "Portfolio", {"data": None})
                if r.get("OK") is False:
                    raise TradevilleError(r.get("err") or "portofoliu indisponibil")
                result: dict[str, Any] = {"portfolio": to_rows(r.get("data")), "quotes": {}}
                for sym in symbols or []:
                    q = await self._call(ws, "Symbol", {"symbol": sym})
                    rows = to_rows(q.get("data"))
                    if rows:
                        result["quotes"][sym] = rows[0]
                return result
        except TradevilleError:
            raise
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise TradevilleError(str(err)) from err
