import asyncio
import httpx

async def t() -> None:
    async with httpx.AsyncClient() as c:
        r = await c.get("https://jsonplaceholder.typicode.com/posts/1", timeout=10)
        print(r.status_code)

asyncio.run(t())