"""Gemini API 호출.

API 키는 서버의 .env 에만 있고, 브라우저에는 응답 텍스트만 전달된다.
"""
import httpx

from app.config import AI_TIMEOUT_SECONDS, GEMINI_API_KEY, GEMINI_MODEL

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def build_contents(question: str, history: list[tuple[str, str]]) -> list[dict]:
    """이전 대화와 새 질문을 Gemini 형식의 대화 목록으로 만든다.

    Gemini는 이전 대화를 기억하지 않으므로, 매번 최근 대화를 함께 보내야 문맥이 유지된다.
    history: 오래된 순서의 (질문, 응답) 목록
    """
    contents = []
    for past_question, past_answer in history:
        contents.append({"role": "user", "parts": [{"text": past_question}]})
        contents.append({"role": "model", "parts": [{"text": past_answer}]})
    contents.append({"role": "user", "parts": [{"text": question}]})
    return contents


async def ask_gemini(question: str, history: list[tuple[str, str]]) -> str:
    """이전 대화와 함께 질문을 Gemini에 보내고 응답 텍스트를 돌려준다."""
    url = GEMINI_URL.format(model=GEMINI_MODEL)
    payload = {"contents": build_contents(question, history)}

    async with httpx.AsyncClient(timeout=AI_TIMEOUT_SECONDS) as client:
        response = await client.post(
            url,
            headers={"x-goog-api-key": GEMINI_API_KEY},
            json=payload,
        )
    response.raise_for_status()  # 4xx/5xx 응답이면 예외 발생

    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]
