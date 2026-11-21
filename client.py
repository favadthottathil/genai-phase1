import asyncio
import random

import httpx

RETRYABLE_STATUS = {429, 500, 502, 503, 504}

async def get_with_retry(
    client: httpx.AsyncClient,
    url: str,
    retries: int = 4,
) -> httpx.Response:
    for attempt in range(retries + 1):
        delay = min(2 ** attempt, 20) + random.random()
        try:
            resp = await client.get(url, timeout=10)
        except httpx.TransportError as exc:
            if attempt == retries:
                raise
            reason = repr(exc)
        else:       
            if resp.status_code not in RETRYABLE_STATUS:
               resp.raise_for_status()
               return resp
            if attempt == retries:
                resp.raise_for_status()
            reason = f"status {resp.status_code}"
            retry_after = resp.headers.get("Retry-After")
            if retry_after and retry_after.isdigit():
                delay = float(retry_after)
        print(f"attempt {attempt+1} failed ({reason}); retrying in {delay:.1f}s")
        await asyncio.sleep(delay)
    raise RuntimeError("unreachable")        