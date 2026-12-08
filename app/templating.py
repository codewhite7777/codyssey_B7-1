"""여러 파일에서 함께 쓰는 Jinja2 템플릿 설정."""
from pathlib import Path

from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory=Path(__file__).resolve().parent / "templates")
