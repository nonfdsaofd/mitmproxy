import asyncio

import pytest

from mitmproxy.connection import Client, Server
from mitmproxy.options import Options
from mitmproxy.proxy import commands, events
from mitmproxy.proxy.context import Context
from mitmproxy.proxy.server import ConnectionHandler, ConnectionIO


class MockConnectionHandler(ConnectionHandler):
    def __init__(self, context):
        self.received_events = []
        super().__init__(context)

    async def handle_hook(self, hook):
        pass

    def server_event(self, event):
        self.received_events.append(event)


@pytest.mark.asyncio
async def test_failed_open_connection_is_not_cached_or_kept(monkeypatch):
    async def fail_to_connect(*args, **kwargs):
        raise ConnectionRefusedError("connection refused")

    monkeypatch.setattr(asyncio, "open_connection", fail_to_connect)

    client = Client(("127.0.0.1", 1234), ("127.0.0.1", 8080), 1)
    handler = MockConnectionHandler(Context(client, Options()))
    server = Server(("127.0.0.1", 80))
    command = commands.OpenConnection(server)
    handler.transports[server] = ConnectionIO()

    await handler.open_connection(command)

    assert server.error is None
    assert server not in handler.transports
    assert len(handler.received_events) == 1
    event = handler.received_events[0]
    assert isinstance(event, events.OpenConnectionCompleted)
    assert event.command is command
    assert event.reply == "connection refused"
