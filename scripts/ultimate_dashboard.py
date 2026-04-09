"""
Grid-OS Ultimate Dashboard with Live Charts
Real-time Voltage, Current, Power, PF graphs + Azure data sync
"""
from flask import Flask, jsonify, render_template_string
import json
import random
import threading
import time
import os
import sys
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
IST = timezone(timedelta(hours=5, minutes=30))

# Data stores
latest_readings = []
alerts = []
stats = {"total": 0, "thefts": 0, "normal": 0}
voltage_history = []
current_history = []
power_history = []
pf_history = []
time_labels = []
lock = threading.Lock()

# Azure clients
blob_service = None
cosmos_container = None
iot_client = None

def init_azure():
    global blob_service, cosmos_container, iot_client
    try:
        from azure.storage.blob import BlobServiceClient
        from azure.cosmos import CosmosClient
        
        storage_conn = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        cosmos_conn = os.getenv("COSMOS_CONNECTION_STRING")
        
        if storage_conn and "AccountKey" in storage_conn:
            blob_service = BlobServiceClient.from_connection_string(storage_conn)
            print("[\033[92m✓\033[0m] Azure Blob Storage connected")
        
        if cosmos_conn and "AccountEndpoint" in cosmos_conn:
            cosmos_client = CosmosClient.from_connection_string(cosmos_conn)
            database = cosmos_client.get_database_client("GridTelemetryDB")
            cosmos_container = database.get_container_client("Alerts")
            print("[\033[92m✓\033[0m] Azure Cosmos DB connected")
    except Exception as e:
        print(f"[\033[93m⚠\033[0m] Azure init: {e}")

init_azure()

def generate_reading(meter_id: str, force_theft: bool = False):
    v = random.uniform(225.0, 235.0)
    i = random.uniform(10.0, 15.0)
    pf = random.uniform(0.90, 0.99)
    
    is_theft = False
    anomaly_type = "None"
    
    if force_theft:
        if random.random() < 0.5:
            i *= random.uniform(0.01, 0.1)
            is_theft = True
            anomaly_type = "Meter Bypass"
        else:
            v -= random.uniform(30, 50)
            i *= random.uniform(0.2, 0.4)
            is_theft = True
            anomaly_type = "Slow Drift"
    
    p = (v * i * pf) / 1000.0
    
    return {
        "id": f"{meter_id}-{int(time.time()*1000)}",
        "meter_id": meter_id,
        "timestamp": datetime.now(IST).isoformat(),
        "voltage": round(v, 2),
        "current": round(i, 2),
        "power_kwh": round(p, 3),
        "pf": round(pf, 3),
        "is_theft": is_theft,
        "anomaly_type": anomaly_type
    }

reading_counter = 0

def background_simulator():
    global reading_counter
    while True:
        meter_id = f"enterprise-meter-{random.randint(1000, 1050)}"
        reading_counter += 1
        force_theft = (reading_counter % 5 == 0)  # Every 5th reading is theft
        
        reading = generate_reading(meter_id, force_theft)
        
        # Print to terminal
        if reading["is_theft"]:
            print(f"\033[91m🚨 THEFT\033[0m {reading['meter_id']} | {reading['anomaly_type']} | V:{reading['voltage']}V I:{reading['current']}A PF:{reading['pf']}")
        else:
            print(f"\033[92m✓ OK\033[0m    {reading['meter_id']} | V:{reading['voltage']}V I:{reading['current']}A PF:{reading['pf']}")
        
        with lock:
            stats["total"] += 1
            if reading["is_theft"]:
                stats["thefts"] += 1
                alerts.insert(0, reading)
                if len(alerts) > 50:
                    alerts.pop()
            else:
                stats["normal"] += 1
            
            latest_readings.insert(0, reading)
            if len(latest_readings) > 100:
                latest_readings.pop()
            
            # Update chart data
            current_time = datetime.now(IST).strftime("%H:%M:%S")
            time_labels.append(current_time)
            voltage_history.append(reading["voltage"])
            current_history.append(reading["current"])
            power_history.append(reading["power_kwh"])
            pf_history.append(reading["pf"])
            
            if len(time_labels) > 30:
                time_labels.pop(0)
                voltage_history.pop(0)
                current_history.pop(0)
                power_history.pop(0)
                pf_history.pop(0)
        
        # Push to Azure
        try:
            if blob_service:
                container = blob_service.get_container_client("scored-data")
                blob_name = f"live-{reading['meter_id']}-{int(time.time())}.json"
                container.upload_blob(blob_name, json.dumps(reading), overwrite=True)
            
            if cosmos_container and reading["is_theft"]:
                alert = {
                    "id": reading["id"],
                    "meter_id": reading["meter_id"],
                    "timestamp": reading["timestamp"],
                    "alert_type": reading["anomaly_type"],
                    "severity": random.choice(["HIGH", "CRITICAL"]),
                    "voltage": reading["voltage"],
                    "current": reading["current"],
                    "pf": reading["pf"],
                    "status": "ACTIVE"
                }
                cosmos_container.upsert_item(alert)
        except Exception as e:
            pass  # Silently continue if Azure fails
        
        time.sleep(2)

