"""Клиент глобального риск-контроля (лимит позиций, слоты, серия убытков).

Общается с локальным API дашборда. При любой ошибке/недоступности сервера
проверка can_open() работает fail-closed: открытие новой позиции запрещено.
"""
import logging
import os
import socket
from typing import Optional

try:
    import aiohttp
    HAS_AIOHTTP = True
except ImportError:
    HAS_AIOHTTP = False

API_URL = os.getenv("DASHBOARD_API_URL", "http://localhost:5001/api")


class RiskClient:
    def __init__(self, symbol: str, logger: logging.Logger):
        self.symbol = symbol
        self.log = logger
        self._session: Optional["aiohttp.ClientSession"] = None
        # Токен резерва слота (если сервер выдал при can_open(reserve=True)).
        self._slot_id: Optional[str] = None

    async def _get_session(self):
        if not HAS_AIOHTTP:
            self.log.warning("[RISK] aiohttp not available, trading blocked")
            return None
        if self._session is None or self._session.closed:
            # trust_env=False + IPv4: локальный API, без прокси/IPv6-резолва.
            connector = aiohttp.TCPConnector(family=socket.AF_INET, ssl=False)
            self._session = aiohttp.ClientSession(connector=connector, trust_env=False)
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def can_open(self, reserve: bool = False, quiet: bool = False) -> dict:
        """Спрашивает сервер, можно ли открыть новую позицию.

        reserve=False — информационная проверка, ничего не занимает.
        reserve=True  — сервер атомарно занимает слот под этот символ; если ордер
        не ушёл, слот нужно вернуть через release_slot().
        Символ, который уже занимает слот (открытая позиция), лимитом позиций не
        блокируется — reverse-нога не конкурирует за слот.
        """
        fail_closed = {"allowed": False, "reason": "check_error"}
        session = await self._get_session()
        if session is None:
            self.log.error(f"[RISK] can_open: no session — FAIL CLOSED for {self.symbol}")
            return fail_closed
        try:
            async with session.post(
                f"{API_URL}/trading/check",
                json={"symbol": self.symbol, "reserve": bool(reserve)},
                timeout=aiohttp.ClientTimeout(total=5),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if reserve:
                        self._slot_id = data.get("reservation_id") if data.get("allowed") else None
                    if not data.get("allowed") and not quiet:
                        reason = data.get("reason", "blocked")
                        self.log.warning(
                            f"[RISK] Trade blocked by server: reason={reason} "
                            f"positions={data.get('positions_open')} "
                            f"loss_streak={data.get('loss_streak')} "
                            f"paused_remaining={data.get('paused_remaining')}"
                        )
                    return data
                self.log.error(f"[RISK] trading/check failed: status={resp.status} — FAIL-CLOSED")
                return fail_closed
        except Exception as e:
            self.log.error(f"[RISK] trading/check error: {e} — FAIL-CLOSED")
            return fail_closed

    async def release_slot(self) -> None:
        """Возвращает слот, занятый can_open(reserve=True). Безопасно вызывать без резерва."""
        token, self._slot_id = self._slot_id, None
        if not token:
            return
        session = await self._get_session()
        if session is None:
            return
        try:
            async with session.post(
                f"{API_URL}/trading/release",
                json={"symbol": self.symbol, "reservation_id": token},
                timeout=aiohttp.ClientTimeout(total=5),
            ) as resp:
                if resp.status != 200:
                    self.log.warning(f"[RISK] release_slot failed: status={resp.status} (TTL will free it)")
        except Exception as e:
            self.log.warning(f"[RISK] release_slot error: {e} (TTL will free it)")

    async def report_result(self, pnl: float, simulated: bool = False) -> None:
        """Сообщает серверу итог закрытой сделки (счётчик серии убытков/дневной лимит)."""
        session = await self._get_session()
        if session is None:
            return
        try:
            async with session.post(
                f"{API_URL}/trading/result",
                json={"symbol": self.symbol, "pnl": pnl, "simulated": simulated},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    self.log.debug(
                        f"[RISK] reported result pnl={pnl:.4f} sim={simulated} "
                        f"loss_streak={data.get('loss_streak')} "
                        f"paused_remaining={data.get('paused_remaining')}"
                    )
                else:
                    self.log.warning(f"[RISK] trading/result failed: {resp.status}")
        except Exception as e:
            self.log.error(f"[RISK] trading/result error: {e}")
