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


class ChatRequest(BaseModel):
    message: str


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

    answer = await ask_gemini(body.message)

    cur = conn.execute(
        "INSERT INTO chats (user_id, question, answer) VALUES (?, ?, ?)",
        (user["id"], body.message, answer),
    )
    conn.commit()

    return {"chat_id": cur.lastrowid, "answer": answer}
