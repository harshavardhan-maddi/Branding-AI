const TOKEN_KEY = "branding_token";
const USER_KEY = "branding_user";
const DISPLAY_NAME_KEY = "branding_display_name";
const DEFAULT_API_BASE = "http://127.0.0.1:8001";

const isFileProtocol =
  window.location.protocol === "file:" ||
  window.location.origin === "null" ||
  window.location.origin.startsWith("file:");
const isLikelyBackend = window.location.port === "8000";
let apiBase = isFileProtocol || !isLikelyBackend
  ? DEFAULT_API_BASE
  : window.location.origin;

const getBaseCandidates = () => {
  const bases = [apiBase];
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

window.API_BASE = apiBase;

const getToken = () => localStorage.getItem(TOKEN_KEY);
const setToken = (token) => localStorage.setItem(TOKEN_KEY, token);
const clearToken = () => localStorage.removeItem(TOKEN_KEY);

const getUser = () => {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) {
    return null;
  }
  try {
    return JSON.parse(raw);
  } catch (error) {
    return null;
  }
};

const getDisplayNameValue = () => {
  const value = localStorage.getItem(DISPLAY_NAME_KEY);
  if (!value) {
    return "";
  }
  return value.trim();
};

const setDisplayNameValue = (value) => {
  if (!value) {
    localStorage.removeItem(DISPLAY_NAME_KEY);
    return;
  }
  localStorage.setItem(DISPLAY_NAME_KEY, value.trim());
};

const saveUser = (user) => {
  const existing = getUser();
  const displayName = getDisplayNameValue() || (existing && existing.display_name);
  const payload = { ...(user || {}) };
  if (displayName) {
    payload.display_name = displayName;
  }
  localStorage.setItem(USER_KEY, JSON.stringify(payload));
};

const clearUser = () => {
  localStorage.removeItem(USER_KEY);
  localStorage.removeItem(DISPLAY_NAME_KEY);
};

const parseJwt = (token) => {
  if (!token || typeof token !== "string") {
    return null;
  }
  const parts = token.split(".");
  if (parts.length !== 3) {
    return null;
  }
  try {
    let payload = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padding = payload.length % 4;
    if (padding) {
      payload += "=".repeat(4 - padding);
    }
    const decoded = atob(payload);
    return JSON.parse(decoded);
  } catch (error) {
    return null;
  }
};

const isTokenExpired = (token) => {
  const payload = parseJwt(token);
  if (!payload || !payload.exp) {
    return false;
  }
  return Date.now() >= payload.exp * 1000;
};

const clearAuth = () => {
  clearToken();
  clearUser();
};

const isLoggedIn = () => {
  const token = getToken();
  if (!token) {
    return false;
  }
  if (isTokenExpired(token)) {
    clearAuth();
    return false;
  }
  return true;
};

const normalizeMessage = (message) => {
  if (message === null || message === undefined) {
    return "";
  }
  if (typeof message === "string") {
    return message;
  }
  try {
    return JSON.stringify(message);
  } catch {
    return String(message);
  }
};

const getDisplayName = (user) => {
  const savedName = getDisplayNameValue();
  if (savedName) {
    return savedName;
  }
  if (user && user.display_name) {
    return String(user.display_name);
  }
  if (!user || !user.email) {
    return "there";
  }
  const handle = String(user.email).split("@")[0] || "";
  if (!handle) {
    return "there";
  }
  return handle.charAt(0).toUpperCase() + handle.slice(1);
};

const normalizeEmail = (value) => {
  if (!value) {
    return "";
  }
  return value.trim().toLowerCase();
};

const setMessage = (element, message, isSuccess = false) => {
  if (!element) {
    return;
  }
  element.textContent = normalizeMessage(message);
  element.classList.toggle("success", isSuccess);
};

const formatApiError = (data) => {
  if (!data) {
    return "Request failed";
  }
  if (typeof data === "string") {
    return data;
  }
  if (Array.isArray(data.detail)) {
    return data.detail
      .map((item) => {
        if (!item || typeof item !== "object") {
          return String(item || "Invalid request");
        }
        const loc = Array.isArray(item.loc)
          ? item.loc.filter((part) => part !== "body").join(".")
          : "field";
        const msg = item.msg || "Invalid value";
        return `${loc}: ${msg}`;
      })
      .join(" | ");
  }
  if (data.detail) {
    return typeof data.detail === "string" ? data.detail : normalizeMessage(data.detail);
  }
  if (data.message) {
    return typeof data.message === "string" ? data.message : normalizeMessage(data.message);
  }
  return normalizeMessage(data);
};

