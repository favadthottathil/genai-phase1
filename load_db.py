import asyncio

import httpx
import psycopg
from pydantic import BaseModel

from client import get_with_retry
from models import Post

BASE = "https://jsonplaceholder.typicode.com"
DSN = "postgresql://postgres:pw@localhost:5432/genai"

SCHEMA = """
DROP TABLE IF EXISTS posts;
DROP TABLE IF EXISTS users;
CREATE TABLE users (
    id INT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL
);
CREATE TABLE posts (
    id INT PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    body TEXT NOT NULL
);
"""


class User(BaseModel):
    id: int
    name: str
    email: str


async def fetch_all() -> tuple[list[User], list[Post]]:
    async with httpx.AsyncClient() as client:
        users_resp, *post_resps = await asyncio.gather(
            get_with_retry(client, f"{BASE}/users"),
            *(get_with_retry(client,f"{BASE}/posts/{i}") for i in range(1, 51)),
        )
    users = [User.model_validate(u) for u in users_resp.json()]
    posts = [Post.model_validate(r.json()) for r in post_resps]
    return users, posts


def save(users: list[User], posts: list[Post]) -> None:
    with psycopg.connect(DSN)  as conn:
        conn.execute(SCHEMA)
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO users (id, name, email) VALUES (%s, %s, %s)",
                [(u.id, u.name, u.email) for u in users]
            )

            cur.executemany(
                "INSERT INTO posts (id, user_id, title, body) VALUES (%s,%s,%s,%s)",
                [(p.id, p.user_id, p.title, p.body) for p in posts]
            )

if __name__ == "__main__":
    users, posts = asyncio.run(fetch_all())
    save(users, posts)
    print(f"saved {len(users)} users, {len(posts)} posts")          