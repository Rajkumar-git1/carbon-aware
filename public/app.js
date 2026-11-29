const pages = [
  ["overview", "Overview", "◈"],
  ["data", "Data explorer", "▤"],
  ["analytics", "Big data analytics", "⌁"],
  ["prediction", "Carbon prediction", "⌕"],
  ["scheduler", "Workload scheduler", "◷"],
  ["energy", "Energy analytics", "ϟ"],
  ["emissions", "Emission comparison", "↘"],
  ["reports", "Reports & exports", "⇩"],
  ["about", "System overview", "ⓘ"],
];

const pageTitles = {
  overview: "Operations overview",
  data: "Workload data explorer",
  analytics: "Big data analytics",
  prediction: "Carbon prediction",
  scheduler: "Workload scheduler",
  energy: "Energy analytics",
  emissions: "Emission comparison",
  reports: "Reports and exports",
  about: "System overview",
};

let dashboard = null;
let currentPage = "overview";

const escapeHtml = (value) => String(value ?? "—")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;")
  .replaceAll("'", "&#39;");

const numeric = (value) => Number.isFinite(Number(value)) ? Number(value) : 0;
const number = (value, digits = 1) => numeric(value).toLocaleString(undefined, {
  maximumFractionDigits: digits,
  minimumFractionDigits: digits,
});
const shortDate = (value) => {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString();
};

function metricCard(label, value, note = "", tone = "") {
  return `<article class="metric-card">
    <div class="metric-label">${escapeHtml(label)}</div>
    <div class="metric-value ${tone}">${escapeHtml(value)}</div>
    ${note ? `<div class="metric-note">${escapeHtml(note)}</div>` : ""}
  </article>`;
}

function panel(title, subtitle, content, tag = "") {
  return `<section class="panel">
    <div class="panel-heading">
      <div><h2>${escapeHtml(title)}</h2>${subtitle ? `<p class="panel-subtitle">${escapeHtml(subtitle)}</p>` : ""}</div>
      ${tag ? `<span class="panel-tag">${escapeHtml(tag)}</span>` : ""}
    </div>
    ${content}
  </section>`;
}

function lineChart(data, series, options = {}) {
  if (!data?.length) return '<div class="chart-empty">No time-series data available</div>';
  const width = 800;
  const height = 250;
  const pad = { left: 62, right: 18, top: 16, bottom: 36 };
  const values = data.flatMap((row) => series.map((item) => numeric(row[item.key])));
  const min = options.min ?? Math.min(...values);
  const max = options.max ?? Math.max(...values);
  const range = max - min || 1;
  const innerWidth = width - pad.left - pad.right;
  const innerHeight = height - pad.top - pad.bottom;
  const colors = ["#42d6b0", "#69aef2", "#f0b660"];
  const yPos = (value) => pad.top + innerHeight - ((numeric(value) - min) / range) * innerHeight;
  const xPos = (index) => pad.left + (data.length < 2 ? innerWidth / 2 : index * innerWidth / (data.length - 1));
  let grid = "";

  for (let tick = 0; tick <= 4; tick += 1) {
    const value = min + (range * tick) / 4;
    const y = yPos(value);
    grid += `<line class="grid-line" x1="${pad.left}" y1="${y}" x2="${width - pad.right}" y2="${y}"></line>
      <text class="axis-label" x="${pad.left - 10}" y="${y + 3}" text-anchor="end">${escapeHtml(number(value, 0))}</text>`;
  }

  const paths = series.map((item, index) => {
    const points = data.map((row, pointIndex) => `${xPos(pointIndex)},${yPos(row[item.key])}`).join(" ");
    return `<polyline class="series-line" stroke="${colors[index % colors.length]}" points="${points}"></polyline>`;
  }).join("");
  const labelIndices = [...new Set([0, Math.floor((data.length - 1) / 2), data.length - 1])];
  const xLabels = labelIndices.map((index) => {
    const label = String(data[index]?.[options.xKey] ?? "").slice(5, 16);
    return `<text class="axis-label" x="${xPos(index)}" y="${height - 8}" text-anchor="middle">${escapeHtml(label)}</text>`;
  }).join("");
  const legend = series.map((item, index) =>
    `<span><i style="background:${colors[index % colors.length]}"></i>${escapeHtml(item.label)}</span>`
  ).join("");

  return `<div class="chart">
    <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHtml(options.alt || "Time-series chart")}">
      ${grid}${paths}${xLabels}
    </svg>
    <div class="legend">${legend}</div>
  </div>`;
}

