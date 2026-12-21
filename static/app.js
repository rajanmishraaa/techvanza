const state = {
  locations: [],
  activeLocation: null, // { name, lat, lon, id? }
  role: "resident",
  riskPayload: null,
};

const els = {
  noticeText: document.getElementById("noticeText"),
  locationPills: document.getElementById("locationPills"),
  useMyLocationBtn: document.getElementById("useMyLocationBtn"),
  refreshBtn: document.getElementById("refreshBtn"),
  statusStrip: document.getElementById("statusStrip"),
  activeLocationName: document.getElementById("activeLocationName"),
  activeCoords: document.getElementById("activeCoords"),
  overallBadge: document.getElementById("overallBadge"),
  globalStaleBadge: document.getElementById("globalStaleBadge"),
  currentConditions: document.getElementById("currentConditions"),
  sourcesStatus: document.getElementById("sourcesStatus"),
  loadingBanner: document.getElementById("loadingBanner"),
  errorBanner: document.getElementById("errorBanner"),
  hazardsGrid: document.getElementById("hazardsGrid"),
  reviewForm: document.getElementById("reviewForm"),
  reviewHazard: document.getElementById("reviewHazard"),
  reviewDecision: document.getElementById("reviewDecision"),
  reviewActionText: document.getElementById("reviewActionText"),
  reviewNote: document.getElementById("reviewNote"),
  reviewsList: document.getElementById("reviewsList"),
};

function fmtVal(val, unit = "") {
  if (val === null || val === undefined) return "N/A";
  return `${val}${unit ? " " + unit : ""}`;
}

function fmtTimestamp(iso) {
  if (!iso) return "No timestamp";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString();
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function renderLocationPills() {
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
    btn.innerHTML = `${escapeHtml(loc.name)} <small>${escapeHtml(loc.region)}</small>`;
    btn.addEventListener("click", () => {
      loadRisk({ name: `${loc.name} (${loc.region})`, lat: loc.lat, lon: loc.lon });
    });
    els.locationPills.appendChild(btn);
  }
}

function buildMetricsForHazard(hazardKey, t) {
  if (!t || Object.keys(t).length === 0) return [];
  if (hazardKey === "heat") {
    return [
      ["Current Temp", fmtVal(t.current_temp_c, "°C")],
      ["Feels Like", fmtVal(t.current_apparent_temp_c, "°C")],
      ["24h Peak Temp", fmtVal(t.eval_24h_peak_temp_c, "°C")],
      ["Next 3d Peak", fmtVal(t.next_3d_peak_temp_c, "°C")],
    ];
  }
  if (hazardKey === "air_quality") {
    return [
      ["24h PM2.5 Avg", fmtVal(t.pm25_24h_avg_ugm3, "µg/m³")],
      ["24h PM10 Avg", fmtVal(t.pm10_24h_avg_ugm3, "µg/m³")],
      ["CPCB AQI Est.", fmtVal(t.cpcb_aqi_estimate)],
      ["CPCB Category", fmtVal(t.cpcb_category)],
    ];
  }
  if (hazardKey === "flood") {
    return [
      ["Past 24h Rain", fmtVal(t.rain_past_24h_mm, "mm")],
      ["Next 72h Rain", fmtVal(t.rain_next_72h_mm, "mm")],
      ["River Discharge", fmtVal(t.river_discharge_next_3d_max_m3s, "m³/s")],
      ["vs 30d Median", t.discharge_ratio_vs_30d_median != null ? `${t.discharge_ratio_vs_30d_median}×` : "N/A"],
    ];
  }
  if (hazardKey === "drought") {
    return [
      ["30d Rain", fmtVal(t.rain_30d_mm, "mm")],
      ["30d ET0", fmtVal(t.et0_30d_mm, "mm")],
      ["Water Balance", fmtVal(t.water_balance_30d_mm, "mm")],
      ["Soil Moisture", fmtVal(t.soil_moisture_0_to_7cm_m3_m3, "m³/m³")],
    ];
  }
  return [];
}

