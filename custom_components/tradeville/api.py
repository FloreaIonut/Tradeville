"""Client minimal pentru API-ul WebSocket Tradeville (doar citire)."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp

from .const import QUOTE_FIELDS, WS_PROTOCOL, WS_URL

_LOGGER = logging.getLogger(__name__)

MSG_TIMEOUT = 20  # secunde pentru un răspuns
TOTAL_TIMEOUT = 60  # secunde pentru login + portofoliu (se adaugă ~1 s pe simbol)
PACE = 0.6  # pauză între comenzi: Tradeville permite max. 20 de comenzi în 10 secunde


class TradevilleError(Exception):
    """Eroare generală de comunicare."""


class TradevilleAuthError(TradevilleError):
    """Tradeville a refuzat logarea (parolă greșită sau acces API neactivat)."""


def to_rows(data: Any) -> list[dict]:
    """API-ul trimite tabelele pe coloane: {"Col": [..], ...}. Le facem rânduri."""
    if isinstance(data, dict) and data and all(isinstance(v, list) for v in data.values()):
        n = max(len(v) for v in data.values())
        return [{k: (v[i] if i < len(v) else None) for k, v in data.items()} for i in range(n)]
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    return []


def _safe(msg: dict) -> dict:
    """Copie a răspunsului fără parametrii trimiși (serverul îi trimite înapoi, cu tot cu parola)."""
    return {k: v for k, v in msg.items() if k not in ("prm", "data")}


def _err_text(msg: dict) -> str:
    return str(msg.get("err") or msg.get("error") or "răspuns neașteptat")[:200]


class TradevilleClient:
    """O conexiune scurtă: login, cereri, închidere."""

    def __init__(self, session: aiohttp.ClientSession, user: str, password: str) -> None:
        self._session = session
        self._user = user
        self._password = password

    @staticmethod
    async def _call(ws: aiohttp.ClientWebSocketResponse, cmd: str, prm: dict) -> dict:
        await ws.send_json({"cmd": cmd, "prm": prm})
        while True:
            msg = await ws.receive(timeout=MSG_TIMEOUT)
            if msg.type in (aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.CLOSING):
                raise TradevilleError("conexiunea a fost închisă de Tradeville")
            if msg.type == aiohttp.WSMsgType.ERROR:
                raise TradevilleError("eroare de conexiune")
            if msg.type != aiohttp.WSMsgType.TEXT:
                continue
            try:
                data = msg.json()
            except ValueError:
                continue
            if isinstance(data, dict) and str(data.get("cmd", "")).lower() == cmd.lower():
                return data

    async def fetch(self, symbols: list[str] | None = None) -> dict[str, Any]:
        """Login + portofoliu + cotații (lista ta + simbolurile din portofoliu)."""
        symbols = list(symbols or [])
        try:
            async with asyncio.timeout(TOTAL_TIMEOUT + len(symbols) + 20):
                async with self._session.ws_connect(
                    WS_URL, protocols=[WS_PROTOCOL], heartbeat=30, timeout=aiohttp.ClientWSTimeout(ws_close=10)
                ) as ws:
                    r = await self._call(
                        ws, "login", {"coduser": self._user, "parola": self._password, "demo": False}
                    )
                    if not (r.get("OK") or r.get("ok")):
                        _LOGGER.warning("Tradeville a refuzat logarea: %s", _safe(r))
                        raise TradevilleAuthError(_err_text(r))
                    r = await self._call(ws, "Portfolio", {"data": None})
                    if r.get("err") or r.get("OK") is False or "data" not in r:
                        raise TradevilleError(f"portofoliu: {_err_text(r)}")
                    portfolio = to_rows(r["data"])
                    result: dict[str, Any] = {"portfolio": portfolio, "quotes": {}}
                    for row in portfolio:
                        sym = str(row.get("Symbol") or "").upper()
                        if row.get("PType") != "B" and sym and sym not in symbols:
                            symbols.append(sym)
                    for sym in symbols:
                        await asyncio.sleep(PACE)
                        q = await self._call(ws, "Symbol", {"symbol": sym})
                        if q.get("err"):
                            _LOGGER.debug("Tradeville: simbolul %s nu a putut fi citit: %s", sym, _err_text(q))
                            continue
                        rows = to_rows(q.get("data"))
                        if rows:
                            result["quotes"][sym] = {k: rows[0].get(k) for k in QUOTE_FIELDS}
                    return result
        except TradevilleError:
            raise
        except (aiohttp.ClientError, TimeoutError, ValueError, TypeError) as err:
            raise TradevilleError(f"conexiune: {type(err).__name__}") from err
