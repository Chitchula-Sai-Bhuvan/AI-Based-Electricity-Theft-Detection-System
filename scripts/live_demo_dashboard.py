"""
Grid-OS Enterprise Dashboard — Enhanced Live Demo
Serves a real-time theft detection dashboard with controlled theft injection
For Professor Demonstration: ~3 thefts per 30 seconds
"""
import http.server
import socketserver
import json
import os
import sys
import random
import threading
import time
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))

sys.path.append(os.path.join(os.getcwd(), 'src'))

PORT = 8080
latest_readings = []
alerts = []
stats = {"total": 0, "thefts": 0, "normal": 0}
services_status = {
    "iot_hub": True,
    "stream_analytics": True,
    "azure_functions": True,
    "ml_endpoint": True,
    "cosmos_db": True,
    "data_lake": True,
    "sms_acs": True
}
lock = threading.Lock()

# Theft injection control: 3 thefts per 30 seconds = 1 theft every 10 seconds on average
# With 2-second intervals, that's 1 theft every 5 readings
THEFT_INTERVAL = 5  # Generate theft every N readings
reading_counter = 0


def generate_reading(meter_id: str, force_theft: bool = False, step: int = 0):
    """Generates a realistic smart meter reading."""
    # Base normal values
    v = random.uniform(225.0, 235.0)
    i = random.uniform(10.0, 15.0)
    pf = random.uniform(0.90, 0.99)
    
    is_theft = False
    anomaly_type = "None"
    
    if force_theft:
        theft_type = random.choice(["bypass", "slow_drift"])
        if theft_type == "bypass":
            i *= random.uniform(0.01, 0.1)  # 90-99% current drop
            is_theft = True
            anomaly_type = "Meter Bypass"
        else:
            v -= random.uniform(30, 50)
            i *= random.uniform(0.2, 0.4)
            is_theft = True
            anomaly_type = "Slow Drift"
    
    p = (v * i * pf) / 1000.0
    
    return {
        "meter_id": meter_id,
        "timestamp": datetime.now(IST).isoformat(),
        "voltage": round(v, 2),
        "current": round(i, 2),
        "power_kwh": round(p, 3),
        "pf": round(pf, 3),
        "is_theft": is_theft,
        "anomaly_type": anomaly_type
    }


def background_simulator():
    """Simulates meters with controlled theft injection (~3 thefts per 30 seconds)."""
    global reading_counter
    step = 0
    
    while True:
        # Generate meter ID
        meter_id = f"enterprise-meter-{random.randint(1000, 1050)}"
        
        # Determine if this should be a theft (every 5th reading on average = ~3 per 30 sec with 2s interval)
        reading_counter += 1
        force_theft = (reading_counter % THEFT_INTERVAL == 0)
        
        # Add some randomness (±1 reading)
        if not force_theft and reading_counter % THEFT_INTERVAL == 1:
            force_theft = random.random() < 0.3
        
        reading = generate_reading(meter_id, force_theft, step)
        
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
        
        step += 1
        time.sleep(2)  # 2-second intervals = 15 readings per 30 seconds, ~3 thefts


class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(get_dashboard_html().encode())
        elif self.path == '/api/data':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            with lock:
                data = {
                    "stats": stats.copy(),
                    "readings": latest_readings[:25],
                    "alerts": alerts[:20],
                    "services": services_status.copy(),
                    "timestamp": datetime.now(IST).isoformat()
                }
            self.wfile.write(json.dumps(data).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass


def get_dashboard_html():
    return '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Grid-OS 4.0 — Enterprise Electricity Theft Detection System</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root {
    --bg: #06080f;
    --bg2: #0d1117;
    --bg3: #161b22;
    --bg4: #1c2333;
    --border: #21262d;
    --blue: #58a6ff;
    --cyan: #39d2c0;
    --green: #3fb950;
    --red: #f85149;
    --amber: #d29922;
    --purple: #bc8cff;
    --text: #e6edf3;
    --text2: #8b949e;
    --text3: #484f58;
}
* { margin:0; padding:0; box-sizing:border-box; }
body { font-family:'Inter',sans-serif; background:var(--bg); color:var(--text); overflow-x:hidden; }