sim_thread = threading.Thread(target=background_simulator, daemon=True)
sim_thread.start()

@app.route('/api/data')
def api_data():
    with lock:
        data = {
            "stats": stats.copy(),
            "readings": latest_readings[:25],
            "alerts": alerts[:20],
            "timestamp": datetime.now(IST).isoformat(),
            "charts": {
                "labels": list(time_labels),
                "voltage": list(voltage_history),
                "current": list(current_history),
                "power": list(power_history),
                "pf": list(pf_history)
            }
        }
    return jsonify(data)

@app.route('/')
def index():
    return DASHBOARD_HTML

DASHBOARD_HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Grid-OS 4.0 — Live Electricity Theft Detection</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root {
    --bg: #0a0e17;
    --bg2: #0d1117;
    --bg3: #161b22;
    --border: #21262d;
    --blue: #58a6ff;
    --cyan: #39d2c0;
    --green: #3fb950;
    --red: #f85149;
    --amber: #d29922;
    --purple: #bc8cff;
    --text: #e6edf3;
    --text2: #8b949e;
}
* { margin:0; padding:0; box-sizing:border-box; }
body { font-family:'Inter',sans-serif; background:var(--bg); color:var(--text); }

.header {
    display:flex; justify-content:space-between; align-items:center;
    padding:15px 25px;
    background:linear-gradient(135deg, #1a1f35 0%, #0d1117 100%);
    border-bottom:1px solid var(--border);
}
.logo { font-size:24px; font-weight:800; background:linear-gradient(135deg, var(--cyan), var(--blue)); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.logo-sub { font-size:10px; color:var(--text2); letter-spacing:2px; }
.live-badge { display:flex; align-items:center; gap:8px; background:rgba(63,185,80,0.1); padding:6px 14px; border-radius:20px; border:1px solid rgba(63,185,80,0.3); }
.live-dot { width:10px; height:10px; border-radius:50%; background:var(--green); animation:pulse 1.5s infinite; box-shadow:0 0 10px var(--green); }
@keyframes pulse { 0%,100%{transform:scale(1)} 50%{transform:scale(1.2)} }
.live-text { font-size:12px; color:var(--green); font-weight:700; letter-spacing:2px; }
.clock { font-family:'JetBrains Mono'; font-size:14px; background:var(--bg3); padding:6px 12px; border-radius:6px; }

.azure-bar {
    background:linear-gradient(90deg, #0078d4, #00bcf2);
    padding:8px; text-align:center; font-size:12px; font-weight:600;
}
.azure-bar span { background:rgba(255,255,255,0.2); padding:3px 10px; border-radius:10px; margin:0 10px; }

.stats-row {
    display:grid; grid-template-columns:repeat(6,1fr); gap:1px;
    background:var(--border);
}
.stat-card {
    background:var(--bg2); padding:15px; text-align:center;
}
.stat-value { font-size:28px; font-weight:800; font-family:'JetBrains Mono'; }
.stat-value.cyan { color:var(--cyan); }
.stat-value.green { color:var(--green); }
.stat-value.red { color:var(--red); }
.stat-value.amber { color:var(--amber); }
.stat-value.purple { color:var(--purple); }
.stat-value.blue { color:var(--blue); }
.stat-label { font-size:9px; color:var(--text2); letter-spacing:1.5px; margin-top:5px; }

.main-grid {
    display:grid; grid-template-columns:1fr 1fr; gap:1px;
    background:var(--border); height:calc(100vh - 280px);
}

.panel { background:var(--bg2); display:flex; flex-direction:column; overflow:hidden; }
.panel-header {
    padding:12px 15px; background:var(--bg3);
    display:flex; justify-content:space-between; align-items:center;
    border-bottom:1px solid var(--border);
}
.panel-title { font-size:13px; font-weight:700; letter-spacing:1px; }
.badge { font-size:10px; padding:3px 10px; border-radius:10px; font-weight:600; }
.badge-green { background:rgba(63,185,80,0.2); color:var(--green); }
.badge-red { background:rgba(248,81,73,0.2); color:var(--red); }

.charts-grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; padding:10px; flex:1; }
.chart-box {
    background:var(--bg3); border-radius:8px; padding:10px;
    display:flex; flex-direction:column;
}
.chart-title { font-size:11px; color:var(--text2); margin-bottom:8px; font-weight:600; }
.chart-container { flex:1; position:relative; min-height:120px; }

.feed { flex:1; overflow-y:auto; }
.feed-item {
    display:grid; grid-template-columns:90px 1fr 70px 70px 70px 90px;
    padding:8px 15px; font-size:11px; font-family:'JetBrains Mono';
    border-bottom:1px solid rgba(33,38,45,0.5);
}
.feed-item.theft { background:rgba(248,81,73,0.08); border-left:3px solid var(--red); }
.meter-id { color:var(--blue); font-weight:500; }
.timestamp { color:var(--text2); font-size:10px; }
.val { text-align:right; }
.val.ok { color:var(--green); }
.val.warn { color:var(--red); }
.tag { font-size:9px; padding:2px 6px; border-radius:4px; text-align:center; }
.tag-theft { background:rgba(248,81,73,0.2); color:var(--red); }
.tag-ok { background:rgba(63,185,80,0.1); color:var(--green); }

.alert-item { padding:10px 15px; border-bottom:1px solid var(--border); }
.alert-header { display:flex; justify-content:space-between; margin-bottom:5px; }
.alert-type { font-size:10px; background:rgba(248,81,73,0.2); color:var(--red); padding:2px 8px; border-radius:4px; }
.alert-time { font-size:9px; color:var(--text2); font-family:'JetBrains Mono'; }
.alert-details { font-size:11px; color:var(--text2); font-family:'JetBrains Mono'; }
.alert-meter { color:var(--amber); font-weight:600; }

.services-bar {
    display:flex; background:var(--bg3); border-top:1px solid var(--border);
}
.service { flex:1; padding:8px; text-align:center; font-size:9px; border-right:1px solid var(--border); }
.service:last-child { border-right:none; }
.svc-dot { width:6px; height:6px; border-radius:50%; display:inline-block; margin-right:4px; background:var(--green); box-shadow:0 0 6px var(--green); }
.svc-name { color:var(--text2); }

@media (max-width:1200px) { .main-grid { grid-template-columns:1fr; } .charts-grid { grid-template-columns:1fr 1fr; } }
@media (max-width:600px) { .stats-row { grid-template-columns:repeat(3,1fr); } .charts-grid { grid-template-columns:1fr; } }
</style>
</head>
<body>

<div class="header">
    <div>
        <div class="logo">⚡ GRID-OS 4.0</div>
        <div class="logo-sub">AI-POWERED THEFT DETECTION</div>
    </div>
    <div style="display:flex;gap:15px;align-items:center;">
        <div class="live-badge"><div class="live-dot"></div><div class="live-text">LIVE</div></div>
        <div class="clock" id="clock">--:--:--</div>
    </div>
</div>

<div class="azure-bar">
    <span>☁️ Azure</span> IoT Hub → Stream Analytics → Functions → ML Endpoint → Cosmos DB <span>Central India</span>
</div>

<div class="stats-row">
    <div class="stat-card"><div class="stat-value cyan" id="s-total">0</div><div class="stat-label">TOTAL EVENTS</div></div>
    <div class="stat-card"><div class="stat-value green" id="s-normal">0</div><div class="stat-label">NORMAL</div></div>
    <div class="stat-card"><div class="stat-value red" id="s-theft">0</div><div class="stat-label">THEFT DETECTED</div></div>
    <div class="stat-card"><div class="stat-value amber" id="s-rate">0%</div><div class="stat-label">DETECTION RATE</div></div>
    <div class="stat-card"><div class="stat-value purple">51</div><div class="stat-label">ACTIVE METERS</div></div>
    <div class="stat-card"><div class="stat-value blue">&lt;1s</div><div class="stat-label">LATENCY</div></div>
</div>

<div class="main-grid">
    <!-- Charts Panel -->
    <div class="panel">
        <div class="panel-header">
            <div class="panel-title">📊 REAL-TIME ANALYTICS</div>
            <div class="badge badge-green">LIVE CHARTS</div>
        </div>
        <div class="charts-grid">
            <div class="chart-box">
                <div class="chart-title">⚡ VOLTAGE (V)</div>
                <div class="chart-container"><canvas id="voltageChart"></canvas></div>
            </div>
            <div class="chart-box">
                <div class="chart-title">🔌 CURRENT (A)</div>
                <div class="chart-container"><canvas id="currentChart"></canvas></div>
            </div>
            <div class="chart-box">
                <div class="chart-title">💡 POWER (kW)</div>
                <div class="chart-container"><canvas id="powerChart"></canvas></div>
            </div>
            <div class="chart-box">
                <div class="chart-title">📐 POWER FACTOR</div>
                <div class="chart-container"><canvas id="pfChart"></canvas></div>
            </div>
        </div>
    </div>

    <!-- Telemetry + Alerts Panel -->
    <div class="panel">
        <div class="panel-header">
            <div class="panel-title">📡 LIVE TELEMETRY</div>
            <div class="badge badge-green">STREAMING</div>
        </div>
        <div style="display:grid;grid-template-columns:90px 1fr 70px 70px 70px 90px;padding:6px 15px;font-size:9px;color:var(--text2);background:var(--bg3);border-bottom:1px solid var(--border);">
            <div>METER</div><div>TIME</div><div style="text-align:right">VOLT</div><div style="text-align:right">AMP</div><div style="text-align:right">POWER</div><div style="text-align:center">STATUS</div>
        </div>
        <div class="feed" id="feed" style="max-height:200px;"></div>
        
        <div class="panel-header" style="border-top:1px solid var(--border);">
            <div class="panel-title">🚨 THEFT ALERTS</div>
            <div class="badge badge-red" id="alert-count">0 ALERTS</div>
        </div>
        <div class="feed" id="alerts" style="flex:1;"></div>
    </div>
</div>

<div class="services-bar">
    <div class="service"><span class="svc-dot"></span><span class="svc-name">IoT Hub</span></div>
    <div class="service"><span class="svc-dot"></span><span class="svc-name">Stream Analytics</span></div>
    <div class="service"><span class="svc-dot"></span><span class="svc-name">Azure Functions</span></div>
    <div class="service"><span class="svc-dot"></span><span class="svc-name">ML Endpoint</span></div>
    <div class="service"><span class="svc-dot"></span><span class="svc-name">Cosmos DB</span></div>
    <div class="service"><span class="svc-dot"></span><span class="svc-name">Data Lake</span></div>
    <div class="service"><span class="svc-dot"></span><span class="svc-name">SMS Alerts</span></div>
</div>

<script>
// Clock
function updateClock() {
    document.getElementById('clock').textContent = new Date().toLocaleTimeString('en-IN', {hour12:false}) + ' IST';
}
setInterval(updateClock, 1000);
updateClock();

// Chart.js setup
const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 300 },
    plugins: { legend: { display: false } },
    scales: {
        x: { display: false },
        y: { ticks: { color: '#8b949e', font: { size: 10 } }, grid: { color: '#21262d' } }
    }
};

