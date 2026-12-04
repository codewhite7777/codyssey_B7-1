"""FastAPI 애플리케이션 진입점.

실행: uvicorn app.main:app --reload
"""
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="AI 챗봇 서비스")

# /static/... 경로로 CSS 같은 정적 파일을 제공한다.
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

# HTML 템플릿(Jinja2)이 있는 폴더
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """메인 페이지를 HTML로 렌더링해 반환한다."""
    return templates.TemplateResponse(request, "index.html")
