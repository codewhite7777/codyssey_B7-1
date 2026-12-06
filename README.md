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

## DB 구조

SQLite 파일(`DATABASE_PATH`, 기본 `chatbot.db`)은 서버를 처음 실행할 때 자동으로 만들어집니다.

**users** (회원)

| 컬럼 | 타입 | 설명 |
|---|---|---|
| `id` | INTEGER, PK | 사용자 번호 |
| `username` | TEXT, UNIQUE | 로그인 아이디 |
| `password_hash` | TEXT | 비밀번호 해시 (원문 저장 안 함) |
| `created_at` | TEXT | 가입 시각 |

**chats** (대화 로그)

| 컬럼 | 타입 | 설명 |
|---|---|---|
| `id` | INTEGER, PK | 대화 번호 |
| `user_id` | INTEGER, FK → users.id | 질문한 사용자 |
| `question` | TEXT | 사용자 질문 |
| `answer` | TEXT | AI 응답 |
| `created_at` | TEXT | 생성 시각 |

테이블 구성 확인:

```bash
python -m scripts.show_tables
```
