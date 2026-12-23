import asyncio

import pytest

pytest.importorskip("mcp")
from mcp import Client

from isnad.mcp_server import build_server


def call(engine, name, arguments):
    async def run():
        async with Client(build_server(engine)) as client:
            return await client.call_tool(name, arguments)

    return asyncio.run(run())


def test_only_read_only_tools_are_offered(engine):
    async def run():
        async with Client(build_server(engine)) as client:
            return (await client.list_tools()).tools

    tools = asyncio.run(run())
    assert {t.name for t in tools} == {"ask", "search", "read_passage"}
    assert all(t.annotations.read_only_hint for t in tools)


def test_ask_over_the_protocol(engine):
    result = call(engine, "ask", {"question": "متى ولد طه حسين؟"})
    assert "1889" in result.structured_content["answers"][0]["answer"]


def test_search_then_read(engine):
    found = call(engine, "search", {"question": "علم الجبر", "limit": 1})
    pid = found.structured_content["passages"][0]["id"]
    text = call(engine, "read_passage", {"passage_id": pid}).structured_content["text"]
    assert "الجبر" in text


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [("read_passage", {"passage_id": "../../etc/passwd"}), ("ask", {"question": ""})],
)
def test_bad_input_is_a_tool_error(engine, tool, arguments):
    assert call(engine, tool, arguments).is_error
