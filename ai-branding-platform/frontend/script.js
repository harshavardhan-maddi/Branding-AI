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

const brandBtn = document.getElementById("brandBtn");
const brandResult = document.getElementById("brandResult");
const logoBtn = document.getElementById("logoBtn");
const logoPreview = document.getElementById("logoPreview");
const logoPreviewLabel = document.getElementById("logoPreviewLabel");
const logoPreviewDetail = document.getElementById("logoPreviewDetail");
const logoPalette = document.getElementById("logoPalette");
const downloadLogoBtn = document.getElementById("downloadLogoBtn");
const contentBtn = document.getElementById("contentBtn");
const contentResult = document.getElementById("contentResult");
const sentimentBtn = document.getElementById("sentimentBtn");
const sentimentResult = document.getElementById("sentimentResult");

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

const escapeHtml = (value) =>
  String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");

const getAuthHeaders = () => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (!token) {
    return null;
  }
  return { Authorization: `Bearer ${token}` };
};

const clearAuthStorage = () => {
  if (typeof window !== "undefined" && typeof window.clearAuth === "function") {
    window.clearAuth();
    return;
  }
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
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

const postJSON = async (path, payload) => {
  const authHeaders = getAuthHeaders();
  if (!authHeaders) {
    throw new Error("Please log in to continue.");
  }

  let lastError = null;
  const candidates = getBaseCandidates();

  for (const base of candidates) {
    try {
      const response = await fetch(`${base}${path}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...authHeaders,
        },
        body: JSON.stringify(payload),
      });

      const data = await response.json().catch(() => ({}));

      if (response.status === 401) {
        const message = formatApiError(data) || "Session expired. Please log in again.";
        clearAuthStorage();
        window.location.href = "login.html";
        throw new Error(message);
      }

      if (!response.ok) {
        throw new Error(formatApiError(data));
      }

      apiBase = base;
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

const setMessage = (element, message) => {
  if (element) {
    element.innerHTML = `<p>${escapeHtml(normalizeMessage(message))}</p>`;
  }
};

if (brandBtn) {
  brandBtn.addEventListener("click", async () => {
    setMessage(brandResult, "Generating brand names...");
    const businessType = document.getElementById("businessType").value || "";
    const targetAudience = document.getElementById("targetAudience").value || "";

    try {
      const data = await postJSON("/generate-brand-name", {
        business_type: businessType,
        audience: targetAudience,
      });
      const names = Array.isArray(data.names) ? data.names : [];
      if (!brandResult) {
        return;
      }
      brandResult.innerHTML = "";
      if (names.length === 0) {
        setMessage(brandResult, "No names returned yet.");
        return;
      }
      names.forEach((name) => {
        if (!name) {
          return;
        }
        if (String(name).trim().toLowerCase() === "names") {
          return;
        }
        const pill = document.createElement("span");
        pill.className = "pill";
        pill.textContent = name;
        brandResult.appendChild(pill);
      });
    } catch (error) {
      setMessage(brandResult, error.message || "Unable to reach the API.");
    }
  });
}

if (logoBtn) {
  logoBtn.addEventListener("click", async () => {
    if (logoPreviewLabel) {
      logoPreviewLabel.textContent = "Generating logo...";
    }
    if (logoPreviewDetail) {
      logoPreviewDetail.textContent = "Please wait while we build a concept.";
    }
    if (logoPalette) {
      logoPalette.innerHTML = "";
    }
    if (downloadLogoBtn) {
      downloadLogoBtn.style.display = "none";
      downloadLogoBtn.removeAttribute("href");
    }

    const brandName = document.getElementById("logoBrand").value || "";
    const industry = document.getElementById("logoIndustry").value || "";

    try {
      const data = await postJSON("/generate-logo", {
        brand_name: brandName,
        industry: industry,
      });

      if (logoPreview && data.image_base64) {
        logoPreview.src = `data:image/png;base64,${data.image_base64}`;
      }
      if (downloadLogoBtn && data.image_base64) {
        const safeName = brandName.trim() ? brandName.trim().replace(/\s+/g, "-") : "logo";
        downloadLogoBtn.href = `data:image/png;base64,${data.image_base64}`;
        downloadLogoBtn.download = `${safeName}.png`;
        downloadLogoBtn.style.display = "inline-flex";
      }
      if (logoPreviewLabel) {
        logoPreviewLabel.textContent = "Logo Preview";
      }
      if (logoPreviewDetail) {
        logoPreviewDetail.textContent = data.prompt ? data.prompt : "Concept ready.";
      }
    } catch (error) {
      if (logoPreviewLabel) {
        logoPreviewLabel.textContent = "Logo Preview";
      }
      if (logoPreviewDetail) {
        logoPreviewDetail.textContent = error.message || "Unable to reach the API.";
      }
    }
  });
}

const renderContent = (content) => {
  if (!contentResult) {
    return;
  }
  if (!content || typeof content !== "object") {
    setMessage(contentResult, "Content ready.");
    return;
  }

  const parts = [];
  if (content.headline) {
    parts.push(`<h4>Headline</h4><p>${escapeHtml(content.headline)}</p>`);
  }
  if (content.tagline) {
    parts.push(`<h4>Tagline</h4><p>${escapeHtml(content.tagline)}</p>`);
  }
  if (content.about) {
    parts.push(`<h4>About</h4><p>${escapeHtml(content.about)}</p>`);
  }
  if (Array.isArray(content.features)) {
    const featureItems = content.features
      .map((feature) => `<li>${escapeHtml(feature)}</li>`)
      .join("");
    parts.push(`<h4>Features</h4><ul>${featureItems}</ul>`);
  }
  if (content.cta) {
    parts.push(`<h4>CTA</h4><p>${escapeHtml(content.cta)}</p>`);
  }

  contentResult.innerHTML = parts.length ? parts.join("") : "<p>Content ready.</p>";
};

if (contentBtn) {
  contentBtn.addEventListener("click", async () => {
    setMessage(contentResult, "Generating content...");
    const brandName = document.getElementById("contentBrand").value || "Your brand";
    const contentType = document.getElementById("contentType").value || "Website";

    try {
      const data = await postJSON("/generate-content", {
        brand_name: brandName,
        content_type: contentType,
      });
      renderContent(data.content);
    } catch (error) {
      setMessage(contentResult, error.message || "Unable to reach the API.");
    }
  });
}

if (sentimentBtn) {
  sentimentBtn.addEventListener("click", async () => {
    setMessage(sentimentResult, "Analyzing sentiment...");
    const text = document.getElementById("sentimentText").value || "";

    try {
      const data = await postJSON("/analyze-sentiment", { text });
      sentimentResult.textContent = `Sentiment: ${data.label || "UNKNOWN"} (${(
        data.score || 0
      ).toFixed(2)})`;
    } catch (error) {
      setMessage(sentimentResult, error.message || "Unable to reach the API.");
    }
  });
}
