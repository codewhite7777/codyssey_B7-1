"""대화 로그를 확인한다. sqlite3 명령어가 없어도 파이썬만으로 실행할 수 있다.

실행:
  python -m scripts.check_logs           # check_logs.sql 의 쿼리 전체 실행
  python -m scripts.check_logs alice     # 특정 사용자의 대화만 시간순으로 조회
"""
import sys
from pathlib import Path

from app.db import get_connection

SQL_FILE = Path(__file__).with_name("check_logs.sql")

USER_QUERY = """
SELECT c.id AS chat_id, c.created_at, c.question, c.answer
FROM chats c
JOIN users u ON u.id = c.user_id
WHERE u.username = ?
ORDER BY c.id
"""


def print_rows(cursor) -> None:
    columns = [col[0] for col in cursor.description]
    rows = cursor.fetchall()
    print(" | ".join(columns))
    print("-" * 60)
    for row in rows:
        print(" | ".join(str(value).replace("\n", " ") for value in row))
    print(f"({len(rows)} rows)\n")


def main() -> None:
    conn = get_connection()
    if len(sys.argv) > 1:
        username = sys.argv[1]
        print(f"## {username} 의 대화 로그")
        print_rows(conn.execute(USER_QUERY, (username,)))
    else:
        # SQL 파일에서 주석을 뺀 뒤 ; 단위로 나눠 차례로 실행한다.
        lines = [line for line in SQL_FILE.read_text(encoding="utf-8").splitlines()
                 if not line.strip().startswith("--")]
        for statement in "\n".join(lines).split(";"):
            if statement.strip():
                print_rows(conn.execute(statement))
    conn.close()


if __name__ == "__main__":
    main()
