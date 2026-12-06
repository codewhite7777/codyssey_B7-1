"""채팅 화면과 채팅 API.

흐름: 질문 수신 → Gemini 호출 → DB 저장 → 응답 반환
"""
import sqlite3

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel

from app.ai import ask_gemini
from app.auth import get_current_user
from app.db import get_db
from app.templating import templates

router = APIRouter()

# 문맥 유지 전략: 같은 사용자의 최근 N개 대화를 함께 보낸다.
RECENT_CHAT_LIMIT = 5


class ChatRequest(BaseModel):
    message: str


def get_recent_history(conn: sqlite3.Connection, user_id: int) -> list[tuple[str, str]]:
    """해당 사용자의 최근 대화를 오래된 순서로 돌려준다."""
    rows = conn.execute(
        "SELECT question, answer FROM chats WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, RECENT_CHAT_LIMIT),
    ).fetchall()
    # 최신순으로 N개를 가져왔으므로, 대화 순서대로 뒤집는다.
    return [(row["question"], row["answer"]) for row in reversed(rows)]


@router.get("/chat", response_class=HTMLResponse)
def chat_page(
    request: Request,
    user=Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
):
    """채팅 페이지. 로그인한 사용자만 볼 수 있고, 이전 대화를 함께 보여준다."""
    if user is None:
        return RedirectResponse("/login", status_code=303)
    chats = conn.execute(
        "SELECT question, answer, created_at FROM chats WHERE user_id = ? ORDER BY id",
        (user["id"],),
    ).fetchall()
    return templates.TemplateResponse(request, "chat.html", {"user": user, "chats": chats})


@router.post("/api/chat")
async def chat_api(
    body: ChatRequest,
    user=Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
):
    """질문을 받아 AI 응답을 만들고, 대화를 DB에 저장한 뒤 응답을 돌려준다."""
    if user is None:
        return JSONResponse({"error": "LOGIN_REQUIRED", "message": "로그인이 필요합니다."}, status_code=401)

    history = get_recent_history(conn, user["id"])
    answer = await ask_gemini(body.message, history)

    cur = conn.execute(
        "INSERT INTO chats (user_id, question, answer) VALUES (?, ?, ?)",
        (user["id"], body.message, answer),
    )
    conn.commit()

    return {"chat_id": cur.lastrowid, "answer": answer}