function barChart(data, key, labelKey, suffix = "", color = "#42d6b0") {
  if (!data?.length) return '<div class="chart-empty">No category data available</div>';
  const max = Math.max(...data.map((row) => numeric(row[key])), 1);
  return `<div class="bar-list">${data.map((row) => {
    const value = numeric(row[key]);
    const width = Math.max(1, (value / max) * 100);
    return `<div class="bar-row">
      <div class="bar-info"><span>${escapeHtml(row[labelKey])}</span><span>${escapeHtml(number(value, 1))}${escapeHtml(suffix)}</span></div>
      <div class="bar-track"><div class="bar-fill" style="width:${width}%;background:linear-gradient(90deg,${color},#69aef2)"></div></div>
    </div>`;
  }).join("")}</div>`;
}

function renderTable(rows, columns, emptyMessage = "No records match these filters.") {
  if (!rows.length) return `<div class="empty-state">${escapeHtml(emptyMessage)}</div>`;
  const header = columns.map((column) => `<th scope="col">${escapeHtml(column.label)}</th>`).join("");
  const body = rows.map((row) => `<tr>${columns.map((column) => {
    const raw = row[column.key];
    if (column.key === "schedule_status") {
      const state = raw === "Scheduled" ? "status-pill" : "status-pill pending";
      return `<td><span class="${state}">${escapeHtml(raw)}</span></td>`;
    }
    const value = column.format ? column.format(raw) : raw;
    return `<td class="${column.mono ? "mono" : ""}">${escapeHtml(value)}</td>`;
  }).join("")}</tr>`).join("");
  return `<div class="table-wrap"><table><thead><tr>${header}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function renderOverview() {
  const summary = dashboard.summary;
  const energyMwh = numeric(summary.total_energy_kwh) / 1000;
  const cards = [
    metricCard("Workloads", number(summary.total_workloads, 0), "Generated job records"),
    metricCard("Scheduled", number(summary.scheduled_workloads, 0), "Feasible placements"),
    metricCard("Unscheduled", number(summary.unscheduled_workloads, 0), "Deadline / capacity constraints", "warn"),
    metricCard("Emission reduction", `${number(summary.emission_reduction_pct, 2)}%`, "Like-for-like comparison", "good"),
  ].join("");
  const carbonChart = lineChart(dashboard.hourly, [
    { key: "carbon_intensity", label: "Hourly carbon intensity" },
  ], {
    xKey: "submission_hour",
    alt: "Hourly mean grid carbon intensity in grams of carbon dioxide equivalent per kilowatt-hour",
  });
  const emissionData = [
    { type: "Baseline", amount: numeric(summary.baseline_emissions_kgco2e) / 1000 },
    { type: "Carbon-aware", amount: numeric(summary.optimized_emissions_kgco2e) / 1000 },
  ];
  const models = [
    metricCard("Energy use", `${number(energyMwh, 1)} MWh`, "Estimated workload energy"),
    metricCard("Baseline emissions", `${number(emissionData[0].amount, 2)} tCO₂e`, "Common scheduled workload set"),
    metricCard("Optimized emissions", `${number(emissionData[1].amount, 2)} tCO₂e`, "Carbon-aware schedule"),
    metricCard("Prediction R²", number(summary.r2, 3), "Chronological holdout score"),
  ].join("");

  return `<div class="metric-grid">${cards}</div>
    <div class="content-grid wide-left">
      ${panel("Grid carbon signal", "Hourly intensity associated with submitted workloads", carbonChart, "TIME SERIES")}
      ${panel("Schedule emissions", "Baseline versus carbon-aware plan · tCO₂e", barChart(emissionData, "amount", "type", " tCO₂e"), "COMPARISON")}
    </div>
    <div class="metric-grid">${models}</div>
    ${panel("Energy by workload class", "Estimated kWh from power × execution duration", barChart(dashboard.energy_by_type, "energy_kwh", "workload_type", " kWh"), "ENERGY PROFILE")}
    <div class="notice">${escapeHtml(dashboard.data_notice)} The optimizer respects workload priority, deadlines, and hourly capacity.</div>`;
}

function renderDataExplorer() {
  const types = [...new Set(dashboard.workloads.map((row) => row.workload_type).filter(Boolean))].sort();
  const typeOptions = ['<option value="">All workload types</option>', ...types.map((type) =>
    `<option value="${escapeHtml(type)}">${escapeHtml(type)}</option>`
  )].join("");
  return `<section class="panel">
    <div class="panel-heading"><div><h2>Processed workload records</h2><p class="panel-subtitle">Filter the engineered dataset. Display is capped at 500 rows.</p></div><span class="panel-tag">DATASET</span></div>
    <div class="data-controls">
      <div class="field"><label for="workload-search">Search workload ID</label><input id="workload-search" type="search" placeholder="WL-000123"></div>
      <div class="field"><label for="workload-type">Workload type</label><select id="workload-type">${typeOptions}</select></div>
      <div class="field"><label for="workload-priority">Priority</label><select id="workload-priority"><option value="">All priorities</option>${[1, 2, 3, 4, 5].map((p) => `<option>${p}</option>`).join("")}</select></div>
    </div>
    <div id="workload-table"></div><div class="table-meta" id="workload-meta"></div>
  </section>`;
}

function bindDataExplorer() {
  const search = document.getElementById("workload-search");
  const type = document.getElementById("workload-type");
  const priority = document.getElementById("workload-priority");
  const table = document.getElementById("workload-table");
  const meta = document.getElementById("workload-meta");
  const columns = [
    { key: "workload_id", label: "Workload ID", mono: true },
    { key: "workload_type", label: "Class" },
    { key: "power_kw", label: "Power kW", format: (v) => number(v, 2) },
    { key: "execution_duration_hours", label: "Duration h", format: (v) => number(v, 2) },
    { key: "submission_time", label: "Submitted", format: shortDate },
    { key: "deadline", label: "Deadline", format: shortDate },
    { key: "priority", label: "Priority" },
    { key: "carbon_intensity", label: "gCO₂e/kWh", format: (v) => number(v, 1) },
    { key: "energy_kwh", label: "Energy kWh", format: (v) => number(v, 2) },
  ];
  const update = () => {
    const query = search.value.trim().toLowerCase();
    const rows = dashboard.workloads.filter((row) =>
      (!query || row.workload_id.toLowerCase().includes(query))
      && (!type.value || row.workload_type === type.value)
      && (!priority.value || String(row.priority) === priority.value)
    );
    table.innerHTML = renderTable(rows.slice(0, 500), columns);
    meta.textContent = `Showing ${Math.min(rows.length, 500).toLocaleString()} of ${rows.length.toLocaleString()} matching records · ${dashboard.workloads.length.toLocaleString()} total`;
  };
  [search, type, priority].forEach((element) => element.addEventListener("input", update));
  [type, priority].forEach((element) => element.addEventListener("change", update));
  update();
}

function renderAnalytics() {
  const rows = dashboard.hourly;
  const summary = dashboard.summary;
  const cards = [
    metricCard("Hourly buckets", number(rows.length, 0), "Aggregated from workload submissions"),
    metricCard("Mean carbon intensity", `${number(summary.average_carbon_intensity, 1)} gCO₂e/kWh`, "Synthetic grid signal"),
    metricCard("Renewable share", `${number(summary.average_renewable_pct, 1)}%`, "Mean hourly share"),
    metricCard("Total energy", `${number(numeric(summary.total_energy_kwh) / 1000, 1)} MWh`, "Estimated compute energy"),
  ].join("");
  const carbon = lineChart(rows, [
    { key: "carbon_intensity", label: "Carbon intensity" },
  ], { xKey: "submission_hour", alt: "Hourly mean carbon intensity" });
  const renewables = lineChart(rows, [
    { key: "renewable_energy_pct", label: "Renewable share" },
  ], { xKey: "submission_hour", min: 0, max: 100, alt: "Hourly mean renewable energy share percentage" });
  return `<div class="metric-grid">${cards}</div><div class="content-grid">
    ${panel("Hourly carbon intensity", "gCO₂e per kWh", carbon, "AGGREGATION")}
    ${panel("Renewable energy signal", "Estimated renewable share by hour", renewables, "AGGREGATION")}
  </div>${panel("Hourly aggregates", "Spark-compatible grouped analytics over the processed dataset", renderTable(rows.slice(0, 400), [
    { key: "submission_hour", label: "Hour", format: shortDate },
    { key: "workload_count", label: "Workloads" },
    { key: "carbon_intensity", label: "Carbon gCO₂e/kWh", format: (v) => number(v, 1) },
    { key: "renewable_energy_pct", label: "Renewables %", format: (v) => number(v, 1) },
    { key: "energy_kwh", label: "Energy kWh", format: (v) => number(v, 1) },
  ]), "DATA GRID")}`;
}

function renderPrediction() {
  const summary = dashboard.summary;
  const cards = [
    metricCard("Mean absolute error", `${number(summary.mae, 2)} gCO₂e/kWh`, "Lower is better"),
    metricCard("Root mean square error", `${number(summary.rmse, 2)} gCO₂e/kWh`, "Penalizes larger errors"),
    metricCard("R² score", number(summary.r2, 3), "Chronological holdout"),
    metricCard("Holdout rows", number(summary.test_records, 0), "Last 20% of ordered records"),
  ].join("");
  const actual = lineChart(dashboard.predictions, [
    { key: "actual", label: "Actual" },
    { key: "predicted", label: "Predicted" },
  ], { xKey: "submission_hour", alt: "Actual and predicted hourly carbon-intensity values" });
  const residuals = dashboard.predictions.map((row) => ({
    submission_hour: row.submission_hour,
    residual: numeric(row.actual) - numeric(row.predicted),
  }));
  const residualChart = lineChart(residuals, [
    { key: "residual", label: "Prediction residual" },
  ], { xKey: "submission_hour", alt: "Prediction residuals in grams of carbon dioxide equivalent per kilowatt-hour" });
  return `<div class="metric-grid">${cards}</div><div class="content-grid">
    ${panel("Observed vs predicted", "Carbon-intensity model · chronological holdout", actual, "MODEL VALIDATION")}
    ${panel("Residual signal", "Actual minus predicted · gCO₂e/kWh", residualChart, "ERROR ANALYSIS")}
  </div><div class="notice">The prediction target is generated synthetic data. Validation is time ordered to reduce temporal leakage; it is not evidence of real-grid forecast performance.</div>`;
}

function renderScheduler() {
  const schedule = dashboard.schedule;
  const scheduled = schedule.filter((row) => row.schedule_status === "Scheduled");
  const summary = dashboard.summary;
  const cards = [
    metricCard("Scheduled", number(summary.scheduled_workloads, 0), "Feasible placements"),
    metricCard("Unscheduled", number(summary.unscheduled_workloads, 0), "No feasible slot found", "warn"),
    metricCard("Hourly power ceiling", `${number(dashboard.capacity_kw, 0)} kW`, "Aggregate scheduled power"),
    metricCard("Schedule emissions saved", `${number(summary.emission_reduction_pct, 2)}%`, "Common workload cohort", "good"),
  ].join("");
  return `<div class="metric-grid">${cards}</div>
    <section class="panel">
      <div class="panel-heading"><div><h2>Workload placement explorer</h2><p class="panel-subtitle">Search records and compare optimized start against deadline.</p></div><span class="panel-tag">DISPATCH</span></div>
      <div class="data-controls">
        <div class="field"><label for="schedule-search">Search workload ID</label><input id="schedule-search" type="search" placeholder="WL-000123"></div>
        <div class="field"><label for="schedule-status">Status</label><select id="schedule-status"><option value="">All states</option><option>Scheduled</option><option>Unscheduled</option></select></div>
        <div class="field"><label for="schedule-priority">Priority</label><select id="schedule-priority"><option value="">All priorities</option>${[1, 2, 3, 4, 5].map((p) => `<option>${p}</option>`).join("")}</select></div>
      </div>
      <div id="schedule-table"></div><div class="table-meta" id="schedule-meta"></div>
    </section>
    ${panel("First scheduled jobs", "Visual window · first 30 optimized placements", renderTimeline(scheduled.slice(0, 30)), "SCHEDULE TIMELINE")}`;
}

function renderTimeline(rows) {
  if (!rows.length) return '<div class="empty-state">No scheduled jobs to display.</div>';
  const times = rows.flatMap((row) => [
    new Date(row.scheduled_start_optimized).getTime(),
    new Date(row.scheduled_end).getTime(),
  ]).filter(Number.isFinite);
  if (!times.length) return '<div class="empty-state">Schedule timestamps are unavailable.</div>';
  const min = Math.min(...times);
  const max = Math.max(...times);
  const span = max - min || 1;
  return `<div class="timeline-list">${rows.map((row) => {
    const start = new Date(row.scheduled_start_optimized).getTime();
    const end = new Date(row.scheduled_end).getTime();
    const left = Math.max(0, ((start - min) / span) * 100);
    const width = Math.max(1, ((end - start) / span) * 100);
    return `<div class="timeline-row">
      <span class="timeline-name">${escapeHtml(row.workload_id)}</span>
      <div class="timeline-track" title="${escapeHtml(shortDate(row.scheduled_start_optimized))}">
        <span class="timeline-bar" style="left:${left}%;width:${width}%"></span>
      </div>
      <span class="timeline-meta">P${escapeHtml(row.priority)}</span>
    </div>`;
  }).join("")}</div>`;
}

function bindScheduler() {
  const search = document.getElementById("schedule-search");
  const status = document.getElementById("schedule-status");
  const priority = document.getElementById("schedule-priority");
  const table = document.getElementById("schedule-table");
  const meta = document.getElementById("schedule-meta");
  const columns = [
    { key: "workload_id", label: "Workload ID", mono: true },
    { key: "schedule_status", label: "Status" },
    { key: "priority", label: "Priority" },
    { key: "power_kw", label: "Power kW", format: (v) => number(v, 2) },
    { key: "scheduled_start_optimized", label: "Optimized start", format: shortDate },
    { key: "deadline", label: "Deadline", format: shortDate },
    { key: "carbon_intensity", label: "gCO₂e/kWh", format: (v) => number(v, 1) },
    { key: "emissions_kgco2e_optimized", label: "Optimized kgCO₂e", format: (v) => number(v, 2) },
  ];
  const update = () => {
    const query = search.value.trim().toLowerCase();
    const rows = dashboard.schedule.filter((row) =>
      (!query || row.workload_id.toLowerCase().includes(query))
      && (!status.value || row.schedule_status === status.value)
      && (!priority.value || String(row.priority) === priority.value)
    );
    table.innerHTML = renderTable(rows.slice(0, 500), columns);
    meta.textContent = `Showing ${Math.min(rows.length, 500).toLocaleString()} of ${rows.length.toLocaleString()} matching records · ${dashboard.schedule.length.toLocaleString()} total`;
  };
  [search, status, priority].forEach((element) => {
    element.addEventListener("input", update);
    element.addEventListener("change", update);
  });
  update();
}

function renderEnergy() {
  const summary = dashboard.summary;
  const cards = [
    metricCard("Total energy", `${number(numeric(summary.total_energy_kwh) / 1000, 1)} MWh`, "Estimated workload energy"),
    metricCard("Estimated emissions", `${number(numeric(summary.total_emissions_kgco2e) / 1000, 2)} tCO₂e`, "Synthetic carbon intensity"),
    metricCard("Mean carbon intensity", `${number(summary.average_carbon_intensity, 1)} gCO₂e/kWh`, "Workload-weighted data"),
  ].join("");
  return `<div class="metric-grid three">${cards}</div><div class="content-grid">
    ${panel("Energy by workload class", "kWh · power × execution time", barChart(dashboard.energy_by_type, "energy_kwh", "workload_type", " kWh"), "ENERGY")}
    ${panel("Emissions by workload class", "kgCO₂e · estimated", barChart(dashboard.energy_by_type, "emissions_kgco2e", "workload_type", " kgCO₂e", "#69aef2"), "EMISSIONS")}
  </div>${panel("Workload class rollup", "Counts and energy/emission totals", renderTable(dashboard.energy_by_type, [
    { key: "workload_type", label: "Workload class" },
    { key: "workload_count", label: "Records" },
    { key: "energy_kwh", label: "Energy kWh", format: (v) => number(v, 2) },
    { key: "emissions_kgco2e", label: "Emissions kgCO₂e", format: (v) => number(v, 2) },
  ]), "AGGREGATE")}`;
}

function renderEmissions() {
  const summary = dashboard.summary;
  const baseline = numeric(summary.baseline_emissions_kgco2e) / 1000;
  const optimized = numeric(summary.optimized_emissions_kgco2e) / 1000;
  const saved = numeric(summary.emission_reduction_kgco2e) / 1000;
  const cards = [
    metricCard("Baseline", `${number(baseline, 2)} tCO₂e`, "Commonly scheduled workload set"),
    metricCard("Carbon-aware", `${number(optimized, 2)} tCO₂e`, "Lower-carbon feasible slots"),
    metricCard("Estimated reduction", `${number(summary.emission_reduction_pct, 2)}%`, `${number(saved, 2)} tCO₂e saved`, "good"),
  ].join("");
  const chart = barChart([
    { type: "Baseline", value: baseline },
    { type: "Carbon-aware", value: optimized },
  ], "value", "type", " tCO₂e");
  return `<div class="metric-grid three">${cards}</div>
    ${panel("Like-for-like emission comparison", "Only workloads scheduled by both plans are included", chart, "SCHEDULE EVALUATION")}
    <div class="notice">Both schedules are compared on the same successful workload cohort. Emissions are estimates based on synthetic carbon-intensity data, not verified or live measurements.</div>`;
}

function renderReports() {
  const reports = [
    ["Analytics summary", "analytics_report.csv", "Pipeline metrics and schedule comparison"],
    ["Processed workloads", "processed_data.csv", "Cleaned records and engineered features"],
    ["Schedule results", "scheduled_workloads.csv", "Placement status, deadlines, and emissions"],
    ["Carbon predictions", "carbon_predictions.csv", "Chronological holdout predictions"],
    ["Raw workloads", "workloads.csv", "Generated synthetic workload input"],
    ["Carbon signal", "carbon_intensity.csv", "Generated synthetic hourly grid signal"],
  ];
  const cards = reports.map(([title, filename, description]) =>
    `<div class="report-card"><div><strong>${escapeHtml(title)}</strong><span>${escapeHtml(description)}</span></div><a class="download-link" href="./data/${encodeURIComponent(filename)}" download>Download CSV</a></div>`
  ).join("");
  return `<section class="panel"><div class="panel-heading"><div><h2>Generated artifacts</h2><p class="panel-subtitle">Static build output created by the Python pipeline.</p></div><span class="panel-tag">EXPORT</span></div><div class="report-list">${cards}</div></section>`;
}

function renderAbout() {
  return `<div class="content-grid">
    ${panel("Processing pipeline", "Builds outputs locally; Vercel serves the static dashboard", `<ol class="technical-list">
      <li>Generate synthetic workload and grid-carbon datasets</li>
      <li>Validate and engineer data features</li>
      <li>Aggregate energy and emissions analytics</li>
      <li>Train a time-ordered Random Forest holdout model</li>
      <li>Schedule jobs against deadlines and hourly capacity</li>
      <li>Export JSON and CSV reports for the static web UI</li>
    </ol>`)}
    ${panel("Technical profile", "Runtime and model metadata", `<dl class="spec-list">
      <div><dt>Analytics mode</dt><dd>${escapeHtml(dashboard.summary.spark_status)}</dd></div>
      <div><dt>Prediction model</dt><dd>Random Forest Regressor</dd></div>
      <div><dt>Validation</dt><dd>Chronological 80/20 split</dd></div>
      <div><dt>Capacity ceiling</dt><dd>${escapeHtml(number(dashboard.capacity_kw, 0))} kW / hour</dd></div>
      <div><dt>Generated at</dt><dd>${escapeHtml(shortDate(dashboard.generated_at))}</dd></div>
    </dl>`)}
  </div><div class="notice">${escapeHtml(dashboard.data_notice)} Model predictions and emission estimates are demonstration outputs and should not be treated as operational grid forecasts.</div>`;
}

function renderPage() {
  document.getElementById("page-title").textContent = pageTitles[currentPage];
  document.getElementById("current-section").textContent = pageTitles[currentPage].toUpperCase();
  const renderers = {
    overview: renderOverview,
    data: renderDataExplorer,
    analytics: renderAnalytics,
    prediction: renderPrediction,
    scheduler: renderScheduler,
    energy: renderEnergy,
    emissions: renderEmissions,
    reports: renderReports,
    about: renderAbout,
  };
  document.getElementById("app-content").innerHTML = renderers[currentPage]();
  if (currentPage === "data") bindDataExplorer();
  if (currentPage === "scheduler") bindScheduler();
  document.querySelectorAll(".nav-button").forEach((button) => {
    const active = button.dataset.page === currentPage;
    button.classList.toggle("active", active);
    button.setAttribute("aria-current", active ? "page" : "false");
  });
}

function start() {
  const navigation = document.getElementById("navigation");
  navigation.innerHTML = pages.map(([id, label, icon]) =>
    `<button class="nav-button${id === currentPage ? " active" : ""}" type="button" data-page="${id}" aria-current="${id === currentPage ? "page" : "false"}"><span class="nav-icon" aria-hidden="true">${icon}</span><span>${escapeHtml(label)}</span></button>`
  ).join("");
  navigation.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-page]");
    if (!button) return;
    currentPage = button.dataset.page;
    renderPage();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  fetch("./data/dashboard.json", { cache: "no-store" })
    .then((response) => {
      if (!response.ok) throw new Error(`Analytics data returned HTTP ${response.status}`);
      return response.json();
    })
    .then((data) => {
      dashboard = data;
      document.getElementById("project-name").textContent = dashboard.title;
      document.getElementById("run-time").textContent = shortDate(dashboard.generated_at);
      document.getElementById("data-notice").textContent = dashboard.data_notice;
      document.getElementById("mode-label").textContent = "STATIC ANALYTICS";
      document.getElementById("record-count").textContent = `${dashboard.workloads.length.toLocaleString()} workload records`;
      renderPage();
    })
    .catch((error) => {
      document.getElementById("app-content").innerHTML = `<div class="notice">Dashboard data is not available. Run <code>python main.py</code> to generate it, then refresh. Details: ${escapeHtml(error.message)}</div>`;
    });
}

start();
