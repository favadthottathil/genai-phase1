import httpx
import pytest

import client as client_module
from client import get_with_retry

@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    """Skip real waiting so tests run instantly."""
    async def fake_sleep(_seconds):
        pass
    monkeypatch.setattr(client_module.asyncio, "sleep", fake_sleep)

def make_client(statuses: list[int]):
    """Fake server: returns the given statuses in order, repeating the last one."""
    calls = {"n": 0}

    def handler(request:httpx.Request) -> httpx.Response:
        status = statuses[min(calls["n"], len(statuses) - 1)]
        calls["n"] += 1
        return httpx.Response(status, json={"ok": True})

    return httpx.AsyncClient(transport=httpx.MockTransport(handler)), calls


@pytest.mark.asyncio
async def test_success_first_try():
    client, calls = make_client([200])
    async with client:
        resp = await get_with_retry(client, "https://example.com")
    assert resp.status_code == 200
    assert calls["n"] == 1

@pytest.mark.asyncio
async def test_retires_then_succeeds():
    client, calls = make_client([503,200])
    async with client:
        resp = await get_with_retry(client, "https://example.com")
    assert resp.status_code == 200
    assert calls["n"] == 2

@pytest.mark.asyncio
async def test_exhausted_retires_raises():
    client, calls = make_client([503])
    async with client:
        with pytest.raises(httpx.HTTPStatusError):
            await get_with_retry(client, "https://example.com", retries=2)
    assert calls["n"] == 3  # 1 first attempt + 2 retries  

@pytest.mark.asyncio
async def test_404_is_not_retried():
    client, calls = make_client([404])
    async with client:
        with pytest.raises(httpx.HTTPStatusError):
            await get_with_retry(client, "https://example.com", retries=2)
    assert calls["n"] == 1           