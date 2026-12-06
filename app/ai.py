"""Gemini API 호출.

API 키는 서버의 .env 에만 있고, 브라우저에는 응답 텍스트만 전달된다.
"""
import httpx

from app.config import AI_TIMEOUT_SECONDS, GEMINI_API_KEY, GEMINI_MODEL

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


async def ask_gemini(question: str) -> str:
    """질문을 Gemini에 보내고 응답 텍스트를 돌려준다."""
    url = GEMINI_URL.format(model=GEMINI_MODEL)
    payload = {"contents": [{"role": "user", "parts": [{"text": question}]}]}

    async with httpx.AsyncClient(timeout=AI_TIMEOUT_SECONDS) as client:
        response = await client.post(
            url,
            headers={"x-goog-api-key": GEMINI_API_KEY},
            json=payload,
        )
    response.raise_for_status()  # 4xx/5xx 응답이면 예외 발생

    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]