function renderRiskPayload(data) {
  state.riskPayload = data;
  els.statusStrip.classList.remove("hidden");

  els.activeLocationName.textContent = data.location.name;
  els.activeCoords.textContent = `${data.location.lat.toFixed(4)}, ${data.location.lon.toFixed(4)}`;

  els.overallBadge.textContent = `Overall: ${data.overall_level}`;
  els.overallBadge.className = `level-badge level-${data.overall_level}`;

  if (data.any_stale) {
    els.globalStaleBadge.classList.remove("hidden");
  } else {
    els.globalStaleBadge.classList.add("hidden");
  }

  const cw = data.current_conditions || {};
  if (cw.observed_time_local) {
    els.currentConditions.innerHTML = `
      <span>Temp: <strong>${fmtVal(cw.temperature_c, "°C")}</strong></span>
      <span>Feels like: <strong>${fmtVal(cw.apparent_temperature_c, "°C")}</strong></span>
      <span>Rain: <strong>${fmtVal(cw.rain_mm, "mm")}</strong></span>
      <span>Wind: <strong>${fmtVal(cw.wind_speed_kmh, "km/h")}</strong></span>
      <span>Local time: <strong>${escapeHtml(cw.observed_time_local)}</strong></span>
    `;
  } else {
    els.currentConditions.innerHTML = `<span>Current surface conditions unavailable (no cached snapshot).</span>`;
  }

  // Sources freshness strip
  els.sourcesStatus.innerHTML = "";
  for (const src of Object.values(data.sources || {})) {
    const chip = document.createElement("div");
    chip.className = "source-chip";
    let statusTag = '<span style="color:#15803d;">LIVE</span>';
    if (!src.available) {
      statusTag = '<span style="color:#b91c1c;">UNAVAILABLE</span>';
    } else if (src.stale) {
      statusTag = '<span class="stale-badge">STALE</span>';
    }
    chip.innerHTML = `
      <div class="source-chip-top">
        <span>${escapeHtml(src.label)}</span>
        ${statusTag}
      </div>
      <div>${src.fetched_at ? `Updated: ${escapeHtml(fmtTimestamp(src.fetched_at))}` : escapeHtml(src.error || "No data")}</div>
    `;
    els.sourcesStatus.appendChild(chip);
  }

  // Render 4 hazard cards
  els.hazardsGrid.innerHTML = "";
  const order = ["heat", "flood", "air_quality", "drought"];
  for (const key of order) {
    const h = data.hazards[key];
    if (!h) continue;
    const card = document.createElement("article");
    card.className = `hazard-card border-${h.level}`;

    const metrics = buildMetricsForHazard(key, h.triggers);
    const metricsHtml = metrics.length
      ? `<div class="metrics-list">${metrics
          .map(
            ([label, val]) =>
              `<div class="metric-item"><span>${escapeHtml(label)}</span><strong>${escapeHtml(val)}</strong></div>`
          )
          .join("")}</div>`
      : "";

    const roleText = (h.guidance && h.guidance[state.role]) || "No guidance available.";
    const signoffHtml =
      h.guidance && h.guidance.human_signoff_required
        ? `<div class="signoff-note">Human coordinator verification required before community broadcast.</div>`
        : "";

    const staleInline = h.stale ? `<span class="stale-badge">STALE</span>` : "";

    card.innerHTML = `
      <div class="hazard-top">
        <h3>${escapeHtml(h.title)}</h3>
        <div style="display:flex; gap:6px; align-items:center;">
          ${staleInline}
          <span class="level-badge level-${escapeHtml(h.level)}">${escapeHtml(h.level)}</span>
        </div>
      </div>
      <p class="trigger-summary">${escapeHtml(h.trigger_summary)}</p>
      ${metricsHtml}
      <div class="guidance-box">
        <div class="guidance-role-tag">${escapeHtml(state.role)} Action</div>
        <div>${escapeHtml(roleText)}</div>
        ${signoffHtml}
      </div>
      <div class="card-meta">
        <div><strong>Source:</strong> ${escapeHtml(h.data_source)}</div>
        <div><strong>Thresholds:</strong> ${escapeHtml(h.threshold_label)}</div>
      </div>
    `;
    els.hazardsGrid.appendChild(card);
  }

  renderReviews(data.recent_coordinator_reviews || []);
}

