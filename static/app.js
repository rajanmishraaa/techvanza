const STORAGE_KEYS = {
  LAST_RISK: "surakshasetu_last_risk_v1",
  APPROVED_ALERTS: "surakshasetu_approved_alerts_v1",
  OFFLINE_QUEUE: "surakshasetu_offline_queue_v1",
};

const I18N = {
  en: {
    stepsHeading: "What to do now (3 short steps)",
    approvedHeading: "Approved Alerts",
    mapHeading: "Risk Map",
    reportHeading: "Report Local Issue",
    reportType: "Issue Type",
    yourName: "Your Name",
    details: "What are you seeing?",
    levels: { Normal: "Normal", Watch: "Watch", Warning: "Warning", Severe: "Severe", Unavailable: "Unavailable" },
    hazards: { heat: "Extreme Heat", flood: "Flood & Rain", air_quality: "Air Quality", drought: "Water Stress" },
    defaultSteps: {
      Normal: [
        "Keep clean drinking water and a charged phone ready.",
        "Follow routine local updates before long commutes.",
        "Report any local waterlogging, smoke, or broken taps below.",
      ],
      Watch: [
        "Limit midday sun, dusty roads, or low-lying underpasses.",
        "Carry drinking water and an N95 mask when travelling.",
        "Check in with elders and neighbours in your ward.",
      ],
      Warning: [
        "Stay indoors during peak hazard hours and avoid flooded or smoky stretches.",
        "Follow only coordinator-approved ward advisories shown below.",
        "Tap 'Need Help' above or dial 112 in an immediate emergency.",
      ],
      Severe: [
        "Move to a safe cool shelter or higher floor immediately if affected.",
        "Avoid all non-essential travel; never cross flowing water.",
        "Call 112 for urgent rescue or medical emergency.",
      ],
      Unavailable: [
        "Live weather feed is currently unreachable.",
        "Check cached timestamps and follow local municipal announcements.",
        "Dial 112 for any immediate emergency.",
      ],
    },
  },
  hi: {
    stepsHeading: "अभी क्या करें (3 आसान कदम)",
    approvedHeading: "समन्वयक द्वारा स्वीकृत अलर्ट",
    mapHeading: "स्थानीय जोखिम मानचित्र",
    reportHeading: "स्थानीय समस्या दर्ज करें",
    reportType: "समस्या का प्रकार",
    yourName: "आपका नाम",
    details: "आप क्या देख रहे हैं?",
    levels: { Normal: "सामान्य (Normal)", Watch: "सतर्क (Watch)", Warning: "चेतावनी (Warning)", Severe: "गंभीर (Severe)", Unavailable: "उपलब्ध नहीं" },
    hazards: { heat: "अत्यधिक गर्मी", flood: "बाढ़ व जलभराव", air_quality: "वायु गुणवत्ता", drought: "सूखा / जल संकट" },
    defaultSteps: {
      Normal: [
        "पीने का साफ पानी और चार्ज किया हुआ फोन तैयार रखें।",
        "लंबी यात्रा से पहले स्थानीय स्थिति देख लें।",
        "नीचे फॉर्म में जलभराव, धुआं या पानी की समस्या दर्ज करें।",
      ],
      Watch: [
        "दोपहर की तेज धूप, धुएं वाले रास्तों और निचले अंडरपास से बचें।",
        "यात्रा में पानी की बोतल और N95 मास्क साथ रखें।",
        "अपने मोहल्ले के बुजुर्गों और पड़ोसियों का हाल पूछें।",
      ],
      Warning: [
        "खतरे के चरम समय में घर के अंदर रहें और प्रभावित रास्तों से बचें।",
        "केवल नीचे दिखाए गए समन्वयक-स्वीकृत अलर्ट का पालन करें।",
        "तुरंत सहायता के लिए ऊपर 'Need Help' दबाएं या 112 पर कॉल करें।",
      ],
      Severe: [
        "प्रभावित होने पर तुरंत सुरक्षित शीतल केंद्र या ऊपरी मंजिल पर जाएं।",
        "अनावश्यक यात्रा रोकें; बहते पानी को पार न करें।",
        "आपात स्थिति में तुरंत 112 पर कॉल करें।",
      ],
      Unavailable: [
        "लाइव डेटा अभी उपलब्ध नहीं है।",
        "कैश किए गए समय की जांच करें और स्थानीय सूचनाओं का पालन करें।",
        "तत्काल सहायता के लिए 112 डायल करें।",
      ],
    },
  },
  mr: {
    stepsHeading: "आता काय करावे (३ सोपे टप्पे)",
    approvedHeading: "समन्वयकांनी मंजूर केलेले अलर्ट",
    mapHeading: "स्थानिक धोका नकाशा",
    reportHeading: "स्थानिक तक्रार नोंदवा",
    reportType: "समस्येचा प्रकार",
    yourName: "तुमचे नाव",
    details: "तुम्ही काय पाहत आहात?",
    levels: { Normal: "सामान्य (Normal)", Watch: "दक्षता (Watch)", Warning: "इशारा (Warning)", Severe: "तीव्र (Severe)", Unavailable: "उपलब्ध नाही" },
    hazards: { heat: "अति उष्णता", flood: "पूर व पाणी साचणे", air_quality: "हवेची गुणवत्ता", drought: "दुष्काळ / पाणीटंचाई" },
    defaultSteps: {
      Normal: [
        "पिण्याचे स्वच्छ पाणी आणि चार्ज केलेला फोन जवळ ठेवा.",
        "प्रवासापूर्वी स्थानिक हवामान व रस्ते तपासा.",
        "पाणी साचणे, धूर किंवा पाणीटंचाई खाली नोंदवा.",
      ],
      Watch: [
        "दुपारचे कडक ऊन, धुरकट रस्ते व सखल अंडरपास टाळा.",
        "प्रवासात पाण्याची बाटली आणि N95 मास्क सोबत ठेवा.",
        "परिसरातील ज्येष्ठ व शेजाऱ्यांची चौकशी करा.",
      ],
      Warning: [
        "धोक्याच्या वेळेत घरातच राहा आणि पूर किंवा धुराचे रस्ते टाळा.",
        "फक्त खालील समन्वयक-मंजूर सूचनांचे पालन करा.",
        "तातडीच्या मदतीसाठी 'Need Help' दाबा किंवा 112 वर कॉल करा.",
      ],
      Severe: [
        "तातडीने सुरक्षित निवारा केंद्र किंवा उंच मजल्यावर स्थलांतर करा.",
        "अनावश्यक प्रवास टाळा; वाहत्या पाण्यातून जाऊ नका.",
        "आणीबाणीसाठी ताबडतोब 112 वर कॉल करा.",
      ],
      Unavailable: [
        "थेट डेटा सध्या उपलब्ध नाही.",
        "जतन केलेली माहिती व स्थानिक प्रशासनाच्या सूचना पहा.",
        "तातडीच्या मदतीसाठी 112 डायल करा.",
      ],
    },
  },
};

