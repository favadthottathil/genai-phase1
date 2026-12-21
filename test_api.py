import pytest
from fastapi.testclient import TestClient
from llm import FakeLLM, get_llm

from api import app, get_conn, get_current_user

POSTS = [
    {"id": 1, "user_id": 1, "title": "first", "body": "b1"},
    {"id": 2, "user_id": 1, "title": "second", "body": "b2"},
    {"id": 3, "user_id": 2, "title": "third", "body": "b3"},
]


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.rows[0] if self.rows else None


class FakeConn:
    """Stands in for the Postgres connection, using the POSTS list above."""

    def execute(self, sql, params=()):
        if "WHERE id" in sql:
            return FakeResult([p for p in POSTS if p["id"] == params[0]])
        if "WHERE user_id" in sql:
            return FakeResult([p for p in POSTS if p["user_id"] == params[0]])
        limit, offset = params
        return FakeResult(POSTS[offset : offset + limit])


def fake_get_conn():
    yield FakeConn()


@pytest.fixture
def api_client():
    app.dependency_overrides[get_conn] = fake_get_conn
    app.dependency_overrides[get_current_user] = lambda: "test-user"
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_list_posts(api_client):
    resp = api_client.get("/posts")
    assert resp.status_code == 200
    assert len(resp.json()) == 3


def test_list_posts_pagination(api_client):
    resp = api_client.get("/posts?limit=2&offset=1")
    assert resp.status_code == 200
    assert [p["id"] for p in resp.json()] == [2, 3]


def test_get_post(api_client):
    resp = api_client.get("/posts/1")
    assert resp.status_code == 200
    assert resp.json()["title"] == "first"


def test_get_post_not_found(api_client):
    resp = api_client.get("/posts/999")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "Post not found"


def test_get_post_bad_id(api_client):
    assert api_client.get("/posts/abc").status_code == 422


def test_limit_too_big(api_client):
    assert api_client.get("/posts?limit=100").status_code == 422


def test_user_posts(api_client):
    resp = api_client.get("/users/1/posts")
    assert resp.status_code == 200
    assert len(resp.json()) == 2

def test_user_with_no_posts(api_client):
    resp = api_client.get("/users/8/posts")
    assert resp.status_code == 200
    assert resp.json() == []

def test_user_posts_requires_login():
    app.dependency_overrides.clear()
    resp = TestClient(app).get("/users/1/posts")
    assert resp.status_code == 401

def test_chat_stream_and_requires_login(api_client):
    app.dependency_overrides[get_llm] = lambda: FakeLLM(delay=0)
    resp = api_client.get("/chat", params={"q": "hi"})
    assert resp.status_code == 200
    # TODO 2: assert the body text equals "Fake answer to: hi " (note the trailing space)
    # TODO 3: write a second test that clears overrides, uses a fresh TestClient(app),
    #         and expects 401 for /chat?q=hi