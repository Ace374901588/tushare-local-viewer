const state = {
  activeApi: null,
  activeTab: "calendar",
  detail: null,
};

const els = {
  errorBox: document.getElementById("errorBox"),
  overviewBody: document.getElementById("overviewBody"),
  overviewMeta: document.getElementById("overviewMeta"),
  detailPanel: document.getElementById("detailPanel"),
  detailTitle: document.getElementById("detailTitle"),
  calendarTab: document.getElementById("calendarTab"),
  previewTab: document.getElementById("previewTab"),
  refreshBtn: document.getElementById("refreshBtn"),
  detailRefreshBtn: document.getElementById("detailRefreshBtn"),
  backBtn: document.getElementById("backBtn"),
};

const knownStatuses = new Set(["present", "missing", "closed", "inactive", "future"]);

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function clearError() {
  els.errorBox.textContent = "";
  els.errorBox.classList.add("hidden");
}

function showError(message) {
  els.errorBox.textContent = message;
  els.errorBox.classList.remove("hidden");
}

async function fetchJson(url) {
  const response = await fetch(url, { headers: { Accept: "application/json" } });
  let payload = {};

  try {
    payload = await response.json();
  } catch (error) {
    if (response.ok) {
      throw new Error("响应不是有效 JSON");
    }
  }

  if (!response.ok) {
    throw new Error(payload.message || payload.error || `HTTP ${response.status}`);
  }
  return payload;
}

function setBusy(button, busy) {
  button.disabled = busy;
  button.setAttribute("aria-busy", String(busy));
}

function safeStatus(status) {
  return knownStatuses.has(status) ? status : "inactive";
}

function formatBool(value) {
  if (value === true) return "是";
  if (value === false) return "否";
  return "-";
}

function tableState(row) {
  if (row.table_exists === true) return { className: "present", label: "已建表" };
  if (row.table_exists === false) return { className: "missing", label: "未建表" };
  return { className: "inactive", label: "未检查" };
}

function renderStatusLine(days) {
  if (!Array.isArray(days) || days.length === 0) {
    return '<span class="muted">-</span>';
  }

  const dots = days.map((day) => {
    const status = safeStatus(day.status);
    const title = day.date_label || day.trade_date || day.date || status;
    return `<span class="statusDot ${status}" title="${escapeHtml(title)}"></span>`;
  });
  return `<div class="statusLine">${dots.join("")}</div>`;
}

function renderOverview(payload) {
  const rows = Array.isArray(payload.rows) ? payload.rows : [];
  els.overviewMeta.textContent = `${rows.length} 个登记接口`;

  if (rows.length === 0) {
    els.overviewBody.innerHTML = '<tr><td colspan="7">没有找到接口登记。</td></tr>';
    return;
  }

  els.overviewBody.innerHTML = rows.map((row) => {
    const status = tableState(row);
    return `
      <tr>
        <td class="mono">${escapeHtml(row.api_name)}</td>
        <td class="mono">${escapeHtml(row.local_table)}</td>
        <td class="purposeCell">${escapeHtml(row.purpose || row.description || "-")}</td>
        <td><span class="statusPill ${status.className}">${escapeHtml(status.label)}</span></td>
        <td>${renderStatusLine(row.recent_days)}</td>
        <td>${escapeHtml(row.missing_count ?? "-")}</td>
        <td><button type="button" data-api="${escapeHtml(row.api_name)}">Open</button></td>
      </tr>
    `;
  }).join("");

  els.overviewBody.querySelectorAll("button[data-api]").forEach((button) => {
    button.addEventListener("click", () => openDetail(button.dataset.api));
  });
}

async function loadOverview() {
  clearError();
  setBusy(els.refreshBtn, true);
  els.overviewMeta.textContent = "Loading...";
  try {
    renderOverview(await fetchJson("/api/overview"));
  } catch (error) {
    els.overviewMeta.textContent = "加载失败";
    els.overviewBody.innerHTML = '<tr><td colspan="7">Overview unavailable.</td></tr>';
    showError(`Overview failed: ${error.message}`);
  } finally {
    setBusy(els.refreshBtn, false);
  }
}

