# AI 챗봇 서비스

FastAPI, SQLite, Gemini API로 만든 웹 기반 AI 챗봇 서비스입니다.

> 문서는 단계별로 채워 나갑니다.

## 실행 방법 (로컬)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # 값 채우기
uvicorn app.main:app --reload
```

브라우저에서 http://127.0.0.1:8000 에 접속합니다.

## 환경 변수

| 이름 | 설명 | 기본값 |
|---|---|---|
| `GEMINI_API_KEY` | Gemini API 키 | 없음 (필수) |
| `GEMINI_MODEL` | 사용할 모델 이름 | `gemini-2.5-flash` |
| `SECRET_KEY` | 세션 쿠키 서명 키 | 없음 (필수) |
| `AI_TIMEOUT_SECONDS` | AI 호출 타임아웃(초) | `15` |
| `DATABASE_PATH` | SQLite 파일 경로 | `chatbot.db` |