const HAZARD_SVGS = {
  heat: `<svg class="hazard-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"/></svg>`,
  flood: `<svg class="hazard-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3l5 5.5a6.5 6.5 0 1 1-10 0z"/><path d="M3 20c2-1.2 4-1.2 6 0s4 1.2 6 0 4-1.2 6 0"/></svg>`,
  air_quality: `<svg class="hazard-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 8h11a2 2 0 1 0-2-2M4 13h14a2 2 0 1 1-2 2M4 18h8"/></svg>`,
  drought: `<svg class="hazard-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3c-3 4-5 6.5-5 9.5a5 5 0 0 0 10 0c0-3-2-5.5-5-9.5z"/><line x1="4" y1="4" x2="20" y2="20"/></svg>`,
};

const state = {
  view: "resident",
  lang: "en",
  locations: [],
  activeLocation: null,
  riskPayload: null,
  lastUpdatedIso: null,
  isOffline: !navigator.onLine,
  coordSession: { unlocked: false, name: "", pin: "" },
  map: null,
  mapMarker: null,
  simMode: false,
  simScenario: "delhi_heatwave",
};

const els = {
  simBanner: document.getElementById("simBanner"),
  simBannerDesc: document.getElementById("simBannerDesc"),
  simToggle: document.getElementById("simToggle"),
  simScenarioSelect: document.getElementById("simScenarioSelect"),
  offlineBanner: document.getElementById("offlineBanner"),
  offlineStatusText: document.getElementById("offlineStatusText"),
  queueBanner: document.getElementById("queueBanner"),
  queueText: document.getElementById("queueText"),
  syncQueueBtn: document.getElementById("syncQueueBtn"),
  errorBanner: document.getElementById("errorBanner"),

  locationSelect: document.getElementById("locationSelect"),
  locationPills: document.getElementById("locationPills"),
  useMyLocationBtn: document.getElementById("useMyLocationBtn"),
  refreshBtn: document.getElementById("refreshBtn"),
  globalSourceMeta: document.getElementById("globalSourceMeta"),
  globalUpdatedMeta: document.getElementById("globalUpdatedMeta"),
  globalStaleBadge: document.getElementById("globalStaleBadge"),

  weatherSceneCanvas: document.getElementById("weatherSceneCanvas"),
  heroLocationName: document.getElementById("heroLocationName"),
  heroOverallBadge: document.getElementById("heroOverallBadge"),
  heroSubMeta: document.getElementById("heroSubMeta"),
  heroTempValue: document.getElementById("heroTempValue"),
  heroAqiValue: document.getElementById("heroAqiValue"),
  heroRainValue: document.getElementById("heroRainValue"),

  residentView: document.getElementById("residentView"),
  coordinatorView: document.getElementById("coordinatorView"),
  checkinName: document.getElementById("checkinName"),
  btnImSafe: document.getElementById("btnImSafe"),
  btnNeedHelp: document.getElementById("btnNeedHelp"),
  checkinFeedback: document.getElementById("checkinFeedback"),
  readAloudBtn: document.getElementById("readAloudBtn"),

  hazardsGrid: document.getElementById("hazardsGrid"),
  stepsHeading: document.getElementById("stepsHeading"),
  stepsMeta: document.getElementById("stepsMeta"),
  threeStepsList: document.getElementById("threeStepsList"),
  approvedHeading: document.getElementById("approvedHeading"),
  approvedAlertsContainer: document.getElementById("approvedAlertsContainer"),
  mapHeading: document.getElementById("mapHeading"),
  mapMeta: document.getElementById("mapMeta"),
  reportHeading: document.getElementById("reportHeading"),
  residentReportForm: document.getElementById("residentReportForm"),
  repHazard: document.getElementById("repHazard"),
  repName: document.getElementById("repName"),
  repObservation: document.getElementById("repObservation"),
  reportFeedback: document.getElementById("reportFeedback"),

  coordLockBox: document.getElementById("coordLockBox"),
  coordUnlockForm: document.getElementById("coordUnlockForm"),
  unlockCoordName: document.getElementById("unlockCoordName"),
  unlockCoordPin: document.getElementById("unlockCoordPin"),
  unlockError: document.getElementById("unlockError"),
  coordConsole: document.getElementById("coordConsole"),
  activeCoordLabel: document.getElementById("activeCoordLabel"),
  coordThresholdNotice: document.getElementById("coordThresholdNotice"),
  runAgentBtn: document.getElementById("runAgentBtn"),
  lockCoordBtn: document.getElementById("lockCoordBtn"),
  agentLoading: document.getElementById("agentLoading"),
  pendingPlansList: document.getElementById("pendingPlansList"),
  tracePlanLabel: document.getElementById("tracePlanLabel"),
  agentTraceList: document.getElementById("agentTraceList"),
  coordIncomingList: document.getElementById("coordIncomingList"),
  auditLogList: document.getElementById("auditLogList"),
};

function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function fmtTime(iso) {
  if (!iso) return "Unknown time";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? String(iso) : d.toLocaleString();
}

function getQueue() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEYS.OFFLINE_QUEUE) || "[]");
  } catch {
    return [];
  }
}

function saveQueue(items) {
  localStorage.setItem(STORAGE_KEYS.OFFLINE_QUEUE, JSON.stringify(items));
  updateQueueBanner();
}

function updateQueueBanner() {
  const q = getQueue();
  if (q.length > 0) {
    els.queueBanner.classList.remove("hidden");
    els.queueText.textContent = `${q.length} queued report/check-in item(s) waiting to send when online`;
  } else {
    els.queueBanner.classList.add("hidden");
  }
}

function updateOfflineBanner(offlineFlag, lastUpdatedIso) {
  state.isOffline = offlineFlag;
  if (offlineFlag) {
    els.offlineBanner.classList.remove("hidden");
    els.offlineStatusText.textContent = `Offline, last updated ${fmtTime(lastUpdatedIso)}`;
  } else {
    els.offlineBanner.classList.add("hidden");
  }
}

