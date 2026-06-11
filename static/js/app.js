const tabs = document.querySelectorAll(".tab");
const refreshBtn = document.getElementById("refreshBtn");
const loadingEl = document.getElementById("loading");
const errorBox = document.getElementById("errorBox");
const rankListEl = document.getElementById("rankList");
const statusLabel = document.getElementById("statusLabel");
const updateDate = document.getElementById("updateDate");

let currentType = "men";

function setLoading(isLoading) {
  loadingEl.classList.toggle("hidden", !isLoading);
  if (isLoading) {
    rankListEl.classList.add("hidden");
    errorBox.classList.add("hidden");
  }
}

function showError(message) {
  errorBox.textContent = message;
  errorBox.classList.remove("hidden");
  rankListEl.classList.add("hidden");
}

function renderList(rankings) {
  rankListEl.innerHTML = rankings
    .map(
      (player) => `
        <article class="rank-item">
          <div class="rank-number">${player["排名"]}</div>
          <div class="rank-name">${player["球员姓名"]}</div>
          <div class="rank-points">
            ${player["积分"]}
            <span>积分</span>
          </div>
        </article>
      `
    )
    .join("");

  rankListEl.classList.toggle("hidden", rankings.length === 0);
}

async function loadRankings(type) {
  currentType = type;
  setLoading(true);
  statusLabel.textContent = "正在加载排名...";
  updateDate.textContent = "";

  try {
    const response = await fetch(`/api/rankings?type=${type}&limit=50`);
    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.error || "加载失败，请稍后重试");
    }

    const { label, updated_at: updatedAt, rankings, source } = payload;
    const sourceText = source === "live" ? "实时更新" : "缓存数据";

    statusLabel.textContent = `${label} · 共 ${rankings.length} 名球员 · ${sourceText}`;
    updateDate.textContent = `更新日期：${updatedAt}`;

    renderList(rankings);
    errorBox.classList.add("hidden");
  } catch (error) {
    showError(error.message);
    statusLabel.textContent = "加载失败";
  } finally {
    setLoading(false);
  }
}

tabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    tabs.forEach((item) => {
      const isActive = item === tab;
      item.classList.toggle("active", isActive);
      item.setAttribute("aria-selected", String(isActive));
    });
    loadRankings(tab.dataset.type);
  });
});

refreshBtn.addEventListener("click", async () => {
  setLoading(true);
  statusLabel.textContent = "正在刷新最新排名...";
  try {
    const response = await fetch(
      `/api/rankings?type=${currentType}&limit=50&refresh=true`
    );
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.error || "刷新失败，请稍后重试");
    }
    const { label, updated_at: updatedAt, rankings } = payload;
    statusLabel.textContent = `${label} · 共 ${rankings.length} 名球员 · 实时更新`;
    updateDate.textContent = `更新日期：${updatedAt}`;
    renderList(rankings);
    errorBox.classList.add("hidden");
  } catch (error) {
    showError(error.message);
    statusLabel.textContent = "刷新失败";
  } finally {
    setLoading(false);
  }
});

const chatMessages = document.getElementById("chatMessages");
const chatInput = document.getElementById("chatInput");
const chatSendBtn = document.getElementById("chatSendBtn");
const chatError = document.getElementById("chatError");

function appendChatBubble(text, role) {
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${role}`;
  bubble.textContent = text;
  chatMessages.appendChild(bubble);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return bubble;
}

function setChatError(message) {
  if (!message) {
    chatError.classList.add("hidden");
    chatError.textContent = "";
    return;
  }
  chatError.textContent = message;
  chatError.classList.remove("hidden");
}

async function sendChatQuestion() {
  const question = chatInput.value.trim();
  if (!question) {
    setChatError("请先输入你的问题");
    return;
  }

  setChatError("");
  appendChatBubble(question, "user");
  chatInput.value = "";
  chatSendBtn.disabled = true;
  chatInput.disabled = true;

  const loadingBubble = appendChatBubble("正在思考中...", "assistant loading");

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const payload = await response.json();

    loadingBubble.remove();

    if (!response.ok) {
      throw new Error(payload.error || "提问失败，请稍后重试");
    }

    appendChatBubble(payload.answer, "assistant");
  } catch (error) {
    loadingBubble.remove();
    setChatError(error.message);
  } finally {
    chatSendBtn.disabled = false;
    chatInput.disabled = false;
    chatInput.focus();
  }
}

chatSendBtn.addEventListener("click", sendChatQuestion);

chatInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendChatQuestion();
  }
});

loadRankings("men");
