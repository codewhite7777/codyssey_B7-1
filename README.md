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

## 배포 (AWS EC2)

Ubuntu 서버 한 대에서 uvicorn을 systemd 서비스로 실행합니다. 서버가 재부팅되거나 프로세스가 죽어도 자동으로 다시 켜집니다.

### 1. EC2 인스턴스 준비 (AWS 콘솔)

| 항목 | 값 |
|---|---|
| AMI | Ubuntu Server 24.04 LTS |
| 인스턴스 유형 | 프리 티어 대상 (t2.micro 또는 t3.micro) |
| 키 페어 | 새로 만들고 `.pem` 파일 보관 |
| 보안 그룹 인바운드 | SSH `22` (내 IP), 사용자 지정 TCP `8000` (0.0.0.0/0) |

### 2. 서버 접속

```bash
chmod 400 my-key.pem
ssh -i my-key.pem ubuntu@<EC2 퍼블릭 IP>
```

### 3. 설치 (EC2 안에서)

```bash
sudo apt update && sudo apt install -y python3-venv git
sudo timedatectl set-timezone Asia/Seoul     # 대화 시각을 한국 시간으로 기록

git clone https://github.com/codewhite7777/codyssey_B7-1.git
cd codyssey_B7-1
python3 -m venv venv
venv/bin/pip install -r requirements.txt

cp .env.example .env
nano .env    # GEMINI_API_KEY, SECRET_KEY 입력
```

`SECRET_KEY` 생성:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### 4. 서비스 등록과 실행

```bash
sudo cp deploy/chatbot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now chatbot
sudo systemctl status chatbot      # active (running) 확인
```

브라우저에서 `http://<EC2 퍼블릭 IP>:8000` 으로 접속합니다.

### 5. 운영 명령

| 할 일 | 명령 |
|---|---|
| 서버 로그 실시간 보기 | `journalctl -u chatbot -f` |
| 채팅 이벤트 로그만 보기 | `journalctl -u chatbot \| grep -E "request_received\|ai_call\|db_save"` |
| 재시작 | `sudo systemctl restart chatbot` |
| 새 코드 반영 | `git pull && venv/bin/pip install -r requirements.txt && sudo systemctl restart chatbot` |
| 대화 로그 확인 | `venv/bin/python -m scripts.check_logs` |

> EC2 인스턴스를 중지했다가 다시 시작하면 퍼블릭 IP가 바뀝니다. 평가 기간에는 인스턴스를 켜 둡니다.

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

## 운영: 로그와 오류 처리

### 서버 로그

서버 로그는 표준 출력에 `시각 레벨 이벤트 key=value` 형식으로 남습니다.

| 이벤트 | 레벨 | 의미 |
|---|---|---|
| `request_received` | INFO | 채팅 요청 수신 |
| `input_invalid` | WARNING | 입력 검증 실패 (빈 입력, 길이 초과, 형식 오류) |
| `ai_call_start` | INFO | Gemini 호출 시작 (`request_id`, 함께 보낸 이전 대화 수) |
| `ai_call_success` | INFO | Gemini 응답 수신 (`latency_ms`) |
| `ai_call_fail` | ERROR | Gemini 호출 실패 (`code`, `detail`) |
| `db_save_success` | INFO | 대화 저장 성공 (`chat_id`) |
| `db_save_fail` | ERROR | 대화 저장 실패 (`error`) |

예시:

```
2026-12-07 10:23:10,235 INFO    request_received user_id=1 path=/api/chat
2026-12-07 10:23:10,236 INFO    ai_call_start user_id=1 request_id=b7d104e1 history=0
2026-12-07 10:23:10,278 INFO    ai_call_success request_id=b7d104e1 latency_ms=41
2026-12-07 10:23:10,280 INFO    db_save_success user_id=1 chat_id=1
```

`request_id`로 한 요청의 AI 호출부터 저장까지를 따라갈 수 있습니다.

### 오류 응답

모든 오류는 `{"error": 코드, "message": 안내 문구}` 형식으로 돌아오고, 채팅 화면에 `안내 문구 (error: 코드)`로 표시됩니다.

| 코드 | HTTP | 상황 |
|---|---|---|
| `LOGIN_REQUIRED` | 401 | 로그인하지 않음 |
| `EMPTY_MESSAGE` | 400 | 빈 질문 (공백만 입력 포함) |
| `MESSAGE_TOO_LONG` | 400 | 질문이 1000자 초과 |
| `INVALID_REQUEST` | 422 | JSON 형식 오류, `message` 누락 |
| `AI_TIMEOUT` | 504 | Gemini가 `AI_TIMEOUT_SECONDS` 안에 응답하지 않음 |
| `AI_ERROR` | 502 | Gemini가 오류 상태 코드를 반환 (키 오류, 사용량 초과 등) |
| `AI_UNAVAILABLE` | 502 | Gemini 서버에 연결할 수 없음 |
| `AI_BAD_RESPONSE` | 502 | 응답에 답변이 없음 (안전 필터 차단 등) |
| `INTERNAL_ERROR` | 500 | 그 밖의 예상하지 못한 오류 |

DB 저장에 실패하면 이미 받은 답변은 그대로 보여 주고(`chat_id: null`), `db_save_fail` 로그로 원인을 남깁니다.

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

### `GET /api/me/chats`

로그인한 사용자 **본인**의 대화 로그를 최신순으로 돌려줍니다.

| 쿼리 파라미터 | 설명 | 기본값 |
|---|---|---|
| `limit` | 가져올 개수 (1~100) | 20 |

요청 예시 (로그인 쿠키 필요):

```bash
curl -b cookie.txt "http://<서버주소>/api/me/chats?limit=2"
```

응답 `200`:

```json
{
  "user_id": 1,
  "username": "alice",
  "count": 2,
  "chats": [
    {
      "chat_id": 3,
      "question": "내가 방금 뭘 물어봤지?",
      "answer": "직전에 '로그 보는 법'을 물어보셨습니다. ...",
      "created_at": "2026-12-07 10:26:34"
    },
    {
      "chat_id": 2,
      "question": "로그 보는 법",
      "answer": "...",
      "created_at": "2026-12-07 10:26:34"
    }
  ]
}
```

응답 `401`: 비로그인 (`LOGIN_REQUIRED`) / 응답 `422`: `limit` 범위 오류 (`INVALID_REQUEST`)

## DB 확인 가이드

대화 로그는 세 가지 방법으로 확인할 수 있습니다.

1. **화면:** 로그인 후 `/chat`에 들어가면 내 이전 대화가 시간순으로 표시됩니다.
2. **API:** `GET /api/me/chats` (위 명세 참고). 브라우저에서 로그인한 상태로 주소창에 입력해도 JSON이 보입니다.
3. **SQL / 스크립트:** 서버에서 실행합니다.

```bash
# sqlite3 명령어가 있을 때
sqlite3 chatbot.db < scripts/check_logs.sql

# sqlite3 명령어가 없을 때 (같은 SQL을 파이썬으로 실행)
python -m scripts.check_logs

# 특정 사용자의 대화만 시간순으로
python -m scripts.check_logs alice
```

`scripts/check_logs.sql`은 최근 대화 20개(사용자, 시각, 질문, 응답)와 사용자별 대화 수를 조회합니다.

실행 결과 예시:

```
chat_id | username | created_at | question | answer
------------------------------------------------------------
3 | alice | 2026-12-07 10:26:34 | 내가 방금 뭘 물어봤지? | 직전에 ...
2 | alice | 2026-12-07 10:26:34 | 로그 보는 법 | ...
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
