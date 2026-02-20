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

const setWidth = (id, value) => {
  const el = document.getElementById(id);
  if (el) {
    el.style.width = value;
  }
};

const updateDonut = (id, centerId, primary, secondary) => {
  const donut = document.getElementById(id);
  const center = document.getElementById(centerId);
  if (!donut || !center) {
    return;
  }

  const total = primary + secondary;
  const percent = total ? Math.round((primary / total) * 100) : 0;
  const primaryDeg = Math.round((percent / 100) * 360);
  const secondaryDeg = total ? 360 - primaryDeg : 0;

  donut.style.background = `conic-gradient(#7c3aed 0deg ${primaryDeg}deg, #14b8a6 ${primaryDeg}deg ${
    primaryDeg + secondaryDeg
  }deg, #e2e8f0 ${primaryDeg + secondaryDeg}deg 360deg)`;
  center.textContent = `${percent}%`;
};

const updateBars = (contentCount, sentimentCount, contentBarId, sentimentBarId) => {
  const total = contentCount + sentimentCount;
  const contentPercent = total ? Math.round((contentCount / total) * 100) : 0;
  const sentimentPercent = total ? 100 - contentPercent : 0;
  setWidth(contentBarId, `${contentPercent}%`);
  setWidth(sentimentBarId, `${sentimentPercent}%`);
};

const applyStats = (stats) => {
  setText("monthTotal", stats.month_total);
  setText("yearTotal", stats.year_total);

  if (stats.most_used_type) {
    setText("mostUsedService", formatServiceName(stats.most_used_type));
    const detail = `${stats.most_used_count} requests this year`;
    setText("mostUsedDetail", detail);
  } else {
    setText("mostUsedService", "No usage yet");
    setText("mostUsedDetail", "Run your first service to see stats.");
  }

  const month = stats.month_by_type || {};
  const year = stats.year_by_type || {};

  setText("monthBrandCount", month.brand_name || 0);
  setText("monthLogoCount", month.logo || 0);
  setText("yearBrandCount", year.brand_name || 0);
  setText("yearLogoCount", year.logo || 0);

  updateDonut("monthDonut", "monthDonutCenter", month.brand_name || 0, month.logo || 0);
  updateDonut("yearDonut", "yearDonutCenter", year.brand_name || 0, year.logo || 0);

  setText("monthContentCount", month.content || 0);
  setText("monthSentimentCount", month.sentiment || 0);
  setText("yearContentCount", year.content || 0);
  setText("yearSentimentCount", year.sentiment || 0);

  updateBars(month.content || 0, month.sentiment || 0, "monthContentBar", "monthSentimentBar");
  updateBars(year.content || 0, year.sentiment || 0, "yearContentBar", "yearSentimentBar");

  setText("tableBrandMonth", month.brand_name || 0);
  setText("tableBrandYear", year.brand_name || 0);
  setText("tableLogoMonth", month.logo || 0);
  setText("tableLogoYear", year.logo || 0);
  setText("tableContentMonth", month.content || 0);
  setText("tableContentYear", year.content || 0);
  setText("tableSentimentMonth", month.sentiment || 0);
  setText("tableSentimentYear", year.sentiment || 0);
};

const fetchStats = async () => {
  const authHeaders = getAuthHeaders();
  if (!authHeaders) {
    window.location.href = "login.html";
    return;
  }

  let lastError = null;
  for (const base of getBaseCandidates()) {
    try {
      const response = await fetch(`${base}/stats`, {
        method: "GET",
        headers: authHeaders,
      });

      const data = await response.json().catch(() => ({}));
      if (response.status === 401) {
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
