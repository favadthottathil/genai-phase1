# genai-phase1

Week 1 of my GenAI engineer roadmap: a small, tested pipeline that fetches data from an API reliably, validates it, and stores it in Postgres.

## What it does
- `client.py`: async HTTP client with retries, exponential backoff with jitter, `Retry-After` support, and fail-fast on 404s
- `models.py`: Pydantic models that validate API responses
- `main.py`: fetches 50 posts concurrently with `asyncio.gather` and a semaphore
- `load_db.py`: loads users and posts into Postgres
- `queries.sql`: joins, GROUP BY/HAVING, a subquery, a window function, and an EXPLAIN
- `test_client.py`: pytest tests using `httpx.MockTransport` (no network needed)

## Setup
```
python -m venv .venv
.venv\Scripts\activate
pip install httpx pydantic pytest pytest-asyncio "psycopg[binary]"
```

## Run
```
python main.py          # concurrent fetch demo
pytest -v               # 4 tests
python load_db.py       # needs Postgres: user postgres, password pw, database genai, port 5432
```

## What I learned
- Retry only temporary failures (timeouts, 429, 5xx); a 404 will never succeed.
- Tests caught a real bug in the retry path that manual runs never hit.
- `gather(return_exceptions=True)` keeps good results when one request fails.
- Pydantic enforces types at runtime; Python itself ignores type hints.


## Week 2: FastAPI
- Read endpoints: /posts, /posts/{id}, /users/{id}/posts (Postgres, psycopg)
- JWT login (/login) with argon2 password hashing; /me and user posts are protected
- Background task: POST /posts/{id}/view
- Streaming: GET /stream (StreamingResponse)
- Tests use dependency overrides, so no real database is needed