const apiPost = async (path, payload) => {
  let lastError = null;
  const candidates = getBaseCandidates();

  for (const base of candidates) {
    try {
      const response = await fetch(`${base}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(formatApiError(data));
      }
      apiBase = base;
      window.API_BASE = apiBase;
      return data;
    } catch (error) {
      const message = error && error.message ? error.message : String(error);
      if (error && error.name === "TypeError") {
        lastError = error;
        continue;
      }
      if (message.toLowerCase().includes("failed to fetch")) {
        lastError = error;
        continue;
      }
      throw error;
    }
  }

  throw lastError || new Error("Request failed");
};

const getCurrentPage = () => {
  const path = window.location.pathname;
  return path.substring(path.lastIndexOf("/") + 1).toLowerCase();
};

const redirectIfLoggedIn = () => {
  const current = getCurrentPage();
  if (isLoggedIn() && (current === "login.html" || current === "register.html" || current === "signup.html")) {
    window.location.href = "index.html";
    return true;
  }
  return false;
};

const requireAuth = () => {
  const requiresAuth = document.body && document.body.dataset.requiresAuth === "true";
  if (requiresAuth && !isLoggedIn()) {
    window.location.href = "login.html";
    return true;
  }
  return false;
};

const bindProtectedLinks = () => {
  const protectedLinks = document.querySelectorAll("[data-protected='true']");
  if (!protectedLinks.length) {
    return;
  }
  protectedLinks.forEach((link) => {
    link.addEventListener("click", (event) => {
      if (!isLoggedIn()) {
        event.preventDefault();
        window.location.href = "login.html";
      }
    });
  });
};

const toggleAuthLinks = () => {
  const loggedIn = isLoggedIn();
  document.querySelectorAll("[data-auth='logged-in']").forEach((el) => {
    el.style.display = loggedIn ? "" : "none";
  });
  document.querySelectorAll("[data-auth='logged-out']").forEach((el) => {
    el.style.display = loggedIn ? "none" : "";
  });
};

const updateNavProfile = () => {
  const profileLink = document.getElementById("navProfileLink");
  const avatarImg = document.getElementById("navProfileAvatar");
  const icon = document.getElementById("navProfileIcon");
  const initials = document.getElementById("navProfileInitials");
  if (!profileLink) {
    return;
  }

  const user = getUser();

  if (!isLoggedIn()) {
    profileLink.href = "login.html";
    profileLink.classList.add("disabled");
    if (avatarImg) {
      avatarImg.style.display = "none";
    }
    if (icon) {
      icon.style.display = "grid";
    }
    if (initials) {
      initials.style.display = "none";
    }
    return;
  }

  profileLink.href = "dashboard.html";
  profileLink.classList.remove("disabled");

  if (avatarImg) {
    avatarImg.style.display = "none";
  }
  if (icon) {
    icon.style.display = "none";
  }
  if (initials) {
    const label = user && user.email ? user.email.trim() : "User";
    initials.textContent = label.charAt(0).toUpperCase();
    initials.style.display = "grid";
  }
};

const updateHomeGreeting = () => {
  const greeting = document.getElementById("homeGreeting");
  if (!greeting) {
    return;
  }
  if (!isLoggedIn()) {
    greeting.textContent = "";
    return;
  }
  const user = getUser();
  greeting.textContent = `Hello ${getDisplayName(user)}`;
  greeting.style.display = "inline-flex";
};

const bindLogout = () => {
  const btn = document.getElementById("logoutBtn");
  if (!btn) {
    return;
  }
  btn.addEventListener("click", () => {
    clearAuth();
    window.location.href = "index.html";
  });
};

const bindRegister = () => {
  const form = document.getElementById("registerForm");
  if (!form) {
    return;
  }
  const messageEl = document.getElementById("registerMessage");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = normalizeEmail(document.getElementById("registerEmail").value);
    const password = document.getElementById("registerPassword").value;
    const confirm = document.getElementById("registerConfirm").value;
    const submitBtn = form.querySelector("button[type='submit']");

    if (!email || !password) {
      setMessage(messageEl, "Please fill out all fields.");
      return;
    }

    if (password.length < 8) {
      setMessage(messageEl, "Password must be at least 8 characters.");
      return;
    }

    if (password !== confirm) {
      setMessage(messageEl, "Passwords do not match.");
      return;
    }

    try {
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = "Creating...";
      }
      const data = await apiPost("/auth/register", { email, password });
      setToken(data.access_token);
      saveUser(data.user);
      let displayName = "";
      if (typeof window !== "undefined") {
        displayName = window.prompt("What should we call you?") || "";
      }
      if (displayName.trim()) {
        setDisplayNameValue(displayName);
        saveUser({ ...data.user, display_name: displayName.trim() });
      }
      setMessage(messageEl, "Account created. Redirecting...", true);
      window.location.href = "index.html";
    } catch (error) {
      setMessage(messageEl, error.message || "Registration failed.");
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = "Create Account";
      }
    }
  });
};

const bindLogin = () => {
  const form = document.getElementById("loginForm");
  if (!form) {
    return;
  }
  const messageEl = document.getElementById("loginMessage");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const email = normalizeEmail(document.getElementById("loginEmail").value);
    const password = document.getElementById("loginPassword").value;
    const submitBtn = form.querySelector("button[type='submit']");

    if (!email || !password) {
      setMessage(messageEl, "Please fill out all fields.");
      return;
    }

    try {
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = "Signing in...";
      }
      const data = await apiPost("/auth/login", { email, password });
      setToken(data.access_token);
      saveUser(data.user);
      setMessage(messageEl, "Login successful. Redirecting...", true);
      window.location.href = "index.html";
    } catch (error) {
      setMessage(messageEl, error.message || "Login failed.");
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = "Login";
      }
    }
  });
};

const initAuth = () => {
  if (redirectIfLoggedIn()) {
    return;
  }
  if (requireAuth()) {
    return;
  }
  toggleAuthLinks();
  updateNavProfile();
  updateHomeGreeting();
  bindProtectedLinks();
  bindLogout();
  bindRegister();
  bindLogin();
};

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initAuth);
} else {
  initAuth();
}

window.clearAuth = clearAuth;
