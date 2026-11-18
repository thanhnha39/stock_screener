"""Probe NEO Market Stream with a read-only WebSocket connection."""
import asyncio
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dotenv import load_dotenv

from screener.providers.neo_market_stream import NEOMarketStream


async def main() -> None:
    load_dotenv()
    stream = NEOMarketStream(
        os.getenv("NEO_MARKET_STREAM_URL", "ws://neoapi.vpbanks.com.vn/stock-stream/broker"),
        os.getenv("NEO_ACCESS_TOKEN", ""),
    )
    subscribe = stream.load_subscribe_messages(os.getenv("NEO_MARKET_STREAM_SUBSCRIBE", ""))
    max_messages = int(os.getenv("NEO_MARKET_STREAM_MAX_MESSAGES", "3"))
    async for message in stream.listen(subscribe_message=subscribe, max_messages=max_messages):
        print(json.dumps(message.payload, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(main())

