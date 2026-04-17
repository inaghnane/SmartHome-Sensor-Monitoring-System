const statusBadge = document.getElementById('statusBadge');
const processedValue = document.getElementById('processedValue');
const anomaliesValue = document.getElementById('anomaliesValue');
const queueValue = document.getElementById('queueValue');
const workersValue = document.getElementById('workersValue');
const lastRefresh = document.getElementById('lastRefresh');
const sensorTableBody = document.getElementById('sensorTableBody');
const alertsList = document.getElementById('alertsList');
const readingGrid = document.getElementById('readingGrid');

const refreshNow = document.getElementById('refreshNow');

function fmt(value, digits = 2) {
  if (value === null || value === undefined) {
    return '-';
  }
  if (typeof value === 'number') {
    return Number.isInteger(value) ? String(value) : value.toFixed(digits);
  }
  return String(value);
}

async function fetchJson(url) {
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`Request failed: ${url}`);
  }
  return res.json();
}

function renderStatus(status) {
  statusBadge.className = `status ${status}`;
  statusBadge.textContent = status.toUpperCase();
}

function renderSensors(sensorStats) {
  const ids = Object.keys(sensorStats);
  if (!ids.length) {
    sensorTableBody.innerHTML = '<tr><td colspan="5">No sensor data yet.</td></tr>';
    return;
  }

  sensorTableBody.innerHTML = ids.map((id) => {
    const s = sensorStats[id];
    return `
      <tr>
        <td>${id}</td>
        <td>${fmt(s.count)}</td>
        <td>${fmt(s.min_value)}</td>
        <td>${fmt(s.max_value)}</td>
        <td>${fmt(s.moving_avg)}</td>
      </tr>
    `;
  }).join('');
}

function renderAlerts(alerts) {
  if (!alerts.length) {
    alertsList.innerHTML = '<li class="alert-item">No alerts right now.</li>';
    return;
  }

  alertsList.innerHTML = alerts.slice(-8).reverse().map((a) => `
    <li class="alert-item">
      <strong>${a.level.toUpperCase()}</strong> - ${a.sensor_id}<br>
      <span>${a.message}</span><br>
      <span class="meta">value=${fmt(a.reading_value)} | z=${fmt(a.z_score)}</span>
    </li>
  `).join('');
}

function renderReadings(cards) {
  if (!cards.length) {
    readingGrid.innerHTML = '<article class="reading-card"><h4>Info</h4><p>No readings yet.</p></article>';
    return;
  }

  readingGrid.innerHTML = cards.map((item) => `
    <article class="reading-card">
      <h4>${item.sensor_id}</h4>
      <p>${fmt(item.value)} (${item.sensor_type})</p>
    </article>
  `).join('');
}

async function loadDashboard() {
  try {
    const [health, stats, alerts] = await Promise.all([
      fetchJson('/health'),
      fetchJson('/monitoring/stats'),
      fetchJson('/alerts?limit=20'),
    ]);

    renderStatus(health.status || 'degraded');
    processedValue.textContent = fmt(health.processed, 0);
    anomaliesValue.textContent = fmt(health.anomalies, 0);
    queueValue.textContent = fmt(health.queue_size, 0);
    workersValue.textContent = fmt(health.active_workers, 0);
    lastRefresh.textContent = new Date().toLocaleTimeString();

    renderSensors(stats.sensor_stats || {});
    renderAlerts(alerts || []);

    const candidateIds = Object.keys(stats.sensor_stats || {}).slice(0, 4);
    const readingResponses = await Promise.all(
      candidateIds.map((id) => fetchJson(`/sensors/${id}/readings?limit=1`).catch(() => []))
    );
    const latestReadings = readingResponses
      .map((arr) => (Array.isArray(arr) && arr.length ? arr[arr.length - 1] : null))
      .filter(Boolean);
    renderReadings(latestReadings);
  } catch (error) {
    renderStatus('degraded');
    lastRefresh.textContent = 'Error';
    console.error(error);
  }
}

refreshNow.addEventListener('click', loadDashboard);
loadDashboard();
setInterval(loadDashboard, 5000);
