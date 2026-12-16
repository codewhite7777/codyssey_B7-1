// 질문을 /api/chat 으로 보내고, 응답을 같은 화면에 추가한다.
const form = document.getElementById("chat-form");
const input = document.getElementById("message");
const sendButton = document.getElementById("send");
const messages = document.getElementById("messages");

function addMessage(text, who) {
  document.getElementById("empty")?.remove();
  const div = document.createElement("div");
  div.className = `msg ${who}`;
  div.textContent = text; // innerHTML 대신 textContent: 응답 속 HTML이 실행되지 않게 한다
  messages.appendChild(div);
  div.scrollIntoView({ block: "end" });
  return div;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // 페이지 새로고침 없이 처리
  if (sendButton.disabled) return; // 답을 기다리는 중에는 Enter 로도 다시 보내지 않는다
  const message = input.value;
  if (!message.trim()) return;

  addMessage(message, "user");
  input.value = "";
  sendButton.disabled = true;
  const pending = addMessage("답변을 생성하고 있어요...", "bot pending");

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    const data = await response.json().catch(() => ({}));
    if (response.ok) {
      pending.textContent = data.answer;
    } else {
      pending.textContent = `${data.message || "오류가 발생했습니다."} (error: ${data.error || response.status})`;
      pending.classList.add("error");
    }
  } catch (err) {
    pending.textContent = "서버에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.";
    pending.classList.add("error");
  } finally {
    pending.classList.remove("pending");
    sendButton.disabled = false;
    input.focus();
  }
});

// Enter 로 전송, Shift+Enter 로 줄바꿈
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});
