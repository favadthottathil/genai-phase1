import asyncio
import time
import httpx
from client import get_with_retry
from models import Post

BASE = "https://jsonplaceholder.typicode.com/posts"

async def fetch_post(client: httpx.AsyncClient, sem: asyncio.Semaphore, post_id: int) -> Post:
    async with sem:
        resp = await get_with_retry(client, f"{BASE}/{post_id}")
    return Post.model_validate(resp.json())



async def main() -> None:
    ids = [*range(1,51), 999999]
    sem = asyncio.Semaphore(10)
    start = time.perf_counter()


    async with httpx.AsyncClient() as client:
        results = await asyncio.gather(
            *(fetch_post(client, sem, i) for i in ids),
            return_exceptions=False
        )

    elapsed = time.perf_counter() - start
    posts =  [r for r in results if isinstance(r,Post)]
    errors = [(i,r) for i, r in zip(ids, results) if isinstance(r, Exception)]

    print(f"{len(posts)} ok, {len(errors)} failed in {elapsed:.2f}s")   
    for post_id, err in errors:
        print(f" id={post_id}: {err!r}")


asyncio.run(main())