async function flushOfflineQueue() {
  const q = getQueue();
  if (!q.length || !navigator.onLine) return;
  const remaining = [];
  for (const item of q) {
    try {
      const res = await fetch(item.endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(item.body),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
    } catch {
      remaining.push(item);
    }
  }
  saveQueue(remaining);
  if (remaining.length < q.length && state.activeLocation) {
    loadRisk(state.activeLocation);
  }
}

function enqueueOffline(endpoint, body) {
  const q = getQueue();
  q.push({ endpoint, body, queuedAt: new Date().toISOString() });
  saveQueue(q);
}

function renderLocationControls() {
  els.locationSelect.innerHTML = state.locations
    .map((loc) => `<option value="${esc(loc.id)}">${esc(loc.name)} (${esc(loc.region)})</option>`)
    .join("");

  if (state.activeLocation && state.activeLocation.id) {
    els.locationSelect.value = state.activeLocation.id;
  }

  els.locationPills.innerHTML = "";
  for (const loc of state.locations) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "loc-pill";
    if (
      state.activeLocation &&
      Math.abs(state.activeLocation.lat - loc.lat) < 0.001 &&
      Math.abs(state.activeLocation.lon - loc.lon) < 0.001
    ) {
      btn.classList.add("active");
    }
    btn.textContent = loc.name;
    btn.addEventListener("click", () => {
      loadRisk({ id: loc.id, name: `${loc.name} (${loc.region})`, lat: loc.lat, lon: loc.lon });
    });
    els.locationPills.appendChild(btn);
  }
}

function updateMap(data) {
  if (typeof window.L === "undefined") {
    els.mapMeta.textContent = "Map tiles unavailable offline";
    return;
  }
  const { lat, lon, name } = data.location;
  if (!state.map) {
    state.map = window.L.map("riskMap").setView([lat, lon], 11);
    window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(state.map);
  } else {
    state.map.setView([lat, lon], 11);
  }

  const simLine = data.simulated
    ? `<strong style="color:#b91c1c;">SIMULATED DATA (${esc(data.simulation_label)})</strong><br/>`
    : "";
  const popupHtml = `
    ${simLine}
    <strong>${esc(name)}</strong><br/>
    Overall: <strong>${esc(data.overall_level)}</strong><br/>
    Source: ${data.simulated ? "SIMULATED DATA" : "Open-Meteo"}<br/>
    Updated: ${esc(fmtTime(state.lastUpdatedIso))}
  `;
  if (state.mapMarker) {
    state.mapMarker.setLatLng([lat, lon]).setPopupContent(popupHtml);
  } else {
    state.mapMarker = window.L.marker([lat, lon]).addTo(state.map).bindPopup(popupHtml);
  }
  els.mapMeta.textContent = `OpenStreetMap • Updated ${fmtTime(state.lastUpdatedIso)}`;
}

function getThreeSteps(data) {
  const lang = state.lang;
  const approved = (data.approved_plans || [])[0];
  if (approved && approved.plan) {
    const langBlock = (approved.plan.languages && approved.plan.languages[lang]) || {};
    const items = langBlock.residents || approved.plan.actions?.residents || [];
    if (items.length > 0) {
      return {
        steps: items.slice(0, 3),
        sourceLabel: `Approved Plan (${approved.coordinator_name || "Coordinator"}) • ${fmtTime(approved.reviewed_at || approved.created_at)}`,
      };
    }
  }
  const dict = I18N[lang] || I18N.en;
  const fallbackSteps = dict.defaultSteps[data.overall_level] || dict.defaultSteps.Normal;
  return {
    steps: fallbackSteps.slice(0, 3),
    sourceLabel: `Rule Engine (${data.overall_level}) • ${fmtTime(state.lastUpdatedIso)}`,
  };
}

function animateCountUp(el, targetValue, decimals = 0, suffix = "") {
  if (!el) return;
  if (targetValue === null || targetValue === undefined || Number.isNaN(Number(targetValue))) {
    el.textContent = "N/A";
    return;
  }
  const endVal = Number(targetValue);
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced) {
    el.textContent = `${endVal.toFixed(decimals)}${suffix}`;
    return;
  }
  const startTime = performance.now();
  const duration = 420;
  function step(now) {
    const t = Math.min(1, (now - startTime) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    const curr = endVal * eased;
    el.textContent = `${curr.toFixed(decimals)}${suffix}`;
    if (t < 1) {
      requestAnimationFrame(step);
    } else {
      el.textContent = `${endVal.toFixed(decimals)}${suffix}`;
    }
  }
  requestAnimationFrame(step);
}

function getHeadlineMetric(key, h) {
  const tr = h.triggers || {};
  if (key === "heat") {
    return { val: tr.eval_24h_peak_temp_c ?? tr.current_temp_c, dec: 1, unit: "°C" };
  }
  if (key === "flood") {
    const r = Math.max(tr.rain_past_24h_mm ?? 0, tr.rain_next_24h_mm ?? 0);
    return { val: tr.rain_past_24h_mm != null || tr.rain_next_24h_mm != null ? r : null, dec: 1, unit: "mm" };
  }
  if (key === "air_quality") {
    return { val: tr.cpcb_aqi_estimate, dec: 0, unit: "AQI" };
  }
  if (key === "drought") {
    return { val: tr.water_balance_30d_mm, dec: 0, unit: "mm" };
  }
  return { val: null, dec: 0, unit: "" };
}

function determineDominantScene(data) {
  const rank = { Unavailable: -1, Normal: 0, Watch: 1, Warning: 2, Severe: 3 };
  let bestKey = "normal";
  let bestScore = 0;
  for (const key of ["flood", "heat", "air_quality", "drought"]) {
    const h = data.hazards?.[key];
    if (!h) continue;
    const score = rank[h.level] ?? 0;
    if (score > bestScore) {
      bestScore = score;
      bestKey = key;
    }
  }
  return bestScore > 0 ? bestKey : "normal";
}

