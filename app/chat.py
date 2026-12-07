"""채팅 화면과 채팅 API.

흐름: 질문 수신 → Gemini 호출 → DB 저장 → 응답 반환
"""
import logging
import sqlite3
import time
import uuid

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel

from app.ai import AIError, ask_gemini
from app.auth import get_current_user
from app.db import get_db
from app.templating import templates

router = APIRouter()
logger = logging.getLogger("chatbot")

# 문맥 유지 전략: 같은 사용자의 최근 N개 대화를 함께 보낸다.
RECENT_CHAT_LIMIT = 5

# 입력 검증: 질문 길이 제한
MESSAGE_MAX_LENGTH = 1000


def error_response(code: str, message: str, status_code: int) -> JSONResponse:
    """오류 응답 형식을 하나로 통일한다: {"error": 코드, "message": 안내 문구}"""
    return JSONResponse({"error": code, "message": message}, status_code=status_code)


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
    request: Request,
    body: ChatRequest,
    user=Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
):
    """질문 수신 → 입력 검증 → AI 호출 → DB 저장 → 응답 반환. 단계마다 로그를 남긴다."""
    user_id = user["id"] if user else None
    logger.info("request_received user_id=%s path=%s", user_id, request.url.path)

    # 1. 로그인 확인
    if user is None:
        logger.warning("auth_required path=%s", request.url.path)
        return error_response("LOGIN_REQUIRED", "로그인이 필요합니다.", 401)

    # 2. 입력 검증
    message = body.message.strip()
    if not message:
        logger.warning("input_invalid user_id=%s reason=empty", user_id)
        return error_response("EMPTY_MESSAGE", "질문을 입력해 주세요.", 400)
    if len(message) > MESSAGE_MAX_LENGTH:
        logger.warning("input_invalid user_id=%s reason=too_long length=%d", user_id, len(message))
        return error_response(
            "MESSAGE_TOO_LONG", f"질문은 {MESSAGE_MAX_LENGTH}자 이하로 입력해 주세요.", 400
        )

    # 3. AI 호출 (최근 대화를 함께 보내 문맥 유지)
    request_id = uuid.uuid4().hex[:8]
    history = get_recent_history(conn, user_id)
    logger.info("ai_call_start user_id=%s request_id=%s history=%d", user_id, request_id, len(history))
    started = time.perf_counter()
    try:
        answer = await ask_gemini(message, history)
    except AIError as e:
        latency_ms = int((time.perf_counter() - started) * 1000)
        logger.error(
            "ai_call_fail request_id=%s code=%s latency_ms=%d detail=%s",
            request_id, e.code, latency_ms, e.detail,
        )
        return error_response(e.code, e.message, e.status_code)
    latency_ms = int((time.perf_counter() - started) * 1000)
    logger.info("ai_call_success request_id=%s latency_ms=%d", request_id, latency_ms)

    # 4. DB 저장 (실패해도 이미 받은 답변은 사용자에게 보여준다)
    chat_id = None
    try:
        cur = conn.execute(
            "INSERT INTO chats (user_id, question, answer) VALUES (?, ?, ?)",
            (user_id, message, answer),
        )
        conn.commit()
        chat_id = cur.lastrowid
        logger.info("db_save_success user_id=%s chat_id=%s", user_id, chat_id)
    except sqlite3.Error as e:
        conn.rollback()
        logger.error("db_save_fail user_id=%s request_id=%s error=%s", user_id, request_id, e)

    return {"chat_id": chat_id, "answer": answer}


@router.get("/api/me/chats")
def my_chats_api(
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
    conn: sqlite3.Connection = Depends(get_db),
):
    """로그인한 사용자 본인의 대화 로그를 최신순으로 돌려준다."""
    if user is None:
        return error_response("LOGIN_REQUIRED", "로그인이 필요합니다.", 401)

    rows = conn.execute(
        """
        SELECT id, question, answer, created_at
        FROM chats
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (user["id"], limit),
    ).fetchall()
    logger.info("chat_history_viewed user_id=%s count=%d", user["id"], len(rows))

    return {
        "user_id": user["id"],
        "username": user["username"],
        "count": len(rows),
        "chats": [
            {
                "chat_id": row["id"],
                "question": row["question"],
                "answer": row["answer"],
                "created_at": row["created_at"],
            }
            for row in rows
        ],
    }