function renderReviews(reviews) {
  if (!reviews.length) {
    els.reviewsList.innerHTML =
      '<p class="muted">No coordinator decisions recorded for this location yet.</p>';
    return;
  }
  els.reviewsList.innerHTML = reviews
    .map(
      (r) => `
      <div class="review-item">
        <div class="review-item-top">
          <span>
            <strong>${escapeHtml(r.hazard.toUpperCase())}</strong> (${escapeHtml(r.risk_level)}) —
            ${escapeHtml(r.location_name)}
          </span>
          <span class="decision-pill decision-${escapeHtml(r.decision)}">${escapeHtml(r.decision)}</span>
        </div>
        <div>${escapeHtml(r.action_text)}</div>
        ${r.coordinator_note ? `<div class="muted">Note: ${escapeHtml(r.coordinator_note)}</div>` : ""}
        <div class="muted">${escapeHtml(fmtTimestamp(r.created_at))}</div>
      </div>
    `
    )
    .join("");
}

async function loadRisk(loc) {
  state.activeLocation = loc;
  renderLocationPills();
  els.errorBanner.classList.add("hidden");
  els.loadingBanner.classList.remove("hidden");

  try {
    const params = new URLSearchParams({
      lat: String(loc.lat),
      lon: String(loc.lon),
    });
    if (loc.name) params.set("name", loc.name);
    const res = await fetch(`/api/risk?${params.toString()}`);
    if (!res.ok) {
      throw new Error(`API error (${res.status})`);
    }
    const data = await res.json();
    renderRiskPayload(data);
  } catch (err) {
    els.errorBanner.textContent = `Could not load risk assessment: ${err.message}`;
    els.errorBanner.classList.remove("hidden");
  } finally {
    els.loadingBanner.classList.add("hidden");
  }
}

async function init() {
  // Role switcher
  document.querySelectorAll(".role-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".role-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.role = btn.dataset.role;
      if (state.riskPayload) {
        renderRiskPayload(state.riskPayload);
      }
    });
  });

  els.refreshBtn.addEventListener("click", () => {
    if (state.activeLocation) loadRisk(state.activeLocation);
  });

  els.useMyLocationBtn.addEventListener("click", () => {
    if (!navigator.geolocation) {
      els.errorBanner.textContent = "Geolocation is not supported by this browser.";
      els.errorBanner.classList.remove("hidden");
      return;
    }
    els.loadingBanner.classList.remove("hidden");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        loadRisk({
          name: "My Current Location",
          lat: Number(pos.coords.latitude.toFixed(4)),
          lon: Number(pos.coords.longitude.toFixed(4)),
        });
      },
      (err) => {
        els.loadingBanner.classList.add("hidden");
        els.errorBanner.textContent = `Location permission failed: ${err.message}`;
        els.errorBanner.classList.remove("hidden");
      },
      { enableHighAccuracy: false, timeout: 10000 }
    );
  });

  els.reviewForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.riskPayload) return;

    const hazardKey = els.reviewHazard.value;
    const riskLevel =
      hazardKey === "overall"
        ? state.riskPayload.overall_level
        : (state.riskPayload.hazards[hazardKey]?.level || "Normal");

    const body = {
      lat: state.riskPayload.location.lat,
      lon: state.riskPayload.location.lon,
      location_name: state.riskPayload.location.name,
      hazard: hazardKey,
      risk_level: riskLevel,
      action_text: els.reviewActionText.value.trim(),
      decision: els.reviewDecision.value,
      coordinator_note: els.reviewNote.value.trim(),
    };

    try {
      const res = await fetch("/api/reviews", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res.ok) throw new Error(`Failed to save decision (${res.status})`);
      els.reviewActionText.value = "";
      els.reviewNote.value = "";
      const listRes = await fetch(
        `/api/reviews?lat=${state.riskPayload.location.lat}&lon=${state.riskPayload.location.lon}`
      );
      if (listRes.ok) {
        const listData = await listRes.json();
        renderReviews(listData.reviews || []);
      }
    } catch (err) {
      els.errorBanner.textContent = err.message;
      els.errorBanner.classList.remove("hidden");
    }
  });

  // Load preset locations and trigger first location
  try {
    const res = await fetch("/api/locations");
    const data = await res.json();
    els.noticeText.textContent = data.prototype_thresholds_notice || "";
    state.locations = data.locations || [];
    renderLocationPills();
    if (state.locations.length > 0) {
      const first = state.locations[0];
      await loadRisk({ name: `${first.name} (${first.region})`, lat: first.lat, lon: first.lon });
    }
  } catch (err) {
    els.errorBanner.textContent = `Failed to load preset locations: ${err.message}`;
    els.errorBanner.classList.remove("hidden");
  }
}

init();