const weatherScene = (() => {
  let scene = "normal";
  let rafId = null;
  let particles = [];
  let t0 = 0;

  function reducedMotion() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function resize() {
    const canvas = els.weatherSceneCanvas;
    if (!canvas) return;
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }

  function seedParticles(kind) {
    const w = window.innerWidth;
    const h = window.innerHeight;
    particles = [];
    if (kind === "flood") {
      for (let i = 0; i < 85; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          len: 16 + Math.random() * 18,
          vy: 7.5 + Math.random() * 5,
          vx: -1.5,
          alpha: 0.22 + Math.random() * 0.2,
        });
      }
    } else if (kind === "air_quality") {
      for (let i = 0; i < 10; i++) {
        particles.push({
          x: Math.random() * w,
          y: (i / 10) * h * 0.88 + 20,
          rw: 260 + Math.random() * 280,
          rh: 65 + Math.random() * 50,
          vx: 0.25 + Math.random() * 0.35,
          alpha: 0.14 + Math.random() * 0.1,
        });
      }
    } else if (kind === "drought") {
      for (let i = 0; i < 46; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: 1.8 + Math.random() * 2.8,
          vx: 0.32 + Math.random() * 0.45,
          vy: -0.15 + Math.random() * 0.3,
          alpha: 0.22 + Math.random() * 0.18,
        });
      }
    } else if (kind === "heat") {
      for (let i = 0; i < 28; i++) {
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: 2.2 + Math.random() * 3.4,
          vy: -(0.28 + Math.random() * 0.38),
          alpha: 0.18 + Math.random() * 0.18,
        });
      }
    } else {
      // Gentle clouds
      for (let i = 0; i < 7; i++) {
        particles.push({
          x: Math.random() * w,
          y: 35 + Math.random() * (h * 0.35),
          scale: 0.8 + Math.random() * 0.8,
          vx: 0.2 + Math.random() * 0.22,
          alpha: 0.44 + Math.random() * 0.24,
        });
      }
    }
  }

  function drawCloud(ctx, x, y, scale, alpha) {
    ctx.save();
    ctx.fillStyle = `rgba(255, 255, 255, ${alpha})`;
    ctx.beginPath();
    ctx.arc(x, y, 28 * scale, 0, Math.PI * 2);
    ctx.arc(x + 26 * scale, y - 10 * scale, 34 * scale, 0, Math.PI * 2);
    ctx.arc(x + 56 * scale, y, 26 * scale, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function frame(now) {
    const canvas = els.weatherSceneCanvas;
    if (!canvas || document.hidden || reducedMotion()) {
      rafId = null;
      return;
    }
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);
    const elapsed = (now - t0) / 1000;

    if (scene === "heat") {
      const pulse = 1 + 0.08 * Math.sin(elapsed * 1.8);
      const gx = w - 140;
      const gy = 120;
      const grad = ctx.createRadialGradient(gx, gy, 18, gx, gy, 240 * pulse);
      grad.addColorStop(0, "rgba(249, 115, 22, 0.42)");
      grad.addColorStop(0.5, "rgba(251, 146, 60, 0.18)");
      grad.addColorStop(1, "rgba(251, 146, 60, 0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(gx, gy, 190 * pulse, 0, Math.PI * 2);
      ctx.fill();

      for (const p of particles) {
        p.y += p.vy;
        if (p.y < -10) {
          p.y = h + 10;
          p.x = Math.random() * w;
        }
        ctx.fillStyle = `rgba(234, 88, 12, ${p.alpha})`;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (scene === "flood") {
      ctx.lineWidth = 1.4;
      for (const p of particles) {
        p.x += p.vx;
        p.y += p.vy;
        if (p.y > h + 20) {
          p.y = -20;
          p.x = Math.random() * (w + 60);
        }
        ctx.strokeStyle = `rgba(51, 65, 85, ${p.alpha})`;
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(p.x + p.vx * 2, p.y + p.len);
        ctx.stroke();
      }
    } else if (scene === "air_quality") {
      for (const p of particles) {
        p.x += p.vx;
        if (p.x - p.rw > w) p.x = -p.rw;
        const grad = ctx.createRadialGradient(p.x, p.y, 10, p.x, p.y, p.rw);
        grad.addColorStop(0, `rgba(100, 116, 139, ${p.alpha})`);
        grad.addColorStop(1, "rgba(100, 116, 139, 0)");
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.ellipse(p.x, p.y, p.rw, p.rh, 0, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (scene === "drought") {
      for (const p of particles) {
        p.x += p.vx;
        p.y += p.vy;
        if (p.x > w + 10) p.x = -10;
        if (p.y < -10) p.y = h + 10;
        if (p.y > h + 10) p.y = -10;
        ctx.fillStyle = `rgba(161, 98, 7, ${p.alpha})`;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
    } else {
      for (const p of particles) {
        p.x += p.vx;
        if (p.x - 100 > w) p.x = -120;
        drawCloud(ctx, p.x, p.y, p.scale, p.alpha);
      }
    }

    rafId = requestAnimationFrame(frame);
  }

  function start() {
    if (rafId || document.hidden || reducedMotion()) return;
    t0 = performance.now();
    rafId = requestAnimationFrame(frame);
  }

  function setScene(nextScene) {
    document.body.dataset.scene = nextScene;
    if (scene !== nextScene || particles.length === 0) {
      scene = nextScene;
      seedParticles(scene);
    }
    if (reducedMotion()) {
      const canvas = els.weatherSceneCanvas;
      const ctx = canvas?.getContext("2d");
      if (ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
      return;
    }
    start();
  }

  function initCanvas() {
    resize();
    seedParticles(scene);
    window.addEventListener("resize", () => {
      resize();
      seedParticles(scene);
    });
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) {
        if (rafId) cancelAnimationFrame(rafId);
        rafId = null;
      } else {
        start();
      }
    });
    start();
  }

  return { initCanvas, setScene };
})();

function renderResidentView(data) {
  const dict = I18N[state.lang] || I18N.en;
  els.stepsHeading.textContent = dict.stepsHeading;
  els.approvedHeading.textContent = dict.approvedHeading;
  els.mapHeading.textContent = dict.mapHeading;
  els.reportHeading.textContent = dict.reportHeading;

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.dataset.i18n;
    if (dict[key]) el.textContent = dict[key];
  });

  // Update Hero Summary
  if (els.heroLocationName) {
    els.heroLocationName.textContent = data.location.name;
  }
  if (els.heroOverallBadge) {
    const overallWord = dict.levels[data.overall_level] || data.overall_level;
    els.heroOverallBadge.textContent = overallWord;
    els.heroOverallBadge.className = `hero-level-badge level-${data.overall_level}`;
  }
  if (els.heroSubMeta) {
    const cw = data.current_conditions || {};
    const feels = cw.apparent_temperature_c != null ? `Feels like ${cw.apparent_temperature_c}°C` : "Conditions synced";
    const wind = cw.wind_speed_kmh != null ? ` • Wind ${cw.wind_speed_kmh} km/h` : "";
    const simPrefix = data.simulated ? `SIMULATED (${data.simulation_label}) • ` : "";
    els.heroSubMeta.textContent = `${simPrefix}${feels}${wind} • Updated ${fmtTime(state.lastUpdatedIso)}`;
  }
  const cw = data.current_conditions || {};
  animateCountUp(els.heroTempValue, cw.temperature_c, 1, "°C");
  const aqTr = data.hazards?.air_quality?.triggers || {};
  animateCountUp(els.heroAqiValue, aqTr.cpcb_aqi_estimate, 0, "");
  const flTr = data.hazards?.flood?.triggers || {};
  const rainVal = flTr.rain_past_24h_mm ?? cw.rain_mm;
  animateCountUp(els.heroRainValue, rainVal, 1, " mm");

  // 4 Big Colour-Coded Risk Cards in a row
  els.hazardsGrid.innerHTML = "";
  const pendingAnimations = [];
  for (const key of ["heat", "flood", "air_quality", "drought"]) {
    const h = data.hazards[key];
    if (!h) continue;
    const card = document.createElement("article");
    card.className = `risk-card risk-${h.level}`;
    const word = dict.levels[h.level] || h.level;
    const title = dict.hazards[key] || h.title;
    const staleTag = h.stale ? ' <span class="stale-badge">STALE</span>' : "";
    const simTag = data.simulated ? ' <span class="sim-pill">SIMULATED DATA</span>' : "";
    const metric = getHeadlineMetric(key, h);
    const metricId = `metric-val-${key}`;
    const rawDetails = JSON.stringify(
      { threshold_label: h.threshold_label, triggers: h.triggers },
      null,
      2
    );
    card.innerHTML = `
      <div class="risk-card-top">
        <div class="risk-title-wrap">
          ${HAZARD_SVGS[key] || ""}
          <h3>${esc(title)}</h3>
        </div>
        <span class="risk-word-pill">${esc(word)}</span>
      </div>
      <div class="risk-big-metric">
        <span id="${metricId}">--</span><span class="risk-big-unit">${esc(metric.unit)}</span>
      </div>
      <div class="risk-numbers">${esc(h.trigger_summary)}</div>
      <div class="risk-source-line">
        ${simTag}
        <strong>Source:</strong> ${esc(h.data_source)}${staleTag} •
        <strong>Updated:</strong> ${esc(fmtTime(h.fetched_at || state.lastUpdatedIso))}
      </div>
      <details class="tech-details">
        <summary>Details</summary>
        <pre>${esc(rawDetails)}</pre>
      </details>
    `;
    els.hazardsGrid.appendChild(card);
    pendingAnimations.push({ id: metricId, val: metric.val, dec: metric.dec });
  }
  for (const item of pendingAnimations) {
    animateCountUp(document.getElementById(item.id), item.val, item.dec, "");
  }

  // What to do now (3 short steps)
  const { steps, sourceLabel } = getThreeSteps(data);
  els.stepsMeta.textContent = sourceLabel;
  els.threeStepsList.innerHTML = steps.map((s) => `<li>${esc(s)}</li>`).join("");

  // ONLY APPROVED Alerts
  const approvedList = (data.approved_plans || []).filter(
    (p) => (p.status === "APPROVED" || p.status === "EDITED_APPROVED") && p.published
  );
  if (!approvedList.length) {
    els.approvedAlertsContainer.innerHTML =
      '<p class="muted">No coordinator-approved alerts published for this location right now.</p>';
  } else {
    els.approvedAlertsContainer.innerHTML = approvedList
      .map((rec) => {
        const pl = rec.plan || {};
        const lb = (pl.languages && pl.languages[state.lang]) || {};
        const summary = lb.summary || pl.summary || "";
        const why = lb.why || pl.why || "";
        const sms = lb.sms || pl.sms || "";
        return `
          <div class="approved-item">
            <div class="plan-top">
              <strong>${rec.is_simulated ? '<span class="sim-pill">SIMULATED DATA</span> ' : ""}${esc(rec.overall_level)} Alert — ${esc(rec.location_name)}</strong>
              <span class="badge badge-${esc(rec.status)}">APPROVED by ${esc(rec.coordinator_name || "Coordinator")}</span>
            </div>
            <div>${esc(summary)}</div>
            <div class="muted">${esc(why)}</div>
            <div class="sms-preview">SMS: ${esc(sms)}</div>
            <div class="muted" style="margin-top:6px;">
              Source: ${esc(rec.source_mode)} (${esc(rec.model_used)}) + Open-Meteo •
              Approved: ${esc(fmtTime(rec.reviewed_at || rec.created_at))}
            </div>
          </div>
        `;
      })
      .join("");
  }

  updateMap(data);
}

function renderCoordinatorView(data) {
  if (!state.coordSession.unlocked) {
    els.coordLockBox.classList.remove("hidden");
    els.coordConsole.classList.add("hidden");
    return;
  }
  els.coordLockBox.classList.add("hidden");
  els.coordConsole.classList.remove("hidden");
  els.activeCoordLabel.textContent = state.coordSession.name;
  els.coordThresholdNotice.textContent = data.prototype_thresholds_notice || "";

  const plans = data.recent_plans || [];
  if (!plans.length) {
    els.pendingPlansList.innerHTML =
      '<p class="muted">No plans generated yet for this location. Click "Create action plan" above.</p>';
  } else {
    els.pendingPlansList.innerHTML = plans
      .map((rec) => {
        const pl = rec.plan || {};
        const sms = pl.sms || "";
        const waText = encodeURIComponent(
          `[SurakshaSetu ${rec.overall_level}] ${rec.location_name}: ${pl.summary || ""} (${sms})`
        );
        const techMeta = JSON.stringify(
          {
            plan_id: rec.plan_id,
            source_mode: rec.source_mode,
            model_used: rec.model_used,
            confidence: pl.confidence || "medium",
            hazard_levels: rec.hazard_levels,
            trace_steps: (rec.trace || []).length,
            created_at: rec.created_at,
          },
          null,
          2
        );
        return `
          <div class="plan-box ${rec.status === "PENDING" ? "is-pending" : ""}" data-plan-id="${esc(rec.plan_id)}">
            <div class="plan-top">
              <div>
                ${rec.is_simulated ? '<span class="sim-pill">SIMULATED DATA</span> ' : ""}
                <strong>${esc(rec.location_name)}</strong> • Level: <strong>${esc(rec.overall_level)}</strong>
              </div>
              <div style="display:flex; gap:6px; flex-wrap:wrap;">
                <span class="badge badge-${esc(rec.status)}">${esc(rec.status)}</span>
                <span class="meta-tag">Confidence: ${esc(pl.confidence || "medium")}</span>
              </div>
            </div>
            <div><strong>Summary:</strong> ${esc(pl.summary || "")}</div>
            <div class="muted"><strong>Evidence:</strong> ${esc(pl.why || "")}</div>
            <div class="sms-preview">SMS (${sms.length}/159): ${esc(sms)}</div>
            <details class="tech-details">
              <summary>Details</summary>
              <pre>${esc(techMeta)}</pre>
            </details>
            <div class="plan-btn-row">
              <button type="button" class="btn-approve" data-action="approve" data-plan="${esc(rec.plan_id)}">Approve</button>
              <button type="button" class="btn-edit" data-action="edit" data-plan="${esc(rec.plan_id)}">Edit</button>
              <button type="button" class="btn-reject" data-action="reject" data-plan="${esc(rec.plan_id)}">Reject</button>
              <button type="button" class="btn-secondary" data-copy-sms="${esc(sms)}">Copy SMS</button>
              <a class="btn-whatsapp" target="_blank" rel="noopener" href="https://wa.me/?text=${waText}">WhatsApp Share</a>
              <button type="button" class="btn-secondary" data-show-trace="${esc(rec.plan_id)}">View Log</button>
            </div>
          </div>
        `;
      })
      .join("");

    els.pendingPlansList.querySelectorAll("[data-action]").forEach((btn) => {
      btn.addEventListener("click", () => handlePlanDecision(btn.dataset.plan, btn.dataset.action));
    });
    els.pendingPlansList.querySelectorAll("[data-copy-sms]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(btn.dataset.copySms);
          btn.textContent = "Copied!";
          setTimeout(() => { btn.textContent = "Copy SMS"; }, 1500);
        } catch {
          btn.textContent = "Copy failed";
        }
      });
    });
    els.pendingPlansList.querySelectorAll("[data-show-trace]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const found = plans.find((p) => p.plan_id === btn.dataset.showTrace);
        if (found) renderTraceTimeline(found);
      });
    });
  }

  if (plans.length > 0) {
    renderTraceTimeline(plans[0]);
  } else {
    els.agentTraceList.innerHTML = '<p class="muted">No agent trace recorded yet.</p>';
  }

  // Incoming Reports & Help Requests marked UNVERIFIED
  const reports = (data.community_reports || []).map((r) => ({
    kind: "REPORT",
    title: `${r.reporter_name} • ${r.hazard}`,
    text: r.observation,
    status: r.verification_status || "UNVERIFIED",
    created_at: r.created_at,
  }));
  const checkins = (data.safety_checkins || []).map((c) => ({
    kind: c.status === "need_help" ? "NEED HELP" : "I'M SAFE",
    title: c.person_name,
    text: c.note || (c.status === "need_help" ? "Requested assistance" : "Marked safe"),
    status: c.verification_status || "UNVERIFIED",
    created_at: c.created_at,
  }));
  const combined = [...checkins, ...reports].sort((a, b) =>
    String(b.created_at).localeCompare(String(a.created_at))
  );

  els.coordIncomingList.innerHTML = combined.length
    ? combined
        .map(
          (item) => `
          <div class="incoming-item">
            <div class="plan-top">
              <strong>[${esc(item.kind)}] ${esc(item.title)}</strong>
              <span class="unverified-badge">${esc(item.status)}</span>
            </div>
            <div>${esc(item.text)}</div>
            <div class="muted">${esc(fmtTime(item.created_at))}</div>
          </div>
        `
        )
        .join("")
    : '<p class="muted">No incoming reports or check-ins yet.</p>';

  // Audit Log
  const audit = data.audit_log || [];
  els.auditLogList.innerHTML = audit.length
    ? audit
        .map(
          (e) => `
          <div class="incoming-item">
            <div class="plan-top">
              <strong>${esc(e.action)}</strong>
              <span class="meta-tag">${esc(e.previous_status)} → ${esc(e.new_status)}</span>
            </div>
            <div>By <strong>${esc(e.coordinator_name)}</strong>: ${esc(e.reason)}</div>
            <div class="muted">${esc(e.plan_id)} • ${esc(fmtTime(e.created_at))}</div>
          </div>
        `
        )
        .join("")
    : '<p class="muted">No audit events recorded yet.</p>';
}

