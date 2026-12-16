"""Gemini API 호출.

API 키는 서버의 .env 에만 있고, 브라우저에는 응답 텍스트만 전달된다.
호출이 실패하면 원인별 오류 코드를 담은 AIError 를 발생시킨다.
"""
import httpx

from app.config import AI_TIMEOUT_SECONDS, GEMINI_API_KEY, GEMINI_MODEL

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

# 화면은 답변을 글자 그대로 보여 주므로(textContent), 마크다운 기호 없이 답하도록 요청한다.
SYSTEM_INSTRUCTION = "답변은 마크다운 기호(**, #, * 목록 등) 없이 일반 문장으로 작성하세요."


class AIError(Exception):
    """AI 호출 실패. code 는 사용자 응답과 로그에, detail 은 로그에만 쓴다."""

    def __init__(self, code: str, message: str, status_code: int, detail: str):
        super().__init__(detail)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.detail = detail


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
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "contents": build_contents(question, history),
    }

    try:
        async with httpx.AsyncClient(timeout=AI_TIMEOUT_SECONDS) as client:
            response = await client.post(
                url,
                headers={"x-goog-api-key": GEMINI_API_KEY},
                json=payload,
            )
        response.raise_for_status()  # 4xx/5xx 응답이면 예외 발생
        data = response.json()
        answer = data["candidates"][0]["content"]["parts"][0]["text"]
        if not answer.strip():
            raise ValueError("empty answer")  # 빈 답은 저장하지 않고 AI_BAD_RESPONSE 로 처리
        return answer

    except httpx.TimeoutException:
        raise AIError(
            "AI_TIMEOUT", "현재 응답이 지연되고 있어요. 잠시 후 다시 시도해 주세요.", 504,
            f"timeout after {AI_TIMEOUT_SECONDS}s",
        )
    except httpx.HTTPStatusError as e:
        raise AIError(
            "AI_ERROR", "AI 서비스에서 오류가 발생했어요. 잠시 후 다시 시도해 주세요.", 502,
            f"status={e.response.status_code} body={' '.join(e.response.text.split())[:300]}",  # 여러 줄 응답을 한 줄로
        )
    except httpx.RequestError as e:
        raise AIError(
            "AI_UNAVAILABLE", "AI 서비스에 연결할 수 없어요. 잠시 후 다시 시도해 주세요.", 502,
            f"{type(e).__name__}: {e}",
        )
    except (KeyError, IndexError, TypeError, ValueError) as e:
        # 응답 형식이 예상과 다를 때 (예: 안전 필터로 답변이 차단된 경우)
        raise AIError(
            "AI_BAD_RESPONSE", "AI가 답변을 만들지 못했어요. 질문을 바꿔서 다시 시도해 주세요.", 502,
            f"unexpected response: {type(e).__name__}: {e}",
        )
