/*
script.js
- Polls /api/latest every few seconds
- Renders panel cards and simple canvas charts (no external libs)
- Uses only local resources to guarantee offline operation
*/

const REFRESH_MS = 4000; // auto-refresh interval

// Map status to display properties
const STATUS_META = {
  normal: { colorClass: "green", label: "Normal", emoji: "✅" },
  warning: { colorClass: "yellow", label: "Warning", emoji: "⚠️" },
  fault: { colorClass: "red", label: "Fault", emoji: "❌" },
};

// Create panel cards initially
function createPanelCards() {
  const container = document.getElementById("panels");
  container.innerHTML = "";
  PANELS.forEach(panel => {
    const card = document.createElement("section");
    card.className = "panel-card";
    card.id = `card-${panel.replace(/\s+/g, "-")}`;
    card.innerHTML = `
      <div class="panel-header">
        <div class="panel-name">${panel}</div>
        <div class="status" id="status-${panel}"><span class="dot"></span><span class="status-text small">Loading</span></div>
      </div>
      <div class="metrics">
        <div class="metric"><div class="label">Power (W)</div><div class="value" id="power-${panel}">—</div></div>
        <div class="metric"><div class="label">Efficiency (%)</div><div class="value" id="eff-${panel}">—</div></div>
        <div class="metric"><div class="label">Temperature (°C)</div><div class="value" id="temp-${panel}">—</div></div>
      </div>
      <div class="small">Last updated: <span id="time-${panel}">—</span></div>
      <div class="canvas-wrap"><canvas id="chart-${panel}" width="400" height="80"></canvas></div>
    `;
    container.appendChild(card);
  });
}

// Draw a simple line chart on canvas for power values
function drawChart(panel, history) {
  const canvas = document.getElementById(`chart-${panel}`);
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0,0,w,h);

  if (!history || history.length === 0) {
    ctx.fillStyle = "#2b3440";
    ctx.fillRect(0,0,w,h);
    ctx.fillStyle = "#9aa4b2";
    ctx.font = "12px sans-serif";
    ctx.fillText("No data", 10, h/2);
    return;
  }

  // Use power_w for chart; scale to min/max
  const values = history.map(p => p.power_w);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const pad = (max - min) * 0.1 || 1;

  // Background
  ctx.fillStyle = "rgba(255,255,255,0.02)";
  ctx.fillRect(0,0,w,h);

  // Draw grid lines
  ctx.strokeStyle = "rgba(255,255,255,0.03)";
  ctx.lineWidth = 1;
  for (let i=0;i<3;i++){
    const y = (h/3)*i + 8;
    ctx.beginPath();
    ctx.moveTo(0,y);
    ctx.lineTo(w,y);
    ctx.stroke();
  }

  // Draw line
  ctx.beginPath();
  values.forEach((v, i) => {
    const x = (i / (values.length - 1 || 1)) * (w - 10) + 5;
    const y = h - 6 - ((v - min) / ( (max - min) + pad)) * (h - 12);
    if (i === 0) ctx.moveTo(x,y); else ctx.lineTo(x,y);
  });
  ctx.strokeStyle = "#60a5fa";
  ctx.lineWidth = 2;
  ctx.stroke();

  // Fill under line
  ctx.lineTo(w-5, h-6);
  ctx.lineTo(5, h-6);
  ctx.closePath();
  ctx.fillStyle = "rgba(96,165,250,0.08)";
  ctx.fill();

  // Draw last value label
  const last = values[values.length-1];
  ctx.fillStyle = "#e6eef6";
  ctx.font = "12px sans-serif";
  ctx.fillText(`${last} W`, 8, 14);
}

// Update UI with API data
async function refreshData() {
  try {
    const res = await fetch("/api/latest");
    const data = await res.json();
    const latest = data.latest;
    const history = data.history;

    PANELS.forEach(panel => {
      const l = latest[panel];
      const hist = history[panel] || [];

      // Update metrics
      document.getElementById(`power-${panel}`).textContent = l ? l.power_w : "—";
      document.getElementById(`eff-${panel}`).textContent = l ? l.efficiency_pct : "—";
      document.getElementById(`temp-${panel}`).textContent = l ? l.temperature_c : "—";
      document.getElementById(`time-${panel}`).textContent = l ? new Date(l.timestamp).toLocaleString() : "—";

      // Update status
      const statusEl = document.getElementById(`status-${panel}`);
      const dot = statusEl.querySelector(".dot");
      const text = statusEl.querySelector(".status-text");
      if (l) {
        const meta = STATUS_META[l.status] || STATUS_META.normal;
        dot.className = `dot ${meta.colorClass}`;
        text.textContent = `${meta.emoji} ${meta.label}`;
      } else {
        dot.className = "dot";
        text.textContent = "No data";
      }

      // Draw chart
      drawChart(panel, hist);
    });
  } catch (err) {
    console.error("Failed to refresh data:", err);
  }
}

// Initialize
createPanelCards();
refreshData();
setInterval(refreshData, REFRESH_MS);