const REFRESH_INTERVAL_MS = 15_000;
const HISTORY_LIMIT = 24;
const readings = [];
let refreshInProgress = false;
let toastTimer;

const $ = (id) => document.getElementById(id);
const formatBytes = (bytes) => {
  if (!Number.isFinite(bytes)) return "—";
  if (bytes < 1024) return `${bytes} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let value = bytes;
  let unitIndex = -1;
  do {
    value /= 1024;
    unitIndex += 1;
  } while (value >= 1024 && unitIndex < units.length - 1);
  return `${value.toFixed(value >= 100 ? 0 : 1)} ${units[unitIndex]}`;
};

const formatCapacity = (value) => `${Number(value || 0).toFixed(1)} GB`;

function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("visible"), 4500);
}

function setMetric(name, value, stateId) {
  const roundedValue = Math.round(Number(value) || 0);
  const valueElement = $(`${name}-value`);
  const progress = $(`${name}-progress`);
  const state = $(stateId);
  valueElement.textContent = roundedValue;
  progress.style.width = `${Math.max(0, Math.min(100, Number(value) || 0))}%`;
  progress.classList.remove("warning", "critical");
  state.classList.remove("warning", "critical");
  if (roundedValue >= 90) {
    progress.classList.add("critical");
    state.classList.add("critical");
    state.textContent = "Crítico";
  } else if (roundedValue >= 75) {
    progress.classList.add("warning");
    state.classList.add("warning");
    state.textContent = "Atenção";
  } else {
    state.textContent = "Normal";
  }
}

function updateChart(metrics) {
  readings.push({
    cpu: Number(metrics.cpu_percent) || 0,
    memory: Number(metrics.memory_percent) || 0,
    disk: Number(metrics.disk_percent) || 0,
    time: new Date(),
  });
  if (readings.length > HISTORY_LIMIT) readings.shift();
  $("chart-empty").classList.toggle("hidden", readings.length > 1);
  $("chart-start-time").textContent = readings[0].time.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });

  const plot = (key) => {
    if (readings.length === 1) return `M 0 ${190 - readings[0][key] * 1.8} L 700 ${190 - readings[0][key] * 1.8}`;
    return readings.map((reading, index) => {
      const x = (index / (readings.length - 1)) * 700;
      const y = 190 - Math.max(0, Math.min(100, reading[key])) * 1.8;
      return `${index === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`;
    }).join(" ");
  };
  const area = (key) => `${plot(key)} L 700 190 L 0 190 Z`;

  $("cpu-line").setAttribute("d", plot("cpu"));
  $("memory-line").setAttribute("d", plot("memory"));
  $("disk-line").setAttribute("d", plot("disk"));
  $("cpu-area").setAttribute("d", area("cpu"));
  $("memory-area").setAttribute("d", area("memory"));

  for (const [key, pointId] of [["cpu", "cpu-point"], ["memory", "memory-point"], ["disk", "disk-point"]]) {
    const point = $(pointId);
    point.setAttribute("cx", 700);
    point.setAttribute("cy", 190 - Math.max(0, Math.min(100, readings.at(-1)[key])) * 1.8);
  }
}

function renderAlerts(alerts) {
  $("nav-alert-count").textContent = alerts.length;
  $("nav-alert-count").classList.toggle("visible", alerts.length > 0);
  $("alert-total").textContent = `${alerts.length} ${alerts.length === 1 ? "alerta" : "alertas"}`;
  $("alert-total").classList.toggle("has-alerts", alerts.length > 0);

  if (!alerts.length) {
    $("alerts-content").innerHTML = `
      <div class="empty-state"><span class="empty-state-icon">✓</span><div><strong>Nenhum alerta ativo</strong><p>Quando uma métrica ultrapassar o limite, o alerta aparecerá aqui.</p></div></div>`;
    return;
  }
  $("alerts-content").innerHTML = `<div class="alert-list">${alerts.map((alert) => {
    const severity = alert.severity === "CRITICAL" ? "critical" : "warning";
    const label = severity === "critical" ? "CRÍTICO" : "ALTO";
    return `<article class="alert-row ${severity === "warning" ? "warning" : ""}">
      <span class="alert-severity-icon" aria-hidden="true">!</span>
      <div class="alert-copy"><strong>${escapeHtml(alert.message)}</strong><span>${escapeHtml(alert.metric)} · Limite ${alert.threshold}%</span></div>
      <span class="alert-value">${Number(alert.value).toFixed(1)}%</span>
      <span class="alert-level">${label}</span>
    </article>`;
  }).join("")}</div>`;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

function renderOverview(data) {
  const metrics = data.metrics;
  setMetric("cpu", metrics.cpu_percent, "cpu-state");
  setMetric("memory", metrics.memory_percent, "memory-state");
  setMetric("disk", metrics.disk_percent, "disk-state");
  $("memory-detail").textContent = `${formatCapacity(metrics.memory_total_gb - metrics.memory_available_gb)} de ${formatCapacity(metrics.memory_total_gb)}`;
  $("disk-detail").textContent = `${formatCapacity(metrics.disk_total_gb - metrics.disk_free_gb)} de ${formatCapacity(metrics.disk_total_gb)}`;
  $("network-sent").textContent = formatBytes(metrics.network_bytes_sent);
  $("network-received").textContent = formatBytes(metrics.network_bytes_received);

  $("hostname").textContent = metrics.hostname || "Host desconhecido";
  $("operating-system").textContent = metrics.operating_system || "Sistema não identificado";
  $("detail-os").textContent = `${metrics.operating_system || "—"} ${metrics.operating_system_version || ""}`.trim();
  $("detail-memory").textContent = formatCapacity(metrics.memory_total_gb);
  $("detail-disk").textContent = formatCapacity(metrics.disk_free_gb);
  $("detail-host").textContent = metrics.hostname || "—";
  $("last-updated").textContent = new Date(metrics.timestamp || Date.now()).toLocaleTimeString("pt-BR");

  const critical = data.status !== "HEALTHY";
  const warning = !critical && [metrics.cpu_percent, metrics.memory_percent, metrics.disk_percent]
    .some((value) => Number(value) >= 75);
  const statusOrb = $("sidebar-status-orb");
  const healthSummary = $("health-summary");
  statusOrb.classList.toggle("error", critical);
  statusOrb.classList.toggle("warning", warning);
  $("sidebar-status-title").textContent = critical ? "Atenção necessária" : warning ? "Uso elevado" : "Sistema saudável";
  $("sidebar-status-subtitle").textContent = `${data.total_alerts} ${data.total_alerts === 1 ? "alerta ativo" : "alertas ativos"}`;
  $("hero-title").textContent = critical ? "Atenção à infraestrutura." : warning ? "Recursos em observação." : "Tudo sob controle.";
  $("hero-description").textContent = critical
    ? `${data.total_alerts} condição(ões) precisam de atenção. Veja os alertas abaixo.`
    : warning
      ? "Um ou mais recursos estão se aproximando do limite de atenção."
    : "Sua infraestrutura está funcionando dentro dos limites esperados.";
  $("system-check").textContent = critical ? "!" : warning ? "!" : "✓";
  $("health-title").textContent = critical ? "Ação recomendada" : warning ? "Recursos próximos do limite" : "Todos os sistemas operacionais";
  $("health-description").textContent = critical ? "Confira os alertas ativos abaixo" : warning ? "Acompanhe o uso dos recursos" : "Nenhuma anomalia detectada";
  healthSummary.classList.toggle("error", critical);
  healthSummary.classList.toggle("warning", warning);

  updateChart(metrics);
  renderAlerts(data.alerts || []);
}

async function refreshDashboard(showError = true) {
  if (refreshInProgress) return;
  refreshInProgress = true;
  $("refresh-button").classList.add("is-loading");
  try {
    const response = await fetch("/api/overview", { cache: "no-store" });
    if (!response.ok) throw new Error(`O servidor respondeu com status ${response.status}.`);
    renderOverview(await response.json());
  } catch (error) {
    $("sidebar-status-orb").classList.add("error");
    $("sidebar-status-title").textContent = "API indisponível";
    $("sidebar-status-subtitle").textContent = "Falha ao carregar métricas";
    if (showError) showToast(`Não foi possível atualizar o painel. ${error.message}`);
  } finally {
    refreshInProgress = false;
    $("refresh-button").classList.remove("is-loading");
  }
}

function renderAnalysis(result) {
  const causes = result.likely_causes || [];
  const recommendations = result.recommendations || [];
  const anomalousLines = result.anomalous_lines || [];
  const llmSuggestion = result.llm_suggestion
    ? `<div class="llm-suggestion"><h4>Sugestão da IA</h4><p>${escapeHtml(result.llm_suggestion).replace(/\n/g, "<br>")}</p></div>`
    : "";
  $("analysis-result").innerHTML = `
    <h3>Análise concluída</h3>
    <p>${escapeHtml(result.summary || "")}</p>
    <div class="analysis-columns">
      <div><h4>Possíveis causas</h4><ul>${causes.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul></div>
      <div><h4>Recomendações</h4><ul>${recommendations.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul></div>
    </div>
    ${anomalousLines.length ? `<div class="llm-suggestion"><h4>Linhas relevantes (${anomalousLines.length})</h4><ul class="anomalous-lines">${anomalousLines.map((line) => `<li><code>${escapeHtml(line)}</code></li>`).join("")}</ul></div>` : ""}
    ${llmSuggestion}`;
}

async function analyzeLogs(event) {
  event.preventDefault();
  const text = $("log-input").value.trim();
  if (!text) {
    $("log-input").focus();
    return;
  }
  const button = $("analyze-button");
  button.disabled = true;
  button.innerHTML = '<span class="button-sparkle">◌</span> Analisando...';
  $("analysis-result").innerHTML = "";

  try {
    const response = await fetch("/api/logs/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ log_text: text }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || `O servidor respondeu com status ${response.status}.`);
    renderAnalysis(result);
  } catch (error) {
    $("analysis-result").innerHTML = `<p class="analysis-error">${escapeHtml(error.message || "Falha ao analisar os logs. Tente novamente.")}</p>`;
  } finally {
    button.disabled = false;
    button.innerHTML = '<span class="button-sparkle">✦</span> Analisar logs';
  }
}

$("refresh-button").addEventListener("click", () => refreshDashboard());
$("log-form").addEventListener("submit", analyzeLogs);
document.querySelectorAll(".nav-link").forEach((link) => {
  link.addEventListener("click", () => {
    document.querySelectorAll(".nav-link").forEach((item) => {
      item.classList.remove("active");
      item.removeAttribute("aria-current");
    });
    link.classList.add("active");
    link.setAttribute("aria-current", "page");
  });
});

refreshDashboard(false);
setInterval(() => refreshDashboard(false), REFRESH_INTERVAL_MS);
