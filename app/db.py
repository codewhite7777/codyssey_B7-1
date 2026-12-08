"""SQLite 연결과 테이블 생성.

ORM 없이 파이썬 표준 라이브러리 sqlite3 만 사용한다.
"""
import sqlite3

from app.config import DATABASE_PATH

# users: 회원 정보 / chats: 대화 로그 (사용자 1명 : 대화 N개)
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS chats (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    question   TEXT    NOT NULL,
    answer     TEXT    NOT NULL,
    created_at TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);
"""


def get_connection() -> sqlite3.Connection:
    """DB 연결을 하나 연다."""
    # FastAPI는 의존성과 async 라우트를 서로 다른 스레드에서 실행할 수 있다.
    # 연결은 요청마다 새로 열고 그 요청 안에서만 쓰므로 스레드 검사를 끈다.
    conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # row["username"] 처럼 컬럼 이름으로 접근
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite는 외래키 검사가 기본으로 꺼져 있다
    return conn


def init_db() -> None:
    """테이블이 없으면 만든다. 이미 있으면 아무것도 하지 않는다."""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def get_db():
    """FastAPI 의존성: 요청마다 연결을 열고, 응답이 끝나면 닫는다."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
