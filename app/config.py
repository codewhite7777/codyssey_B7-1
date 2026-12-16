"""환경 변수를 읽어 설정값으로 제공한다.

민감정보(API 키, 비밀 키)는 코드에 쓰지 않고 .env 에서만 읽는다.
"""
import os

from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
SECRET_KEY = os.getenv("SECRET_KEY", "")
AI_TIMEOUT_SECONDS = float(os.getenv("AI_TIMEOUT_SECONDS", "15"))
DATABASE_PATH = os.getenv("DATABASE_PATH", "chatbot.db")