function renderTraceTimeline(planRecord) {
  els.tracePlanLabel.textContent = `${planRecord.plan_id} (${planRecord.model_used})`;
  const trace = planRecord.trace || [];
  if (!trace.length) {
    els.agentTraceList.innerHTML = '<p class="muted">No trace steps logged.</p>';
    return;
  }
  els.agentTraceList.innerHTML = trace
    .map((s) => {
      const payload =
        s.step_type === "tool_call"
          ? s.input
          : s.step_type === "tool_result" || s.step_type === "error" || s.step_type === "final_plan"
            ? s.output
            : null;
      const snippet =
        payload && Object.keys(payload).length ? JSON.stringify(payload, null, 2) : "";
      return `
        <div class="trace-item trace-${esc(s.step_type)}">
          <div class="plan-top">
            <strong>#${s.step_index} ${esc(s.tool_name || s.step_type)}</strong>
            <span class="muted">${esc(fmtTime(s.created_at))}</span>
          </div>
          <div>${esc(s.note || "")}</div>
          ${snippet ? `<details class="tech-details"><summary>Details</summary><pre class="trace-payload">${esc(snippet)}</pre></details>` : ""}
        </div>
      `;
    })
    .join("");
}

async function handlePlanDecision(planId, action) {
  const reason = window.prompt(`Reason for ${action.toUpperCase()} (logged in SQLite audit log):`);
  if (!reason || reason.trim().length < 2) return;

  let editedSummary = null;
  let editedSms = null;
  if (action === "edit") {
    const existing = (state.riskPayload?.recent_plans || []).find((p) => p.plan_id === planId);
    editedSummary = window.prompt("Edit summary:", existing?.plan?.summary || "");
    editedSms = window.prompt("Edit SMS (<160 chars):", existing?.plan?.sms || "");
  }

  try {
    const res = await fetch(`/api/plans/${planId}/decision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        pin: state.coordSession.pin,
        coordinator_name: state.coordSession.name,
        reason: reason.trim(),
        decision: action,
        edited_summary: editedSummary,
        edited_sms: editedSms,
      }),
    });
    const out = await res.json();
    if (!res.ok) throw new Error(out.detail || "Decision failed");
    await loadRisk(state.activeLocation);
  } catch (err) {
    els.errorBanner.textContent = err.message;
    els.errorBanner.classList.remove("hidden");
  }
}

function renderAll(data) {
  state.riskPayload = data;
  if (data.simulated) {
    els.simBanner.classList.remove("hidden");
    els.simBannerDesc.textContent = `Scenario: ${data.simulation_label} (${data.location.name}) — Synthetic telemetry fed through deterministic risk engine & agent. Stored separately from live alerts.`;
  } else {
    els.simBanner.classList.add("hidden");
  }
  const sources = Object.values(data.sources || {});
  const availableSources = sources.filter((s) => s.available && s.fetched_at);
  const latestTs = availableSources.length
    ? availableSources.map((s) => s.fetched_at).sort().reverse()[0]
    : state.lastUpdatedIso;
  state.lastUpdatedIso = latestTs || new Date().toISOString();

  els.globalSourceMeta.textContent = data.simulated
    ? `SIMULATED DATA (${data.simulation_label}) • ${data.location.name}`
    : `Sources: Open-Meteo (Forecast, AQ, Flood) • ${data.location.name}`;
  els.globalUpdatedMeta.textContent = `Last updated: ${fmtTime(state.lastUpdatedIso)}`;
  if (data.any_stale) {
    els.globalStaleBadge.classList.remove("hidden");
  } else {
    els.globalStaleBadge.classList.add("hidden");
  }

  renderResidentView(data);
  renderCoordinatorView(data);
  weatherScene.setScene(determineDominantScene(data));
}

async function loadRisk(loc) {
  state.activeLocation = loc;
  renderLocationControls();
  els.errorBanner.classList.add("hidden");

  const params = new URLSearchParams({ lat: String(loc.lat), lon: String(loc.lon) });
  if (loc.name) params.set("name", loc.name);
  if (state.simMode && state.simScenario) {
    params.set("simulation_scenario", state.simScenario);
  }

  try {
    const res = await fetch(`/api/risk?${params.toString()}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const savedAt = new Date().toISOString();
    state.lastUpdatedIso = savedAt;
    if (!data.simulated) {
      localStorage.setItem(
        STORAGE_KEYS.LAST_RISK,
        JSON.stringify({ savedAt, data })
      );
      localStorage.setItem(
        STORAGE_KEYS.APPROVED_ALERTS,
        JSON.stringify({ savedAt, approved: data.approved_plans || [] })
      );
    }
    updateOfflineBanner(!navigator.onLine, savedAt);
    renderAll(data);
  } catch (err) {
    const cachedRaw = localStorage.getItem(STORAGE_KEYS.LAST_RISK);
    if (cachedRaw) {
      const parsed = JSON.parse(cachedRaw);
      state.lastUpdatedIso = parsed.savedAt;
      updateOfflineBanner(true, parsed.savedAt);
      renderAll(parsed.data);
    } else {
      updateOfflineBanner(true, null);
      els.errorBanner.textContent = `Offline and no cached risk data available (${err.message}).`;
      els.errorBanner.classList.remove("hidden");
    }
  }
}

async function sendOrQueue(endpoint, body, feedbackEl, okMsg) {
  if (!navigator.onLine) {
    enqueueOffline(endpoint, body);
    feedbackEl.textContent = "Queued offline — will send automatically when back online.";
    feedbackEl.classList.remove("hidden");
    return;
  }
  try {
    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    feedbackEl.textContent = okMsg;
    feedbackEl.classList.remove("hidden");
    if (state.activeLocation) loadRisk(state.activeLocation);
  } catch {
    enqueueOffline(endpoint, body);
    feedbackEl.textContent = "Network unavailable — queued offline and will sync automatically.";
    feedbackEl.classList.remove("hidden");
  }
}

function toggleReadAloud() {
  if (!("speechSynthesis" in window)) {
    els.errorBanner.textContent = "Read-aloud is not supported in this browser.";
    els.errorBanner.classList.remove("hidden");
    return;
  }
  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    els.readAloudBtn.textContent = "Read Aloud";
    return;
  }
  if (!state.riskPayload) return;
  const { steps } = getThreeSteps(state.riskPayload);
  const dict = I18N[state.lang] || I18N.en;
  const levelWord = dict.levels[state.riskPayload.overall_level] || state.riskPayload.overall_level;
  const text = `${state.riskPayload.location.name}. ${levelWord}. ${dict.stepsHeading}. ${steps.join(" ")}`;
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = state.lang === "hi" ? "hi-IN" : state.lang === "mr" ? "mr-IN" : "en-IN";
  utter.onend = () => { els.readAloudBtn.textContent = "Read Aloud"; };
  els.readAloudBtn.textContent = "Stop";
  window.speechSynthesis.speak(utter);
}

