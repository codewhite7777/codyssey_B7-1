"""회원가입, 로그인, 로그아웃과 로그인 사용자 확인.

- 비밀번호는 원문 대신 PBKDF2 해시로 저장한다.
- 로그인 상태는 서명된 세션 쿠키(request.session)에 user_id 로 기록한다.
"""
import hashlib
import re
import secrets
import sqlite3

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app.db import get_db
from app.templating import templates

router = APIRouter()

PBKDF2_ITERATIONS = 200_000
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,20}$")
PASSWORD_MIN_LENGTH = 8


# ---------- 비밀번호 해시 ----------

def hash_password(password: str) -> str:
    """'salt$hash' 형태의 문자열을 만든다. salt는 사용자마다 다르다."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), PBKDF2_ITERATIONS)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """입력한 비밀번호를 같은 salt로 해시해서 저장된 값과 비교한다."""
    salt, expected = stored.split("$", 1)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), PBKDF2_ITERATIONS)
    return secrets.compare_digest(digest.hex(), expected)


# ---------- 로그인 사용자 확인 ----------

def get_current_user(request: Request, conn: sqlite3.Connection = Depends(get_db)):
    """세션에 user_id 가 있으면 해당 사용자 행을, 없으면 None 을 돌려준다."""
    user_id = request.session.get("user_id")
    if user_id is None:
        return None
    return conn.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()


# ---------- 회원가입 ----------

@router.get("/signup")
def signup_page(request: Request, user=Depends(get_current_user)):
    if user:
        return RedirectResponse("/chat", status_code=303)
    return templates.TemplateResponse(request, "signup.html", {"user": None})


@router.post("/signup")
def signup(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    conn: sqlite3.Connection = Depends(get_db),
):
    username = username.strip()
    error = None
    if not USERNAME_PATTERN.match(username):
        error = "아이디는 영문, 숫자, _ 로 3~20자여야 합니다."
    elif len(password) < PASSWORD_MIN_LENGTH:
        error = f"비밀번호는 {PASSWORD_MIN_LENGTH}자 이상이어야 합니다."
    else:
        try:
            cur = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, hash_password(password)),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            error = "이미 사용 중인 아이디입니다."

    if error:
        return templates.TemplateResponse(
            request, "signup.html", {"user": None, "error": error, "username": username},
            status_code=400,
        )

    # 가입하면 바로 로그인 상태로 만든다.
    request.session["user_id"] = cur.lastrowid
    return RedirectResponse("/chat", status_code=303)


# ---------- 로그인 / 로그아웃 ----------

@router.get("/login")
def login_page(request: Request, user=Depends(get_current_user)):
    if user:
        return RedirectResponse("/chat", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"user": None})


@router.post("/login")
def login(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    conn: sqlite3.Connection = Depends(get_db),
):
    row = conn.execute(
        "SELECT id, password_hash FROM users WHERE username = ?", (username.strip(),)
    ).fetchone()
    if row is None or not verify_password(password, row["password_hash"]):
        # 아이디가 없는지, 비밀번호가 틀렸는지 구분하지 않는다(계정 존재 여부 노출 방지).
        return templates.TemplateResponse(
            request, "login.html",
            {"user": None, "error": "아이디 또는 비밀번호가 올바르지 않습니다.", "username": username},
            status_code=401,
        )

    request.session["user_id"] = row["id"]
    return RedirectResponse("/chat", status_code=303)


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)
