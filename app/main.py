"""FastAPI 애플리케이션 진입점.

실행: uvicorn app.main:app --reload
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app import auth, chat
from app.auth import get_current_user
from app.config import GEMINI_API_KEY, SECRET_KEY
from app.db import init_db
from app.templating import templates

# 서버 로그 형식: 시각 레벨 이벤트 key=value ...
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s")
logger = logging.getLogger("chatbot")
logging.getLogger("httpx").setLevel(logging.WARNING)  # httpx 자체 요청 로그는 숨긴다

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY 가 설정되지 않았습니다. .env 파일을 확인하세요.")
if not GEMINI_API_KEY:
    # 서버는 띄우되(화면·로그인 확인 가능), 채팅은 AI_ERROR 로 실패하므로 시작 로그에 원인을 남긴다.
    logger.warning("config_missing GEMINI_API_KEY 가 비어 있어 채팅 요청이 실패합니다. .env 를 확인하세요.")

BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    """서버가 시작될 때 한 번 실행된다: DB 테이블 준비."""
    init_db()
    yield


app = FastAPI(title="AI 챗봇 서비스", lifespan=lifespan)

# /static/... 경로로 CSS 같은 정적 파일을 제공한다.
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

# 세션 쿠키: 로그인한 사용자의 user_id 를 SECRET_KEY 로 서명해서 브라우저에 저장한다.
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)

# 회원가입 / 로그인 / 로그아웃 라우트
app.include_router(auth.router)
# 채팅 화면 / 채팅 API 라우트
app.include_router(chat.router)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """요청 형식이 틀렸을 때(JSON 아님, message 누락 등) 통일된 오류 형식으로 답한다."""
    logger.warning("input_invalid path=%s reason=bad_request", request.url.path)
    return JSONResponse(
        {"error": "INVALID_REQUEST", "message": "요청 형식이 올바르지 않습니다."}, status_code=422
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    """예상하지 못한 오류: 원인은 로그에 남기고, 사용자에게는 안내만 보낸다."""
    logger.exception("unexpected_error path=%s", request.url.path)
    return JSONResponse(
        {"error": "INTERNAL_ERROR", "message": "서버 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."},
        status_code=500,
    )


@app.get("/", response_class=HTMLResponse)
def index(request: Request, user=Depends(get_current_user)):
    """메인 페이지. 누구나 볼 수 있다."""
    return templates.TemplateResponse(request, "index.html", {"user": user})

