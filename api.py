from collections.abc import Iterator
from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query
from psycopg.rows import dict_row
from pydantic import BaseModel

DSN = "postgresql://postgres:pw@localhost:5432/genai"

app = FastAPI(title="genai-phase1 API")

class PostOut(BaseModel):
    id: int
    user_id: int
    title: str
    body: str

def get_conn() -> Iterator[psycopg.Connection]:
    with psycopg.connect(DSN, row_factory=dict_row) as conn:
        yield conn

Conn = Annotated[psycopg.Connection, Depends(get_conn)]

@app.get("/posts", response_model=list[PostOut])
def list_posts(
    conn: Conn,
    limit: int = Query(10, ge=1, le=50),
    offset: int = Query(0, ge=0),
):

    return conn.execute(
        "SELECT id, user_id, title, body FROM posts ORDER BY id LIMIT %s OFFSET %s",
        (limit, offset),
    ).fetchall()


@app.get("/posts/{post_id}", response_model=PostOut)
def get_post(post_id: int, conn: Conn):
    row = conn.execute(
        "SELECT id, user_id, title, body FROM posts WHERE id = %s", (post_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return row 


@app.get("/users/{user_id}/posts", response_model=list[PostOut])
def list_user_posts(user_id: int, conn: Conn):
    return conn.execute(
        "SELECT id, user_id, title, body FROM posts WHERE user_id = %s ORDER BY id",
        (user_id,),
    ).fetchall()       