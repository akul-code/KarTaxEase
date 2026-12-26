/**
 * app.js — KarTaxEase Frontend Controller
 * Connects cleanly to the pure-Python backend APIs (app.py).
 */

const state = {
  lang: localStorage.getItem("kte_lang") || "en",
  token: localStorage.getItem("kte_token") || "",
  activeTab: "home",
  data: null, // bootstrap payload from /api/bootstrap
  completedSteps: JSON.parse(localStorage.getItem("kte_steps") || "[]"),
  speaking: false,
  speakingStepIdx: null,
  geoDraft: {
    id: null,
    nickname: "",
    address: "",
    zone: "A",
    ward: "Ward 80",
    usage: "self_occupied",
    built_up_area: 1200,
    parking_area: 120,
    building_age: 6,
    latitude: 12.9719,
    longitude: 77.6412,
    photo_name: "",
    photo_data: "",
  },
  calcDraft: {
    zone: "A",
    usage: "self_occupied",
    built_up_area: 1450,
    parking_area: 150,
    building_age: 9,
    payment_timing: "early",
    months_late: 0,
  },
  lastCalcResult: null,
  activeAiPropId: null,
  dateFilter: "all",
  geoMapZoom: 1,
  geoAutoMessage: "",
  geoAutoMatched: false,
  geoMode: "bengaluru", // bengaluru | karnataka
  selectedAdminZoneId: "yelahanka",
  selectedDistrict: "Bengaluru Rural",
  geoWardName: "",
  geoDbSearch: "",
  geoDbResults: null,
};

// Bengaluru bounding box for interactive offline SVG zone map
const MAP_BOUNDS = {
  minLat: 12.82,
  maxLat: 13.13,
  minLng: 77.44,
  maxLng: 77.78,
};

