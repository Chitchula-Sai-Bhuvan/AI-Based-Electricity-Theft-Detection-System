"""
Grid-OS Enterprise Dashboard — Local Web Server
Serves a real-time theft detection dashboard on localhost.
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
from simulator.iot_simulator import generate_profiled_reading

PORT = 8080
latest_readings = []
alerts = []
stats = {"total": 0, "thefts": 0, "normal": 0}
lock = threading.Lock()


def background_simulator():
    """Simulates meters in the background and stores readings."""
    profiles = ["normal", "normal", "normal", "bypass", "slow_drift"]
    step = 0
    while True:
        meter_id = f"enterprise-meter-{random.randint(1000, 1050)}"
        profile = random.choice(profiles)
        reading = generate_profiled_reading(meter_id, profile, step)
        reading["timestamp"] = datetime.now(IST).isoformat()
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
        time.sleep(0.5)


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
                    "readings": latest_readings[:20],
                    "alerts": alerts[:15],
                    "timestamp": datetime.now(IST).isoformat()
                }
            self.wfile.write(json.dumps(data).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass  # Suppress logs


def get_dashboard_html():
    return '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Grid-OS 4.0 — Enterprise Control Center</title>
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
    background:var(--bg2);
    border-bottom:1px solid var(--border);
}
.header-left { display:flex; align-items:center; gap:14px; }
.logo {
    font-size:22px; font-weight:800;
    background:linear-gradient(135deg, var(--cyan), var(--blue));
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.logo-sub { font-size:11px; color:var(--text3); letter-spacing:2px; text-transform:uppercase; }
.header-right { display:flex; align-items:center; gap:16px; }
.live-dot {
    width:8px; height:8px; border-radius:50%; background:var(--green);
    box-shadow:0 0 8px var(--green);
    animation:blink 1.5s infinite;
}
@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0.3} }
.live-text { font-size:12px; color:var(--green); font-weight:600; letter-spacing:1px; }
.clock { font-family:'JetBrains Mono',monospace; font-size:13px; color:var(--text2); }

/* Stats Bar */
.stats-bar {
    display:grid; grid-template-columns:repeat(6,1fr); gap:1px;
    background:var(--border); margin:0;
}
.stat-card {
    background:var(--bg2); padding:18px 20px; text-align:center;
}
.stat-value {
    font-size:28px; font-weight:800;
    font-family:'JetBrains Mono',monospace;
}
.stat-value.blue { color:var(--blue); }
.stat-value.green { color:var(--green); }
.stat-value.red { color:var(--red); }
.stat-value.cyan { color:var(--cyan); }
.stat-value.amber { color:var(--amber); }
.stat-value.purple { color:var(--purple); }
.stat-label { font-size:10px; color:var(--text3); margin-top:4px; letter-spacing:1.5px; text-transform:uppercase; }

/* Main Grid */
.main {
    display:grid;
    grid-template-columns:1fr 380px;
    gap:1px;
    background:var(--border);
    height:calc(100vh - 130px);
}

/* Feed */
.panel {
    background:var(--bg2);
    display:flex; flex-direction:column;
    overflow:hidden;
}
.panel-header {
    padding:14px 20px;
    border-bottom:1px solid var(--border);
    display:flex; align-items:center; justify-content:space-between;
    flex-shrink:0;
}
.panel-title { font-size:13px; font-weight:700; letter-spacing:1px; text-transform:uppercase; }
.panel-badge {
    font-size:10px; font-weight:700; padding:3px 10px; border-radius:10px;
    letter-spacing:1px;
}
.badge-green { background:rgba(63,185,80,0.15); color:var(--green); }
.badge-red { background:rgba(248,81,73,0.15); color:var(--red); }

.feed { flex:1; overflow-y:auto; padding:4px 0; }
.feed::-webkit-scrollbar { width:4px; }
.feed::-webkit-scrollbar-thumb { background:var(--border); border-radius:4px; }

.feed-item {
    display:grid;
    grid-template-columns:90px 1fr 70px 70px 70px 90px;
    align-items:center;
    padding:8px 20px;
    border-bottom:1px solid rgba(33,38,45,0.5);
    font-size:12px;
    font-family:'JetBrains Mono',monospace;
    transition:background 0.2s;
}
.feed-item:hover { background:var(--bg3); }
.feed-item.theft { background:rgba(248,81,73,0.06); border-left:3px solid var(--red); }
.feed-item.normal { border-left:3px solid transparent; }

.meter-id { color:var(--blue); font-weight:500; }
.timestamp { color:var(--text3); font-size:11px; }
.val { text-align:right; }
.val.ok { color:var(--green); }
.val.warn { color:var(--red); }
.anomaly-tag {
    font-size:10px; font-weight:700; padding:2px 8px; border-radius:4px;
    text-align:center;
}
.tag-theft { background:rgba(248,81,73,0.2); color:var(--red); }
.tag-ok { background:rgba(63,185,80,0.1); color:var(--text3); }

/* Alerts Panel */
.alert-item {
    padding:12px 16px;
    border-bottom:1px solid var(--border);
    transition:background 0.2s;
}
.alert-item:hover { background:var(--bg3); }
.alert-header {
    display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;
}
.alert-type {
    font-size:11px; font-weight:700; padding:2px 8px; border-radius:4px;
    background:rgba(248,81,73,0.2); color:var(--red);
}
.alert-time { font-size:10px; color:var(--text3); font-family:'JetBrains Mono',monospace; }
.alert-details {
    font-size:12px; color:var(--text2); font-family:'JetBrains Mono',monospace;
}
.alert-meter { color:var(--amber); font-weight:600; }

/* Azure Services Bar */
.services-bar {
    display:flex; gap:0; border-top:1px solid var(--border);
    background:var(--bg2); flex-shrink:0;
}
.service-item {
    flex:1; padding:10px 12px; text-align:center;
    border-right:1px solid var(--border);
    font-size:10px;
}
.service-item:last-child { border-right:none; }
.service-dot {
    width:6px; height:6px; border-radius:50%; display:inline-block; margin-right:4px;
}
.service-dot.on { background:var(--green); box-shadow:0 0 6px var(--green); }
.service-dot.off { background:var(--amber); }
.service-name { color:var(--text2); font-weight:600; }

/* Responsive */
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
            <div class="logo-sub">Enterprise Control Center</div>
        </div>
    </div>
    <div class="header-right">
        <div class="live-dot"></div>
        <div class="live-text">LIVE</div>
        <div class="clock" id="clock">--:--:--</div>
    </div>
</div>

<div class="stats-bar">
    <div class="stat-card">
        <div class="stat-value cyan" id="s-total">0</div>
        <div class="stat-label">Total Events</div>
    </div>
    <div class="stat-card">
        <div class="stat-value green" id="s-normal">0</div>
        <div class="stat-label">Normal</div>
    </div>
    <div class="stat-card">
        <div class="stat-value red" id="s-theft">0</div>
        <div class="stat-label">Theft Detected</div>
    </div>
    <div class="stat-card">
        <div class="stat-value amber" id="s-rate">0%</div>
        <div class="stat-label">Theft Rate</div>
    </div>
    <div class="stat-card">
        <div class="stat-value purple" id="s-meters">51</div>
        <div class="stat-label">Active Meters</div>
    </div>
    <div class="stat-card">
        <div class="stat-value blue" id="s-latency">&lt;1s</div>
        <div class="stat-label">Detection Latency</div>
    </div>
</div>

<div class="main">
    <div class="panel">
        <div class="panel-header">
            <div class="panel-title">📡 Live Telemetry Feed</div>
            <div class="panel-badge badge-green">STREAMING</div>
        </div>
        <div style="display:grid;grid-template-columns:90px 1fr 70px 70px 70px 90px;padding:6px 20px;font-size:10px;color:var(--text3);letter-spacing:1px;text-transform:uppercase;border-bottom:1px solid var(--border);font-weight:600;">
            <div>Meter</div><div>Time</div><div style="text-align:right">Voltage</div><div style="text-align:right">Current</div><div style="text-align:right">Power</div><div style="text-align:center">Status</div>
        </div>
        <div class="feed" id="feed"></div>
        <div class="services-bar">
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">IoT Hub</span></div>
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">Stream Analytics</span></div>
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">Azure Functions</span></div>
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">ML Endpoint</span></div>
            <div class="service-item"><span class="service-dot on"></span><span class="service-name">Cosmos DB</span></div>
            <div class="service-item"><span class="service-dot off"></span><span class="service-name">SMS (ACS)</span></div>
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

<script>
function updateClock() {
    document.getElementById('clock').textContent = new Date().toLocaleTimeString('en-IN', {hour12:false});
}
setInterval(updateClock, 1000);
updateClock();

async function fetchData() {
    try {
        const res = await fetch('/api/data');
        const data = await res.json();

        document.getElementById('s-total').textContent = data.stats.total.toLocaleString();
        document.getElementById('s-normal').textContent = data.stats.normal.toLocaleString();
        document.getElementById('s-theft').textContent = data.stats.thefts.toLocaleString();
        const rate = data.stats.total > 0 ? ((data.stats.thefts / data.stats.total) * 100).toFixed(1) : '0';
        document.getElementById('s-rate').textContent = rate + '%';

        // Feed
        const feed = document.getElementById('feed');
        feed.innerHTML = data.readings.map(r => {
            const isTheft = r.is_theft;
            const cls = isTheft ? 'theft' : 'normal';
            const vClass = r.voltage < 200 ? 'warn' : 'ok';
            const iClass = r.current < 2 ? 'warn' : 'ok';
            const tag = isTheft
                ? `<span class="anomaly-tag tag-theft">${r.anomaly_type}</span>`
                : `<span class="anomaly-tag tag-ok">Normal</span>`;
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
                    <span class="alert-type">⚠ ${a.anomaly_type}</span>
                    <span class="alert-time">${time}</span>
                </div>
                <div class="alert-details">
                    <span class="alert-meter">${a.meter_id}</span> — V:${a.voltage}V I:${a.current}A PF:${a.pf}
                </div>
            </div>`;
        }).join('');

    } catch(e) { console.error('Fetch error:', e); }
}

setInterval(fetchData, 800);
fetchData();
</script>
</body>
</html>'''


if __name__ == "__main__":
    print("\033[96m" + "=" * 56)
    print("  ⚡ GRID-OS 4.0 — Enterprise Control Center")
    print("=" * 56 + "\033[0m")
    print(f"\n  Dashboard:  \033[92mhttp://localhost:{PORT}\033[0m")
    print(f"  API:        http://localhost:{PORT}/api/data")
    print(f"\n  Press Ctrl+C to stop.\n")

    # Start background simulator
    sim_thread = threading.Thread(target=background_simulator, daemon=True)
    sim_thread.start()

    with socketserver.TCPServer(("", PORT), DashboardHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[*] Shutting down Grid-OS dashboard.")