function setActiveTab(tabName) {
  state.activeTab = tabName;
  document.querySelectorAll(".tabs button").forEach((button) => {
    const isActive = button.dataset.tab === tabName;
    button.classList.toggle("active", isActive);
    button.setAttribute("aria-selected", String(isActive));
  });
  els.calendarTab.classList.toggle("hidden", tabName !== "calendar");
  els.previewTab.classList.toggle("hidden", tabName !== "preview");
}

function renderDetail(detail) {
  els.detailTitle.textContent = detail.api_name || state.activeApi;
  els.calendarTab.innerHTML = `
    <div class="detailGrid">
      <div class="detailItem">
        <span>本地表</span>
        <strong class="mono">${escapeHtml(detail.local_table || "-")}</strong>
      </div>
      <div class="detailItem">
        <span>Date field</span>
        <strong class="mono">${escapeHtml(detail.date_field || "-")}</strong>
      </div>
      <div class="detailItem">
        <span>Coverage enabled</span>
        <strong>${escapeHtml(formatBool(detail.coverage_enabled))}</strong>
      </div>
      <div class="detailItem">
        <span>Calendar gap check</span>
        <strong>${escapeHtml(formatBool(detail.calendar_gap_check))}</strong>
      </div>
    </div>
    <p><strong>Purpose:</strong> ${escapeHtml(detail.purpose || "-")}</p>
  `;
}

function renderPreviewTable(preview) {
  const columns = Array.isArray(preview.columns) ? preview.columns : [];
  const rows = Array.isArray(preview.rows) ? preview.rows : [];

  if (columns.length === 0) {
    els.previewTab.innerHTML = '<p class="muted">没有可预览字段。</p>';
    return;
  }

  const head = columns.map((column) => `<th>${escapeHtml(column)}</th>`).join("");
  const body = rows.map((row) => {
    const cells = columns.map((column) => `<td>${escapeHtml(row[column])}</td>`).join("");
    return `<tr>${cells}</tr>`;
  }).join("");

  els.previewTab.innerHTML = `
    <div class="tableWrap">
      <table>
        <thead><tr>${head}</tr></thead>
        <tbody>${body || `<tr><td colspan="${columns.length}">没有返回数据。</td></tr>`}</tbody>
      </table>
    </div>
  `;
}

async function loadPreview() {
  if (!state.activeApi) return;

  els.previewTab.innerHTML = '<p class="muted">Loading preview...</p>';
  try {
    const preview = await fetchJson(`/api/preview?api=${encodeURIComponent(state.activeApi)}&page_size=50`);
    renderPreviewTable(preview);
  } catch (error) {
    els.previewTab.innerHTML = `<div class="previewError">Preview failed: ${escapeHtml(error.message)}</div>`;
  }
}

async function loadDetail() {
  if (!state.activeApi) return;

  clearError();
  setBusy(els.detailRefreshBtn, true);
  els.calendarTab.innerHTML = '<p class="muted">Loading detail...</p>';
  try {
    state.detail = await fetchJson(`/api/detail?api=${encodeURIComponent(state.activeApi)}`);
    renderDetail(state.detail);
    await loadPreview();
  } catch (error) {
    els.calendarTab.innerHTML = "";
    showError(`Detail failed: ${error.message}`);
  } finally {
    setBusy(els.detailRefreshBtn, false);
  }
}

async function openDetail(apiName) {
  state.activeApi = apiName;
  state.detail = null;
  setActiveTab("calendar");
  els.detailTitle.textContent = apiName;
  els.detailPanel.classList.remove("hidden");
  await loadDetail();
}

els.refreshBtn.addEventListener("click", loadOverview);
els.detailRefreshBtn.addEventListener("click", loadDetail);
els.backBtn.addEventListener("click", () => {
  clearError();
  state.activeApi = null;
  state.detail = null;
  els.detailPanel.classList.add("hidden");
});

document.querySelectorAll(".tabs button").forEach((button) => {
  button.addEventListener("click", () => setActiveTab(button.dataset.tab));
});

loadOverview();
