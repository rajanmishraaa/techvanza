const state = {
  locations: [],
  activeLocation: null,
  role: "resident",
  lang: "en",
  riskPayload: null,
  activePlanRecord: null,
};

const els = {
  noticeText: document.getElementById("noticeText"),
  locationPills: document.getElementById("locationPills"),
  useMyLocationBtn: document.getElementById("useMyLocationBtn"),
  refreshBtn: document.getElementById("refreshBtn"),
  generatePlanBtn: document.getElementById("generatePlanBtn"),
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

  agentLoading: document.getElementById("agentLoading"),
  planEmptyState: document.getElementById("planEmptyState"),
  planContent: document.getElementById("planContent"),
  planStatusBadge: document.getElementById("planStatusBadge"),
  planSourceBadge: document.getElementById("planSourceBadge"),
  planConfidenceBadge: document.getElementById("planConfidenceBadge"),
  planIdTag: document.getElementById("planIdTag"),
  pendingBanner: document.getElementById("pendingBanner"),
  planSummaryText: document.getElementById("planSummaryText"),
  planWhyText: document.getElementById("planWhyText"),
  planSmsCount: document.getElementById("planSmsCount"),
  planSmsText: document.getElementById("planSmsText"),
  planResidentsList: document.getElementById("planResidentsList"),
  planCommutersList: document.getElementById("planCommutersList"),
  planCoordinatorsList: document.getElementById("planCoordinatorsList"),
  agentTraceList: document.getElementById("agentTraceList"),

  planDecisionForm: document.getElementById("planDecisionForm"),
  coordName: document.getElementById("coordName"),
  coordPin: document.getElementById("coordPin"),
  coordDecision: document.getElementById("coordDecision"),
  coordReason: document.getElementById("coordReason"),
  editFieldsBox: document.getElementById("editFieldsBox"),
  coordEditSummary: document.getElementById("coordEditSummary"),
  coordEditSms: document.getElementById("coordEditSms"),
  decisionFeedback: document.getElementById("decisionFeedback"),

  reportForm: document.getElementById("reportForm"),
  repName: document.getElementById("repName"),
  repHazard: document.getElementById("repHazard"),
  repObservation: document.getElementById("repObservation"),
  reportsList: document.getElementById("reportsList"),
  auditLogList: document.getElementById("auditLogList"),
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

  renderReports(data.community_reports || []);
  renderAuditLog(data.audit_log || []);
  const recentPlans = data.recent_plans || [];
  if (recentPlans.length > 0) {
    renderPlanRecord(recentPlans[0]);
  } else {
    state.activePlanRecord = null;
    els.planEmptyState.classList.remove("hidden");
    els.planContent.classList.add("hidden");
  }
}

function renderPlanRecord(record) {
  state.activePlanRecord = record;
  els.planEmptyState.classList.add("hidden");
  els.planContent.classList.remove("hidden");

  els.planStatusBadge.textContent = `${record.status} (${record.published ? "Published" : "Not Published"})`;
  els.planStatusBadge.className = `status-pill status-${record.status}`;

  els.planSourceBadge.textContent =
    record.source_mode === "template" ? "template" : `AI: ${record.model_used}`;
  els.planSourceBadge.className = `source-pill source-${record.source_mode}`;

  const plan = record.plan || {};
  els.planConfidenceBadge.textContent = `Confidence: ${plan.confidence || "medium"}`;
  els.planIdTag.textContent = `${record.plan_id} • Rule Level: ${record.overall_level}`;

  if (record.status === "PENDING") {
    els.pendingBanner.classList.remove("hidden");
  } else {
    els.pendingBanner.classList.add("hidden");
  }

  const langBlock = (plan.languages && plan.languages[state.lang]) || {
    summary: plan.summary,
    why: plan.why,
    residents: plan.actions?.residents || [],
    commuters: plan.actions?.commuters || [],
    coordinators: plan.actions?.coordinators || [],
    sms: plan.sms,
  };

  els.planSummaryText.textContent = langBlock.summary || plan.summary || "";
  els.planWhyText.textContent = langBlock.why || plan.why || "";
  const smsStr = langBlock.sms || plan.sms || "";
  els.planSmsText.textContent = smsStr;
  els.planSmsCount.textContent = String(smsStr.length);

  const fillList = (ul, items) => {
    ul.innerHTML = (items || []).map((i) => `<li>${escapeHtml(i)}</li>`).join("");
  };
  fillList(els.planResidentsList, langBlock.residents);
  fillList(els.planCommutersList, langBlock.commuters);
  fillList(els.planCoordinatorsList, langBlock.coordinators);

  // Render SQLite agent trace
  const trace = record.trace || [];
  els.agentTraceList.innerHTML = trace
    .map((s) => {
      const payload =
        s.step_type === "tool_call"
          ? s.input
          : s.step_type === "tool_result" || s.step_type === "error" || s.step_type === "final_plan"
            ? s.output
            : null;
      const snippet = payload && Object.keys(payload).length
        ? JSON.stringify(payload).slice(0, 320) + (JSON.stringify(payload).length > 320 ? "..." : "")
        : "";
      return `
        <div class="trace-item trace-${escapeHtml(s.step_type)}">
          <div class="trace-top">
            <span>#${s.step_index} [${escapeHtml(s.step_type)}] ${escapeHtml(s.tool_name || "")}</span>
            <span class="muted">${escapeHtml(fmtTimestamp(s.created_at))}</span>
          </div>
          <div>${escapeHtml(s.note || "")}</div>
          ${snippet ? `<pre class="trace-payload">${escapeHtml(snippet)}</pre>` : ""}
        </div>
      `;
    })
    .join("");
}