function initNavbarAutoHide() {
  const topbarWrap = document.querySelector(".topbar-wrap");
  if (!topbarWrap) return;

  const lastTopByContainer = new WeakMap();
  let lastWindowTop = window.scrollY || document.documentElement.scrollTop || 0;
  let ticking = false;

  function isSimDropdownActive() {
    const sel = els.simScenarioSelect;
    if (!sel) return false;
    return document.activeElement === sel || sel.matches(":focus");
  }

  function evaluateScroll(container) {
    if (isSimDropdownActive()) {
      topbarWrap.classList.remove("nav-hidden");
      return;
    }

    const isRoot =
      !container ||
      container === window ||
      container === document ||
      container === document.documentElement ||
      container === document.body;

    let currentTop = 0;
    let prevTop = 0;

    if (isRoot) {
      currentTop = Math.max(
        0,
        window.scrollY || document.documentElement.scrollTop || document.body.scrollTop || 0
      );
      prevTop = lastWindowTop;
      lastWindowTop = currentTop;
    } else {
      currentTop = Math.max(0, container.scrollTop || 0);
      prevTop = lastTopByContainer.get(container) ?? currentTop;
      lastTopByContainer.set(container, currentTop);
    }

    const delta = currentTop - prevTop;
    if (currentTop <= 16) {
      topbarWrap.classList.remove("nav-hidden");
    } else if (delta > 6 && currentTop > 48) {
      topbarWrap.classList.add("nav-hidden");
    } else if (delta < -4) {
      topbarWrap.classList.remove("nav-hidden");
    }
  }

  function onScrollEvent(e) {
    const target = e.target;
    if (
      target &&
      target !== document &&
      target !== document.documentElement &&
      target !== document.body &&
      target.classList &&
      (target.classList.contains("trace-list") || target.closest(".leaflet-container"))
    ) {
      return;
    }
    if (!ticking) {
      ticking = true;
      requestAnimationFrame(() => {
        evaluateScroll(target);
        ticking = false;
      });
    }
  }

  window.addEventListener("scroll", () => onScrollEvent({ target: window }), { passive: true });
  document.addEventListener("scroll", onScrollEvent, { capture: true, passive: true });

  if (els.simScenarioSelect) {
    els.simScenarioSelect.addEventListener("focus", () => {
      topbarWrap.classList.remove("nav-hidden");
    });
    els.simScenarioSelect.addEventListener("pointerdown", () => {
      topbarWrap.classList.remove("nav-hidden");
    });
  }
}

