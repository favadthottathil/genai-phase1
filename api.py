import os
import asyncio
from datetime import datetime, timedelta, timezone
from collections.abc import Iterator
from typing import Annotated
from fastapi import BackgroundTasks
from fastapi.responses import StreamingResponse
import time
from llm import LLM, get_llm


import jwt
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query
from psycopg.rows import dict_row
from pydantic import BaseModel, Field, ValidationError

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

SECRET_KEY = os.environ.get("JWT_SECRET", "dev-only-change-me")
ALGORITHM = "HS256"
TOKEN_MINUTES = 30

password_hash = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

class Token(BaseModel):
    access_token: str
    token_type: str

def create_token(username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    return jwt.encode({"sub": username, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token:Annotated[str, Depends(oauth2_scheme)]) -> str:
    credentials_error = HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        raise credentials_error
    username = payload.get("sub")
    if username is None:
        raise credentials_error
    return username

CurrentUser = Annotated[str, Depends(get_current_user)]

@app.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], conn: Conn):
    row = conn.execute(
        "SELECT username, password_hash FROM accounts WHERE username = %s",
        (form.username,),
    ).fetchone()
    if row is None or not password_hash.verify(form.password, row["password_hash"]):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate":"Bearer"},
        )
    return {"access_token": create_token(row["username"]), "token_type": "bearer"}

@app.get("/me")
def me(user: CurrentUser):
    return {"username": user}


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
def list_user_posts(user_id: int, user: CurrentUser, conn: Conn):
    return conn.execute(
        "SELECT id, user_id, title, body FROM posts WHERE user_id = %s ORDER BY id",
        (user_id,),
    ).fetchall()

def log_view(post_id: int) -> None:
    import time
    time.sleep(2) # pretend this is slow work (analytics, email, etc.)
    with open("views.log", "a") as f:
        f.write(f"viewed post {post_id}\n")

@app.post("/posts/{post_id}/view")
def record_view(post_id: int, background: BackgroundTasks):
    # TODO 1: schedule log_view for this post_id (hint: background.add_task(function, argument))
    # TODO 2: return {"status": "queued"}
    return {"status": "queued"}

async def fake_llm(prompt: str):
    for word in f"You asked: {prompt}. Here is a streamed answer,".split():
        yield word + " "
        await asyncio.sleep(0.3)

@app.get("/stream")
async def stream(q: str = "hello"):
    return StreamingResponse(fake_llm(q), media_type="text/plain")

@app.get("/chat")
async def chat(q: str, llm: Annotated[LLM, Depends(get_llm)], user: CurrentUser):
    return StreamingResponse(llm.stream(q), media_type="text/plain") 


class SummarizeIn(BaseModel):
    text: str

class Summary(BaseModel):
    title: str
    tags: list[str]
    score: float = Field(ge=0, le=1)

@app.post("/summarize", response_model=Summary)
async def summarize(body: SummarizeIn, llm: Annotated[LLM,Depends(get_llm)], user: CurrentUser):
    messages = [
        {"role": "system", "content": "Reply ONLY with json: title, tags, score."},
        {"role": "user", "content": body.text},
    ]
    raw = await llm.complete(messages)
    try: 
        summary = Summary.model_validate_json(raw)
    except ValidationError:
        raise HTTPException(status_code=502, detail="Model returned invalid output")
    return summary         