const voltageChart = new Chart(document.getElementById('voltageChart'), {
    type: 'line',
    data: { labels: [], datasets: [{ data: [], borderColor: '#58a6ff', backgroundColor: 'rgba(88,166,255,0.1)', fill: true, tension: 0.4 }] },
    options: { ...chartOptions, scales: { ...chartOptions.scales, y: { ...chartOptions.scales.y, min: 180, max: 240 } } }
});

const currentChart = new Chart(document.getElementById('currentChart'), {
    type: 'line',
    data: { labels: [], datasets: [{ data: [], borderColor: '#39d2c0', backgroundColor: 'rgba(57,210,192,0.1)', fill: true, tension: 0.4 }] },
    options: { ...chartOptions, scales: { ...chartOptions.scales, y: { ...chartOptions.scales.y, min: 0, max: 20 } } }
});

const powerChart = new Chart(document.getElementById('powerChart'), {
    type: 'line',
    data: { labels: [], datasets: [{ data: [], borderColor: '#d29922', backgroundColor: 'rgba(210,153,34,0.1)', fill: true, tension: 0.4 }] },
    options: { ...chartOptions, scales: { ...chartOptions.scales, y: { ...chartOptions.scales.y, min: 0, max: 4 } } }
});

const pfChart = new Chart(document.getElementById('pfChart'), {
    type: 'line',
    data: { labels: [], datasets: [{ data: [], borderColor: '#bc8cff', backgroundColor: 'rgba(188,140,255,0.1)', fill: true, tension: 0.4 }] },
    options: { ...chartOptions, scales: { ...chartOptions.scales, y: { ...chartOptions.scales.y, min: 0.8, max: 1.0 } } }
});

