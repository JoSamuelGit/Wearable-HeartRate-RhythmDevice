/**
 * dashboard/dashboard.js
 * Heart Rhythm Monitor — Live Dashboard Logic
 *
 * In production, replace the mock data generators with
 * real WebSocket / SSE / polling calls to your backend API.
 *
 *   WebSocket example:
 *     const ws = new WebSocket('wss://your-api.example.com/ws/heart');
 *     ws.onmessage = (e) => updateMetrics(JSON.parse(e.data));
 *
 *   Polling example (every 5 s):
 *     setInterval(() => fetch('/api/latest').then(r=>r.json()).then(updateMetrics), 5000);
 */

'use strict';

// ── ECG chart ────────────────────────────────────────────────
const ECG_LEN = 200;
let ecgData = Array(ECG_LEN).fill(0);

function genECGSegment(n = 10) {
  const seg = [];
  for (let i = 0; i < n; i++) {
    const p = Math.random();
    if      (p < 0.05) seg.push(0.05 + Math.random() * .08);
    else if (p < 0.07) seg.push(-(0.1  + Math.random() * .10));
    else if (p < 0.10) seg.push(0.9   + Math.random() * .15);
    else if (p < 0.13) seg.push(-(0.25 + Math.random() * .10));
    else if (p < 0.18) seg.push(0.08  + Math.random() * .06);
    else               seg.push((Math.random() - .5) * .04);
  }
  return seg;
}

const ecgChart = new Chart(document.getElementById('ecgChart'), {
  type: 'line',
  data: {
    labels: Array(ECG_LEN).fill(''),
    datasets: [{
      data: ecgData,
      borderColor: '#1D9E75',
      borderWidth: 1.5,
      pointRadius: 0,
      tension: 0.3,
      fill: false,
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { display: false },
      y: { display: false, min: -0.5, max: 1.3 },
    },
  },
});

// ── Trend chart ──────────────────────────────────────────────
let trendData = [];

(function buildTrend() {
  const now = new Date();
  for (let h = 23; h >= 0; h--) {
    const t = new Date(now - h * 3600000);
    trendData.push({
      x: t.getHours().toString().padStart(2, '0') + ':00',
      y: Math.round(62 + Math.random() * 22),
    });
  }
})();

const trendChart = new Chart(document.getElementById('trendChart'), {
  type: 'line',
  data: {
    labels: trendData.map(d => d.x),
    datasets: [{
      data: trendData.map(d => d.y),
      borderColor: '#378ADD',
      borderWidth: 1.5,
      pointRadius: 0,
      tension: 0.4,
      fill: { target: 'origin', above: 'rgba(55,138,221,0.08)' },
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: { legend: { display: false } },
    scales: {
      x: {
        ticks: { font: { size: 9 }, maxRotation: 0, autoSkip: true, maxTicksLimit: 6 },
        grid: { display: false },
      },
      y: {
        ticks: { font: { size: 9 }, callback: v => v + ' bpm' },
        grid: { color: 'rgba(128,128,128,.08)' },
      },
    },
  },
});

// ── History table ────────────────────────────────────────────
let history = [];

const BADGE = {
  Normal:      'badge-normal',
  Bradycardia: 'badge-brady',
  Tachycardia: 'badge-tachy',
  Irregular:   'badge-irr',
};

function renderHistory() {
  document.getElementById('hist-body').innerHTML = history
    .map(h => `
      <tr>
        <td>${h.time}</td>
        <td>${h.bpm}</td>
        <td>${h.hrv}</td>
        <td><span class="badge ${BADGE[h.rhythm] || 'badge-normal'}">${h.rhythm}</span></td>
        <td>${h.sig}</td>
        <td><span class="badge badge-sent">✓ Sent</span></td>
      </tr>
    `).join('');
}

// ── Metric update ─────────────────────────────────────────────
/**
 * updateMetrics(data) — call this with real API payloads in production.
 * @param {Object} data — shape mirrors HeartReading from wearable_monitor.py
 */
function updateMetrics(data = null) {
  // ── mock data (remove when wired to real API) ──
  const bpm     = data?.bpm     ?? Math.round(62 + Math.random() * 22);
  const hrv     = data?.hrv_ms  ?? parseFloat((20 + Math.random() * 30).toFixed(1));
  const rhythms = ['Normal', 'Normal', 'Normal', 'Bradycardia', 'Tachycardia', 'Irregular'];
  const rhythm  = data?.rhythm_label ?? rhythms[Math.floor(Math.random() * rhythms.length)];
  const sig     = data?.signal_quality ?? ['Excellent','Good','Good','Poor'][Math.floor(Math.random()*4)];
  const conf    = data?.confidence     ?? Math.round(85 + Math.random() * 14);
  const bat     = data?.battery_pct    ?? Math.round(72 + Math.random() * 26);
  // ── end mock ──

  const bpmEl = document.getElementById('m-bpm');
  bpmEl.textContent = bpm;
  bpmEl.className = 'metric-value ' + (bpm < 60 ? 'amber' : bpm > 100 ? 'red' : 'green');
  document.getElementById('m-hrv').textContent    = hrv;
  document.getElementById('m-rhythm').textContent = rhythm;
  document.getElementById('m-conf').textContent   = `confidence ${conf}%`;
  document.getElementById('m-bat').textContent    = `${bat}%`;
  document.getElementById('m-sig').textContent    = `Signal: ${sig}`;

  const now = new Date().toISOString().replace('T', ' ').slice(0, 19);
  history.unshift({ time: now, bpm, hrv, rhythm, sig });
  if (history.length > 8) history.pop();
  renderHistory();

  const label = new Date().getHours().toString().padStart(2, '0') + ':00';
  trendData.push({ x: label, y: bpm });
  if (trendData.length > 24) trendData.shift();
  trendChart.data.labels = trendData.map(d => d.x);
  trendChart.data.datasets[0].data = trendData.map(d => d.y);
  trendChart.update('none');
}

// ── Manual upload trigger ─────────────────────────────────────
function forceUpload() {        // eslint-disable-line no-unused-vars
  updateMetrics();
  secondsLeft = 3600;
}

// ── Clock & countdown ─────────────────────────────────────────
let secondsLeft = 3600;

setInterval(() => {
  secondsLeft--;
  if (secondsLeft <= 0) { updateMetrics(); secondsLeft = 3600; }
  const m = Math.floor(secondsLeft / 60).toString().padStart(2, '0');
  const s = (secondsLeft % 60).toString().padStart(2, '0');
  document.getElementById('countdown').textContent = `${m}:${s}`;
  document.getElementById('live-time').textContent =
    'LIVE · ' + new Date().toTimeString().slice(0, 8);
}, 1000);

// ── ECG animation ─────────────────────────────────────────────
setInterval(() => {
  ecgData.push(...genECGSegment(5));
  ecgData = ecgData.slice(-ECG_LEN);
  ecgChart.data.datasets[0].data = [...ecgData];
  ecgChart.update('none');
}, 80);

// ── Init ──────────────────────────────────────────────────────
updateMetrics();
