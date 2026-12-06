"""FastAPI 애플리케이션 진입점.

실행: uvicorn app.main:app --reload
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app import auth
from app.auth import get_current_user
from app.config import SECRET_KEY
from app.db import init_db
from app.templating import templates

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY 가 설정되지 않았습니다. .env 파일을 확인하세요.")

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


@app.get("/", response_class=HTMLResponse)
def index(request: Request, user=Depends(get_current_user)):
    """메인 페이지. 누구나 볼 수 있다."""
    return templates.TemplateResponse(request, "index.html", {"user": user})


@app.get("/chat", response_class=HTMLResponse)
def chat_page(request: Request, user=Depends(get_current_user)):
    """채팅 페이지. 로그인한 사용자만 볼 수 있다."""
    if user is None:
        return RedirectResponse("/login", status_code=303)
    return templates.TemplateResponse(request, "chat.html", {"user": user})
