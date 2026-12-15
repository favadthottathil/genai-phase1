import psycopg
from pwdlib import PasswordHash

DSN = "postgresql://postgres:pw@localhost:5432/genai"
password_hash = PasswordHash.recommended()

with psycopg.connect(DSN) as conn:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "INSERT INTO accounts (username, password_hash) VALUES (%s, %s) "
        "ON CONFLICT (username) DO NOTHING",
        ("demo", password_hash.hash("demo-pass-123")),
    )
print("account ready")