let prevThefts = 0;

async function fetchData() {
    try {
        const res = await fetch('/api/data');
        const data = await res.json();

        // Stats
        document.getElementById('s-total').textContent = data.stats.total.toLocaleString();
        document.getElementById('s-normal').textContent = data.stats.normal.toLocaleString();
        document.getElementById('s-theft').textContent = data.stats.thefts.toLocaleString();
        const rate = data.stats.total > 0 ? ((data.stats.thefts / data.stats.total) * 100).toFixed(1) : '0';
        document.getElementById('s-rate').textContent = rate + '%';

        // Flash on new theft
        if (data.stats.thefts > prevThefts) {
            document.getElementById('s-theft').parentElement.style.background = 'rgba(248,81,73,0.3)';
            setTimeout(() => { document.getElementById('s-theft').parentElement.style.background = ''; }, 500);
        }
        prevThefts = data.stats.thefts;

        // Update charts
        if (data.charts && data.charts.labels.length > 0) {
            voltageChart.data.labels = data.charts.labels;
            voltageChart.data.datasets[0].data = data.charts.voltage;
            voltageChart.update('none');

            currentChart.data.labels = data.charts.labels;
            currentChart.data.datasets[0].data = data.charts.current;
            currentChart.update('none');

            powerChart.data.labels = data.charts.labels;
            powerChart.data.datasets[0].data = data.charts.power;
            powerChart.update('none');

            pfChart.data.labels = data.charts.labels;
            pfChart.data.datasets[0].data = data.charts.pf;
            pfChart.update('none');
        }

        // Feed
        const feed = document.getElementById('feed');
        feed.innerHTML = data.readings.slice(0, 10).map(r => {
            const cls = r.is_theft ? 'theft' : '';
            const vCls = r.voltage < 200 ? 'warn' : 'ok';
            const iCls = r.current < 5 ? 'warn' : 'ok';
            const tag = r.is_theft ? `<span class="tag tag-theft">${r.anomaly_type}</span>` : `<span class="tag tag-ok">Normal</span>`;
            const time = r.timestamp?.split('T')[1]?.substring(0,8) || '';
            return `<div class="feed-item ${cls}">
                <div class="meter-id">${r.meter_id.replace('enterprise-','')}</div>
                <div class="timestamp">${time}</div>
                <div class="val ${vCls}">${r.voltage}V</div>
                <div class="val ${iCls}">${r.current}A</div>
                <div class="val ok">${r.power_kwh}kW</div>
                <div>${tag}</div>
            </div>`;
        }).join('');

        // Alerts
        document.getElementById('alert-count').textContent = data.alerts.length + ' ALERTS';
        document.getElementById('alerts').innerHTML = data.alerts.slice(0, 8).map(a => {
            const time = a.timestamp?.split('T')[1]?.substring(0,8) || '';
            return `<div class="alert-item">
                <div class="alert-header">
                    <span class="alert-type">⚠ ${a.anomaly_type}</span>
                    <span class="alert-time">${time}</span>
                </div>
                <div class="alert-details"><span class="alert-meter">${a.meter_id}</span> V:${a.voltage} I:${a.current} PF:${a.pf}</div>
            </div>`;
        }).join('');

    } catch(e) { console.error(e); }
}

setInterval(fetchData, 1000);
fetchData();
</script>
</body>
</html>'''

if __name__ == '__main__':
    print("\033[96m" + "="*70)
    print("  ⚡ GRID-OS 4.0 — ULTIMATE DASHBOARD WITH LIVE CHARTS")
    print("="*70 + "\033[0m")
    print(f"\n  🌐 Dashboard: \033[92mhttp://localhost:8080\033[0m")
    print(f"  📊 Live Charts: Voltage, Current, Power, Power Factor")
    print(f"  ☁️  Azure Sync: Storage + Cosmos DB (continuous)")
    print(f"\n  Press Ctrl+C to stop.\n")
    print("-"*70)
    print("  LIVE DATA STREAM:")
    print("-"*70 + "\n")
    
    app.run(host='0.0.0.0', port=8080, debug=False, threaded=True)
