const CHAT_TOKEN_KEY = "branding_token";
const CHAT_DEFAULT_API_BASE = "http://127.0.0.1:8001";

const isFileProtocol =
  window.location.protocol === "file:" ||
  window.location.origin === "null" ||
  window.location.origin.startsWith("file:");
const isLikelyBackend = window.location.port === "8000";
let chatApiBase = isFileProtocol || !isLikelyBackend
  ? CHAT_DEFAULT_API_BASE
  : window.location.origin;

const getChatBaseCandidates = () => {
  const bases = [chatApiBase];
  const fallbacks = [
    "http://127.0.0.1:8001",
    "http://127.0.0.1:8000",
    "http://localhost:8001",
    "http://localhost:8000",
  ];
  fallbacks.forEach((base) => {
    if (!bases.includes(base)) {
      bases.push(base);
    }
  });
  return bases;
};

const getChatToken = () => localStorage.getItem(CHAT_TOKEN_KEY);

const fetchChatJson = async (path, options = {}) => {
  let lastError = null;
  for (const base of getChatBaseCandidates()) {
    try {
      const response = await fetch(`${base}${path}`, options);
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail =
          typeof data.detail === "string"
            ? data.detail
            : data.message || "Request failed";
        throw new Error(detail);
      }
      chatApiBase = base;
      return data;
    } catch (error) {
      lastError = error;
    }
  }
  throw lastError || new Error("Request failed");
};

const createMessage = (role, text) => {
  const wrap = document.createElement("div");
  wrap.className = `chat-message chat-message-${role}`;
  wrap.textContent = text;
  return wrap;
};

const updateEmptyState = (container) => {
  const empty = container.querySelector(".chat-empty");
  if (!empty) {
    return;
  }
  if (container.querySelector(".chat-message")) {
    empty.style.display = "none";
  } else {
    empty.style.display = "block";
  }
};

const renderHistory = (items, listEl) => {
  listEl.innerHTML = "";
  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "chat-muted";
    empty.textContent = "No questions yet.";
    listEl.appendChild(empty);
    return;
  }
  items.forEach((item) => {
    const row = document.createElement("div");
    row.className = "chat-history-item";
    const question = document.createElement("strong");
    question.textContent = item.message;
    const meta = document.createElement("span");
    meta.textContent = new Date(item.created_at).toLocaleString();
    row.appendChild(question);
    row.appendChild(meta);
    listEl.appendChild(row);
  });
};

const loadHistory = async (listEl, messagesEl) => {
  const token = getChatToken();
  if (!token) {
    return;
  }
  const data = await fetchChatJson("/chat/history?limit=20", {
    method: "GET",
    headers: { Authorization: `Bearer ${token}` },
  });
  const items = Array.isArray(data.items) ? data.items : [];
  renderHistory(items, listEl);

  if (messagesEl) {
    messagesEl.innerHTML = "";
    const ordered = [...items].reverse().slice(-5);
    ordered.forEach((item) => {
      messagesEl.appendChild(createMessage("user", item.message));
      messagesEl.appendChild(createMessage("assistant", item.reply));
    });
    if (!ordered.length) {
      const empty = document.createElement("div");
      empty.className = "chat-empty";
      empty.textContent = "Ask anything about branding...";
      messagesEl.appendChild(empty);
    }
  }
};

const initChatbot = () => {
  const fab = document.getElementById("chatbotFab");
  const windowEl = document.getElementById("chatbotWindow");
  const closeBtn = document.getElementById("chatbotClose");
  const form = document.getElementById("chatForm");
  const input = document.getElementById("chatInput");
  const messagesEl = document.getElementById("chatMessages");
  const historyList = document.getElementById("chatHistoryList");

  if (!fab || !windowEl || !form || !input || !messagesEl || !historyList) {
    return;
  }

  const setWindowOpen = (isOpen) => {
    if (isOpen) {
      windowEl.classList.add("open");
      windowEl.setAttribute("aria-hidden", "false");
      windowEl.style.display = "block";
    } else {
      windowEl.classList.remove("open");
      windowEl.setAttribute("aria-hidden", "true");
      windowEl.style.display = "";
    }
  };

  const openChat = async () => {
    setWindowOpen(true);
    try {
      await loadHistory(historyList, messagesEl);
    } catch (error) {
      messagesEl.innerHTML = "";
      const msg = createMessage(
        "assistant",
        "Unable to load history right now. You can still ask a question."
      );
      messagesEl.appendChild(msg);
    }
    updateEmptyState(messagesEl);
  };

  const closeChat = () => {
    setWindowOpen(false);
  };

  fab.addEventListener("click", (event) => {
    event.preventDefault();
    openChat();
  });
  if (closeBtn) {
    closeBtn.addEventListener("click", closeChat);
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const token = getChatToken();
    if (!token) {
      messagesEl.appendChild(
        createMessage("assistant", "Please log in to use the chatbot.")
      );
      updateEmptyState(messagesEl);
      return;
    }
    const message = input.value.trim();
    if (!message) {
      return;
    }

    input.value = "";
    const userBubble = createMessage("user", message);
    messagesEl.appendChild(userBubble);
    updateEmptyState(messagesEl);

    const loadingBubble = createMessage("assistant", "Thinking...");
    loadingBubble.classList.add("chat-loading");
    messagesEl.appendChild(loadingBubble);

    try {
      const data = await fetchChatJson("/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ message }),
      });
      loadingBubble.textContent = data.reply || "No response.";
      loadingBubble.classList.remove("chat-loading");
      await loadHistory(historyList);
    } catch (error) {
      loadingBubble.textContent = error.message || "Unable to get response.";
      loadingBubble.classList.remove("chat-loading");
    }
  });
};

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initChatbot);
} else {
  initChatbot();
}
