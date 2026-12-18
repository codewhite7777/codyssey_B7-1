# AI 챗봇 서비스

FastAPI, SQLite, Gemini API로 만든 웹 기반 AI 챗봇 서비스입니다. 로그인한 사용자가 질문하면 서버가 이전 대화와 함께 Gemini에 전달하고, 답변을 같은 화면에 보여 준 뒤 대화를 사용자별로 저장합니다.

- **서비스 URL:** http://13.125.25.189:8000
- **GitHub:** https://github.com/codewhite7777/codyssey_B7-1
- **작동 원리 애니메이션:** [바로 열기](https://codewhite7777.github.io/codyssey_B7-1/docs/animation.html) — 과제 산출물 8개와 과제 목표 6개를 14장면으로, 다음을 누를 때마다 한 단계씩 실제 코드와 함께 보여 줍니다. (파일: `docs/animation.html`)
- **평가 준비:** [바로 열기](https://codewhite7777.github.io/codyssey_B7-1/docs/evaluation.html) — 과제 기능 요구 순서대로 구현 방법, 근거 코드, 시연 방법, 예상 질문을 정리했습니다. (파일: `docs/evaluation.html`)

## 목차

1. [프로젝트 개요](#프로젝트-개요)
2. [시스템 구조](#시스템-구조)
3. [채팅 요청 처리 흐름](#채팅-요청-처리-흐름)
4. [인증과 접근 제어](#인증과-접근-제어)
5. [문맥 유지 전략](#문맥-유지-전략)
6. [운영: 로그와 오류 처리](#운영-로그와-오류-처리)
7. [API 명세](#api-명세)
8. [DB 구조](#db-구조)
9. [DB 확인 가이드](#db-확인-가이드)
10. [실행 방법 (로컬)](#실행-방법-로컬)
11. [환경 변수](#환경-변수)
12. [배포 (AWS EC2)](#배포-aws-ec2)
13. [민감정보 관리](#민감정보-관리)
14. [협업과 형상관리](#협업과-형상관리)
15. [팀 구성원 역할 및 개인별 작업 요약](#팀-구성원-역할-및-개인별-작업-요약)

## 프로젝트 개요

### 문제 정의

AI API를 서비스에 그냥 붙이면 다음 네 가지 문제가 생깁니다.

| 문제 | 이 프로젝트의 해결 방법 |
|---|---|
| 브라우저에서 AI API를 직접 호출하면 API 키가 노출됩니다. | AI 호출은 서버에서만 하고, 브라우저에는 답변 텍스트만 보냅니다. |
| AI는 이전 대화를 기억하지 못해서 "방금 뭐라고 했지?"에 답하지 못합니다. | 같은 사용자의 최근 5개 대화를 매 요청에 함께 보냅니다. |
| 누가 무엇을 물었는지 기록이 남지 않습니다. | 모든 질문과 답변을 사용자·시각과 함께 DB에 저장하고, 사용자 기준으로 조회합니다. |
| AI 서버가 느리거나 실패하면 화면이 멈추고 원인을 알 수 없습니다. | 15초 타임아웃과 원인별 오류 코드로 사용자에게 안내하고, 서버 로그에 원인을 남깁니다. |

### 타겟 사용자

- **질문하는 사용자:** 학습이나 업무 중에 궁금한 것을 바로 묻고, 이전 질문에 이어서 묻고 싶은 사람
- **운영자·평가자:** 누가 언제 무엇을 물었는지, 장애가 났을 때 어디서 실패했는지 확인해야 하는 사람

### 핵심 시나리오

1. 사용자가 회원가입하면 바로 로그인되고 채팅 화면으로 이동합니다.
2. 질문을 입력하면 새로고침 없이 같은 화면에 AI 답변이 표시됩니다.
3. "내가 방금 뭘 물어봤지?"처럼 이어서 물으면, 직전 대화를 바탕으로 답합니다.
4. AI 응답이 15초를 넘기면 "현재 응답이 지연되고 있어요. (error: AI_TIMEOUT)"라고 안내하고, 서버는 계속 동작합니다.
5. 다시 로그인하면 이전 대화가 그대로 보이고, `GET /api/me/chats`로 내 기록을 JSON으로 받을 수 있습니다.
6. 운영자는 서버 로그로 한 요청의 수신, AI 호출, DB 저장 결과를 순서대로 추적합니다.

### 기술 스택

| 영역 | 사용 기술 |
|---|---|
| 백엔드 | Python 3, FastAPI, uvicorn |
| 화면 | Jinja2 템플릿, 바닐라 JavaScript(`fetch`) |
| DB | SQLite (파이썬 표준 `sqlite3`, ORM 없음) |
| AI | Google Gemini API (`generateContent` REST, `httpx`) |
| 인증 | PBKDF2-SHA256 비밀번호 해시, 서명된 세션 쿠키 |
| 배포 | AWS EC2 (Ubuntu), systemd |

## 시스템 구조

```mermaid
flowchart LR
    B[사용자 브라우저] -- HTTP 요청 --> U
    U -- HTML / JSON --> B
    subgraph EC2[AWS EC2 · Ubuntu]
        U[uvicorn :8000] --> R[FastAPI 라우트]
        R --> A[auth.py<br/>해시 · 세션]
        R --> C[chat.py<br/>채팅 · 로그 조회]
        C --> AI[ai.py<br/>Gemini 호출 · 타임아웃]
        C --> D[db.py<br/>sqlite3]
        A --> D
        D --> F[(chatbot.db)]
        E[.env<br/>키 · 설정] -.-> CFG[config.py<br/>설정 읽기]
        CFG -.-> AI
        C -.-> L[서버 로그<br/>journald]
    end
    AI -- HTTPS + API 키 --> G[Gemini API]
```

브라우저는 FastAPI 서버하고만 통신합니다. Gemini API 키는 서버의 `.env`에만 있으므로 브라우저에 노출되지 않습니다.

### 주요 컴포넌트 역할

| 파일 | 역할 |
|---|---|
| `app/main.py` | 앱 생성, 세션 미들웨어, 라우터 연결, 로그 설정, 공통 오류 처리기, 시작 시 DB 초기화 |
| `app/config.py` | `.env`에서 설정값을 읽어 제공 |
| `app/auth.py` | 비밀번호 해시, 로그인 사용자 확인(`get_current_user`), 회원가입·로그인·로그아웃 |
| `app/chat.py` | 채팅 화면, `POST /api/chat`(검증 → 문맥 구성 → AI 호출 → 저장), `GET /api/me/chats` |
| `app/ai.py` | Gemini 요청 생성(`build_contents`, 일반 문장 답변 지시), 호출, 실패 원인 분류(`AIError`) |
| `app/db.py` | SQLite 연결, 테이블 생성, 요청별 연결 의존성(`get_db`) |
| `app/templates/`, `app/static/` | 화면 템플릿, 채팅 전송 스크립트(`chat.js`), 스타일 |
| `scripts/` | 대화 로그 확인 SQL과 스크립트, 테이블 확인 스크립트 |
| `deploy/chatbot.service` | EC2에서 서비스를 자동 실행·재시작하는 systemd 설정 |

### 디렉터리 구조

```
.
├── app/
│   ├── main.py          # 진입점
│   ├── config.py        # 환경 변수
│   ├── auth.py          # 인증
│   ├── chat.py          # 채팅 / 로그 조회
│   ├── ai.py            # Gemini 호출
│   ├── db.py            # SQLite
│   ├── templating.py    # 템플릿 설정
│   ├── templates/       # base, index, login, signup, chat
│   └── static/          # chat.js, style.css
├── scripts/             # check_logs.sql, check_logs.py, show_tables.py
├── deploy/              # chatbot.service
├── .env.example         # 환경 변수 견본 (값 없음)
├── .gitignore
└── requirements.txt
```

## 채팅 요청 처리 흐름

```mermaid
sequenceDiagram
    participant B as 브라우저
    participant S as FastAPI (/api/chat)
    participant DB as SQLite
    participant G as Gemini API
    B->>S: POST 질문 + 세션 쿠키
    Note over S: request_received
    S->>S: 로그인 확인 (없으면 401)
    S->>S: 입력 검증 (빈 값·1000자 초과면 400)
    S->>DB: 같은 사용자의 최근 5개 대화 조회
    Note over S: ai_call_start
    S->>G: 이전 대화 + 새 질문 (타임아웃 15초)
    alt 성공
        G-->>S: 답변
        Note over S: ai_call_success
        S->>DB: INSERT (user_id, question, answer)
        Note over S: db_save_success / db_save_fail
        S-->>B: 200 chat_id, answer
    else 타임아웃·실패
        Note over S: ai_call_fail
        S-->>B: 504 또는 502 error, message
    end
```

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

`request_id`는 한 요청의 `ai_call_start`, `ai_call_success`/`ai_call_fail`, `db_save_fail`에 같은 값으로 찍혀 이 줄들을 묶어 줍니다. 저장에 성공하면 바로 다음 줄 `db_save_success`의 `chat_id`가 DB `chats` 표의 해당 행 번호입니다.

실제 배포 서버(EC2)의 로그 (2026-12-17, `journalctl -u chatbot --since today | grep -E "request_received|ai_call|db_save" | tail -15`):

![서버 로그](docs/images/server_log.webp)

질문 한 번에 `request_received` → `ai_call_start` → `ai_call_success` → `db_save_success` 4줄이 남습니다. 마지막 요청의 `chat_id=11`은 위 DB 확인 가이드 캡처의 11번 대화와 같은 대화이고, `history=0→1→2→3`은 이전 대화가 하나씩 더 함께 전달되는 것을 보여 줍니다.

### 오류 응답

`/api/*` 경로의 오류는 `{"error": 코드, "message": 안내 문구}` 형식으로 돌아오고, 채팅 화면에 `안내 문구 (error: 코드)`로 표시됩니다.

| 코드 | HTTP | 상황 |
|---|---|---|
| `LOGIN_REQUIRED` | 401 | 로그인하지 않음 |
| `EMPTY_MESSAGE` | 400 | 빈 질문 (공백만 입력 포함) |
| `MESSAGE_TOO_LONG` | 400 | 질문이 1000자 초과 |
| `INVALID_REQUEST` | 422 | JSON 형식 오류, `message` 누락 |
| `AI_TIMEOUT` | 504 | Gemini가 `AI_TIMEOUT_SECONDS` 안에 응답하지 않음 |
| `AI_ERROR` | 502 | Gemini가 오류 상태 코드를 반환 (키 오류, 사용량 초과 등) |
| `AI_UNAVAILABLE` | 502 | Gemini 서버에 연결할 수 없음 |
| `AI_BAD_RESPONSE` | 502 | 응답에 답변이 없거나 빈 답변 (안전 필터 차단 등) |
| `INTERNAL_ERROR` | 500 | 그 밖의 예상하지 못한 오류 |

DB 저장에 실패하면 이미 받은 답변은 그대로 보여 주고(`chat_id: null`), `db_save_fail` 로그로 원인을 남깁니다.

## API 명세

| 메서드 | 경로 | 로그인 | 설명 |
|---|---|---|---|
| GET | `/` | 불필요 | 메인 페이지 |
| GET / POST | `/signup` | 불필요 | 회원가입 화면 / 처리 (폼: `username`, `password`) |
| GET / POST | `/login` | 불필요 | 로그인 화면 / 처리 (폼: `username`, `password`) |
| POST | `/logout` | 불필요 | 로그아웃 (세션 삭제) |
| GET | `/chat` | 필요 | 채팅 화면 (이전 대화 포함) |
| POST | `/api/chat` | 필요 | 질문 → AI 응답 (JSON) |
| GET | `/api/me/chats` | 필요 | 내 대화 로그 조회 (JSON) |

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

## DB 구조

SQLite 파일(`DATABASE_PATH`, 기본 `chatbot.db`)은 서버를 처음 실행할 때 자동으로 만들어집니다.

```mermaid
erDiagram
    users ||--o{ chats : "1명이 N개 대화"
    users {
        INTEGER id PK
        TEXT username UK
        TEXT password_hash
        TEXT created_at
    }
    chats {
        INTEGER id PK
        INTEGER user_id FK
        TEXT question
        TEXT answer
        TEXT created_at
    }
```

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

EC2에서는 가상환경의 파이썬으로 실행합니다(`sqlite3` 명령어는 기본 설치되어 있지 않음).

```bash
cd ~/codyssey_B7-1
venv/bin/python -m scripts.show_tables   # 표 구조와 줄 수
venv/bin/python -m scripts.check_logs    # 최근 대화 20개, 사용자별 대화 수
```

실제 배포 서버(EC2)에서 실행한 결과 (2026-12-17):

`show_tables`: 표 2개(`users`, `chats`)와 칸, 줄 수

![show_tables 실행 결과](docs/images/show_tables.png)

`check_logs`: 최근 대화(누가·언제·질문·답)와 사용자별 대화 수

![check_logs 실행 결과](docs/images/check_logs.webp)

## 실행 방법 (로컬)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # 값 채우기
uvicorn app.main:app --reload
```

브라우저에서 http://127.0.0.1:8000 에 접속합니다.

`.env`의 `SECRET_KEY`가 비어 있으면 서버가 시작되지 않습니다. 생성 방법은 [환경 변수](#환경-변수)를 참고합니다.

## 환경 변수

| 이름 | 설명 | 기본값 |
|---|---|---|
| `GEMINI_API_KEY` | Gemini API 키 | 없음 (필수) |
| `GEMINI_MODEL` | 사용할 모델 이름 | `gemini-3.5-flash-lite` |
| `SECRET_KEY` | 세션 쿠키 서명 키 | 없음 (필수) |
| `AI_TIMEOUT_SECONDS` | AI 호출 타임아웃(초) | `15` |
| `DATABASE_PATH` | SQLite 파일 경로 | `chatbot.db` |

`SECRET_KEY` 생성:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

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

## 민감정보 관리

| 항목 | 적용 내용 |
|---|---|
| 키 보관 위치 | `GEMINI_API_KEY`, `SECRET_KEY`는 `.env`에만 저장합니다. 코드와 문서에는 실제 값을 쓰지 않습니다. |
| 저장소 제외 | `.gitignore`에 `.env`, `*.db`, `*.log`를 등록해 키, 대화 데이터, 로그가 GitHub에 올라가지 않습니다. |
| 견본 제공 | `.env.example`에 변수 이름과 기본값만 적어 둡니다. 실행하는 사람이 복사해서 값을 채웁니다. |
| 키 노출 방지 | Gemini 호출은 서버에서만 하고, 키는 요청 헤더(`x-goog-api-key`)로 보냅니다. 브라우저에는 답변만 전달됩니다. |
| 비밀번호 | PBKDF2-SHA256(사용자별 salt, 20만 회 반복) 해시로만 저장합니다. 원문은 저장하지 않습니다. |
| 세션 | 쿠키는 `SECRET_KEY`로 서명되어 위조할 수 없습니다. `SECRET_KEY`가 없으면 서버가 시작을 거부합니다. |
| 오류 응답 | 사용자에게는 오류 코드와 안내만 보내고, AI 오류 본문 등 상세 원인은 서버 로그에만 남깁니다. |

## 협업과 형상관리

### 브랜치 전략

| 브랜치 | 용도 |
|---|---|
| `main` | 배포 버전. `develop`에서 릴리스 PR로만 합칩니다. |
| `develop` | 통합 브랜치. 기능 브랜치를 PR로 합칩니다. |
| `feature/*`, `docs/*` | 단계별 작업 브랜치. `develop`에서 만들고, 끝나면 PR을 엽니다. |

작업 흐름: `develop`에서 브랜치 생성 → 커밋 → PR 작성(작업 내용·확인 결과 기재) → `develop`에 머지 → 배포 시점에 `develop` → `main` 릴리스 PR.

### PR 기록

| PR | 브랜치 | 내용 |
|---|---|---|
| #1 | `feature/setup` | 프로젝트 뼈대, 환경 변수 관리 |
| #2 | `feature/base-page` | FastAPI 앱, 기본 페이지 |
| #3 | `feature/db` | SQLite 연결, `users`·`chats` 테이블 |
| #4 | `feature/auth` | 회원가입, 로그인, 접근 제어 |
| #5 | `feature/chat` | 채팅 화면, Gemini 호출 |
| #6 | `feature/context` | 최근 5개 대화로 문맥 유지 |
| #7 | `feature/error-logging` | 이벤트 로그, 실패·타임아웃 처리, 입력 검증 |
| #8 | `feature/chat-history` | 내 대화 로그 조회 API, 확인용 SQL |
| #9 | `feature/deploy` | EC2 배포 설정과 문서 |
| #10 | `develop` → `main` | 릴리스 v1 |
| #11 | `docs/readme` | 기술 문서 완성 |
| #12 | `docs/final-check` | 최종 점검 결과 반영 (문서 정확도, 키 누락 경고) |
| #13 | `develop` → `main` | 릴리스 v2 |
| #14 | `docs/animation` | 요구사항·요청 흐름 작동 원리 애니메이션 |
| #15 | `feature/fix-edge-cases` | 예외 점검에서 찾은 버그 수정 (대기 중 Enter 중복 전송, AI 빈 답변 저장) |
| #16 | `docs/readme-v3` | 협업 기록에 #15~#17 반영 |
| #17 | `develop` → `main` | 릴리스 v3 |
| #18 | `feature/deploy-fixes` | 배포 확인 결과 반영 (모델 변경, 서비스 URL, 오류 로그 한 줄 기록, 일반 문장 답변) |
| #19 | `docs/readme-v4` | 협업 기록에 #18~#20 반영 |
| #20 | `develop` → `main` | 릴리스 v4 |
| #21 | `feature/fix-long-text-wrap` | 띄어쓰기 없는 긴 글자가 말풍선 밖으로 넘치는 문제 수정 |
| #22 | `docs/readme-v5` | 협업 기록에 #21~#23 반영 |
| #23 | `develop` → `main` | 릴리스 v5 |
| #24 | `docs/pages-link` | GitHub Pages로 애니메이션 바로 열기 링크, 협업 기록에 #24~#25 반영 |
| #25 | `develop` → `main` | 릴리스 v6 |
| #26 | `docs/animation-simple` | 애니메이션을 14장면·실제 코드 설명으로 교체, 평가 준비 페이지 추가, README 로그 추적 설명 정정 |
| #27 | `develop` → `main` | 릴리스 v7 |
| #28 | `docs/evidence-captures` | EC2 실행 결과 캡처(show_tables, check_logs, 서버 로그) 추가 |
| #29 | `develop` → `main` | 릴리스 v8 |
| #30 | `docs/animation-v2` | 애니메이션을 과제 산출물·과제 목표 순서의 14장면으로 다시 구성, 평가 준비 페이지 장면 링크 갱신 |
| #31 | `develop` → `main` | 릴리스 v9 |
| #32 | `docs/no-scroll` | 애니메이션 장면을 스크롤 없이 한 화면에 맞춤, 위쪽 목차를 두 줄로 줄임 |
| #33 | `develop` → `main` | 릴리스 v10 |
| #34 | `docs/fastapi-intro` | 애니메이션 9번 장면 첫 쪽에 "FastAPI가 하는 일" 추가 |
| #35 | `develop` → `main` | 릴리스 v11 |
| #36 | `docs/polish` | 애니메이션 다듬기: 핵심 시나리오 정렬, 시스템 구조에 보안 그룹·uvicorn 연결, 라우팅 주소 목록 표 |
| #37 | `develop` → `main` | 릴리스 v12 |
| #38 | `docs/polish-2` | 애니메이션 보강: 처리 단계별 코드 위치, ChatRequest 검사, 세션 쿠키·서명, salt와 비밀번호 확인 과정, 평가 항목별 답변 |
| #39 | `develop` → `main` | 릴리스 v13 |
| #40 | `fix/image-reload` | 애니메이션 캡처 그림이 보이지 않던 문제 수정 (그림을 받을 때마다 화면 맞춤이 반복되던 버그) |
| #41 | `develop` → `main` | 릴리스 v14 |

## 팀 구성원 역할 및 개인별 작업 요약

이 프로젝트는 **1인**으로 진행했습니다. 기획, 백엔드, 화면, DB, 배포, 문서를 모두 직접 맡았습니다.

| 구성원 | 역할 |
|---|---|
| codewhite7777 | 기획, 백엔드(FastAPI), 프론트엔드(템플릿·JS), DB 설계, AI 연동, 배포, 문서화 |

### 개인별 작업 요약

| 단계 | 작업 | PR | 커밋 |
|---|---|---|---|
| 0 | 저장소 초기화, `.gitignore`, `requirements.txt`, `.env.example`, 설정 모듈 | #1 | 4 (+ 최초 커밋 1) |
| 1 | FastAPI 앱 진입점, 공통 레이아웃과 메인 페이지 템플릿, 기본 CSS | #2 | 4 |
| 2 | SQLite 연결과 테이블 스키마, 시작 시 자동 생성, 테이블 확인 스크립트 | #3 | 4 |
| 3 | PBKDF2 해시, 회원가입·로그인·로그아웃, 세션 미들웨어, 로그인 전용 채팅 페이지 | #4 | 6 |
| 4 | Gemini 호출 모듈, 채팅 API, 새로고침 없는 채팅 화면 | #5 | 6 |
| 5 | 최근 5개 대화를 Gemini 형식으로 만들어 함께 전송 | #6 | 3 |
| 6 | `AIError` 실패 분류, 입력 검증, 단계별 이벤트 로그, 공통 오류 처리기 | #7 | 5 |
| 7 | `GET /api/me/chats`, `check_logs.sql`, `check_logs.py` | #8 | 4 |
| 8 | systemd 서비스 설정, EC2 배포 문서 | #9 | 2 |
| 9 | README 기술 문서 완성 (개요, 구조, 민감정보 관리, 협업, 작업 요약), 최종 점검 결과 반영 | #11, #12 | 1 + 3 |
| 10 | 요구사항과 요청 흐름을 장면별로 보여 주는 작동 원리 애니메이션 (`docs/animation.html`) | #14 | 2 |
| 11 | 예외·엣지 상황 34가지 점검, 대기 중 Enter 중복 전송과 AI 빈 답변 저장 수정 | #15 | 1 |
| 12 | EC2 배포, 실제 Gemini 확인 결과 반영 (모델 변경, 서비스 URL, 오류 로그, 답변 형식) | #18 | 1 |
| 13 | 긴 글자(URL 등) 말풍선 줄바꿈 수정 | #21 | 1 |
| 14 | GitHub Pages 공개, README 애니메이션 링크를 바로 열리는 주소로 변경 | #24 | 1 |
| 15 | 작동 원리 애니메이션 단순화(장면별 실제 코드), 기능 요구 순서의 평가 준비 페이지 | #26 | 4 |
| 16 | EC2에서 DB 확인 스크립트와 서버 로그를 실행한 결과 캡처를 문서에 첨부 | #28 | 1 |
| 17 | 작동 원리 애니메이션을 과제 산출물 8개·과제 목표 6개 순서로 다시 구성 (장면별 승인 후 반영) | #30 | 23 |
| 18 | 애니메이션 장면이 화면 높이를 넘으면 스크롤 대신 한 화면에 맞게 줄이기 | #32 | 2 |
| 19 | 애니메이션 9번 장면에 FastAPI가 대신 해 주는 일(주소 연결, 입력 검사, 준비물, 응답 변환) 설명 추가 | #34 | 1 |
| 20 | 애니메이션 다듬기 (시스템 구조에 브라우저 → 보안 그룹 → uvicorn → main.py 연결, 라우팅을 주소 목록 표로 설명) | #36 | 1 |
| 21 | 애니메이션 보강 (처리 단계별 코드 위치, ChatRequest 입력 검사, request.session과 쿠키 서명, salt·비밀번호 확인 과정, SECRET_KEY 만드는 법, 평가 항목별 답변) | #38 | 1 |
| 22 | 애니메이션 8번 장면 캡처 그림이 보이지 않고 링크가 눌리지 않던 버그 수정 (화면 맞춤 무한 반복) | #40 | 1 |

각 단계의 상세 변경 내용과 확인 결과는 해당 PR 본문에 기록했습니다.