function init() {
  weatherScene.initCanvas();
  initNavbarAutoHide();
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  window.addEventListener("online", () => {
    updateOfflineBanner(false, state.lastUpdatedIso);
    flushOfflineQueue();
  });
  window.addEventListener("offline", () => {
    updateOfflineBanner(true, state.lastUpdatedIso);
  });

  els.syncQueueBtn.addEventListener("click", flushOfflineQueue);
  updateQueueBanner();

  document.querySelectorAll(".view-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".view-tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      state.view = tab.dataset.view;
      if (state.view === "resident") {
        els.residentView.classList.remove("hidden");
        els.coordinatorView.classList.add("hidden");
        if (state.map) setTimeout(() => state.map.invalidateSize(), 150);
      } else {
        els.residentView.classList.add("hidden");
        els.coordinatorView.classList.remove("hidden");
        if (state.riskPayload) renderCoordinatorView(state.riskPayload);
      }
    });
  });

  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".lang-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.lang = btn.dataset.lang;
      if (state.riskPayload) renderResidentView(state.riskPayload);
    });
  });

  els.readAloudBtn.addEventListener("click", toggleReadAloud);

  els.locationSelect.addEventListener("change", () => {
    const loc = state.locations.find((l) => l.id === els.locationSelect.value);
    if (loc) loadRisk({ id: loc.id, name: `${loc.name} (${loc.region})`, lat: loc.lat, lon: loc.lon });
  });

  els.refreshBtn.addEventListener("click", () => {
    if (state.activeLocation) loadRisk(state.activeLocation);
  });

  els.useMyLocationBtn.addEventListener("click", () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        loadRisk({
          name: "My Current Location",
          lat: Number(pos.coords.latitude.toFixed(4)),
          lon: Number(pos.coords.longitude.toFixed(4)),
        });
      },
      (err) => {
        els.errorBanner.textContent = `GPS error: ${err.message}`;
        els.errorBanner.classList.remove("hidden");
      }
    );
  });

  els.btnImSafe.addEventListener("click", () => {
    if (!state.activeLocation) return;
    sendOrQueue(
      "/api/checkins",
      {
        lat: state.activeLocation.lat,
        lon: state.activeLocation.lon,
        location_name: state.activeLocation.name,
        person_name: els.checkinName.value.trim() || "Resident",
        status: "safe",
        note: "Marked I'm safe",
      },
      els.checkinFeedback,
      "Saved: marked as I'm Safe (sent to coordinator log as unverified)."
    );
  });

  els.btnNeedHelp.addEventListener("click", () => {
    if (!state.activeLocation) return;
    sendOrQueue(
      "/api/checkins",
      {
        lat: state.activeLocation.lat,
        lon: state.activeLocation.lon,
        location_name: state.activeLocation.name,
        person_name: els.checkinName.value.trim() || "Resident",
        status: "need_help",
        note: "Resident requested assistance",
      },
      els.checkinFeedback,
      "Help request logged! For immediate danger, tap Call 112."
    );
  });

  els.residentReportForm.addEventListener("submit", (e) => {
    e.preventDefault();
    if (!state.activeLocation) return;
    sendOrQueue(
      "/api/reports",
      {
        lat: state.activeLocation.lat,
        lon: state.activeLocation.lon,
        location_name: state.activeLocation.name,
        reporter_name: els.repName.value.trim(),
        reporter_role: "resident",
        hazard: els.repHazard.value,
        observation: els.repObservation.value.trim(),
      },
      els.reportFeedback,
      "Report submitted (marked UNVERIFIED for coordinator review)."
    );
    els.repObservation.value = "";
  });

  els.coordUnlockForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    els.unlockError.textContent = "";
    try {
      const res = await fetch("/api/coordinator/verify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pin: els.unlockCoordPin.value }),
      });
      const out = await res.json();
      if (!res.ok) throw new Error(out.detail || "Invalid PIN");
      state.coordSession = {
        unlocked: true,
        name: els.unlockCoordName.value.trim(),
        pin: els.unlockCoordPin.value,
      };
      els.unlockCoordPin.value = "";
      if (state.riskPayload) renderCoordinatorView(state.riskPayload);
    } catch (err) {
      els.unlockError.textContent = err.message;
    }
  });

  els.lockCoordBtn.addEventListener("click", () => {
    state.coordSession = { unlocked: false, name: "", pin: "" };
    if (state.riskPayload) renderCoordinatorView(state.riskPayload);
  });

  els.runAgentBtn.addEventListener("click", async () => {
    if (!state.activeLocation) return;
    els.agentLoading.classList.remove("hidden");
    els.runAgentBtn.disabled = true;
    try {
      const res = await fetch("/api/agent/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lat: state.activeLocation.lat,
          lon: state.activeLocation.lon,
          name: state.activeLocation.name,
          simulation_scenario: state.simMode ? state.simScenario : null,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      await loadRisk(state.activeLocation);
    } catch (err) {
      els.errorBanner.textContent = `Agent run error: ${err.message}`;
      els.errorBanner.classList.remove("hidden");
    } finally {
      els.agentLoading.classList.add("hidden");
      els.runAgentBtn.disabled = false;
    }
  });

  els.simToggle.addEventListener("change", () => {
    state.simMode = els.simToggle.checked;
    els.simScenarioSelect.disabled = !state.simMode;
    if (state.simMode) {
      state.simScenario = els.simScenarioSelect.value;
    }
    if (state.activeLocation) loadRisk(state.activeLocation);
  });

  els.simScenarioSelect.addEventListener("change", () => {
    state.simScenario = els.simScenarioSelect.value;
    if (state.simMode && state.activeLocation) loadRisk(state.activeLocation);
  });

  // Boot: load locations (falls back to cached locations via SW or last risk)
  fetch("/api/locations")
    .then((r) => r.json())
    .then((data) => {
      state.locations = data.locations || [];
      renderLocationControls();
      if (state.locations.length > 0) {
        const first = state.locations[0];
        return loadRisk({ id: first.id, name: `${first.name} (${first.region})`, lat: first.lat, lon: first.lon });
      }
    })
    .catch(() => {
      const cachedRaw = localStorage.getItem(STORAGE_KEYS.LAST_RISK);
      if (cachedRaw) {
        const parsed = JSON.parse(cachedRaw);
        state.lastUpdatedIso = parsed.savedAt;
        updateOfflineBanner(true, parsed.savedAt);
        renderAll(parsed.data);
      }
    });
}

init();