function renderReports(reports) {
  if (!reports.length) {
    els.reportsList.innerHTML = '<p class="muted">No community ground reports for this location yet.</p>';
    return;
  }
  els.reportsList.innerHTML = reports
    .map(
      (r) => `
      <div class="review-item">
        <div class="review-item-top">
          <span><strong>${escapeHtml(r.reporter_name)}</strong> (${escapeHtml(r.reporter_role)})</span>
          <span class="decision-pill">${escapeHtml(r.hazard)}</span>
        </div>
        <div>${escapeHtml(r.observation)}</div>
        <div class="muted">${escapeHtml(fmtTimestamp(r.created_at))}</div>
      </div>
    `
    )
    .join("");
}

function renderAuditLog(entries) {
  if (!entries.length) {
    els.auditLogList.innerHTML = '<p class="muted">No plan audit events recorded yet.</p>';
    return;
  }
  els.auditLogList.innerHTML = entries
    .map(
      (e) => `
      <div class="review-item">
        <div class="review-item-top">
          <span><strong>${escapeHtml(e.action)}</strong> by ${escapeHtml(e.coordinator_name)}</span>
          <span class="coords-tag">${escapeHtml(e.previous_status)} → ${escapeHtml(e.new_status)}</span>
        </div>
        <div>${escapeHtml(e.reason)}</div>
        <div class="muted">${escapeHtml(e.plan_id)} • ${escapeHtml(fmtTimestamp(e.created_at))}</div>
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
    if (!res.ok) throw new Error(`API error (${res.status})`);
    const data = await res.json();
    renderRiskPayload(data);
  } catch (err) {
    els.errorBanner.textContent = `Could not load risk assessment: ${err.message}`;
    els.errorBanner.classList.remove("hidden");
  } finally {
    els.loadingBanner.classList.add("hidden");
  }
}

async function generateAgentPlan() {
  if (!state.activeLocation) return;
  els.errorBanner.classList.add("hidden");
  els.agentLoading.classList.remove("hidden");
  els.generatePlanBtn.disabled = true;

  try {
    const res = await fetch("/api/agent/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        lat: state.activeLocation.lat,
        lon: state.activeLocation.lon,
        name: state.activeLocation.name,
      }),
    });
    if (!res.ok) throw new Error(`Agent failed (${res.status})`);
    const data = await res.json();
    if (data.risk) {
      renderRiskPayload({
        ...data.risk,
        community_reports: state.riskPayload?.community_reports || [],
        audit_log: data.plan_record?.audit_log || state.riskPayload?.audit_log || [],
        recent_plans: [data.plan_record],
      });
    }
    if (data.plan_record) {
      renderPlanRecord(data.plan_record);
    }
  } catch (err) {
    els.errorBanner.textContent = `Agentic planning error: ${err.message}`;
    els.errorBanner.classList.remove("hidden");
  } finally {
    els.agentLoading.classList.add("hidden");
    els.generatePlanBtn.disabled = false;
  }
}

async function init() {
  document.querySelectorAll(".role-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".role-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.role = btn.dataset.role;
      if (state.riskPayload) {
        const currentPlan = state.activePlanRecord;
        renderRiskPayload(state.riskPayload);
        if (currentPlan) renderPlanRecord(currentPlan);
      }
    });
  });

  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".lang-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.lang = btn.dataset.lang;
      if (state.activePlanRecord) {
        renderPlanRecord(state.activePlanRecord);
      }
    });
  });

  els.coordDecision.addEventListener("change", () => {
    if (els.coordDecision.value === "edit") {
      els.editFieldsBox.classList.remove("hidden");
    } else {
      els.editFieldsBox.classList.add("hidden");
    }
  });

  els.refreshBtn.addEventListener("click", () => {
    if (state.activeLocation) loadRisk(state.activeLocation);
  });

  els.generatePlanBtn.addEventListener("click", generateAgentPlan);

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

  els.planDecisionForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.activePlanRecord) return;
    els.decisionFeedback.textContent = "Verifying PIN...";
    try {
      const res = await fetch(`/api/plans/${state.activePlanRecord.plan_id}/decision`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          pin: els.coordPin.value,
          coordinator_name: els.coordName.value.trim(),
          reason: els.coordReason.value.trim(),
          decision: els.coordDecision.value,
          edited_summary: els.coordEditSummary.value.trim() || null,
          edited_sms: els.coordEditSms.value.trim() || null,
        }),
      });
      const payload = await res.json();
      if (!res.ok) {
        throw new Error(payload.detail || `Error (${res.status})`);
      }
      els.coordPin.value = "";
      els.coordReason.value = "";
      els.decisionFeedback.textContent = `Recorded: ${payload.plan_record.status}`;
      renderPlanRecord(payload.plan_record);
      renderAuditLog(payload.plan_record.audit_log || []);
    } catch (err) {
      els.decisionFeedback.textContent = `Rejected: ${err.message}`;
    }
  });

  els.reportForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.activeLocation) return;
    try {
      const res = await fetch("/api/reports", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lat: state.activeLocation.lat,
          lon: state.activeLocation.lon,
          location_name: state.activeLocation.name,
          reporter_name: els.repName.value.trim(),
          reporter_role: state.role,
          hazard: els.repHazard.value,
          observation: els.repObservation.value.trim(),
        }),
      });
      if (!res.ok) throw new Error("Failed to save ground report");
      els.repObservation.value = "";
      const listRes = await fetch(
        `/api/reports?lat=${state.activeLocation.lat}&lon=${state.activeLocation.lon}`
      );
      if (listRes.ok) {
        const listData = await listRes.json();
        renderReports(listData.reports || []);
      }
    } catch (err) {
      els.errorBanner.textContent = err.message;
      els.errorBanner.classList.remove("hidden");
    }
  });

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