function t(key) {
  return (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
}

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function fmtMoney(n) {
  const val = Number(n || 0);
  return "₹" + val.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function fmtMiniChat(text) {
  let safe = esc(text);
  safe = safe.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  safe = safe.replace(/`([^`]+)`/g, "<code style='background:#eef5f3;padding:1px 5px;border-radius:5px;font-size:12px;'>$1</code>");
  return safe;
}

function showToast(msg, type = "") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = "toast " + type;
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => el.classList.add("hidden"), 3400);
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.token) headers["Authorization"] = "Bearer " + state.token;
  const res = await fetch(path, { ...options, headers });
  const json = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && state.token) {
      logoutLocal();
    }
    throw new Error(json.error || "Request failed");
  }
  return json;
}

function applyStaticI18n() {
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    const val = t(key);
    if (typeof val === "string") el.textContent = val;
  });
  const phoneIn = document.getElementById("loginPhone");
  const nameIn = document.getElementById("loginName");
  const otpIn = document.getElementById("loginOtp");
  if (phoneIn) phoneIn.placeholder = t("phonePlaceholder");
  if (nameIn) nameIn.placeholder = t("nameOptionalPlaceholder");
  if (otpIn) otpIn.placeholder = t("otpPlaceholder");

  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.getAttribute("data-lang") === state.lang);
  });
}

async function setLanguage(lang) {
  if (state.speakingStepIdx !== null) {
    stopSpeaking();
  }
  state.lang = lang === "kn" ? "kn" : "en";
  localStorage.setItem("kte_lang", state.lang);
  applyStaticI18n();
  if (state.data) {
    renderAll();
    try {
      const res = await api("/api/user/preferences", {
        method: "POST",
        body: JSON.stringify({ language: state.lang }),
      });
      state.data.user = res.user;
    } catch (_) {}
  }
}

function switchTab(tab) {
  if (tab !== "guide" && state.speakingStepIdx !== null) {
    stopSpeaking();
  }
  state.activeTab = tab;
  document.querySelectorAll(".tab-panel").forEach((s) => s.classList.add("hidden"));
  const target = document.getElementById("tab-" + tab);
  if (target) target.classList.remove("hidden");

  document.querySelectorAll(".nav-tab, .bottom-tab").forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-tab") === tab);
  });
  window.scrollTo({ top: 0, behavior: "smooth" });

  if (tab === "calc" && !state.lastCalcResult) {
    runCalculation();
  }
  if (tab === "ai") {
    scrollChatToBottom();
  }
}

function updateBadges() {
  if (!state.data) return;
  const pendingPays = state.data.payments.filter((p) => p.status === "pending_approval").length;
  const pendingAlerts = state.data.notifications.filter((n) => n.requires_action === 1).length;

  ["aiBadgeTop", "aiBadgeBot"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = pendingPays;
    el.classList.toggle("hidden", pendingPays === 0);
  });
  ["remindBadgeTop", "remindBadgeBot"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = pendingAlerts;
    el.classList.toggle("hidden", pendingAlerts === 0);
  });
}

function syncDraftsFromFirstProperty() {
  if (!state.data || !state.data.properties.length) return;
  const p = state.data.properties[0];
  if (!state.geoDraft.id) {
    state.geoDraft = {
      id: p.id,
      nickname: p.nickname,
      address: p.address,
      zone: p.zone,
      ward: p.ward,
      usage: p.usage,
      built_up_area: p.built_up_area,
      parking_area: p.parking_area,
      building_age: p.building_age,
      latitude: p.latitude,
      longitude: p.longitude,
      photo_name: p.photo_name || "",
      photo_data: p.photo_data || "",
    };
  }
  if (!state.lastCalcResult) {
    state.calcDraft = {
      zone: p.zone,
      usage: p.usage,
      built_up_area: p.built_up_area,
      parking_area: p.parking_area,
      building_age: p.building_age,
      payment_timing: state.data.deadline.in_rebate_period ? "early" : "standard",
      months_late: 0,
    };
  }
  if (!state.activeAiPropId) {
    state.activeAiPropId = p.id;
  }
}

function renderAll() {
  if (!state.data) return;
  document.getElementById("headerUserInfo").textContent =
    `${state.data.user.name} • ${state.data.user.phone}`;
  updateBadges();
  renderHome();
  renderGuide();
  renderGeoTag();
  renderCalculator();
  renderAiAgent();
  renderReminders();
  renderPortals();
  switchTab(state.activeTab);
}

/* ============================================================
   TAB 1: HOME DASHBOARD
   ============================================================ */
function renderHome() {
  const container = document.getElementById("tab-home");
  const { user, properties, payments, deadline } = state.data;
  const pendingPays = payments.filter((p) => p.status === "pending_approval");
  const totalSavings = properties.reduce(
    (sum, p) => sum + (p.payment_status === "paid" ? 0 : (p.tax_estimate?.potential_rebate || 0)),
    0
  );

  const propsHtml = properties
    .map((p) => {
      const est = p.tax_estimate;
      const isPaid = p.payment_status === "paid";
      return `
      <div class="prop-card">
        <div class="prop-card-head">
          <div>
            <div style="font-size:15.5px;font-weight:800;">${esc(p.nickname)}</div>
            <div class="prop-meta">${esc(p.ward)} • Zone ${esc(p.zone)} • ${esc(p.pid_masked)}</div>
          </div>
          <span class="pill-badge ${isPaid ? "green" : "amber"}">
            ${isPaid ? "✅ " + t("statusPaid") : "⏳ " + t("statusPending")}
          </span>
        </div>
        <div class="prop-meta">📍 ${esc(p.address)}</div>
        <div class="prop-meta">GPS: <code>${Number(p.latitude).toFixed(4)}, ${Number(p.longitude).toFixed(4)}</code> • ${p.built_up_area} sq.ft</div>
        <div style="display:flex;justify-content:space-between;align-items:flex-end;margin-top:4px;gap:8px;flex-wrap:wrap;">
          <div>
            <div style="font-size:11px;color:var(--muted);">${isPaid ? t("receiptNo") + ": " + esc(p.last_paid_receipt) : t("finalPayableLabel")}</div>
            <div class="prop-amount">${fmtMoney(est?.final_payable || 0)}</div>
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <button class="btn btn-secondary btn-sm" onclick="loadPropToCalc(${p.id})">🧮 ${t("navCalc")}</button>
            <button class="btn btn-primary btn-sm" onclick="startAiPayForProp(${p.id})">🤖 ${t("qaPayAi")}</button>
          </div>
        </div>
      </div>`;
    })
    .join("");

  const receiptsHtml = payments.length
    ? payments
        .slice(0, 6)
        .map((pay) => {
          const badgeCls =
            pay.status === "paid" ? "green" : pay.status === "cancelled" ? "red" : "amber";
          const statusLbl =
            pay.status === "paid"
              ? t("approvedPaid")
              : pay.status === "cancelled"
              ? t("cancelled")
              : t("pendingApproval");
          return `
          <div class="receipt-list-item">
            <div>
              <div style="font-weight:700;font-size:14px;">${esc(pay.property_name)}</div>
              <div class="prop-meta">
                ${pay.receipt_no ? esc(t("receiptNo")) + ": <code>" + esc(pay.receipt_no) + "</code> • " : ""}
                ${esc(pay.payment_method)} • ${esc((pay.decided_at || pay.created_at || "").slice(0, 16))}
              </div>
            </div>
            <div style="text-align:right;">
              <div style="font-weight:800;">${fmtMoney(pay.amount)}</div>
              <span class="pill-badge ${badgeCls}">${statusLbl}</span>
            </div>
          </div>`;
        })
        .join("")
    : `<div class="prop-meta">${esc(t("noPaymentsYet"))}</div>`;

  container.innerHTML = `
    <div class="hero-banner">
      <div>
        <div style="font-size:13px;opacity:0.9;margin-bottom:4px;">${esc(t("welcome"))}, <strong>${esc(user.name)}</strong> (${esc(user.phone)})</div>
        <h2>${deadline.in_rebate_period ? "🎉 " + esc(t("rebateBannerTitle")) : "📅 " + esc(t("rebateExpiredTitle"))}</h2>
        <p>${esc(t("alertWindowLabel"))} <strong>${user.reminder_days} ${state.lang === "kn" ? "ದಿನ" : "days"}</strong> • ${state.lang === "kn" ? "ಕೊನೆಯ ದಿನಾಂಕ" : "Deadline"}: <strong>${esc(deadline.deadline)}</strong></p>
      </div>
      <div class="hero-kpi">
        <div class="kpi-num">${Math.max(0, deadline.days_remaining)} ${esc(t("daysLeft"))}</div>
        <div class="kpi-lbl">${esc(t("saveLabel"))}: <strong>${fmtMoney(totalSavings)}</strong></div>
      </div>
    </div>

    ${
      pendingPays.length
        ? `<div class="alert-banner">
            <span>⚠️ ${esc(t("pendingApprovalsBanner"))} (${pendingPays.length})</span>
            <button class="btn btn-amber btn-sm" onclick="switchTab('ai')">${esc(t("reviewNow"))}</button>
           </div>`
        : ""
    }

    <div class="card">
      <div class="card-title">
        <span>${esc(t("linkedProperties"))}</span>
        <button class="btn btn-secondary btn-sm" onclick="openNewGeoProperty()">+ ${esc(t("addNewProperty"))}</button>
      </div>
      <div class="grid-2">${propsHtml}</div>
    </div>

    <div class="card">
      <div class="card-title"><span>${esc(t("quickActions"))}</span></div>
      <div class="grid-3">
        <button class="qa-card" onclick="switchTab('ai')"><div class="qa-ico">🤖</div><div><div class="qa-title">${esc(t("qaPayAi"))}</div><div class="qa-sub">${esc(t("qaPayAiSub"))}</div></div></button>
        <button class="qa-card" onclick="switchTab('calc')"><div class="qa-ico">🧮</div><div><div class="qa-title">${esc(t("qaCalc"))}</div><div class="qa-sub">${esc(t("qaCalcSub"))}</div></div></button>
        <button class="qa-card" onclick="switchTab('geo')"><div class="qa-ico">📍</div><div><div class="qa-title">${esc(t("qaGeo"))}</div><div class="qa-sub">${esc(t("qaGeoSub"))}</div></div></button>
        <button class="qa-card" onclick="switchTab('guide')"><div class="qa-ico">📘</div><div><div class="qa-title">${esc(t("qaGuide"))}</div><div class="qa-sub">${esc(t("qaGuideSub"))}</div></div></button>
        <button class="qa-card" onclick="switchTab('remind')"><div class="qa-ico">🔔</div><div><div class="qa-title">${esc(t("qaRemind"))}</div><div class="qa-sub">${esc(t("qaRemindSub"))}</div></div></button>
        <button class="qa-card" onclick="switchTab('portals')"><div class="qa-ico">🏛️</div><div><div class="qa-title">${esc(t("qaPortal"))}</div><div class="qa-sub">${esc(t("qaPortalSub"))}</div></div></button>
      </div>
    </div>

    <div class="card">
      <div class="card-title">
        <span>📅 ${esc(t("datesHomeTitle"))}</span>
        <button class="btn btn-secondary btn-sm" onclick="switchTab('portals'); setTimeout(() => document.getElementById('datesCalendarCard')?.scrollIntoView({behavior:'smooth'}), 120);">${esc(t("seeFullCalendar"))} →</button>
      </div>
      ${(state.data.important_dates || [])
        .slice(0, 4)
        .map((d) => {
          const ttl = state.lang === "kn" ? d.title_kn : d.title_en;
          const pName = state.lang === "kn" ? d.portal_name_kn : d.portal_name_en;
          const lbl = state.lang === "kn" ? d.date_label_kn : d.date_label_en;
          const daysTxt =
            d.days_away === 0
              ? t("dueTodayLabel")
              : `${t("inDaysPrefix")} ${d.days_away} ${t("daysSuffix")}`;
          return `
            <div class="home-date-row cat-${esc(d.category)}">
              <div>
                <div style="font-weight:700;font-size:13.5px;">${esc(ttl)}</div>
                <div class="prop-meta">${esc(pName)} • <strong>${esc(lbl)}</strong></div>
              </div>
              <div style="display:flex;align-items:center;gap:8px;">
                <span class="date-countdown ${d.days_away <= 30 ? "urgent" : ""}">${esc(daysTxt)}</span>
                <button class="btn btn-secondary btn-sm" onclick="applyDateToReminder('${esc(d.next_date)}')">🔔 ${esc(t("setReminderForDate"))}</button>
              </div>
            </div>`;
        })
        .join("")}
    </div>

    <div class="card">
      <div class="card-title"><span>${esc(t("recentReceipts"))}</span></div>
      ${receiptsHtml}
    </div>
  `;
}

/* ============================================================
   TAB 2: INTERACTIVE TUTORIAL / GUIDE
   ============================================================ */
function renderGuide() {
  const container = document.getElementById("tab-guide");
  const steps = t("tutorialSteps");
  const pct = Math.round((state.completedSteps.length / steps.length) * 100);

  const stepsHtml = steps
    .map((s, idx) => {
      const done = state.completedSteps.includes(idx);
      return `
      <div class="step-card ${done ? "done" : ""}">
        <div class="step-num">${done ? "✓" : idx + 1}</div>
        <div class="step-body">
          <div class="step-head">
            <h3>${esc(s.title)}</h3>
            <span class="pill-badge">${esc(s.time)}</span>
          </div>
          <p class="step-desc">${esc(s.desc)}</p>
          <div class="step-tip">💡 ${esc(s.tip)}</div>
          <div class="step-actions">
            <button class="btn ${done ? "btn-success" : "btn-secondary"} btn-sm" onclick="toggleTutorialStep(${idx})">
              ${done ? "✓ " + esc(t("completed")) : esc(t("markDone"))}
            </button>
            <button class="btn btn-primary btn-sm" onclick="switchTab('${s.actionTab}')">
              ${esc(s.actionLabel)} →
            </button>
            <button class="btn ${state.speakingStepIdx === idx ? "btn-danger" : "btn-ghost"} btn-sm" onclick="speakText(${idx})" aria-pressed="${state.speakingStepIdx === idx}">
              ${state.speakingStepIdx === idx ? "⏹ " + esc(t("stopReading")) : "🔊 " + esc(t("readAloud"))}
            </button>
          </div>
        </div>
      </div>`;
    })
    .join("");

  container.innerHTML = `
    <div class="page-header">
      <h1>📘 ${esc(t("guideTitle"))}</h1>
      <p>${esc(t("guideSubtitle"))}</p>
    </div>

    <div class="card">
      <div class="card-title">
        <span>${esc(t("guideProgress"))}</span>
        <span class="pill-badge green">${state.completedSteps.length} / ${steps.length} (${pct}%)</span>
      </div>
      <div class="progress-bar-wrap"><div class="progress-bar-fill" style="width:${pct}%"></div></div>
    </div>

    <div class="card" style="background:linear-gradient(135deg,#ecfdf5,#f0fdfa);border-color:#99d5cc;">
      <div class="card-title">
        <span>📍 ${esc(t("geoTagTipTitle"))}</span>
        <button class="btn btn-primary btn-sm" onclick="switchTab('geo')">${esc(t("navGeo"))} →</button>
      </div>
      <p style="font-size:13.5px;color:#115e59;">${esc(t("geoTagTipBody"))}</p>
    </div>

    <div style="margin-top:16px;">${stepsHtml}</div>
  `;
}

function toggleTutorialStep(idx) {
  const pos = state.completedSteps.indexOf(idx);
  if (pos >= 0) state.completedSteps.splice(pos, 1);
  else state.completedSteps.push(idx);
  localStorage.setItem("kte_steps", JSON.stringify(state.completedSteps));
  renderGuide();
}

function stopSpeaking(showMessage = false) {
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
  state.speaking = false;
  state.speakingStepIdx = null;
  if (document.getElementById("tab-guide")) {
    renderGuide();
  }
  if (showMessage) {
    showToast(state.lang === "kn" ? "⏹ ಓದುವುದನ್ನು ನಿಲ್ಲಿಸಲಾಗಿದೆ" : "⏹ Stopped reading aloud.");
  }
}

function speakText(idx) {
  if (!("speechSynthesis" in window)) {
    showToast("Speech synthesis not supported in this browser.", "error");
    return;
  }
  // Toggle off if clicking the same step that is currently being read aloud
  if (state.speakingStepIdx === idx) {
    stopSpeaking(true);
    return;
  }
  // Stop any previous speech before starting the newly clicked step
  window.speechSynthesis.cancel();
  const s = t("tutorialSteps")[idx];
  const utter = new SpeechSynthesisUtterance(`${s.title}. ${s.desc}`);
  utter.lang = state.lang === "kn" ? "kn-IN" : "en-IN";
  state.speaking = true;
  state.speakingStepIdx = idx;
  utter.onend = () => {
    if (state.speakingStepIdx === idx) {
      state.speaking = false;
      state.speakingStepIdx = null;
      renderGuide();
    }
  };
  utter.onerror = () => {
    if (state.speakingStepIdx === idx) {
      state.speaking = false;
      state.speakingStepIdx = null;
      renderGuide();
    }
  };
  renderGuide();
  window.speechSynthesis.speak(utter);
  showToast(state.lang === "kn" ? "🔊 ಓದುತ್ತಿದೆ... (ನಿಲ್ಲಿಸಲು ಮತ್ತೆ ಒತ್ತಿ)" : "🔊 Reading step aloud... (click Stop to pause)");
}

/* ============================================================
   TAB 3: GEO-TAGGED PROPERTY LOCATOR (Auto-Detect + Clear Map)
   ============================================================ */
function latLngToSvg(lat, lng, w = 720, h = 440) {
  const x = ((lng - MAP_BOUNDS.minLng) / (MAP_BOUNDS.maxLng - MAP_BOUNDS.minLng)) * w;
  const y = (1 - (lat - MAP_BOUNDS.minLat) / (MAP_BOUNDS.maxLat - MAP_BOUNDS.minLat)) * h;
  return {
    x: Math.max(24, Math.min(w - 24, x)),
    y: Math.max(28, Math.min(h - 24, y)),
  };
}

function svgToLatLng(x, y, w = 720, h = 440) {
  const lng = MAP_BOUNDS.minLng + (x / w) * (MAP_BOUNDS.maxLng - MAP_BOUNDS.minLng);
  const lat = MAP_BOUNDS.minLat + (1 - y / h) * (MAP_BOUNDS.maxLat - MAP_BOUNDS.minLat);
  return {
    lat: Number(lat.toFixed(5)),
    lng: Number(lng.toFixed(5)),
  };
}

function getZoomViewBox() {
  const d = state.geoDraft;
  const W = 720;
  const H = 440;
  const z = Math.max(1, Math.min(2.6, state.geoMapZoom || 1));
  if (z <= 1.01) return `0 0 ${W} ${H}`;
  const pin = latLngToSvg(d.latitude, d.longitude, W, H);
  const vw = W / z;
  const vh = H / z;
  const vx = Math.max(0, Math.min(W - vw, pin.x - vw / 2));
  const vy = Math.max(0, Math.min(H - vh, pin.y - vh / 2));
  return `${vx.toFixed(1)} ${vy.toFixed(1)} ${vw.toFixed(1)} ${vh.toFixed(1)}`;
}

function renderGeoTag() {
  const container = document.getElementById("tab-geo");
  const d = state.geoDraft;
  const W = 720;
  const H = 440;
  const center = latLngToSvg(12.9756, 77.5946, W, H);
  const pin = latLngToSvg(d.latitude, d.longitude, W, H);
  const vb = getZoomViewBox();

  const quickAreas = [
    "Indiranagar", "Koramangala", "Jayanagar", "Malleshwaram",
    "HSR Layout", "Whitefield", "Hebbal", "Yelahanka",
    "Electronic City", "Kengeri", "RR Nagar", "KR Puram",
  ];

  // Key clickable localities shown directly on the map
  const mapLabels = [
    { name: "MG Road", lat: 12.9756, lng: 77.6066, zone: "A", ward: "Ward 111", dx: 8, dy: -6 },
    { name: "Indiranagar", lat: 12.9719, lng: 77.6412, zone: "A", ward: "Ward 80", dx: 10, dy: 4 },
    { name: "Koramangala", lat: 12.9352, lng: 77.6245, zone: "A", ward: "Ward 151", dx: 10, dy: 4 },
    { name: "Jayanagar", lat: 12.9250, lng: 77.5938, zone: "B", ward: "Ward 168", dx: -76, dy: 4 },
    { name: "Malleshwaram", lat: 13.0031, lng: 77.5643, zone: "B", ward: "Ward 45", dx: -94, dy: 4 },
    { name: "HSR Layout", lat: 12.9121, lng: 77.6446, zone: "B", ward: "Ward 174", dx: 10, dy: 14 },
    { name: "Whitefield", lat: 12.9698, lng: 77.7499, zone: "C", ward: "Ward 84", dx: -74, dy: -10 },
    { name: "Hebbal", lat: 13.0358, lng: 77.5970, zone: "C", ward: "Ward 21", dx: 10, dy: 4 },
    { name: "Banashankari", lat: 12.9255, lng: 77.5468, zone: "C", ward: "Ward 162", dx: -92, dy: 16 },
    { name: "Yelahanka", lat: 13.1007, lng: 77.5963, zone: "D", ward: "Ward 4", dx: 10, dy: 4 },
    { name: "KR Puram", lat: 13.0075, lng: 77.6959, zone: "D", ward: "Ward 52", dx: 10, dy: 4 },
    { name: "RR Nagar", lat: 12.9141, lng: 77.5205, zone: "D", ward: "Ward 160", dx: -68, dy: 4 },
    { name: "Electronic City", lat: 12.8452, lng: 77.6602, zone: "D", ward: "Ward 191", dx: -96, dy: 4 },
    { name: "Kengeri", lat: 12.9177, lng: 77.4833, zone: "E", ward: "Ward 159", dx: -56, dy: -10 },
  ];

  // Subtle road corridor lines for instant visual orientation
  const roadPts = (arr) => arr.map(([lt, lg]) => {
    const p = latLngToSvg(lt, lg, W, H);
    return `${p.x.toFixed(1)},${p.y.toFixed(1)}`;
  }).join(" ");

  const roadsSvg = `
    <polyline points="${roadPts([[13.128, 77.60], [13.036, 77.597], [12.976, 77.595], [12.925, 77.594], [12.845, 77.660]])}" fill="none" stroke="#ffffff" stroke-width="5" opacity="0.88" stroke-linecap="round" stroke-linejoin="round"/>
    <polyline points="${roadPts([[12.918, 77.483], [12.950, 77.540], [12.976, 77.595], [12.972, 77.641], [13.008, 77.696], [12.970, 77.750]])}" fill="none" stroke="#ffffff" stroke-width="5" opacity="0.88" stroke-linecap="round" stroke-linejoin="round"/>
    <polyline points="${roadPts([[13.036, 77.597], [13.014, 77.652], [12.959, 77.697], [12.926, 77.676], [12.912, 77.645], [12.916, 77.610], [12.925, 77.547], [12.972, 77.530], [13.028, 77.541], [13.036, 77.597]])}" fill="none" stroke="#cbd5e1" stroke-width="2.5" stroke-dasharray="6 4" opacity="0.85"/>
  `;

  const localitiesSvg = mapLabels
    .map((lm) => {
      const pt = latLngToSvg(lm.lat, lm.lng, W, H);
      const pillW = Math.max(52, lm.name.length * 6.3 + 12);
      const isSelected = Math.abs(d.latitude - lm.lat) < 0.008 && Math.abs(d.longitude - lm.lng) < 0.008;
      return `<g class="map-locality-node" onclick="selectLocalityChip('${lm.name}', event)">
        <rect x="${pt.x + lm.dx}" y="${pt.y + lm.dy - 11}" width="${pillW}" height="17" rx="5"
              fill="${isSelected ? "#0f766e" : "rgba(255,255,255,0.92)"}"
              stroke="${isSelected ? "#0f766e" : "#94a3b8"}" stroke-width="1"/>
        <text x="${pt.x + lm.dx + 6}" y="${pt.y + lm.dy + 1}" font-size="10.2" font-weight="700"
              fill="${isSelected ? "#ffffff" : "#0f172a"}">${lm.name}</text>
        <circle cx="${pt.x}" cy="${pt.y}" r="${isSelected ? 5.5 : 4.2}"
                fill="${isSelected ? "#d97706" : "#334155"}" stroke="#fff" stroke-width="1.6"/>
      </g>`;
    })
    .join("");

  const savedPinsSvg = state.data.properties
    .map((p) => {
      const pt = latLngToSvg(p.latitude, p.longitude, W, H);
      return `<circle cx="${pt.x}" cy="${pt.y}" r="6.5" fill="#0f766e" stroke="#fff" stroke-width="2" opacity="0.9"/>`;
    })
    .join("");

  const pinBadgeText = `${(d.nickname || "Property").slice(0, 18)} • Zone ${d.zone} • ${d.ward}`;
  const pinBadgeW = Math.max(120, pinBadgeText.length * 6.6 + 18);
  const badgeX = pin.x + pinBadgeW / 2 > W - 8 ? W - 8 - pinBadgeW : pin.x - pinBadgeW / 2 < 8 ? 8 : pin.x - pinBadgeW / 2;
  const badgeY = pin.y < 64 ? pin.y + 12 : pin.y - 56;

  const savedListHtml = state.data.properties
    .map(
      (p) => `
      <div class="receipt-list-item">
        <div>
          <div style="font-weight:700;">📍 ${esc(p.nickname)} <span class="pill-badge">Zone ${esc(p.zone)}</span> <span class="pill-badge indigo">${esc(p.ward)}</span></div>
          <div class="prop-meta">${esc(p.address)} • ${Number(p.latitude).toFixed(4)}, ${Number(p.longitude).toFixed(4)}</div>
        </div>
        <button class="btn btn-secondary btn-sm" onclick="editGeoProperty(${p.id})">${esc(t("editPin"))}</button>
      </div>`
    )
    .join("");

  const gmapsUrl = `https://www.google.com/maps?q=${d.latitude},${d.longitude}`;
  const osmUrl = `https://www.openstreetmap.org/?mlat=${d.latitude}&mlon=${d.longitude}#map=15/${d.latitude}/${d.longitude}`;

  container.innerHTML = `
    <div class="page-header">
      <h1>📍 ${esc(t("geoTitle"))}</h1>
      <p>${esc(t("geoSubtitle"))}</p>
    </div>

    <!-- STEP 1: EASY AUTO-FILL FROM PROPERTY NAME & ADDRESS -->
    <div class="card">
      <div class="card-title">
        <span class="geo-step-badge">${esc(t("geoStep1Title"))}</span>
        <button class="btn btn-secondary btn-sm" onclick="openNewGeoProperty()">+ ${esc(t("addNewProperty"))}</button>
      </div>

      <!-- Mode Switch: Bengaluru BBMP Wards vs Other Karnataka Cities & Small Towns -->
      <div class="geo-mode-tabs">
        <button type="button" class="geo-mode-btn ${state.geoMode === "bengaluru" ? "active" : ""}" onclick="setGeoMode('bengaluru')">🏙️ ${esc(t("geoModeBengaluru"))}</button>
        <button type="button" class="geo-mode-btn ${state.geoMode === "karnataka" ? "active" : ""}" onclick="setGeoMode('karnataka')">🏘️ ${esc(t("geoModeKarnataka"))}</button>
      </div>

      <!-- Global Quick Search across Wards, Sub-Areas & Small Towns -->
      <div class="field" style="margin-bottom:10px;">
        <div style="display:flex;gap:8px;">
          <input class="input" id="geoDbSearchInput" value="${esc(state.geoDbSearch)}" placeholder="${esc(t("geoSearchDbPlaceholder"))}" oninput="handleDbSearch(this.value)" />
          ${state.geoDbSearch ? `<button type="button" class="btn btn-ghost btn-sm" onclick="clearDbSearch()">✕</button>` : ""}
        </div>
        ${renderDbSearchDropdown()}
      </div>

      <div class="form-row-2">
        <div class="field" style="margin-bottom:8px;">
          <label>${esc(t("propNickname"))}</label>
          <input class="input" id="geoNickname" value="${esc(d.nickname)}" placeholder="e.g. Yelahanka Home / Jayanagar Flat" oninput="scheduleGeoLookup()" />
        </div>
        <div class="field" style="margin-bottom:8px;">
          <label>${esc(t("propAddress"))}</label>
          <div style="display:flex;gap:8px;">
            <input class="input" id="geoAddress" value="${esc(d.address)}" placeholder="e.g. Attur Layout, Yelahanka, Bengaluru" oninput="scheduleGeoLookup()" />
            <button type="button" class="btn btn-primary btn-sm" style="white-space:nowrap;" onclick="runGeoLookupNow()">🔍 ${esc(t("geoFindBtn"))}</button>
          </div>
        </div>
      </div>

      <div id="geoAutoStatus" class="geo-auto-status ${state.geoAutoMatched ? "" : "muted"}">
        ${state.geoAutoMessage ? esc(state.geoAutoMessage) : "💡 " + esc(t("geoTypeHint"))}
      </div>

      ${state.geoMode === "bengaluru" ? renderBengaluruZoneDirectory() : renderKarnatakaUlbDirectory()}

      <!-- Editable Detected Summary (Zone + Ward Number + Ward Name) -->
      <div class="geo-detected-grid" style="grid-template-columns:repeat(auto-fit,minmax(160px,1fr));">
        <div class="geo-stat-box">
          <label>✓ ${esc(t("propZone"))} (${state.lang === "kn" ? "ತಿದ್ದಬಹುದು" : "Editable"})</label>
          <select class="select" id="geoZone" onchange="onManualZoneChange()">
            ${["A", "B", "C", "D", "E", "F"].map((z) => `<option value="${z}" ${d.zone === z ? "selected" : ""}>Zone ${z}</option>`).join("")}
          </select>
        </div>
        <div class="geo-stat-box">
          <label>✓ ${esc(t("propWard"))} (${state.lang === "kn" ? "ತಿದ್ದಬಹುದು" : "Editable"})</label>
          <input class="input" id="geoWard" value="${esc(d.ward)}" oninput="state.geoDraft.ward=this.value; updateMapPinVisual();" />
        </div>
        <div class="geo-stat-box">
          <label>✓ ${esc(t("geoWardNameLabel"))}</label>
          <input class="input" id="geoWardName" value="${esc(state.geoWardName)}" placeholder="e.g. Attur / Kempegowda" oninput="state.geoWardName=this.value" />
        </div>
      </div>
      <div class="prop-meta" style="margin-top:6px;">✏️ ${esc(t("geoEditableNote"))}</div>
    </div>

    <!-- STEP 2: CRYSTAL-CLEAR INTERACTIVE BENGALURU MAP -->
    <div class="card">
      <div class="card-title">
        <span class="geo-step-badge">${esc(t("geoStep2Title"))}</span>
        <span class="pill-badge green" id="geoLivePill">Zone ${esc(d.zone)} • ${esc(d.ward)}</span>
      </div>

      <div class="map-toolbar">
        <div style="display:flex;flex-wrap:wrap;gap:8px;">
          <button id="gpsBtn" class="btn btn-primary btn-sm" onclick="captureLiveGps()">🎯 ${esc(t("useGps"))}</button>
          <a href="${gmapsUrl}" target="_blank" rel="noopener noreferrer" class="btn btn-secondary btn-sm">🗺️ ${esc(t("openGoogleMaps"))} ↗</a>
          <a href="${osmUrl}" target="_blank" rel="noopener noreferrer" class="btn btn-secondary btn-sm">🌐 ${esc(t("openOsm"))} ↗</a>
        </div>
        <div class="map-zoom-group">
          <button type="button" class="btn btn-ghost btn-sm" onclick="zoomGeoMap(0.4)" title="${esc(t("geoZoomIn"))}">＋</button>
          <button type="button" class="btn btn-ghost btn-sm" onclick="zoomGeoMap(-0.4)" title="${esc(t("geoZoomOut"))}">－</button>
          <button type="button" class="btn btn-ghost btn-sm" onclick="resetGeoMapZoom()">${esc(t("geoZoomReset"))}</button>
        </div>
      </div>

      <div class="map-wrap">
        <svg id="zoneMapSvg" viewBox="${vb}" onclick="handleMapClick(event)">
          <rect width="${W}" height="${H}" fill="#eef5f3" />
          <!-- Clear subtle grid -->
          <path d="M0 110 H720 M0 220 H720 M0 330 H720 M180 0 V440 M360 0 V440 M540 0 V440" stroke="#dce9e5" stroke-width="1"/>
          <!-- Zone rings F -> A (high clarity) -->
          <circle cx="${center.x}" cy="${center.y}" r="265" fill="rgba(100,116,139,0.12)" stroke="#64748b" stroke-width="1.2" stroke-dasharray="5 4" />
          <circle cx="${center.x}" cy="${center.y}" r="196" fill="rgba(14,165,233,0.13)" stroke="#0284c7" stroke-width="1.2" stroke-dasharray="5 4" />
          <circle cx="${center.x}" cy="${center.y}" r="140" fill="rgba(16,185,129,0.15)" stroke="#059669" stroke-width="1.2" stroke-dasharray="5 4" />
          <circle cx="${center.x}" cy="${center.y}" r="94" fill="rgba(245,158,11,0.18)" stroke="#d97706" stroke-width="1.4" />
          <circle cx="${center.x}" cy="${center.y}" r="54" fill="rgba(239,68,68,0.20)" stroke="#dc2626" stroke-width="1.8" />
          <!-- Major roads -->
          ${roadsSvg}
          <!-- Zone badges -->
          <text x="${center.x - 18}" y="${center.y - 36}" font-size="11" font-weight="900" fill="#991b1b">Zone A</text>
          <text x="${center.x - 18}" y="${center.y - 75}" font-size="11" font-weight="900" fill="#92400e">Zone B</text>
          <text x="${center.x - 18}" y="${center.y - 120}" font-size="11" font-weight="900" fill="#065f46">Zone C</text>
          <text x="${center.x - 18}" y="${center.y - 174}" font-size="11" font-weight="900" fill="#075985">Zone D</text>
          <text x="${center.x - 24}" y="${center.y - 235}" font-size="11" font-weight="900" fill="#475569">Zone E / F</text>
          ${localitiesSvg}
          ${savedPinsSvg}
          <!-- Active Pin + Tooltip -->
          <g transform="translate(${pin.x}, ${pin.y})">
            <circle r="18" fill="rgba(217,119,6,0.22)" />
            <circle r="10" fill="rgba(217,119,6,0.34)" />
            <path d="M0 0 C-9 -12 -14 -20 -14 -27 A14 14 0 1 1 14 -27 C14 -20 9 -12 0 0 Z" fill="#d97706" stroke="#fff" stroke-width="2.5"/>
            <circle cy="-27" r="5" fill="#fff"/>
          </g>
          <g>
            <rect x="${badgeX}" y="${badgeY}" width="${pinBadgeW}" height="24" rx="7" fill="#0f172a" opacity="0.93"/>
            <text x="${badgeX + pinBadgeW / 2}" y="${badgeY + 16}" text-anchor="middle" font-size="11" font-weight="800" fill="#ffffff">${esc(pinBadgeText)}</text>
          </g>
        </svg>
      </div>

      <div class="map-legend">
        <span><i class="map-swatch" style="background:#ef4444;"></i>${esc(t("geoLegendA"))}</span>
        <span><i class="map-swatch" style="background:#f59e0b;"></i>${esc(t("geoLegendB"))}</span>
        <span><i class="map-swatch" style="background:#10b981;"></i>${esc(t("geoLegendC"))}</span>
        <span><i class="map-swatch" style="background:#0ea5e9;"></i>${esc(t("geoLegendD"))}</span>
        <span><i class="map-swatch" style="background:#64748b;"></i>${esc(t("geoLegendEF"))}</span>
      </div>
    </div>

    <!-- STEP 3: SIZE, OPTIONAL PHOTO & SAVE -->
    <div class="card">
      <div class="card-title"><span class="geo-step-badge">${esc(t("geoStep3Title"))}</span></div>

      <div class="grid-2">
        <div>
          <div class="form-row-2">
            <div class="field">
              <label>${esc(t("propUsage"))}</label>
              <select class="select" id="geoUsage">
                <option value="self_occupied" ${d.usage === "self_occupied" ? "selected" : ""}>${esc(t("usageSelf"))}</option>
                <option value="tenanted" ${d.usage === "tenanted" ? "selected" : ""}>${esc(t("usageTenanted"))}</option>
                <option value="commercial" ${d.usage === "commercial" ? "selected" : ""}>${esc(t("usageCommercial"))}</option>
              </select>
            </div>
            <div class="field">
              <label>${esc(t("propArea"))}</label>
              <input class="input" id="geoArea" type="number" value="${d.built_up_area}" />
            </div>
          </div>

          <div class="form-row-2">
            <div class="field">
              <label>${esc(t("propParking"))}</label>
              <input class="input" id="geoParking" type="number" value="${d.parking_area}" />
            </div>
            <div class="field">
              <label>${esc(t("propAge"))}</label>
              <input class="input" id="geoAge" type="number" value="${d.building_age}" />
            </div>
          </div>

          <div class="form-row-2">
            <div class="field">
              <label>${esc(t("latLabel"))} (${esc(t("geoAdvancedCoords"))})</label>
              <input class="input" id="geoLat" type="number" step="0.0001" value="${d.latitude}" />
            </div>
            <div class="field">
              <label>${esc(t("lngLabel"))}</label>
              <input class="input" id="geoLng" type="number" step="0.0001" value="${d.longitude}" />
            </div>
          </div>
        </div>

        <div>
          <div class="field">
            <label>📸 ${esc(t("photoLabel"))}</label>
            <input class="input" type="file" accept="image/*" onchange="handleGeoPhoto(event)" />
            ${
              d.photo_data
                ? `<div class="photo-preview-wrap">
                    <img src="${d.photo_data}" alt="Property preview" />
                    <div class="photo-watermark">📍 ${d.latitude.toFixed(5)}, ${d.longitude.toFixed(5)} | Zone ${esc(d.zone)} | ${esc(d.ward)} | ${new Date().toLocaleDateString()}</div>
                   </div>`
                : `<div class="info-strip" style="margin-top:8px;">📸 ${esc(t("geoTagTipBody"))}</div>`
            }
          </div>
        </div>
      </div>

      <button class="btn btn-primary btn-full" onclick="saveGeoProperty()" style="margin-top:8px;">💾 ${esc(t("saveGeoTag"))}</button>
    </div>

    <div class="card">
      <div class="card-title"><span>${esc(t("savedPropertiesTitle"))}</span></div>
      ${savedListHtml}
    </div>

    <div class="card" style="background:var(--surface-alt);">
      <div class="card-title"><span>🏛️ ${esc(t("geoOfficialDbTitle"))}</span></div>
      <p class="prop-meta">${esc(t("geoOfficialDbNote"))}</p>
      <div class="official-links-grid">
        ${(state.data.directory_links || [])
          .map(
            (lk) =>
              `<a href="${esc(lk.url)}" target="_blank" rel="noopener noreferrer" class="btn btn-secondary btn-sm" style="justify-content:space-between;">
                <span>${esc(state.lang === "kn" ? lk.name_kn : lk.name_en)}</span><span>↗</span>
              </a>`
          )
          .join("")}
      </div>
    </div>
  `;
}

function renderDbSearchDropdown() {
  const res = state.geoDbResults;
  if (!res || !state.geoDbSearch) return "";
  const wards = res.wards || [];
  const towns = res.towns || [];
  if (!wards.length && !towns.length) return "";
  return `
    <div style="margin-top:8px;padding:10px;border:1.5px solid var(--primary);border-radius:12px;background:#f0fdfa;">
      <div style="display:flex;flex-wrap:wrap;gap:6px;">
        ${wards
          .slice(0, 8)
          .map(
            (w) =>
              `<button type="button" class="subarea-chip" onclick="pickSubArea('${esc(w.admin_zone_id)}', ${w.ward_no}, '${esc((w.matched_sub_areas && w.matched_sub_areas[0]) || w.ward_name)}')">
                <strong>Ward ${w.ward_no}</strong> • ${esc(w.ward_name)} (${esc((w.matched_sub_areas && w.matched_sub_areas[0]) || "")})
              </button>`
          )
          .join("")}
        ${towns
          .slice(0, 8)
          .map(
            (tn) =>
              `<button type="button" class="subarea-chip" onclick="pickUlbTown('${esc(tn.district)}', '${esc(tn.type)}', '${esc(tn.town)}')">
                🏘️ ${esc(tn.town)} <span style="opacity:0.7;">(${esc(tn.type)} • ${esc(tn.district)})</span>
              </button>`
          )
          .join("")}
      </div>
    </div>`;
}

function renderBengaluruZoneDirectory() {
  const zones = state.data.bbmp_zones || [];
  const activeZone = zones.find((z) => z.id === state.selectedAdminZoneId) || zones[0];
  if (!activeZone) return "";

  const zoneChips = zones
    .map(
      (z) =>
        `<button type="button" class="chip-btn ${z.id === activeZone.id ? "active" : ""}" onclick="selectAdminZone('${z.id}')">
          ${esc(state.lang === "kn" ? z.name_kn : z.name_en)} (${z.wards.length})
        </button>`
    )
    .join("");

  const wardsHtml = activeZone.wards
    .map((w) => {
      const isSelected = String(state.geoDraft.ward).trim() === `Ward ${w.ward_no}`;
      const wn = state.lang === "kn" ? w.ward_name_kn : w.ward_name;
      return `
        <div class="ward-dir-card ${isSelected ? "selected" : ""}">
          <div class="ward-dir-head">
            <div>
              <div style="font-weight:800;font-size:13.5px;">${esc(wn)}</div>
              <div class="prop-meta" style="font-size:11px;">${esc(w.sub_division)} • Tax Zone <strong>${esc(w.tax_zone)}</strong></div>
            </div>
            <button type="button" class="ward-num-badge" style="border:none;cursor:pointer;" onclick="pickSubArea('${activeZone.id}', ${w.ward_no}, '${esc(w.ward_name)}')">Ward ${w.ward_no}</button>
          </div>
          <div class="chip-row" style="gap:5px;">
            ${w.sub_areas
              .map(
                (sa) =>
                  `<button type="button" class="subarea-chip" onclick="pickSubArea('${activeZone.id}', ${w.ward_no}, '${esc(sa)}')">${esc(sa)}</button>`
              )
              .join("")}
          </div>
        </div>`;
    })
    .join("");

  return `
    <div style="margin-top:14px;">
      <div class="prop-meta" style="font-weight:800;margin-bottom:6px;">${esc(t("geoSelectAdminZone"))}</div>
      <div class="chip-row">${zoneChips}</div>

      <div style="margin-top:12px;padding:12px;border:1.5px solid #b6d4cd;border-radius:14px;background:#f7fcfa;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
          <strong style="font-size:14px;">📌 ${esc(t("geoSubAreasTitle"))} ${esc(state.lang === "kn" ? activeZone.name_kn : activeZone.name_en)}</strong>
          <span class="pill-badge green">${activeZone.wards.length} Wards</span>
        </div>
        <div class="prop-meta" style="margin-top:2px;">${esc(t("geoSubAreasHint"))}</div>
        <div class="ward-dir-grid">${wardsHtml}</div>
      </div>
    </div>`;
}

function renderKarnatakaUlbDirectory() {
  const ulbs = state.data.karnataka_ulbs || {};
  const districts = Object.keys(ulbs);
  const activeDist = ulbs[state.selectedDistrict] ? state.selectedDistrict : districts[0];
  const cats = ulbs[activeDist] || {};

  const groupsHtml = Object.keys(cats)
    .filter((k) => (cats[k] || []).length > 0)
    .map(
      (k) => `
      <div class="ulb-group">
        <div class="ulb-group-title">${esc(k)} (${cats[k].length})</div>
        <div class="chip-row">
          ${cats[k]
            .map(
              (town) =>
                `<button type="button" class="subarea-chip" onclick="pickUlbTown('${esc(activeDist)}', '${esc(k)}', '${esc(town)}')">🏘️ ${esc(town)}</button>`
            )
            .join("")}
        </div>
      </div>`
    )
    .join("");

  return `
    <div style="margin-top:14px;padding:12px;border:1.5px solid #b6d4cd;border-radius:14px;background:#f7fcfa;">
      <div class="field" style="margin-bottom:8px;">
        <label>${esc(t("geoSelectDistrict"))}</label>
        <select class="select" onchange="state.selectedDistrict=this.value; renderGeoTag();">
          ${districts.map((dist) => `<option value="${esc(dist)}" ${dist === activeDist ? "selected" : ""}>${esc(dist)}</option>`).join("")}
        </select>
      </div>
      <div class="prop-meta">${esc(t("geoSelectTownHint"))}</div>
      ${groupsHtml}
    </div>`;
}

function setGeoMode(mode) {
  readGeoInputsIntoDraft();
  state.geoMode = mode;
  renderGeoTag();
}

function selectAdminZone(zoneId) {
  readGeoInputsIntoDraft();
  state.selectedAdminZoneId = zoneId;
  renderGeoTag();
}

function pickSubArea(zoneId, wardNo, subAreaName) {
  readGeoInputsIntoDraft();
  const zone = (state.data.bbmp_zones || []).find((z) => z.id === zoneId);
  if (!zone) return;
  const ward = zone.wards.find((w) => w.ward_no === wardNo);
  if (!ward) return;
  state.geoMode = "bengaluru";
  state.selectedAdminZoneId = zoneId;
  state.geoDraft.zone = ward.tax_zone;
  state.geoDraft.ward = `Ward ${ward.ward_no}`;
  state.geoWardName = state.lang === "kn" ? ward.ward_name_kn : ward.ward_name;
  state.geoDraft.latitude = ward.lat;
  state.geoDraft.longitude = ward.lng;
  state.geoDraft.address = `${subAreaName}, ${zone.name_en.replace(" Zone", "")}, Bengaluru`;
  if (!state.geoDraft.nickname) state.geoDraft.nickname = `${subAreaName} Property`;
  state.geoAutoMatched = true;
  state.geoAutoMessage = `✓ ${t("geoAutoBadge")}: ${subAreaName} → Ward ${ward.ward_no} (${ward.ward_name}) • Tax Zone ${ward.tax_zone}`;
  state.geoDbResults = null;
  showToast(state.geoAutoMessage, "success");
  renderGeoTag();
}

function pickUlbTown(district, ulbType, townName) {
  readGeoInputsIntoDraft();
  state.geoMode = "karnataka";
  state.selectedDistrict = district;
  state.geoDraft.address = `${townName} (${ulbType}), ${district}, Karnataka`;
  if (!state.geoDraft.nickname) state.geoDraft.nickname = `${townName} Property`;
  state.geoWardName = `${townName} (${ulbType})`;
  state.geoDraft.zone = ulbType === "City Corporation" ? "C" : ulbType === "CMC" ? "D" : ulbType === "TMC" ? "E" : "F";
  state.geoDraft.ward = "Ward 1";
  state.geoAutoMatched = true;
  state.geoAutoMessage = `✓ ${townName} (${ulbType}, ${district}) selected — please confirm/edit your exact Ward No.`;
  state.geoDbResults = null;
  showToast(state.geoAutoMessage, "success");
  renderGeoTag();
}

async function handleDbSearch(val) {
  state.geoDbSearch = val;
  clearTimeout(window._dbSearchTimer);
  if (!val.trim()) {
    state.geoDbResults = null;
    renderGeoTag();
    return;
  }
  window._dbSearchTimer = setTimeout(async () => {
    try {
      state.geoDbResults = await api(`/api/directory/search?q=${encodeURIComponent(val.trim())}`);
      const activeId = document.activeElement?.id;
      const caret = document.activeElement?.selectionStart;
      renderGeoTag();
      if (activeId === "geoDbSearchInput") {
        const el = document.getElementById("geoDbSearchInput");
        if (el) {
          el.focus();
          if (typeof caret === "number") el.setSelectionRange(caret, caret);
        }
      }
    } catch (_) {}
  }, 240);
}

function clearDbSearch() {
  state.geoDbSearch = "";
  state.geoDbResults = null;
  renderGeoTag();
}

function scheduleGeoLookup() {
  readGeoInputsIntoDraft();
  clearTimeout(window._geoLookupTimer);
  window._geoLookupTimer = setTimeout(() => runGeoLookup(false), 300);
}

function runGeoLookupNow() {
  readGeoInputsIntoDraft();
  runGeoLookup(true);
}

async function runGeoLookup(showNotify = false) {
  const combined = `${state.geoDraft.nickname || ""} ${state.geoDraft.address || ""}`.trim();
  if (!combined) return;
  try {
    const info = await api(`/api/geo/lookup?q=${encodeURIComponent(combined)}`);
    const statusEl = document.getElementById("geoAutoStatus");
    if (info.matched) {
      state.geoDraft.zone = info.zone;
      state.geoDraft.ward = info.ward;
      state.geoDraft.latitude = info.latitude;
      state.geoDraft.longitude = info.longitude;
      if (info.admin_zone_id) state.selectedAdminZoneId = info.admin_zone_id;
      if (info.ward_name) state.geoWardName = info.ward_name;
      state.geoAutoMatched = true;
      const locName = state.lang === "kn" ? (info.locality_kn || info.locality) : info.locality;
      state.geoAutoMessage = `✓ ${t("geoAutoBadge")}: ${locName} → ${info.ward}${info.ward_name ? " (" + info.ward_name + ")" : ""} • Tax Zone ${info.zone}`;

      // Smoothly update live fields & map without losing typing focus!
      const zEl = document.getElementById("geoZone");
      const wEl = document.getElementById("geoWard");
      const latEl = document.getElementById("geoLat");
      const lngEl = document.getElementById("geoLng");
      const pillEl = document.getElementById("geoLivePill");
      if (zEl) zEl.value = info.zone;
      if (wEl) wEl.value = info.ward;
      if (latEl) latEl.value = info.latitude;
      if (lngEl) lngEl.value = info.longitude;
      if (pillEl) pillEl.textContent = `Zone ${info.zone} • ${info.ward}`;
      if (statusEl) {
        statusEl.className = "geo-auto-status";
        statusEl.textContent = state.geoAutoMessage;
      }
      // Refresh only when user clicked Find (or update map pin directly)
      updateMapPinVisual();
      if (showNotify) {
        showToast(state.geoAutoMessage, "success");
        renderGeoTag();
      }
    } else if (showNotify) {
      state.geoAutoMatched = false;
      state.geoAutoMessage = t("geoNotFound");
      if (statusEl) {
        statusEl.className = "geo-auto-status muted";
        statusEl.textContent = state.geoAutoMessage;
      }
      showToast(t("geoNotFound"));
    }
  } catch (_) {}
}

function updateMapPinVisual() {
  const svg = document.getElementById("zoneMapSvg");
  if (!svg) return;
  const d = state.geoDraft;
  const W = 720;
  const H = 440;
  const pin = latLngToSvg(d.latitude, d.longitude, W, H);
  // Update active pin transform & viewBox cleanly without disturbing input focus
  const gs = svg.querySelectorAll("g");
  if (gs.length >= 2) {
    const pinG = gs[gs.length - 2];
    const badgeG = gs[gs.length - 1];
    pinG.setAttribute("transform", `translate(${pin.x}, ${pin.y})`);
    const txt = `${(d.nickname || "Property").slice(0, 18)} • Zone ${d.zone} • ${d.ward}`;
    const bw = Math.max(120, txt.length * 6.6 + 18);
    const bx = pin.x + bw / 2 > W - 8 ? W - 8 - bw : pin.x - bw / 2 < 8 ? 8 : pin.x - bw / 2;
    const by = pin.y < 64 ? pin.y + 12 : pin.y - 56;
    const rect = badgeG.querySelector("rect");
    const text = badgeG.querySelector("text");
    if (rect) {
      rect.setAttribute("x", bx);
      rect.setAttribute("y", by);
      rect.setAttribute("width", bw);
    }
    if (text) {
      text.setAttribute("x", bx + bw / 2);
      text.setAttribute("y", by + 16);
      text.textContent = txt;
    }
  }
  svg.setAttribute("viewBox", getZoomViewBox());
}

async function selectLocalityChip(areaName, evt) {
  if (evt) evt.stopPropagation();
  readGeoInputsIntoDraft();
  if (!state.geoDraft.nickname) state.geoDraft.nickname = `${areaName} Property`;
  state.geoDraft.address = `${areaName}, Bengaluru`;
  try {
    const info = await api(`/api/geo/lookup?q=${encodeURIComponent(areaName)}`);
    if (info.matched) {
      state.geoDraft.zone = info.zone;
      state.geoDraft.ward = info.ward;
      state.geoDraft.latitude = info.latitude;
      state.geoDraft.longitude = info.longitude;
      if (info.admin_zone_id) state.selectedAdminZoneId = info.admin_zone_id;
      if (info.ward_name) state.geoWardName = info.ward_name;
      state.geoAutoMatched = true;
      const locName = state.lang === "kn" ? (info.locality_kn || info.locality) : info.locality;
      state.geoAutoMessage = `✓ ${t("geoAutoBadge")}: ${locName} → ${info.ward}${info.ward_name ? " (" + info.ward_name + ")" : ""} • Tax Zone ${info.zone}`;
      showToast(state.geoAutoMessage, "success");
    }
  } catch (_) {}
  renderGeoTag();
}

function onManualZoneChange() {
  const zEl = document.getElementById("geoZone");
  if (zEl) state.geoDraft.zone = zEl.value;
  const pillEl = document.getElementById("geoLivePill");
  if (pillEl) pillEl.textContent = `Zone ${state.geoDraft.zone} • ${state.geoDraft.ward}`;
  updateMapPinVisual();
}

function zoomGeoMap(delta) {
  state.geoMapZoom = Math.max(1, Math.min(2.6, (state.geoMapZoom || 1) + delta));
  updateMapPinVisual();
}

function resetGeoMapZoom() {
  state.geoMapZoom = 1;
  updateMapPinVisual();
}

function readGeoInputsIntoDraft() {
  const get = (id) => document.getElementById(id);
  if (!get("geoNickname")) return;
  state.geoDraft.nickname = get("geoNickname").value;
  state.geoDraft.address = get("geoAddress").value;
  if (get("geoLat")) state.geoDraft.latitude = parseFloat(get("geoLat").value) || state.geoDraft.latitude;
  if (get("geoLng")) state.geoDraft.longitude = parseFloat(get("geoLng").value) || state.geoDraft.longitude;
  if (get("geoZone")) state.geoDraft.zone = get("geoZone").value;
  if (get("geoWard")) state.geoDraft.ward = get("geoWard").value;
  if (get("geoUsage")) state.geoDraft.usage = get("geoUsage").value;
  if (get("geoArea")) state.geoDraft.built_up_area = parseFloat(get("geoArea").value) || 1200;
  if (get("geoParking")) state.geoDraft.parking_area = parseFloat(get("geoParking").value) || 0;
  if (get("geoAge")) state.geoDraft.building_age = parseInt(get("geoAge").value, 10) || 0;
}

async function handleMapClick(evt) {
  if (evt.target && evt.target.closest && evt.target.closest(".map-locality-node")) return;
  readGeoInputsIntoDraft();
  const svg = document.getElementById("zoneMapSvg");
  const rect = svg.getBoundingClientRect();
  const [vx, vy, vw, vh] = (svg.getAttribute("viewBox") || "0 0 720 440").split(" ").map(Number);
  const x = vx + ((evt.clientX - rect.left) / rect.width) * vw;
  const y = vy + ((evt.clientY - rect.top) / rect.height) * vh;
  const { lat, lng } = svgToLatLng(x, y, 720, 440);
  state.geoDraft.latitude = lat;
  state.geoDraft.longitude = lng;
  try {
    const info = await api(`/api/geo/detect?lat=${lat}&lng=${lng}`);
    state.geoDraft.zone = info.zone;
    state.geoDraft.ward = info.ward;
    if (info.locality) {
      state.geoAutoMatched = true;
      const locName = state.lang === "kn" ? (info.locality_kn || info.locality) : info.locality;
      state.geoAutoMessage = `✓ ${t("geoAutoBadge")}: ${locName} → Zone ${info.zone} • ${info.ward}`;
    }
    showToast(`📍 Zone ${info.zone} (${info.ward}) detected!`, "success");
  } catch (_) {}
  renderGeoTag();
}

function captureLiveGps() {
  if (!navigator.geolocation) {
    showToast("GPS not available on this device. Click the map instead!", "error");
    return;
  }
  const btn = document.getElementById("gpsBtn");
  if (btn) btn.textContent = t("detectingGps");
  navigator.geolocation.getCurrentPosition(
    async (pos) => {
      readGeoInputsIntoDraft();
      const lat = Number(pos.coords.latitude.toFixed(5));
      const lng = Number(pos.coords.longitude.toFixed(5));
      state.geoDraft.latitude = lat;
      state.geoDraft.longitude = lng;
      try {
        const info = await api(`/api/geo/detect?lat=${lat}&lng=${lng}`);
        state.geoDraft.zone = info.zone;
        state.geoDraft.ward = info.ward;
      } catch (_) {}
      showToast(`🎯 GPS locked: ${lat}, ${lng}`, "success");
      renderGeoTag();
    },
    () => {
      showToast("Location permission denied — tap anywhere on the map to pin.", "error");
      renderGeoTag();
    },
    { timeout: 6000 }
  );
}

function handleGeoPhoto(evt) {
  readGeoInputsIntoDraft();
  const file = evt.target.files?.[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    state.geoDraft.photo_name = file.name;
    state.geoDraft.photo_data = String(reader.result).slice(0, 580000);
    renderGeoTag();
  };
  reader.readAsDataURL(file);
}

function editGeoProperty(id) {
  const p = state.data.properties.find((x) => x.id === id);
  if (!p) return;
  state.geoDraft = { ...p, photo_name: p.photo_name || "", photo_data: p.photo_data || "" };
  state.geoAutoMatched = true;
  state.geoAutoMessage = `✓ ${t("geoAutoBadge")}: ${p.nickname} → Zone ${p.zone} • ${p.ward}`;
  state.geoMapZoom = 1;
  renderGeoTag();
}

function openNewGeoProperty() {
  state.geoDraft = {
    id: null,
    nickname: "",
    address: "",
    zone: "B",
    ward: "Ward 112",
    usage: "self_occupied",
    built_up_area: 1200,
    parking_area: 120,
    building_age: 5,
    latitude: 12.956,
    longitude: 77.612,
    photo_name: "",
    photo_data: "",
  };
  state.geoAutoMatched = false;
  state.geoAutoMessage = "";
  state.geoMapZoom = 1;
  switchTab("geo");
  renderGeoTag();
}

async function saveGeoProperty() {
  readGeoInputsIntoDraft();
  try {
    state.data = await api("/api/properties/geotag", {
      method: "POST",
      body: JSON.stringify(state.geoDraft),
    });
    showToast(t("geoSavedMsg"), "success");
    renderAll();
    switchTab("geo");
  } catch (e) {
    showToast(e.message, "error");
  }
}

/* ============================================================
   TAB 4: TRANSPARENT TAX CALCULATOR
   ============================================================ */
function renderCalculator() {
  const container = document.getElementById("tab-calc");
  const d = state.calcDraft;
  const r = state.lastCalcResult || state.data.properties[0]?.tax_estimate;
  const zones = state.data.zones || {};

  const propChips = state.data.properties
    .map(
      (p) =>
        `<button class="chip-btn" onclick="loadPropToCalc(${p.id})">📍 ${esc(p.nickname)} (Zone ${esc(p.zone)})</button>`
    )
    .join("");

  let resultHtml = "";
  if (r) {
    const totalBar = Math.max(1, r.base_tax + r.total_cess + r.penalty_amount);
    const pBase = Math.round((r.base_tax / totalBar) * 100);
    const pCess = Math.round((r.total_cess / totalBar) * 100);
    const pPen = Math.round((r.penalty_amount / totalBar) * 100);

    const rows = r.steps
      .map((s) => {
        const cls = s.highlight ? "hl" : s.is_discount ? "disc" : s.is_penalty ? "pen" : "";
        const title = state.lang === "kn" ? s.title_kn : s.title_en;
        const amtStr = (s.amount < 0 ? "−" : "") + fmtMoney(Math.abs(s.amount));
        return `<tr class="${cls}">
          <td>
            <div>${s.step}. ${esc(title)}</div>
            <div class="step-formula-sub">${esc(s.formula)}</div>
          </td>
          <td class="amt-cell">${amtStr}</td>
        </tr>`;
      })
      .join("");

    resultHtml = `
      <div class="formula-box">
        <div style="font-size:10.5px;color:#94a3b8;margin-bottom:3px;">${esc(t("formulaBannerLabel"))}</div>
        ${esc(r.formula_text)}
      </div>

      <div class="calc-summary-kpi">
        <div>
          <div style="font-size:12px;color:var(--primary-dark);font-weight:700;">${esc(t("finalPayableLabel"))}</div>
          <div class="calc-final-amt">${fmtMoney(r.final_payable)}</div>
          <div class="prop-meta">${esc(state.lang === "kn" ? r.zone_name_kn : r.zone_name_en)} • UAV ₹${r.uav_rate}/sq.ft/mo</div>
        </div>
        <button class="btn btn-primary" onclick="handoffCalcToAi()">🤖 ${esc(t("handOffAiBtn"))}</button>
      </div>

      <div class="stacked-bar">
        <div class="bar-seg bar-base" style="width:${pBase}%"></div>
        <div class="bar-seg bar-cess" style="width:${pCess}%"></div>
        ${r.penalty_amount > 0 ? `<div class="bar-seg bar-penalty" style="width:${pPen}%"></div>` : ""}
      </div>
      <div class="bar-legend">
        <span><i class="legend-dot bar-base"></i>${esc(t("baseTaxLabel"))}: <strong>${fmtMoney(r.base_tax)}</strong></span>
        <span><i class="legend-dot bar-cess"></i>${esc(t("cessLabel"))}: <strong>${fmtMoney(r.total_cess)}</strong></span>
        ${r.rebate_amount > 0 ? `<span><i class="legend-dot bar-rebate"></i>${esc(t("rebateLabel"))}: <strong>−${fmtMoney(r.rebate_amount)}</strong></span>` : ""}
        ${r.penalty_amount > 0 ? `<span><i class="legend-dot bar-penalty"></i>${esc(t("penaltyLabel"))}: <strong>+${fmtMoney(r.penalty_amount)}</strong></span>` : ""}
      </div>

      <div style="font-weight:800;font-size:14px;margin-bottom:6px;">${esc(t("stepBreakdownTitle"))}</div>
      <table class="step-table">${rows}</table>
      <p class="prop-meta" style="margin-top:12px;">ℹ️ ${esc(t("disclaimerNote"))}</p>
    `;
  }

  container.innerHTML = `
    <div class="page-header">
      <h1>🧮 ${esc(t("calcTitle"))}</h1>
      <p>${esc(t("calcSubtitle"))}</p>
    </div>

    <div class="grid-2">
      <div class="card">
        <div style="margin-bottom:12px;">
          <div class="prop-meta" style="margin-bottom:6px;font-weight:700;">${esc(t("loadFromProp"))}</div>
          <div class="chip-row">${propChips}</div>
        </div>

        <div class="field">
          <label>${esc(t("propZone"))}</label>
          <select class="select" id="calcZone" onchange="runCalculation()">
            ${Object.keys(zones)
              .map(
                (z) =>
                  `<option value="${z}" ${d.zone === z ? "selected" : ""}>${esc(state.lang === "kn" ? zones[z].name_kn : zones[z].name_en)}</option>`
              )
              .join("")}
          </select>
        </div>

        <div class="field">
          <label>${esc(t("propUsage"))}</label>
          <select class="select" id="calcUsage" onchange="runCalculation()">
            <option value="self_occupied" ${d.usage === "self_occupied" ? "selected" : ""}>${esc(t("usageSelf"))}</option>
            <option value="tenanted" ${d.usage === "tenanted" ? "selected" : ""}>${esc(t("usageTenanted"))}</option>
            <option value="commercial" ${d.usage === "commercial" ? "selected" : ""}>${esc(t("usageCommercial"))}</option>
          </select>
        </div>

        <div class="form-row-2">
          <div class="field">
            <label>${esc(t("propArea"))}</label>
            <input class="input" id="calcArea" type="number" value="${d.built_up_area}" oninput="runCalculationDebounced()" />
          </div>
          <div class="field">
            <label>${esc(t("propParking"))}</label>
            <input class="input" id="calcParking" type="number" value="${d.parking_area}" oninput="runCalculationDebounced()" />
          </div>
        </div>

        <div class="form-row-2">
          <div class="field">
            <label>${esc(t("propAge"))}</label>
            <input class="input" id="calcAge" type="number" min="0" max="100" value="${d.building_age}" oninput="runCalculationDebounced()" />
          </div>
          <div class="field">
            <label>${esc(t("timingLabel"))}</label>
            <select class="select" id="calcTiming" onchange="runCalculation()">
              <option value="early" ${d.payment_timing === "early" ? "selected" : ""}>${esc(t("timingEarly"))}</option>
              <option value="standard" ${d.payment_timing === "standard" ? "selected" : ""}>${esc(t("timingStandard"))}</option>
              <option value="late" ${d.payment_timing === "late" ? "selected" : ""}>${esc(t("timingLate"))}</option>
            </select>
          </div>
        </div>

        ${
          d.payment_timing === "late"
            ? `<div class="field">
                <label>${esc(t("monthsLateLabel"))}</label>
                <input class="input" id="calcMonthsLate" type="number" min="1" max="36" value="${d.months_late || 2}" oninput="runCalculationDebounced()" />
               </div>`
            : ""
        }

        <button class="btn btn-primary btn-full" onclick="runCalculation()">🔄 ${esc(t("calculateBtn"))}</button>
      </div>

      <div class="card">
        ${resultHtml}
      </div>
    </div>
  `;
}

function runCalculationDebounced() {
  clearTimeout(window._calcTimer);
  window._calcTimer = setTimeout(runCalculation, 220);
}

async function runCalculation() {
  const get = (id) => document.getElementById(id);
  if (get("calcZone")) {
    state.calcDraft = {
      zone: get("calcZone").value,
      usage: get("calcUsage").value,
      built_up_area: parseFloat(get("calcArea").value) || 1000,
      parking_area: parseFloat(get("calcParking").value) || 0,
      building_age: parseInt(get("calcAge").value, 10) || 0,
      payment_timing: get("calcTiming").value,
      months_late: get("calcMonthsLate") ? parseInt(get("calcMonthsLate").value, 10) || 1 : 0,
    };
  }
  try {
    state.lastCalcResult = await api("/api/calculate", {
      method: "POST",
      body: JSON.stringify(state.calcDraft),
    });
    renderCalculator();
  } catch (e) {
    showToast(e.message, "error");
  }
}

function loadPropToCalc(id) {
  const p = state.data.properties.find((x) => x.id === id);
  if (!p) return;
  state.calcDraft = {
    zone: p.zone,
    usage: p.usage,
    built_up_area: p.built_up_area,
    parking_area: p.parking_area,
    building_age: p.building_age,
    payment_timing: state.data.deadline.in_rebate_period ? "early" : "standard",
    months_late: 0,
  };
  state.activeAiPropId = p.id;
  switchTab("calc");
  runCalculation();
}

async function handoffCalcToAi() {
  if (!state.lastCalcResult) await runCalculation();
  switchTab("ai");
  const msg =
    state.lang === "kn"
      ? `ಲೆಕ್ಕಾಚಾರದ ಪ್ರಕಾರ ₹${state.lastCalcResult.final_payable.toFixed(2)} ತೆರಿಗೆ ಪಾವತಿಸಿ (UPI)`
      : `Please draft payment for my calculated tax of ₹${state.lastCalcResult.final_payable.toFixed(2)} via UPI`;
  await sendAiMessage(msg, state.lastCalcResult);
}

/* ============================================================
   TAB 5: AI AGENT & APPROVAL-GATED PAYMENT
   ============================================================ */
function renderAiAgent() {
  const container = document.getElementById("tab-ai");
  const { properties, chats, payments } = state.data;
  const chips = t("aiQuickChips");

  const propOpts = properties
    .map(
      (p) =>
        `<option value="${p.id}" ${String(state.activeAiPropId) === String(p.id) ? "selected" : ""}>${esc(p.nickname)} (Zone ${esc(p.zone)})</option>`
    )
    .join("");

  const msgsHtml = chats.length
    ? chats
        .map((m) => {
          let extraCard = "";
          if (m.card_type === "approval" && m.card_id) {
            const pay = payments.find((p) => p.id === m.card_id);
            if (pay) {
              const isPending = pay.status === "pending_approval";
              const isPaid = pay.status === "paid";
              extraCard = `
              <div class="approval-card ${isPaid ? "done" : pay.status === "cancelled" ? "cancelled" : ""}">
                <h4>${isPaid ? "✅ " + esc(t("receiptCardTitle")) : pay.status === "cancelled" ? "✖ " + esc(t("cancelled")) : "🛡️ " + esc(t("approvalCardTitle"))}</h4>
                ${isPending ? `<div style="font-size:12px;color:#78350f;">${esc(t("approvalCardSafe"))}</div>` : ""}
                <div class="approval-grid">
                  <div><strong>${esc(pay.property_name)}</strong></div>
                  <div style="text-align:right;"><span class="approval-total">${fmtMoney(pay.amount)}</span></div>
                  <div>${esc(t("baseTaxLabel"))}: ${fmtMoney(pay.base_tax)}</div>
                  <div>${esc(t("cessLabel"))}: ${fmtMoney(pay.total_cess)}</div>
                  <div>${esc(t("rebateLabel"))}: −${fmtMoney(pay.rebate_amount)}</div>
                  <div>${pay.receipt_no ? esc(t("receiptNo")) + ": <code>" + esc(pay.receipt_no) + "</code>" : esc(pay.payment_method)}</div>
                </div>
                ${
                  isPending
                    ? `<div class="field" style="margin-bottom:6px;">
                        <label>${esc(t("paymentMethodLabel"))}</label>
                        <select class="select" id="payMethod-${pay.id}">
                          <option ${pay.payment_method.includes("UPI") ? "selected" : ""}>UPI (PhonePe / GPay / BHIM)</option>
                          <option ${pay.payment_method.includes("Net") ? "selected" : ""}>NetBanking</option>
                          <option ${pay.payment_method.includes("Card") ? "selected" : ""}>Debit/Credit Card</option>
                        </select>
                       </div>
                       <div class="approval-btns">
                        <button class="btn btn-success btn-sm" onclick="decidePayment(${pay.id}, 'approve')">✅ ${esc(t("approvePayBtn"))}</button>
                        <button class="btn btn-danger btn-sm" onclick="decidePayment(${pay.id}, 'reject')">❌ ${esc(t("cancelBtn"))}</button>
                       </div>`
                    : ""
                }
              </div>`;
            }
          }
          return `<div class="chat-bubble ${m.sender}">${fmtMiniChat(m.message)}</div>${extraCard}`;
        })
        .join("")
    : `<div class="chat-bubble agent">${fmtMiniChat(
        state.lang === "kn"
          ? `ನಮಸ್ಕಾರ **${state.data.user.name}**! ನಾನು ನಿಮ್ಮ KarTaxEase AI ಸಹಾಯಕ. ತೆರಿಗೆ ಲೆಕ್ಕಾಚಾರ, ರಿಯಾಯಿತಿ ದಿನಾಂಕ, ಜಿಯೋ-ಟ್ಯಾಗ್, ಅಥವಾ ನಿಮ್ಮ ಅನುಮೋದನೆಯೊಂದಿಗೆ ಪಾವತಿ ಕರಡು ಸಿದ್ಧಪಡಿಸಲು ಕೆಳಗೆ ಕೇಳಿ!`
          : `Hello **${state.data.user.name}**! I'm your **KarTaxEase AI Assistant** (English & ಕನ್ನಡ).\nAsk anything about your tax calculation, rebate deadline, portals — or say **"Pay my property tax"** and I'll send an explicit approval card before paying!`
      )}</div>`;

  container.innerHTML = `
    <div class="page-header">
      <h1>🤖 ${esc(t("aiTitle"))}</h1>
      <p>${esc(t("aiSubtitle"))}</p>
    </div>

    <div class="chat-shell">
      <div class="chat-head">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <span class="pill-badge green">🛡️ ${esc(t("aiSafetyBadge"))}</span>
          <label style="font-size:12px;font-weight:700;color:var(--muted);">${esc(t("aiPropSelect"))}</label>
          <select class="select" style="width:auto;padding:5px 8px;font-size:12.5px;" onchange="state.activeAiPropId=this.value">
            ${propOpts}
          </select>
        </div>
        <button class="btn btn-ghost btn-sm" onclick="clearAiChat()">🗑️ ${esc(t("aiClear"))}</button>
      </div>

      <div id="chatMessages" class="chat-messages">${msgsHtml}</div>

      <div class="chat-chips">
        ${chips.map((c) => `<button class="chip-btn" onclick='sendAiMessage(${JSON.stringify(c.msg)})'>${esc(c.label)}</button>`).join("")}
      </div>

      <form class="chat-input-bar" onsubmit="handleAiSubmit(event)">
        <input id="aiInput" class="input" placeholder="${esc(t("aiPlaceholder"))}" />
        <button type="submit" class="btn btn-primary">${esc(t("aiSend"))}</button>
      </form>
    </div>
  `;
  scrollChatToBottom();
}

function scrollChatToBottom() {
  const el = document.getElementById("chatMessages");
  if (el) el.scrollTop = el.scrollHeight;
}

async function handleAiSubmit(evt) {
  evt.preventDefault();
  const input = document.getElementById("aiInput");
  const msg = (input.value || "").trim();
  if (!msg) return;
  input.value = "";
  await sendAiMessage(msg);
}

async function sendAiMessage(msg, customCalc = null) {
  try {
    state.data = await api("/api/agent/chat", {
      method: "POST",
      body: JSON.stringify({
        message: msg,
        language: state.lang,
        property_id: state.activeAiPropId,
        custom_calc: customCalc,
      }),
    });
    updateBadges();
    renderHome();
    renderAiAgent();
  } catch (e) {
    showToast(e.message, "error");
  }
}

async function startAiPayForProp(id) {
  state.activeAiPropId = id;
  switchTab("ai");
  const msg =
    state.lang === "kn"
      ? "ನನ್ನ ಆಸ್ತಿ ತೆರಿಗೆ ಪಾವತಿಸಿ UPI"
      : "Pay my property tax via UPI";
  await sendAiMessage(msg);
}

async function decidePayment(paymentId, decision) {
  const methodEl = document.getElementById("payMethod-" + paymentId);
  const payment_method = methodEl ? methodEl.value : undefined;
  try {
    state.data = await api("/api/payments/decide", {
      method: "POST",
      body: JSON.stringify({ payment_id: paymentId, decision, payment_method }),
    });
    updateBadges();
    renderHome();
    renderAiAgent();
    renderReminders();
    showToast(
      decision === "approve"
        ? state.lang === "kn"
          ? "✅ ಪಾವತಿ ಯಶಸ್ವಿಯಾಗಿದೆ!"
          : "✅ Payment approved & receipt generated!"
        : state.lang === "kn"
        ? "ಪಾವತಿ ರದ್ದುಗೊಳಿಸಲಾಗಿದೆ."
        : "Payment cancelled — no money charged.",
      decision === "approve" ? "success" : ""
    );
  } catch (e) {
    showToast(e.message, "error");
  }
}

async function clearAiChat() {
  try {
    state.data = await api("/api/agent/clear", { method: "POST" });
    renderAiAgent();
  } catch (e) {
    showToast(e.message, "error");
  }
}

/* ============================================================
   TAB 6: EARLY REMINDERS (3 / 5 / 7 DAYS) & PRE-APPROVAL
   ============================================================ */
function renderReminders() {
  const container = document.getElementById("tab-remind");
  const { user, notifications, deadline } = state.data;

  const notifsHtml = notifications.length
    ? notifications
        .map((n) => {
          const title = state.lang === "kn" ? n.title_kn : n.title_en;
          const body = state.lang === "kn" ? n.body_kn : n.body_en;
          let actionHtml = "";
          if (n.requires_action) {
            actionHtml = `
              <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;">
                <button class="btn btn-primary btn-sm" onclick="respondNotif(${n.id}, 'authorize_draft')">🤖 ${esc(t("authDraftBtn"))}</button>
                <button class="btn btn-secondary btn-sm" onclick="respondNotif(${n.id}, 'wait_manual')">✋ ${esc(t("waitManualBtn"))}</button>
              </div>`;
          } else if (n.action_status === "authorize_draft") {
            actionHtml = `<div style="margin-top:6px;"><span class="pill-badge green">✓ ${esc(t("actionDoneDrafted"))}</span></div>`;
          } else if (n.action_status === "wait_manual") {
            actionHtml = `<div style="margin-top:6px;"><span class="pill-badge">✓ ${esc(t("actionDoneManual"))}</span></div>`;
          }
          return `
            <div class="notif-item ${esc(n.kind)}">
              <div class="notif-head">
                <strong style="font-size:14px;">${esc(title)}</strong>
                <span class="pill-badge amber">${esc(n.channel)}</span>
              </div>
              <div class="notif-body">${esc(body)}</div>
              ${actionHtml}
              <div class="notif-meta">${esc((n.created_at || "").slice(0, 16))}</div>
            </div>`;
        })
        .join("")
    : `<div class="prop-meta">${esc(t("noNotifications"))}</div>`;

  container.innerHTML = `
    <div class="page-header">
      <h1>🔔 ${esc(t("remindTitle"))}</h1>
      <p>${esc(t("remindSubtitle"))}</p>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-title">
          <span>${esc(t("alertWindowLabel"))}</span>
          <span class="pill-badge amber">${Math.max(0, deadline.days_remaining)} ${esc(t("daysLeft"))}</span>
        </div>

        <div class="segment-group">
          ${[3, 5, 7]
            .map(
              (days) => `
              <button type="button" class="segment-btn ${user.reminder_days === days ? "active" : ""}" onclick="selectReminderDays(${days})">
                ${days === 3 ? esc(t("days3")) : days === 5 ? esc(t("days5")) : esc(t("days7"))}
              </button>`
            )
            .join("")}
        </div>

        <div class="field">
          <label>${esc(t("channelsLabel"))}</label>
          <div style="display:grid;gap:8px;">
            <label class="check-row"><input type="checkbox" id="chInApp" ${user.notify_in_app ? "checked" : ""} /> 📲 ${esc(t("chInApp"))}</label>
            <label class="check-row"><input type="checkbox" id="chSms" ${user.notify_sms ? "checked" : ""} /> 💬 ${esc(t("chSms"))}</label>
            <label class="check-row"><input type="checkbox" id="chWhatsapp" ${user.notify_whatsapp ? "checked" : ""} /> 🟢 ${esc(t("chWhatsapp"))}</label>
          </div>
        </div>

        <div class="field">
          <label>${esc(t("preReminderModeLabel"))}</label>
          <p class="prop-meta" style="margin-bottom:6px;">${esc(t("preReminderModeDesc"))}</p>
          <select class="select" id="preReminderMode">
            <option value="ask_before_pay" ${user.pre_reminder_mode === "ask_before_pay" ? "selected" : ""}>${esc(t("modeAsk"))}</option>
            <option value="draft_only" ${user.pre_reminder_mode === "draft_only" ? "selected" : ""}>${esc(t("modeDraft"))}</option>
            <option value="manual_only" ${user.pre_reminder_mode === "manual_only" ? "selected" : ""}>${esc(t("modeManual"))}</option>
          </select>
        </div>

        <div class="field">
          <label>${esc(t("demoDeadlineLabel"))}</label>
          <input class="input" id="customDeadline" type="date" value="${esc(user.custom_deadline || deadline.deadline)}" />
        </div>

        <div style="display:flex;flex-wrap:wrap;gap:10px;">
          <button class="btn btn-primary" style="flex:1;" onclick="saveReminders()">💾 ${esc(t("saveReminderBtn"))}</button>
          <button class="btn btn-amber" style="flex:1;" onclick="simulateReminder()">🔔 ${esc(t("simulateAlertBtn"))}</button>
        </div>
      </div>

      <div class="card">
        <div class="card-title"><span>${esc(t("notificationsTitle"))}</span></div>
        ${notifsHtml}
      </div>
    </div>
  `;
}

async function selectReminderDays(days) {
  state.data.user.reminder_days = days;
  renderReminders();
  await saveReminders();
}

async function saveReminders() {
  try {
    const res = await api("/api/user/preferences", {
      method: "POST",
      body: JSON.stringify({
        language: state.lang,
        reminder_days: state.data.user.reminder_days,
        notify_in_app: document.getElementById("chInApp")?.checked ?? true,
        notify_sms: document.getElementById("chSms")?.checked ?? true,
        notify_whatsapp: document.getElementById("chWhatsapp")?.checked ?? true,
        pre_reminder_mode: document.getElementById("preReminderMode")?.value || "ask_before_pay",
        custom_deadline: document.getElementById("customDeadline")?.value || "",
      }),
    });
    state.data.user = res.user;
    state.data.deadline = res.deadline;
    renderHome();
    renderReminders();
    showToast(t("remindersSavedMsg"), "success");
  } catch (e) {
    showToast(e.message, "error");
  }
}

async function simulateReminder() {
  try {
    state.data = await api("/api/reminders/simulate", {
      method: "POST",
      body: JSON.stringify({ reminder_days: state.data.user.reminder_days }),
    });
    updateBadges();
    renderReminders();
    renderAiAgent();
    showToast(
      `🔔 ${state.data.user.reminder_days}-${state.lang === "kn" ? "ದಿನದ ಎಚ್ಚರಿಕೆ ಕಳುಹಿಸಲಾಗಿದೆ!" : "day alert simulated & AI consent sent!"}`,
      "success"
    );
  } catch (e) {
    showToast(e.message, "error");
  }
}

async function respondNotif(id, action) {
  try {
    state.data = await api("/api/notifications/respond", {
      method: "POST",
      body: JSON.stringify({ notification_id: id, action }),
    });
    updateBadges();
    renderReminders();
    renderAiAgent();
    renderHome();
    if (action === "authorize_draft") {
      switchTab("ai");
      showToast(t("actionDoneDrafted"), "success");
    } else {
      showToast(t("actionDoneManual"));
    }
  } catch (e) {
    showToast(e.message, "error");
  }
}

/* ============================================================
   TAB 7: OFFICIAL KARNATAKA TAX PORTALS & DATES TO REMEMBER
   ============================================================ */
function getDateCategoryBadge(cat) {
  if (cat === "rebate") return `<span class="pill-badge green">💸 ${esc(t("catRebate"))}</span>`;
  if (cat === "penalty") return `<span class="pill-badge red">⚠️ ${esc(t("catPenalty"))}</span>`;
  if (cat === "filing") return `<span class="pill-badge indigo">📄 ${esc(t("catFiling"))}</span>`;
  return `<span class="pill-badge amber">🗓️ ${esc(t("catWindow"))}</span>`;
}

function renderPortals() {
  const container = document.getElementById("tab-portals");
  const portals = state.data.portals || [];
  const allDates = state.data.important_dates || [];
  const p = state.data.properties[0];

  const filters = [
    { id: "all", label: t("filterAll") },
    { id: "bbmp", label: t("filterBbmp") },
    { id: "eaasthi", label: t("filterEaasthi") },
    { id: "panchatantra", label: t("filterPanchatantra") },
    { id: "karnatakaone", label: t("filterKarnatakaOne") },
    { id: "ptax", label: t("filterPtax") },
  ];

  const filteredDates =
    state.dateFilter === "all"
      ? allDates
      : allDates.filter((d) => d.portal_id === state.dateFilter);

  const dateCardsHtml = filteredDates
    .map((d) => {
      const pName = state.lang === "kn" ? d.portal_name_kn : d.portal_name_en;
      const dateLbl = state.lang === "kn" ? d.date_label_kn : d.date_label_en;
      const title = state.lang === "kn" ? d.title_kn : d.title_en;
      const desc = state.lang === "kn" ? d.desc_kn : d.desc_en;
      const note = state.lang === "kn" ? d.note_kn : d.note_en;
      const daysTxt =
        d.days_away === 0
          ? t("dueTodayLabel")
          : `${t("inDaysPrefix")} ${d.days_away} ${t("daysSuffix")}`;
      return `
        <div class="date-item cat-${esc(d.category)}">
          <div class="date-item-top">
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
              <span class="date-pill">📅 ${esc(dateLbl)}</span>
              ${getDateCategoryBadge(d.category)}
              <span class="pill-badge">${esc(pName)}</span>
            </div>
            <span class="date-countdown ${d.days_away <= 30 ? "urgent" : ""}">${esc(daysTxt)} (${esc(d.next_date)})</span>
          </div>
          <div class="date-title">${esc(title)}</div>
          <div class="date-desc">${esc(desc)}</div>
          <div class="prop-meta">ℹ️ ${esc(note)}</div>
          <div class="date-actions">
            <button class="btn btn-primary btn-sm" onclick="applyDateToReminder('${esc(d.next_date)}')">🔔 ${esc(t("setReminderForDate"))}</button>
            <button class="btn btn-secondary btn-sm" onclick="downloadIcs('${esc(d.id)}')">📆 ${esc(t("addToCalendar"))}</button>
            <a href="${esc(d.portal_url)}" target="_blank" rel="noopener noreferrer" class="btn btn-ghost btn-sm">${esc(t("openPortal"))} ↗</a>
          </div>
        </div>`;
    })
    .join("");

  const cards = portals
    .map((pt) => {
      const name = state.lang === "kn" ? pt.name_kn : pt.name_en;
      const desc = state.lang === "kn" ? pt.desc_kn : pt.desc_en;
      const badge = state.lang === "kn" ? pt.badge_kn : pt.badge_en;
      const docs = state.lang === "kn" ? pt.docs_kn : pt.docs_en;
      return `
        <div class="portal-card">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
            <h3 style="font-size:17px;font-weight:800;">${esc(name)}</h3>
            <span class="pill-badge indigo">${esc(badge)}</span>
          </div>
          <div class="portal-url">${esc(pt.url.replace("https://", ""))}</div>
          <p style="font-size:13.5px;color:#334155;">${esc(desc)}</p>
          <div class="prop-meta"><strong>${esc(t("docsNeeded"))}:</strong> ${esc(docs)}</div>
          <a href="${esc(pt.url)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary" style="margin-top:auto;">
            ${esc(t("openPortal"))} ↗
          </a>
        </div>`;
    })
    .join("");

  container.innerHTML = `
    <div class="page-header">
      <h1>🏛️ ${esc(t("portalsTitle"))}</h1>
      <p>${esc(t("portalsSubtitle"))}</p>
    </div>

    ${
      p
        ? `<div class="card" style="background:var(--surface-alt);margin-bottom:16px;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
              <div>
                <div style="font-weight:800;font-size:14.5px;">📋 ${esc(t("copySummaryTitle"))}</div>
                <div class="prop-meta">${esc(t("copySummaryDesc"))}</div>
              </div>
              <button id="copySummaryBtn" class="btn btn-primary btn-sm" onclick="copyPropertySummary()">${esc(t("copyBtn"))}</button>
            </div>
           </div>`
        : ""
    }

    <div class="card" id="datesCalendarCard" style="margin-bottom:18px;">
      <div class="card-title">
        <span>📅 ${esc(t("datesTitle"))}</span>
        <span class="pill-badge amber">${filteredDates.length}</span>
      </div>
      <p class="prop-meta" style="margin-bottom:12px;">${esc(t("datesSubtitle"))}</p>

      <div class="filter-chips">
        ${filters
          .map(
            (f) =>
              `<button class="chip-btn ${state.dateFilter === f.id ? "active" : ""}" onclick="setDateFilter('${f.id}')">${esc(f.label)}</button>`
          )
          .join("")}
      </div>

      <div style="display:grid;gap:10px;">${dateCardsHtml}</div>
      <p class="prop-meta" style="margin-top:12px;">ℹ️ ${esc(t("datesVerifyNote"))}</p>
    </div>

    <div class="grid-2">${cards}</div>
  `;
}

function setDateFilter(portalId) {
  state.dateFilter = portalId;
  renderPortals();
}

async function applyDateToReminder(isoDate) {
  state.data.user.custom_deadline = isoDate;
  try {
    const res = await api("/api/user/preferences", {
      method: "POST",
      body: JSON.stringify({
        language: state.lang,
        reminder_days: state.data.user.reminder_days,
        notify_in_app: state.data.user.notify_in_app,
        notify_sms: state.data.user.notify_sms,
        notify_whatsapp: state.data.user.notify_whatsapp,
        pre_reminder_mode: state.data.user.pre_reminder_mode,
        custom_deadline: isoDate,
      }),
    });
    state.data.user = res.user;
    state.data.deadline = res.deadline;
  } catch (_) {}
  renderHome();
  renderReminders();
  switchTab("remind");
  showToast(`📅 ${isoDate} — ${t("reminderLoadedToast")}`, "success");
}

function downloadIcs(dateId) {
  const item = (state.data.important_dates || []).find((x) => x.id === dateId);
  if (!item) return;
  const dt = item.next_date.replace(/-/g, "");
  const title = state.lang === "kn" ? item.title_kn : item.title_en;
  const desc = `${state.lang === "kn" ? item.desc_kn : item.desc_en}\\nPortal: ${item.portal_url}`;
  const ics = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//KarTaxEase//Karnataka Tax Dates//EN",
    "BEGIN:VEVENT",
    `UID:${item.id}-${dt}@kartaxease.local`,
    `DTSTART;VALUE=DATE:${dt}`,
    `SUMMARY:${title} (${state.lang === "kn" ? item.portal_name_kn : item.portal_name_en})`,
    `DESCRIPTION:${desc}`,
    "END:VEVENT",
    "END:VCALENDAR",
  ].join("\r\n");

  const blob = new Blob([ics], { type: "text/calendar;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `karnataka-tax-${item.id}.ics`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  showToast(t("icsDownloadedToast"), "success");
}

function copyPropertySummary() {
  const p = state.data.properties[0];
  if (!p) return;
  const txt = `Property: ${p.nickname}\nPhone: ${state.data.user.phone}\nZone: ${p.zone} (${p.ward})\nGPS: ${p.latitude}, ${p.longitude}\nArea: ${p.built_up_area} sq.ft\nEstimated Tax: ${fmtMoney(p.tax_estimate?.final_payable || 0)}`;
  navigator.clipboard?.writeText(txt).then(() => {
    const btn = document.getElementById("copySummaryBtn");
    if (btn) btn.textContent = "✓ " + t("copiedBtn");
    showToast(t("copiedBtn"), "success");
  });
}

/* ============================================================
   AUTH FLOW (Phone + OTP)
   ============================================================ */
async function sendOtp(autoFillDemo = false) {
  const phone = (document.getElementById("loginPhone").value || "").replace(/\D/g, "");
  if (phone.length !== 10) {
    showToast(
      state.lang === "kn"
        ? "ದಯವಿಟ್ಟು 10 ಅಂಕಿಯ ಮೊಬೈಲ್ ಸಂಖ್ಯೆ ನಮೂದಿಸಿ."
        : "Please enter a valid 10-digit mobile number.",
      "error"
    );
    return;
  }
  try {
    const res = await api("/api/auth/send-otp", {
      method: "POST",
      body: JSON.stringify({ phone }),
    });
    const banner = document.getElementById("demoOtpBanner");
    const otpInput = document.getElementById("loginOtp");
    if (res.mode === "sms") {
      // Real SMS was sent — do NOT display or auto-fill the OTP on screen
      banner.classList.add("hidden");
      otpInput.value = "";
      showToast(`📱 ${res.message}`, "success");
    } else {
      // Demo Mode — no SMS gateway key configured
      banner.classList.remove("hidden");
      document.getElementById("demoOtpValue").textContent = res.demo_otp;
      otpInput.value = autoFillDemo ? res.demo_otp : "";
      showToast(
        state.lang === "kn"
          ? `ಡೆಮೋ ಮೋಡ್: SMS ಗೇಟ್‌ವೇ ಇಲ್ಲ — OTP ಪರದೆಯ ಮೇಲೆ ತೋರಿಸಲಾಗಿದೆ (${phone})`
          : `Demo Mode (no SMS gateway key set): OTP shown on screen for ${phone}.`,
        "success"
      );
    }
    document.getElementById("otpStep1").classList.add("hidden");
    document.getElementById("otpStep2").classList.remove("hidden");
    otpInput.focus();
  } catch (e) {
    showToast(e.message, "error");
  }
}

async function verifyOtp() {
  const phone = (document.getElementById("loginPhone").value || "").replace(/\D/g, "");
  const otp = (document.getElementById("loginOtp").value || "").trim();
  const name = (document.getElementById("loginName").value || "").trim();
  try {
    const payload = await api("/api/auth/verify-otp", {
      method: "POST",
      body: JSON.stringify({ phone, otp, name, language: state.lang }),
    });
    state.token = payload.token;
    localStorage.setItem("kte_token", state.token);
    state.data = payload;
    state.lang = payload.user.language || state.lang;
    localStorage.setItem("kte_lang", state.lang);
    state.geoDraft.id = null;
    state.lastCalcResult = null;
    state.activeAiPropId = null;
    syncDraftsFromFirstProperty();
    showApp();
  } catch (e) {
    showToast(e.message, "error");
  }
}

function showApp() {
  document.getElementById("loginView").classList.add("hidden");
  document.getElementById("appView").classList.remove("hidden");
  applyStaticI18n();
  renderAll();
}

function logoutLocal() {
  state.token = "";
  state.data = null;
  localStorage.removeItem("kte_token");
  document.getElementById("appView").classList.add("hidden");
  document.getElementById("loginView").classList.remove("hidden");
  document.getElementById("otpStep2").classList.add("hidden");
  document.getElementById("otpStep1").classList.remove("hidden");
}

async function logout() {
  try {
    await api("/api/auth/logout", { method: "POST" });
  } catch (_) {}
  logoutLocal();
}

async function boot() {
  applyStaticI18n();

  document.querySelectorAll(".lang-btn").forEach((btn) =>
    btn.addEventListener("click", () => setLanguage(btn.getAttribute("data-lang")))
  );
  document.querySelectorAll(".nav-tab, .bottom-tab").forEach((btn) =>
    btn.addEventListener("click", () => switchTab(btn.getAttribute("data-tab")))
  );

  document.getElementById("sendOtpBtn").addEventListener("click", () => sendOtp(false));
  document.getElementById("resendOtpBtn").addEventListener("click", () => sendOtp(false));
  document.getElementById("verifyOtpBtn").addEventListener("click", verifyOtp);
  document.getElementById("changePhoneBtn").addEventListener("click", () => {
    document.getElementById("otpStep2").classList.add("hidden");
    document.getElementById("otpStep1").classList.remove("hidden");
  });
  document.getElementById("logoutBtn").addEventListener("click", logout);

  document.getElementById("demoRajeshBtn").addEventListener("click", () => {
    document.getElementById("loginPhone").value = "9876543210";
    setLanguage("en");
    sendOtp(true);
  });
  document.getElementById("demoKavithaBtn").addEventListener("click", () => {
    document.getElementById("loginPhone").value = "9845012345";
    setLanguage("kn");
    sendOtp(true);
  });

  if (state.token) {
    try {
      state.data = await api("/api/bootstrap");
      state.lang = state.data.user.language || state.lang;
      syncDraftsFromFirstProperty();
      showApp();
    } catch (_) {
      logoutLocal();
    }
  }
}

document.addEventListener("DOMContentLoaded", boot);
