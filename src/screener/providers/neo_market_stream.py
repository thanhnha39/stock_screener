"""Read-only NEO Market Stream WebSocket client.

The endpoint is used for market data only.  The subscribe payload is kept
configurable because NEO's broker stream contract may vary by account.
"""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from typing import Any, AsyncIterator, Optional

import websockets

log = logging.getLogger("screener.neo.market_stream")


@dataclass(frozen=True)
class MarketStreamMessage:
    """A raw message received from NEO, with a best-effort JSON payload."""

    raw: str
    payload: Any


class NEOMarketStreamError(Exception):
    """Raised when the NEO market stream cannot be opened or read."""


class NEOMarketStream:
    """Connect to NEO's read-only market stream with bounded reconnects."""

    def __init__(
        self,
        url: str,
        access_token: str,
        reconnect_attempts: int = 3,
        reconnect_delay_s: float = 2.0,
    ) -> None:
        self.url = self._websocket_url(url)
        self.access_token = access_token
        self.reconnect_attempts = reconnect_attempts
        self.reconnect_delay_s = reconnect_delay_s

    @staticmethod
    def decode(raw: str | bytes) -> MarketStreamMessage:
        text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        try:
            payload: Any = json.loads(text)
        except json.JSONDecodeError:
            payload = text
        return MarketStreamMessage(raw=text, payload=payload)

    @staticmethod
    def _websocket_url(url: str) -> str:
        """Use TLS when NEO redirects the plain ws endpoint to HTTPS."""
        value = url.strip().rstrip()
        if value.startswith("http://"):
            return "ws://" + value[7:]
        if value.startswith("https://") or value.startswith("ws://"):
            return "wss://" + value.split("://", 1)[1]
        return value

    @staticmethod
    def load_subscribe_messages(raw_json: str = "") -> list[dict[str, Any]]:
        """Parse one or more JSON subscription messages from configuration."""
        if not raw_json.strip():
            return []
        value = json.loads(raw_json)
        values = value if isinstance(value, list) else [value]
        if not all(isinstance(item, dict) for item in values):
            raise ValueError("NEO_MARKET_STREAM_SUBSCRIBE must be a JSON object or array of objects")
        return values

    async def listen(
        self,
        subscribe_message: Optional[dict[str, Any] | list[dict[str, Any]]] = None,
        max_messages: Optional[int] = None,
        timeout_s: float = 30.0,
    ) -> AsyncIterator[MarketStreamMessage]:
        """Yield raw market messages; never sends trading/order commands."""
        if not self.url or not self.access_token:
            raise NEOMarketStreamError("Thiếu NEO_MARKET_STREAM_URL hoặc NEO_ACCESS_TOKEN")

        last_error: Optional[Exception] = None
        received = 0
        for attempt in range(self.reconnect_attempts + 1):
            try:
                async with websockets.connect(
                    self.url,
                    additional_headers={"Authorization": f"Bearer {self.access_token}"},
                    open_timeout=timeout_s,
                    close_timeout=timeout_s,
                ) as socket:
                    await socket.send(json.dumps({"action": "auth", "data": self.access_token}))
                    subscriptions = subscribe_message if isinstance(subscribe_message, list) else [subscribe_message]
                    subscriptions = [item for item in subscriptions if item is not None]
                    while max_messages is None or received < max_messages:
                        raw = await asyncio.wait_for(socket.recv(), timeout=timeout_s)
                        received += 1
                        message = self.decode(raw)
                        payload = message.payload
                        if isinstance(payload, dict) and payload.get("type") == "auth":
                            if payload.get("status") != "success":
                                raise NEOMarketStreamError(f"NEO auth thất bại: {payload}")
                            for item in subscriptions:
                                await socket.send(json.dumps(item, ensure_ascii=False))
                        yield message
                    return
            except (OSError, asyncio.TimeoutError, websockets.WebSocketException, NEOMarketStreamError) as exc:
                last_error = exc
                log.warning("NEO Market Stream lần %d/%d lỗi: %s", attempt + 1, self.reconnect_attempts + 1, exc)
                if attempt < self.reconnect_attempts:
                    await asyncio.sleep(self.reconnect_delay_s * (2**attempt))
        raise NEOMarketStreamError(f"Không đọc được NEO Market Stream: {last_error}") from last_error

