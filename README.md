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

## 인증과 접근 제어

| 경로 | 비로그인 | 로그인 |
|---|---|---|
| `GET /` | 접근 가능 | 접근 가능 |
| `GET /signup`, `GET /login` | 접근 가능 | `/chat`으로 이동 |
| `POST /signup`, `POST /login` | 가입·로그인 처리 | - |
| `POST /logout` | - | 세션 삭제 후 `/`로 이동 |
| `GET /chat` | `/login`으로 이동 | 접근 가능 |

- 비밀번호는 PBKDF2-SHA256(사용자별 salt) 해시로만 저장합니다.
- 로그인 상태는 `SECRET_KEY`로 서명한 세션 쿠키에 `user_id`로 저장합니다. 쿠키를 조작하면 서명 검증에 실패해 비로그인으로 처리됩니다.
- 입력 검증: 아이디는 영문·숫자·`_` 3~20자, 비밀번호는 8자 이상입니다.

## 문맥 유지 전략

Gemini는 이전 대화를 기억하지 않습니다. 그래서 질문할 때마다 **같은 사용자의 최근 5개 대화(질문·응답)**를 DB에서 꺼내 새 질문 앞에 붙여 보냅니다.

```
[user] 이전 질문 1 → [model] 이전 응답 1 → ... → [user] 이전 질문 5 → [model] 이전 응답 5 → [user] 새 질문
```

- 개수는 `app/chat.py`의 `RECENT_CHAT_LIMIT`로 정합니다. 너무 많이 보내면 요청이 길어지고 응답이 느려집니다.
- `WHERE user_id = ?` 조건으로 꺼내므로 다른 사용자의 대화는 섞이지 않습니다.

## API 명세

### `POST /api/chat`

로그인한 사용자의 질문을 Gemini에 보내고, 대화를 DB에 저장한 뒤 응답을 돌려줍니다.

요청:

```json
{ "message": "FastAPI 배포 방법 알려줘" }
```

응답 `200`:

```json
{ "chat_id": 1, "answer": "FastAPI는 uvicorn으로 실행하고 ..." }
```

응답 `401` (비로그인):

```json
{ "error": "LOGIN_REQUIRED", "message": "로그인이 필요합니다." }
```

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