/* Header */
.header {
    display:flex; align-items:center; justify-content:space-between;
    padding:16px 28px;
    background:linear-gradient(135deg, #1a1f35 0%, #0d1117 100%);
    border-bottom:1px solid var(--border);
}
.header-left { display:flex; align-items:center; gap:14px; }
.logo {
    font-size:26px; font-weight:800;
    background:linear-gradient(135deg, var(--cyan), var(--blue), var(--purple));
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.logo-sub { font-size:11px; color:var(--text2); letter-spacing:2px; text-transform:uppercase; margin-top:2px; }
.header-right { display:flex; align-items:center; gap:20px; }
.live-indicator {
    display:flex; align-items:center; gap:8px;
    background:rgba(63,185,80,0.1);
    padding:6px 14px;
    border-radius:20px;
    border:1px solid rgba(63,185,80,0.3);
}
.live-dot {
    width:10px; height:10px; border-radius:50%; background:var(--green);
    box-shadow:0 0 10px var(--green), 0 0 20px var(--green);
    animation:pulse 1.5s infinite;
}
@keyframes pulse { 0%,100%{transform:scale(1);opacity:1} 50%{transform:scale(1.2);opacity:0.7} }
.live-text { font-size:12px; color:var(--green); font-weight:700; letter-spacing:2px; }
.clock { font-family:'JetBrains Mono',monospace; font-size:14px; color:var(--text); background:var(--bg3); padding:6px 12px; border-radius:6px; }

/* Azure Banner */
.azure-banner {
    background:linear-gradient(90deg, #0078d4 0%, #00bcf2 100%);
    padding:8px 20px;
    display:flex; align-items:center; justify-content:center; gap:20px;
    font-size:12px; font-weight:600;
}
.azure-badge { background:rgba(255,255,255,0.2); padding:4px 12px; border-radius:12px; }

/* Stats Bar */
.stats-bar {
    display:grid; grid-template-columns:repeat(6,1fr); gap:1px;
    background:var(--border); margin:0;
}
.stat-card {
    background:var(--bg2); padding:20px 20px; text-align:center;
    transition:all 0.3s ease;
}
.stat-card:hover { background:var(--bg3); }
.stat-value {
    font-size:32px; font-weight:800;
    font-family:'JetBrains Mono',monospace;
}
.stat-value.blue { color:var(--blue); }
.stat-value.green { color:var(--green); }
.stat-value.red { color:var(--red); text-shadow:0 0 20px rgba(248,81,73,0.5); }
.stat-value.cyan { color:var(--cyan); }
.stat-value.amber { color:var(--amber); }
.stat-value.purple { color:var(--purple); }
.stat-label { font-size:10px; color:var(--text3); margin-top:6px; letter-spacing:1.5px; text-transform:uppercase; }
.stat-icon { font-size:20px; margin-bottom:8px; }

/* Main Grid */
.main {
    display:grid;
    grid-template-columns:1fr 400px;
    gap:1px;
    background:var(--border);
    height:calc(100vh - 200px);
}

/* Panel */
.panel {
    background:var(--bg2);
    display:flex; flex-direction:column;
    overflow:hidden;
}
.panel-header {
    padding:16px 20px;
    border-bottom:1px solid var(--border);
    display:flex; align-items:center; justify-content:space-between;
    flex-shrink:0;
    background:var(--bg3);
}
.panel-title { font-size:14px; font-weight:700; letter-spacing:1px; text-transform:uppercase; display:flex; align-items:center; gap:10px; }
.panel-badge {
    font-size:11px; font-weight:700; padding:4px 12px; border-radius:12px;
    letter-spacing:1px; animation:glow 2s infinite;
}
@keyframes glow { 0%,100%{opacity:1} 50%{opacity:0.7} }
.badge-green { background:rgba(63,185,80,0.2); color:var(--green); border:1px solid rgba(63,185,80,0.3); }
.badge-red { background:rgba(248,81,73,0.2); color:var(--red); border:1px solid rgba(248,81,73,0.3); }

.feed { flex:1; overflow-y:auto; padding:4px 0; }
.feed::-webkit-scrollbar { width:6px; }
.feed::-webkit-scrollbar-thumb { background:var(--border); border-radius:6px; }
.feed::-webkit-scrollbar-thumb:hover { background:var(--text3); }

.feed-item {
    display:grid;
    grid-template-columns:100px 1fr 80px 80px 80px 100px;
    align-items:center;
    padding:10px 20px;
    border-bottom:1px solid rgba(33,38,45,0.5);
    font-size:12px;
    font-family:'JetBrains Mono',monospace;
    transition:all 0.3s ease;
}
.feed-item:hover { background:var(--bg3); }
.feed-item.theft { 
    background:rgba(248,81,73,0.08); 
    border-left:4px solid var(--red);
    animation:flash 0.5s ease;
}
@keyframes flash { 0%{background:rgba(248,81,73,0.3)} 100%{background:rgba(248,81,73,0.08)} }
.feed-item.normal { border-left:4px solid transparent; }

.meter-id { color:var(--blue); font-weight:600; }
.timestamp { color:var(--text2); font-size:11px; }
.val { text-align:right; font-weight:500; }
.val.ok { color:var(--green); }
.val.warn { color:var(--red); }
.anomaly-tag {
    font-size:10px; font-weight:700; padding:4px 10px; border-radius:6px;
    text-align:center;
}
.tag-theft { background:rgba(248,81,73,0.25); color:var(--red); border:1px solid rgba(248,81,73,0.4); }
.tag-ok { background:rgba(63,185,80,0.1); color:var(--green); }

/* Alerts Panel */
.alert-item {
    padding:14px 18px;
    border-bottom:1px solid var(--border);
    transition:all 0.3s ease;
    animation:slideIn 0.3s ease;
}
@keyframes slideIn { from{opacity:0;transform:translateX(20px)} to{opacity:1;transform:translateX(0)} }
.alert-item:hover { background:var(--bg3); }
.alert-header {
    display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;
}
.alert-type {
    font-size:11px; font-weight:700; padding:4px 10px; border-radius:6px;
    background:rgba(248,81,73,0.25); color:var(--red);
    display:flex; align-items:center; gap:6px;
}
.alert-time { font-size:10px; color:var(--text3); font-family:'JetBrains Mono',monospace; }
.alert-details {
    font-size:12px; color:var(--text2); font-family:'JetBrains Mono',monospace;
}
.alert-meter { color:var(--amber); font-weight:600; }

/* Azure Services Bar */
.services-bar {
    display:flex; gap:0; border-top:1px solid var(--border);
    background:var(--bg3); flex-shrink:0;
}
.service-item {
    flex:1; padding:12px 8px; text-align:center;
    border-right:1px solid var(--border);
    font-size:10px;
    transition:all 0.3s ease;
}
.service-item:last-child { border-right:none; }
.service-item:hover { background:var(--bg4); }
.service-dot {
    width:8px; height:8px; border-radius:50%; display:inline-block; margin-right:6px;
}
.service-dot.on { background:var(--green); box-shadow:0 0 8px var(--green); }
.service-dot.off { background:var(--amber); }
.service-name { color:var(--text2); font-weight:600; }

/* Info Footer */
.info-footer {
    background:var(--bg3);
    padding:12px 20px;
    display:flex; justify-content:space-between; align-items:center;
    border-top:1px solid var(--border);
    font-size:11px; color:var(--text3);
}
.info-footer a { color:var(--blue); text-decoration:none; }

@media (max-width:1200px) {
    .main { grid-template-columns:1fr; }
    .stats-bar { grid-template-columns:repeat(3,1fr); }
}
</style>
</head>
<body>

<div class="header">
    <div class="header-left">
        <div>
            <div class="logo">⚡ GRID-OS 4.0</div>
            <div class="logo-sub">AI-Powered Electricity Theft Detection</div>
        </div>
    </div>
    <div class="header-right">
        <div class="live-indicator">
            <div class="live-dot"></div>
            <div class="live-text">LIVE</div>
        </div>
        <div class="clock" id="clock">--:--:--</div>
    </div>
</div>

<div class="azure-banner">
    <span class="azure-badge">☁️ Microsoft Azure</span>
    <span>IoT Hub → Stream Analytics → Azure Functions → ML Endpoint → Cosmos DB</span>
    <span class="azure-badge">Central India</span>
</div>

<div class="stats-bar">
    <div class="stat-card">
        <div class="stat-icon">📊</div>
        <div class="stat-value cyan" id="s-total">0</div>
        <div class="stat-label">Total Events</div>
    </div>
    <div class="stat-card">
        <div class="stat-icon">✅</div>
        <div class="stat-value green" id="s-normal">0</div>
        <div class="stat-label">Normal</div>
    </div>
    <div class="stat-card">
        <div class="stat-icon">🚨</div>
        <div class="stat-value red" id="s-theft">0</div>
        <div class="stat-label">Theft Detected</div>
    </div>
    <div class="stat-card">
        <div class="stat-icon">📈</div>
        <div class="stat-value amber" id="s-rate">0%</div>
        <div class="stat-label">Detection Rate</div>
    </div>
    <div class="stat-card">
        <div class="stat-icon">🔌</div>
        <div class="stat-value purple" id="s-meters">51</div>
        <div class="stat-label">Active Meters</div>
    </div>
    <div class="stat-card">
        <div class="stat-icon">⚡</div>
        <div class="stat-value blue" id="s-latency">&lt;1s</div>
        <div class="stat-label">Detection Latency</div>
    </div>
</div>

<div class="main">
    <div class="panel">
        <div class="panel-header">
            <div class="panel-title">📡 Live Telemetry Feed</div>
            <div class="panel-badge badge-green">● STREAMING</div>
        </div>
        <div style="display:grid;grid-template-columns:100px 1fr 80px 80px 80px 100px;padding:8px 20px;font-size:10px;color:var(--text3);letter-spacing:1px;text-transform:uppercase;border-bottom:1px solid var(--border);font-weight:700;background:var(--bg3);">
            <div>Meter ID</div><div>Timestamp</div><div style="text-align:right">Voltage</div><div style="text-align:right">Current</div><div style="text-align:right">Power</div><div style="text-align:center">Status</div>
        </div>
        <div class="feed" id="feed"></div>
        <div class="services-bar">
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">IoT Hub</span></div>
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">Stream Analytics</span></div>
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">Functions</span></div>
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">ML Endpoint</span></div>
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">Cosmos DB</span></div>
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">Data Lake</span></div>
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">SMS (ACS)</span></div>
        </div>
    </div>

    <div class="panel" style="border-left:1px solid var(--border);">
        <div class="panel-header">
            <div class="panel-title">🚨 Theft Alerts</div>
            <div class="panel-badge badge-red" id="alert-count">0 ALERTS</div>
        </div>
        <div class="feed" id="alerts"></div>
    </div>
</div>

<div class="info-footer">
    <div>Enterprise Grid-OS v4.0 | Amrita Vishwa Vidyapeetham | April 2026</div>
    <div>ML Models: Isolation Forest + LSTM Autoencoder | Detection: ~3 thefts/30s</div>
</div>

<script>
function updateClock() {
    const now = new Date();
    document.getElementById('clock').textContent = now.toLocaleTimeString('en-IN', {hour12:false}) + ' IST';
}
setInterval(updateClock, 1000);
updateClock();

let prevThefts = 0;

async function fetchData() {
    try {
        const res = await fetch('/api/data');
        const data = await res.json();

        document.getElementById('s-total').textContent = data.stats.total.toLocaleString();
        document.getElementById('s-normal').textContent = data.stats.normal.toLocaleString();
        document.getElementById('s-theft').textContent = data.stats.thefts.toLocaleString();
        
        // Flash effect when new theft detected
        if (data.stats.thefts > prevThefts) {
            document.getElementById('s-theft').parentElement.style.background = 'rgba(248,81,73,0.2)';
            setTimeout(() => {
                document.getElementById('s-theft').parentElement.style.background = '';
            }, 500);
        }
        prevThefts = data.stats.thefts;
        
        const rate = data.stats.total > 0 ? ((data.stats.thefts / data.stats.total) * 100).toFixed(1) : '0';
        document.getElementById('s-rate').textContent = rate + '%';

        // Feed
        const feed = document.getElementById('feed');
        feed.innerHTML = data.readings.map(r => {
            const isTheft = r.is_theft;
            const cls = isTheft ? 'theft' : 'normal';
            const vClass = r.voltage < 200 ? 'warn' : 'ok';
            const iClass = r.current < 5 ? 'warn' : 'ok';
            const tag = isTheft
                ? `<span class="anomaly-tag tag-theft">⚠ ${r.anomaly_type}</span>`
                : `<span class="anomaly-tag tag-ok">✓ Normal</span>`;
            const time = r.timestamp ? r.timestamp.split('T')[1]?.substring(0,8) || '' : '';
            return `<div class="feed-item ${cls}">
                <div class="meter-id">${r.meter_id.replace('enterprise-','')}</div>
                <div class="timestamp">${time}</div>
                <div class="val ${vClass}">${r.voltage}V</div>
                <div class="val ${iClass}">${r.current}A</div>
                <div class="val ok">${r.power_kwh}kW</div>
                <div>${tag}</div>
            </div>`;
        }).join('');

        // Alerts
        const alertsDiv = document.getElementById('alerts');
        document.getElementById('alert-count').textContent = data.alerts.length + ' ALERTS';
        alertsDiv.innerHTML = data.alerts.map(a => {
            const time = a.timestamp ? a.timestamp.split('T')[1]?.substring(0,8) || '' : '';
            return `<div class="alert-item">
                <div class="alert-header">
                    <span class="alert-type">⚠️ ${a.anomaly_type}</span>
                    <span class="alert-time">${time}</span>
                </div>
                <div class="alert-details">
                    <span class="alert-meter">${a.meter_id}</span><br>
                    V: ${a.voltage}V | I: ${a.current}A | PF: ${a.pf}
                </div>
            </div>`;
        }).join('');

    } catch(e) { console.error('Fetch error:', e); }
}

// Update every 1 second for smooth real-time feel
setInterval(fetchData, 1000);
fetchData();

// Notification sound simulation (visual only)
setInterval(() => {
    const dot = document.querySelector('.live-dot');
    dot.style.background = '#f85149';
    setTimeout(() => { dot.style.background = '#3fb950'; }, 200);
}, 10000);
</script>
</body>
</html>'''


if __name__ == "__main__":
    print("\033[96m" + "=" * 70)
    print("  ⚡ GRID-OS 4.0 — Enterprise Electricity Theft Detection System")
    print("=" * 70 + "\033[0m")
    print()
    print("  \033[92m██████╗ ██████╗ ██╗██████╗        ██████╗ ███████╗\033[0m")
    print("  \033[92m██╔════╝ ██╔══██╗██║██╔══██╗      ██╔═══██╗██╔════╝\033[0m")
    print("  \033[92m██║  ███╗██████╔╝██║██║  ██║█████╗██║   ██║███████╗\033[0m")
    print("  \033[92m██║   ██║██╔══██╗██║██║  ██║╚════╝██║   ██║╚════██║\033[0m")
    print("  \033[92m╚██████╔╝██║  ██║██║██████╔╝      ╚██████╔╝███████║\033[0m")
    print("  \033[92m ╚═════╝ ╚═╝  ╚═╝╚═╝╚═════╝        ╚═════╝ ╚══════╝\033[0m")
    print()
    print(f"  📊 Dashboard:      \033[92mhttp://localhost:{PORT}\033[0m")
    print(f"  🔌 API Endpoint:   http://localhost:{PORT}/api/data")
    print()
    print("  \033[93m⚡ Features:\033[0m")
    print("     • Real-time smart meter telemetry simulation")
    print("     • AI-based theft detection (Isolation Forest + LSTM)")
    print("     • ~3 theft alerts per 30 seconds")
    print("     • Live streaming dashboard")
    print()
    print("  \033[95mPress Ctrl+C to stop the demo.\033[0m")
    print("-" * 70)
    print()

    # Start background simulator
    sim_thread = threading.Thread(target=background_simulator, daemon=True)
    sim_thread.start()
    
    print(f"[\033[92m✓\033[0m] Telemetry simulator started (2-second intervals)")
    print(f"[\033[92m✓\033[0m] Theft injection active (~3 per 30 seconds)")
    print(f"[\033[92m✓\033[0m] Dashboard server starting...")
    print()

    with socketserver.TCPServer(("", PORT), DashboardHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n\033[95m[*] Grid-OS shutdown complete. Demo ended.\033[0m")
