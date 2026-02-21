const TOKEN_KEY = "branding_token";
const USER_KEY = "branding_user";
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

const clearAuthStorage = () => {
  if (typeof window !== "undefined" && typeof window.clearAuth === "function") {
    window.clearAuth();
    return;
  }
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
};

const getAuthHeaders = () => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (!token) {
    return null;
  }
  return { Authorization: `Bearer ${token}` };
};

const formatServiceName = (type) => {
  const map = {
    brand_name: "Brand Names",
    logo: "Logo Generator",
    content: "Content Generator",
    sentiment: "Sentiment Analyzer",
  };
  return map[type] || type || "Unknown";
};

const setText = (id, value) => {
  const el = document.getElementById(id);
  if (el) {
    el.textContent = value;
  }
};

const toNumber = (value) => {
  const num = Number(value);
  return Number.isFinite(num) ? num : 0;
};

const coalesceCounts = (stats) => {
  if (stats && typeof stats.by_type === "object" && stats.by_type !== null) {
    return stats.by_type;
  }
  if (stats && typeof stats.year_by_type === "object" && stats.year_by_type !== null) {
    return stats.year_by_type;
  }
  if (stats && typeof stats.month_by_type === "object" && stats.month_by_type !== null) {
    return stats.month_by_type;
  }
  return {};
};

const applyStats = (stats) => {
  const byType = coalesceCounts(stats);
  const total =
    typeof stats.total === "number"
      ? stats.total
      : Object.values(byType).reduce((sum, value) => sum + toNumber(value), 0);
  setText("totalServices", total);

  const mostUsedType =
    stats && stats.most_used_type
      ? stats.most_used_type
      : Object.keys(byType).reduce((best, key) => {
          if (!best) {
            return key;
          }
          return toNumber(byType[key]) > toNumber(byType[best]) ? key : best;
        }, "");

  if (mostUsedType) {
    setText("mostUsedService", formatServiceName(mostUsedType));
    const count =
      typeof stats.most_used_count === "number"
        ? stats.most_used_count
        : toNumber(byType[mostUsedType]);
    const detail = `${count} total requests`;
    setText("mostUsedDetail", detail);
  } else {
    setText("mostUsedService", "No usage yet");
    setText("mostUsedDetail", "Run your first service to see stats.");
  }

  setText("tableBrandTotal", toNumber(byType.brand_name));
  setText("tableLogoTotal", toNumber(byType.logo));
  setText("tableContentTotal", toNumber(byType.content));
  setText("tableSentimentTotal", toNumber(byType.sentiment));
};

const fetchStats = async () => {
  const authHeaders = getAuthHeaders();

  let lastError = null;
  for (const base of getBaseCandidates()) {
    try {
      const response = await fetch(`${base}/stats`, {
        method: "GET",
        headers: authHeaders || undefined,
      });

      const data = await response.json().catch(() => ({}));
      if (response.status === 401 && authHeaders) {
        // Retry once without auth to show global stats.
        const retry = await fetch(`${base}/stats`, { method: "GET" });
        const retryData = await retry.json().catch(() => ({}));
        if (retry.ok) {
          apiBase = base;
          applyStats(retryData);
          return;
        }
        clearAuthStorage();
        window.location.href = "login.html";
        return;
      }
      if (!response.ok) {
        throw new Error(data.detail || "Unable to load stats");
      }

      apiBase = base;
      applyStats(data);
      return;
    } catch (error) {
      lastError = error;
    }
  }

  if (lastError) {
    console.warn("Dashboard stats error:", lastError);
  }
};

const initDashboard = () => {
  fetchStats();
  setInterval(fetchStats, 15000);
};

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initDashboard);
} else {
  initDashboard();
}
