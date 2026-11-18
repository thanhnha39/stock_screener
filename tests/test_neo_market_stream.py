from screener.providers.neo_market_stream import NEOMarketStream


def test_market_stream_uses_secure_url_after_http_redirect():
    assert NEOMarketStream._websocket_url("ws://neoapi.vpbanks.com.vn/stock-stream/broker").startswith("wss://")


def test_market_stream_decodes_json_and_plain_text():
    assert NEOMarketStream.decode('{"type":"auth","status":"success"}').payload["type"] == "auth"
    assert NEOMarketStream.decode("heartbeat").payload == "heartbeat"


def test_market_stream_loads_multiple_subscriptions():
    messages = NEOMarketStream.load_subscribe_messages(
        '[{"type":"sub","channel":"stockInfo","listId":["VPB"]}]'
    )
    assert messages == [{"type": "sub", "channel": "stockInfo", "listId": ["VPB"]}]
