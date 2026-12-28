/* ==========================================================================
   NusaSehat · Spatial Atlas Controller
   Handles 1-click top metric layer switcher, 5 global filters, choropleth
   polygon clicks, live inspector panel, and sortable 34-province table.
   ========================================================================== */

(() => {
  "use strict";

  const state = {
    year_start: 2019,
    year_end: 2024,
    regions: [],
    province: "ALL",
    metric: "stunting_pct",
    disease_category: "ALL",
    theme: document.documentElement.dataset.theme === "light" ? "light" : "dark",
    tableRows: [],
    sortKey: "stunting_pct",
    sortDir: "desc",
    searchQuery: "",
  };

  const PLOTLY_CONFIG = {
    responsive: true,
    displayModeBar: false,
    displaylogo: false,
  };

  const CHART_KEYS = ["geo", "trend", "distribution", "correlation", "workforce", "disease"];
  const IS_3D_PREVIEW = window.NUSASEHAT_3D_PREVIEW === true;

  let activeController = null;
  let geoClickBound = false;
  let cachedGeoJson = null;
  let geoJsonPromise = null;
  let lastFocusCallout = null;
  let lastPinCoords = null;
  let latestDashboardPayload = null;
  let threeMounted = false;

  function sync3DMap(payload) {
    if (!IS_3D_PREVIEW || !payload) return;
    latestDashboardPayload = payload;
    const engine = window.NusaSehat3D;
    if (!engine) return;
    if (!threeMounted) {
      const mountEl = document.getElementById("chart-geo");
      if (!mountEl) return;
      engine.mount({
        mountEl,
        stageEl: el.heroStage,
        onProvinceClick: toggleProvinceFocus,
      });
      threeMounted = true;
    }
    engine.update({
      geojson: cachedGeoJson,
      payload,
      metric: state.metric,
      focusProvince: state.province,
      themeMode: state.theme,
    });
  }

  function ensureGeoJson() {
    if (cachedGeoJson) return Promise.resolve(cachedGeoJson);
    if (!geoJsonPromise) {
      geoJsonPromise = fetch("/api/geojson", { headers: { Accept: "application/json" } })
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          cachedGeoJson = data;
          return data;
        })
        .catch(() => null);
    }
    return geoJsonPromise;
  }

  const el = {
    metricSwitcher: document.getElementById("metric-switcher"),
    yearStart: document.getElementById("year-start"),
    yearEnd: document.getElementById("year-end"),
    province: document.getElementById("province-select"),
    diseaseCat: document.getElementById("disease-cat-select"),
    regionChips: document.getElementById("region-chips"),
    resetBtn: document.getElementById("reset-filters-btn"),
    emptyResetBtn: document.getElementById("empty-reset-btn"),
    retryBtn: document.getElementById("retry-btn"),
    scopeValue: document.getElementById("scope-value"),
    exportCsvBtn: document.getElementById("export-csv-btn"),
    kpiGrid: document.getElementById("kpi-grid"),
    rankingTitle: document.getElementById("ranking-title"),
    rankingList: document.getElementById("ranking-list"),
    facHospitals: document.getElementById("fac-hospitals"),
    facPuskesmas: document.getElementById("fac-puskesmas"),
    errorBanner: document.getElementById("error-banner"),
    errorMessage: document.getElementById("error-message"),
    emptyState: document.getElementById("empty-state"),
    analyticsContent: document.getElementById("analytics-content"),
    tableSearch: document.getElementById("table-search"),
    triageTbody: document.getElementById("triage-tbody"),
    spotlightBar: document.getElementById("spotlight-bar"),
    spotRegion: document.getElementById("spot-region"),
    spotName: document.getElementById("spot-name"),
    spotTier: document.getElementById("spot-tier"),
    spotMetrics: document.getElementById("spot-metrics"),
    clearSpotlightBtn: document.getElementById("clear-spotlight-btn"),
    themeToggle: document.getElementById("theme-toggle"),
    metricPillBg: document.getElementById("metric-pill-bg"),
    heroStage: document.getElementById("section-geospatial"),
    mapFocusPin: document.getElementById("map-focus-pin"),
    pinProv: document.getElementById("pin-prov"),
    pinVal: document.getElementById("pin-val"),
  };

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function buildQueryString() {
    const params = new URLSearchParams();
    params.set("year_start", String(state.year_start));
    params.set("year_end", String(state.year_end));
    params.set("regions", state.regions.length ? state.regions.join(",") : "ALL");
    params.set("province", state.province);
    params.set("metric", state.metric);
    params.set("disease_category", state.disease_category);
    return params.toString();
  }

  function countActiveFilters() {
    let n = 0;
    if (state.year_start !== 2019 || state.year_end !== 2024) n += 1;
    if (state.regions.length > 0) n += 1;
    if (state.province !== "ALL") n += 1;
    if (state.metric !== "stunting_pct") n += 1;
    if (state.disease_category !== "ALL") n += 1;
    return n;
  }

  function syncResetButton() {
    if (!el.resetBtn) return;
    const active = countActiveFilters();
    el.resetBtn.textContent = active > 0 ? `Atur Ulang (${active})` : "Atur Ulang";
    el.resetBtn.disabled = active === 0;
  }

  function syncThemeUI() {
    const isLight = state.theme === "light";
    document.documentElement.dataset.theme = state.theme;
    if (el.themeToggle) {
      el.themeToggle.setAttribute("aria-checked", isLight ? "true" : "false");
      el.themeToggle.setAttribute(
        "aria-label",
        isLight ? "Mode terang aktif — klik untuk ganti ke mode gelap" : "Mode gelap aktif — klik untuk ganti ke mode terang"
      );
    }
    try {
      if (window.localStorage) window.localStorage.setItem("ns_theme", state.theme);
    } catch (_e) {
      /* ignore storage errors */
    }
    if (IS_3D_PREVIEW && window.NusaSehat3D && threeMounted) {
      window.NusaSehat3D.setTheme(state.theme, false);
    }
  }

  function syncUrlState() {
    if (!window.history || typeof window.history.replaceState !== "function") return;
    const active = countActiveFilters();
    const params = new URLSearchParams(active > 0 ? buildQueryString() : "");
    if (state.theme === "light") params.set("theme", "light");
    const qs = params.toString();
    const nextUrl = qs ? `?${qs}` : window.location.pathname;
    window.history.replaceState(null, "", nextUrl);
  }

  function hydrateFromUrl() {
    const params = new URLSearchParams(window.location.search);
    const tParam = params.get("theme");
    if (tParam === "light" || tParam === "dark") {
      state.theme = tParam;
    }
    syncThemeUI();
    if (!params.toString()) return;
    const ys = parseInt(params.get("year_start") || "", 10);
    const ye = parseInt(params.get("year_end") || "", 10);
    if (!Number.isNaN(ys) && ys >= 2019 && ys <= 2024) state.year_start = ys;
    if (!Number.isNaN(ye) && ye >= 2019 && ye <= 2024) state.year_end = ye;
    if (state.year_start > state.year_end) {
      const tmp = state.year_start;
      state.year_start = state.year_end;
      state.year_end = tmp;
    }
    const regs = params.get("regions");
    if (regs && regs !== "ALL") {
      state.regions = regs.split(",").map((s) => s.trim()).filter(Boolean);
    }
    const prov = params.get("province");
    if (prov && prov !== "ALL") state.province = prov;
    const met = params.get("metric");
    if (met) state.metric = met;
    const dcat = params.get("disease_category");
    if (dcat) state.disease_category = dcat;

    el.yearStart.value = String(state.year_start);
    el.yearEnd.value = String(state.year_end);
    el.province.value = state.province;
    el.diseaseCat.value = state.disease_category;
    syncMetricSwitcherUI();
    syncRegionUI();
  }

  function syncExportLinks() {
    if (el.exportCsvBtn) {
      el.exportCsvBtn.href = `/api/export.csv?${buildQueryString()}`;
    }
    syncResetButton();
    syncUrlState();
  }

  function setUpdating(isUpdating) {
    const bar = document.getElementById("loading-bar");
    if (bar) bar.hidden = !isUpdating;
    if (el.analyticsContent) {
      el.analyticsContent.classList.toggle("is-updating", isUpdating);
      el.analyticsContent.setAttribute("aria-busy", isUpdating ? "true" : "false");
    }
  }

  let glideTimer = null;

  function updateMetricPill(animateGlide = false) {
    if (!el.metricSwitcher || !el.metricPillBg) return;
    const activeBtn = el.metricSwitcher.querySelector(".metric-btn.is-active");
    if (!activeBtn || activeBtn.offsetWidth <= 0) return;

    if (!animateGlide) {
      el.metricPillBg.style.transition = "none";
      el.metricPillBg.style.width = `${activeBtn.offsetWidth}px`;
      el.metricPillBg.style.transform = `translate3d(${activeBtn.offsetLeft}px, 0, 0)`;
      void el.metricPillBg.offsetWidth;
      el.metricPillBg.style.transition = "";
      el.metricSwitcher.classList.remove("is-gliding");
      return;
    }

    clearTimeout(glideTimer);
    el.metricSwitcher.classList.add("is-gliding");
    window.requestAnimationFrame(() => {
      el.metricPillBg.style.width = `${activeBtn.offsetWidth}px`;
      el.metricPillBg.style.transform = `translate3d(${activeBtn.offsetLeft}px, 0, 0)`;
    });
    glideTimer = setTimeout(() => {
      el.metricSwitcher.classList.remove("is-gliding");
    }, 220);
  }

  function hideMapFocusPin() {
    if (!el.mapFocusPin) return;
    el.mapFocusPin.classList.remove("is-open");
    if (lastPinCoords) {
      el.mapFocusPin.style.transform = `translate3d(${lastPinCoords.x}px, ${lastPinCoords.y}px, 0) translate(-50%, calc(-100% - 10px)) scale(0.94)`;
    }
  }

  function renderMapFocusPin(focusCallout) {
    lastFocusCallout = focusCallout || null;
    if (!el.mapFocusPin || !el.heroStage) return;
    if (!focusCallout || window.innerWidth <= 960) {
      hideMapFocusPin();
      return;
    }
    const geoEl = document.getElementById("chart-geo");
    if (!geoEl) return;
    const pts = geoEl.querySelectorAll(".scatterlayer path.point");
    const targetPoint = pts.length ? pts[pts.length - 1] : null;
    if (!targetPoint) {
      hideMapFocusPin();
      return;
    }
    const stageRect = el.heroStage.getBoundingClientRect();
    const ptRect = targetPoint.getBoundingClientRect();
    if (ptRect.width === 0 && ptRect.height === 0) {
      hideMapFocusPin();
      return;
    }
    const rawX = ptRect.left - stageRect.left + ptRect.width / 2;
    const rawY = ptRect.top - stageRect.top + ptRect.height / 2;
    const cx = Math.max(120, Math.min(stageRect.width - 120, Math.round(rawX)));
    const cy = Math.max(96, Math.min(stageRect.height - 96, Math.round(rawY)));

    if (el.pinProv) el.pinProv.textContent = focusCallout.province;
    if (el.pinVal) {
      el.pinVal.textContent = focusCallout.formatted;
      el.pinVal.className = "pin-val" + (focusCallout.tone && focusCallout.tone !== "accent" ? ` tone-${focusCallout.tone}` : "");
    }

    const wasOpen = el.mapFocusPin.classList.contains("is-open");
    lastPinCoords = { x: cx, y: cy };
    if (!wasOpen) {
      el.mapFocusPin.style.transition = "none";
      el.mapFocusPin.style.transform = `translate3d(${cx}px, ${cy}px, 0) translate(-50%, calc(-100% - 10px)) scale(0.94)`;
      void el.mapFocusPin.offsetWidth;
      el.mapFocusPin.style.transition = "";
    }
    el.mapFocusPin.style.transform = `translate3d(${cx}px, ${cy}px, 0) translate(-50%, calc(-100% - 16px)) scale(1)`;
    el.mapFocusPin.classList.add("is-open");
  }

  function renderSpotlight(spotlight) {
    if (!spotlight) {
      el.spotlightBar.classList.remove("is-open");
      el.spotlightBar.setAttribute("aria-hidden", "true");
      el.spotlightBar.setAttribute("inert", "");
      return;
    }
    el.spotRegion.textContent = spotlight.region;
    el.spotName.textContent = `${spotlight.province} (${spotlight.year})`;
    el.spotTier.textContent = spotlight.stunting_tier;
    const sDiff = spotlight.stunting_vs_nat >= 0 ? `+${spotlight.stunting_vs_nat}` : `${spotlight.stunting_vs_nat}`;
    const bDiff = spotlight.bor_vs_nat >= 0 ? `+${spotlight.bor_vs_nat}` : `${spotlight.bor_vs_nat}`;
    el.spotMetrics.innerHTML = `
      <div class="spot-cell">
        <span class="spot-cell-lbl">Stunting</span>
        <strong class="spot-cell-val">${spotlight.stunting_pct.toFixed(1)}%</strong>
        <span class="spot-cell-sub">${sDiff} pp vs nas.</span>
      </div>
      <div class="spot-cell">
        <span class="spot-cell-lbl">BOR RS</span>
        <strong class="spot-cell-val">${spotlight.bor_pct.toFixed(1)}%</strong>
        <span class="spot-cell-sub">${bDiff} pp vs nas.</span>
      </div>
      <div class="spot-cell">
        <span class="spot-cell-lbl">Dokter</span>
        <strong class="spot-cell-val">${spotlight.doctor_ratio.toFixed(2)}</strong>
        <span class="spot-cell-sub">per 1.000 pddk</span>
      </div>
      <div class="spot-cell">
        <span class="spot-cell-lbl">Fasilitas</span>
        <strong class="spot-cell-val">${spotlight.hospitals} RS</strong>
        <span class="spot-cell-sub">${spotlight.puskesmas} Puskesmas</span>
      </div>
    `;
    el.spotlightBar.removeAttribute("inert");
    el.spotlightBar.setAttribute("aria-hidden", "false");
    el.spotlightBar.classList.add("is-open");
  }

  function renderKpisAndRanking(kpis) {
    if (!kpis || kpis.empty) {
      el.kpiGrid.innerHTML = "";
      el.rankingList.innerHTML = "";
      renderSpotlight(null);
      return;
    }

    el.facHospitals.textContent = Number(kpis.total_hospitals).toLocaleString("id-ID");
    el.facPuskesmas.textContent = Number(kpis.total_puskesmas).toLocaleString("id-ID");
    renderSpotlight(kpis.spotlight);

    el.kpiGrid.innerHTML = kpis.cards
      .map((c) => {
        const unitHtml = c.unit ? `<span class="kpi-unit">${escapeHtml(c.unit)}</span>` : "";
        const activeCls = c.is_active ? "is-active" : "";
        const metricKey = c.metric_key || "";
        return `
          <button type="button" class="hud-glass kpi-capsule ${activeCls}" data-metric="${escapeHtml(metricKey)}" aria-pressed="${c.is_active ? "true" : "false"}">
            <div class="kpi-val tone-${escapeHtml(c.tone)}">${escapeHtml(c.value)}${unitHtml}</div>
            <div class="kpi-lbl">${escapeHtml(c.label)}</div>
            <div class="kpi-sub">${escapeHtml(c.sub)}</div>
          </button>
        `;
      })
      .join("");

    el.rankingTitle.textContent = `Provinsi Ekstrem · ${kpis.latest_year}`;
    el.rankingList.innerHTML = (kpis.ranking || [])
      .map((item) => {
        const focused = state.province === item.province ? "is-focused" : "";
        return `
          <button type="button" class="rank-row ${focused}" data-province="${escapeHtml(item.province)}" aria-pressed="${focused ? "true" : "false"}" aria-label="Sorot ${escapeHtml(item.province)}">
            <span class="rank-name">${escapeHtml(item.province)}</span>
            <span class="rank-bar-track" aria-hidden="true">
              <span class="rank-bar-fill tone-${escapeHtml(item.tone)}" style="width:${item.pct_width}%"></span>
            </span>
            <span class="rank-val">${escapeHtml(item.formatted)}</span>
          </button>
        `;
      })
      .join("");
  }

  function renderCharts(charts, payload) {
    if (typeof window.Plotly === "undefined") return;

    CHART_KEYS.forEach((key) => {
      const dataObj = charts[key];
      if (!dataObj) return;

      const titleEl = document.getElementById(`title-${key}`);
      const tagEl = document.getElementById(`tag-${key}`);
      const typeEl = document.getElementById(`type-${key}`);
      const summaryEl = document.getElementById(`summary-${key}`);
      const mountEl = document.getElementById(`chart-${key}`);

      if (titleEl) titleEl.textContent = dataObj.insight_title;
      if (tagEl) tagEl.textContent = dataObj.question_tag;
      if (typeEl) typeEl.textContent = dataObj.chart_type;
      if (summaryEl) summaryEl.textContent = dataObj.summary;

      if (IS_3D_PREVIEW && key === "geo") {
        sync3DMap(payload);
        return;
      }

      if (mountEl && dataObj.figure) {
        const isNarrow = window.innerWidth <= 760;
        const figData = (dataObj.figure.data || [])
          .filter((trace) => {
            if (key === "geo" && isNarrow && trace.mode === "text" && Array.isArray(trace.text) && trace.text[0] === "0°00' EQ") {
              return false;
            }
            return true;
          })
          .map((trace) => {
            if (key === "geo" && trace.type === "choropleth" && !trace.geojson && cachedGeoJson) {
              return Object.assign({}, trace, { geojson: cachedGeoJson });
            }
            return trace;
          });
        const figLayout = Object.assign({}, dataObj.figure.layout || {});
        const plotCfg =
          key === "geo"
            ? Object.assign({}, PLOTLY_CONFIG, { displayModeBar: false })
            : PLOTLY_CONFIG;
        if (key === "geo") {
          figLayout.height =
            window.innerWidth <= 960
              ? 326
              : Math.max(760, Math.min(960, window.innerHeight));
        }
        window.Plotly.react(
          mountEl,
          figData,
          figLayout,
          plotCfg
        ).then(() => {
          if (key === "geo") {
            if (!geoClickBound && typeof mountEl.on === "function") {
              geoClickBound = true;
              mountEl.on("plotly_click", (ev) => {
                const pt = ev && ev.points && ev.points[0];
                if (pt && pt.text && typeof pt.text === "string" && !pt.text.includes("<")) {
                  toggleProvinceFocus(pt.text.trim());
                }
              });
            }
            window.requestAnimationFrame(() => renderMapFocusPin(dataObj.focus_callout));
          }
        });
      }
    });
  }

  function tierClass(tierText) {
    if (!tierText) return "t-mod";
    if (tierText.includes("Tercapai")) return "t-ok";
    if (tierText.includes("Sedang")) return "t-mod";
    if (tierText.includes("Sangat")) return "t-crit";
    return "t-high";
  }

  function stuntBarColor(val) {
    if (val <= 14) return "var(--ns-emerald)";
    if (val < 20) return "var(--ns-teal)";
    if (val < 30) return "var(--ns-terracotta)";
    return "var(--ns-crimson)";
  }

  function renderTable() {
    const q = state.searchQuery.trim().toLowerCase();
    let rows = state.tableRows.slice();

    if (q) {
      rows = rows.filter(
        (r) =>
          r.province.toLowerCase().includes(q) ||
          r.region.toLowerCase().includes(q) ||
          r.stunting_tier.toLowerCase().includes(q)
      );
    }

    const dir = state.sortDir === "asc" ? 1 : -1;
    const key = state.sortKey;
    rows.sort((a, b) => {
      const av = a[key];
      const bv = b[key];
      if (typeof av === "number" && typeof bv === "number") {
        return (av - bv) * dir;
      }
      return String(av).localeCompare(String(bv), "id") * dir;
    });

    if (!rows.length) {
      el.triageTbody.innerHTML = `
        <tr>
          <td colspan="9" style="text-align:center; padding: 22px; color: var(--ns-ink-muted);">
            Tidak ada provinsi yang cocok dengan kata kunci "${escapeHtml(state.searchQuery)}".
          </td>
        </tr>
      `;
      return;
    }

    el.triageTbody.innerHTML = rows
      .map((r) => {
        const focused = state.province === r.province ? "is-focused" : "";
        const stuntW = Math.min(100, (r.stunting_pct / 42) * 100).toFixed(0);
        const borW = Math.min(100, r.bor_pct).toFixed(0);
        const borCol = r.bor_pct >= 60 && r.bor_pct <= 85 ? "var(--ns-teal)" : "var(--ns-ochre)";

        return `
          <tr class="${focused}" data-province="${escapeHtml(r.province)}" tabindex="0" aria-label="Sorot provinsi ${escapeHtml(r.province)}">
            <td><strong>${escapeHtml(r.province)}</strong></td>
            <td style="color:var(--ns-ink-secondary)">${escapeHtml(r.region)}</td>
            <td class="num">
              <span class="cell-bar">
                <span class="bar-rail" aria-hidden="true"><span style="width:${stuntW}%;background:${stuntBarColor(r.stunting_pct)}"></span></span>
                <span>${r.stunting_pct.toFixed(1)}%</span>
              </span>
            </td>
            <td><span class="tier-mark ${tierClass(r.stunting_tier)}">${escapeHtml(r.stunting_tier)}</span></td>
            <td class="num">
              <span class="cell-bar">
                <span class="bar-rail" aria-hidden="true"><span style="width:${borW}%;background:${borCol}"></span></span>
                <span>${r.bor_pct.toFixed(1)}%</span>
              </span>
            </td>
            <td class="num">${r.doctor_ratio_per_1k.toFixed(2)}</td>
            <td class="num">${r.bed_ratio_per_1k.toFixed(2)}</td>
            <td class="num">${r.life_expectancy_yrs.toFixed(2)}</td>
            <td class="num">${r.hospitals_count}</td>
          </tr>
        `;
      })
      .join("");
  }

  function updateScopeReadout(payload) {
    const yrLabel =
      state.year_start === state.year_end
        ? `${state.year_end}`
        : `${state.year_start}–${state.year_end}`;
    const provCount = payload.table ? payload.table.length : 0;
    const focusPart = state.province !== "ALL" ? ` · ${state.province}` : "";
    el.scopeValue.textContent = `${yrLabel} · ${provCount} Provinsi${focusPart}`;
  }

  async function fetchDashboard() {
    if (activeController) activeController.abort();
    activeController = new AbortController();

    el.errorBanner.hidden = true;
    setUpdating(true);
    syncExportLinks();

    try {
      const geo = await ensureGeoJson();
      const geoFlag = geo ? "&geo_cached=1" : "";
      const themeFlag = `&theme=${encodeURIComponent(state.theme)}`;
      const resp = await fetch(`/api/dashboard?${buildQueryString()}${geoFlag}${themeFlag}`, {
        signal: activeController.signal,
        headers: { Accept: "application/json" },
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const payload = await resp.json();

      if (payload.empty) {
        el.analyticsContent.hidden = true;
        el.emptyState.hidden = false;
        el.scopeValue.textContent = "0 Provinsi";
        renderSpotlight(null);
        hideMapFocusPin();
        return;
      }

      el.emptyState.hidden = true;
      el.analyticsContent.hidden = false;

      state.tableRows = payload.table || [];
      updateScopeReadout(payload);
      renderKpisAndRanking(payload.kpis);
      renderCharts(payload.charts, payload);
      renderTable();
    } catch (err) {
      if (err && err.name === "AbortError") return;
      el.errorMessage.textContent = "Data sementara belum dapat dimuat. Periksa koneksi jaringan lalu klik Coba Lagi.";
      el.errorBanner.hidden = false;
    } finally {
      setUpdating(false);
    }
  }

  function syncMetricSwitcherUI(animateGlide = false) {
    el.metricSwitcher.querySelectorAll(".metric-btn").forEach((btn) => {
      const act = btn.dataset.metric === state.metric;
      btn.classList.toggle("is-active", act);
      btn.setAttribute("aria-pressed", act ? "true" : "false");
    });
    updateMetricPill(animateGlide);
  }

  function syncRegionUI() {
    const isAll = state.regions.length === 0;
    el.regionChips.querySelectorAll(".reg-btn").forEach((btn) => {
      const reg = btn.dataset.region;
      const selected = reg === "ALL" ? isAll : state.regions.includes(reg);
      btn.classList.toggle("is-selected", selected);
      btn.setAttribute("aria-pressed", selected ? "true" : "false");
    });
  }

  function toggleProvinceFocus(prov) {
    state.province = state.province === prov ? "ALL" : prov;
    el.province.value = state.province;
    fetchDashboard();
  }

  function resetAllFilters() {
    state.year_start = 2019;
    state.year_end = 2024;
    state.regions = [];
    state.province = "ALL";
    state.metric = "stunting_pct";
    state.disease_category = "ALL";
    state.searchQuery = "";

    el.yearStart.value = "2019";
    el.yearEnd.value = "2024";
    el.province.value = "ALL";
    el.diseaseCat.value = "ALL";
    el.tableSearch.value = "";
    syncMetricSwitcherUI();
    syncRegionUI();
    if (IS_3D_PREVIEW && window.NusaSehat3D && threeMounted) {
      window.NusaSehat3D.resetView(false);
    }
    fetchDashboard();
  }

  function bindEvents() {
    if (IS_3D_PREVIEW) {
      window.addEventListener("nusasehat3d:ready", () => {
        if (latestDashboardPayload) sync3DMap(latestDashboardPayload);
      });
    }
    if (el.themeToggle) {
      el.themeToggle.addEventListener("click", () => {
        state.theme = state.theme === "light" ? "dark" : "light";
        syncThemeUI();
        fetchDashboard();
      });
    }

    el.kpiGrid.addEventListener("click", (ev) => {
      const card = ev.target.closest(".kpi-capsule[data-metric]");
      if (!card || !card.dataset.metric) return;
      state.metric = card.dataset.metric;
      syncMetricSwitcherUI(true);
      fetchDashboard();
    });

    el.metricSwitcher.addEventListener("click", (ev) => {
      const btn = ev.target.closest(".metric-btn");
      if (!btn) return;
      state.metric = btn.dataset.metric;
      syncMetricSwitcherUI(true);
      fetchDashboard();
    });

    el.yearStart.addEventListener("change", () => {
      state.year_start = parseInt(el.yearStart.value, 10);
      if (state.year_start > state.year_end) {
        state.year_end = state.year_start;
        el.yearEnd.value = String(state.year_end);
      }
      fetchDashboard();
    });

    el.yearEnd.addEventListener("change", () => {
      state.year_end = parseInt(el.yearEnd.value, 10);
      if (state.year_end < state.year_start) {
        state.year_start = state.year_end;
        el.yearStart.value = String(state.year_start);
      }
      fetchDashboard();
    });

    el.province.addEventListener("change", () => {
      state.province = el.province.value;
      fetchDashboard();
    });

    el.diseaseCat.addEventListener("change", () => {
      state.disease_category = el.diseaseCat.value;
      fetchDashboard();
    });

    el.regionChips.addEventListener("click", (ev) => {
      const btn = ev.target.closest(".reg-btn");
      if (!btn) return;
      const reg = btn.dataset.region;
      if (reg === "ALL") {
        state.regions = [];
      } else {
        const idx = state.regions.indexOf(reg);
        if (idx >= 0) state.regions.splice(idx, 1);
        else state.regions.push(reg);
      }
      if (state.province !== "ALL" && state.regions.length > 0 && window.NUSASEHAT_PROVINCE_REGIONS) {
        const provReg = window.NUSASEHAT_PROVINCE_REGIONS[state.province];
        if (provReg && !state.regions.includes(provReg)) {
          state.province = "ALL";
          el.province.value = "ALL";
        }
      }
      syncRegionUI();
      fetchDashboard();
    });

    el.resetBtn.addEventListener("click", resetAllFilters);
    el.emptyResetBtn.addEventListener("click", resetAllFilters);
    el.retryBtn.addEventListener("click", fetchDashboard);
    el.clearSpotlightBtn.addEventListener("click", () => {
      state.province = "ALL";
      el.province.value = "ALL";
      fetchDashboard();
    });

    el.rankingList.addEventListener("click", (ev) => {
      const row = ev.target.closest(".rank-row[data-province]");
      if (!row) return;
      toggleProvinceFocus(row.dataset.province);
    });
    el.rankingList.addEventListener("keydown", (ev) => {
      if (ev.key !== "Enter" && ev.key !== " ") return;
      const row = ev.target.closest(".rank-row[data-province]");
      if (!row) return;
      ev.preventDefault();
      toggleProvinceFocus(row.dataset.province);
    });

    el.tableSearch.addEventListener("input", () => {
      state.searchQuery = el.tableSearch.value;
      renderTable();
    });

    document.querySelectorAll(".sort-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.dataset.sort;
        if (state.sortKey === key) {
          state.sortDir = state.sortDir === "desc" ? "asc" : "desc";
        } else {
          state.sortKey = key;
          state.sortDir = key === "province" || key === "region" ? "asc" : "desc";
        }
        document.querySelectorAll(".sort-btn").forEach((b) => {
          b.classList.remove("is-sorted-asc", "is-sorted-desc");
          const th = b.closest("th");
          if (th) th.setAttribute("aria-sort", "none");
        });
        btn.classList.add(state.sortDir === "asc" ? "is-sorted-asc" : "is-sorted-desc");
        const activeTh = btn.closest("th");
        if (activeTh) activeTh.setAttribute("aria-sort", state.sortDir === "asc" ? "ascending" : "descending");
        renderTable();
      });
    });

    el.triageTbody.addEventListener("click", (ev) => {
      const tr = ev.target.closest("tr[data-province]");
      if (!tr) return;
      toggleProvinceFocus(tr.dataset.province);
    });
    el.triageTbody.addEventListener("keydown", (ev) => {
      if (ev.key !== "Enter" && ev.key !== " ") return;
      const tr = ev.target.closest("tr[data-province]");
      if (!tr) return;
      ev.preventDefault();
      toggleProvinceFocus(tr.dataset.province);
    });

    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && state.province !== "ALL") {
        state.province = "ALL";
        el.province.value = "ALL";
        fetchDashboard();
      }
    });

    const heroStage = el.heroStage;
    const backToMap = document.getElementById("back-to-map");
    if (heroStage && typeof IntersectionObserver !== "undefined") {
      const heroObs = new IntersectionObserver(
        (entries) => {
          const inHero = entries[0] && entries[0].isIntersecting;
          if (backToMap) {
            backToMap.classList.toggle("is-visible", !inHero);
            backToMap.setAttribute("aria-hidden", inHero ? "true" : "false");
            backToMap.tabIndex = inHero ? -1 : 0;
          }
          if (el.spotlightBar) el.spotlightBar.classList.toggle("is-deck-pinned", !inHero);
        },
        { threshold: 0.15 }
      );
      heroObs.observe(heroStage);
    }

    const prefersReduced =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const deckCards = Array.from(document.querySelectorAll("#analytics-deck .glass-card"));
    if (!prefersReduced && deckCards.length && typeof IntersectionObserver !== "undefined") {
      deckCards.forEach((card) => card.classList.add("is-reveal-pending"));
      const revealObs = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.remove("is-reveal-pending");
              entry.target.classList.add("is-revealed");
              revealObs.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.08, rootMargin: "0px 0px -24px 0px" }
      );
      deckCards.forEach((card) => revealObs.observe(card));
    }

    let resizeTimer = null;
    window.addEventListener("resize", () => {
      updateMetricPill();
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => {
        if (typeof window.Plotly === "undefined") return;
        CHART_KEYS.forEach((key) => {
          const node = document.getElementById(`chart-${key}`);
          if (node && node.data && node.offsetParent !== null) {
            window.Plotly.Plots.resize(node);
          }
        });
        if (!IS_3D_PREVIEW) {
          window.requestAnimationFrame(() => renderMapFocusPin(lastFocusCallout));
        }
      }, 140);
    });
  }

  function waitForPlotlyAndBoot() {
    hydrateFromUrl();
    bindEvents();
    updateMetricPill();
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(updateMetricPill);
    }
    if (typeof window.Plotly !== "undefined") {
      fetchDashboard();
      return;
    }
    const timer = setInterval(() => {
      if (typeof window.Plotly !== "undefined") {
        clearInterval(timer);
        fetchDashboard();
      }
    }, 60);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", waitForPlotlyAndBoot);
  } else {
    waitForPlotlyAndBoot();
  }
})();
