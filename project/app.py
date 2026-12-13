"""
app.py

Offline Solar Panel Monitoring and Fault Prevention System
- Flask app serving a local dashboard
- Simulates 3 panels and writes timestamped readings to SQLite
- Provides API endpoints for latest readings, history, and CSV export

Run:
    python app.py
"""

import sqlite3
import threading
import time
import csv
import io
from datetime import datetime
from flask import Flask, g, render_template, jsonify, send_file, Response

# -----------------------
# Configuration
# -----------------------
DB_PATH = "database.db"
SIM_INTERVAL_SECONDS = 5        # how often simulation writes new readings
HISTORY_POINTS = 30             # how many recent points to return for charts

PANELS = ["Panel A", "Panel B", "Panel C"]

# Health thresholds (example, defensible for demo)
# - Normal: efficiency >= 80% and temperature <= 60C and power > 50W
# - Warning: borderline values (intervene before failure)
# - Fault: efficiency very low or temperature very high or power near zero
THRESHOLDS = {
    "efficiency_warning": 70.0,
    "efficiency_fault": 50.0,
    "temp_warning": 55.0,
    "temp_fault": 75.0,
    "power_fault": 5.0
}

# -----------------------
# Flask app
# -----------------------
app = Flask(__name__, static_folder="../static", template_folder="templates")

# -----------------------
# Database helpers
# -----------------------
def get_db():
    """Return a SQLite connection for the current thread/request."""
    db = getattr(g, "_database", None)
    if db is None:
        db = sqlite3.connect(DB_PATH, check_same_thread=False)
        db.row_factory = sqlite3.Row
        g._database = db
    return db

@app.teardown_appcontext
def close_connection(exception):
    """Close DB connection when app context tears down."""
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()

def init_db():
    """Create readings table if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS readings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        panel_name TEXT NOT NULL,
        power_w REAL NOT NULL,
        efficiency_pct REAL NOT NULL,
        temperature_c REAL NOT NULL,
        status TEXT NOT NULL,
        timestamp TEXT NOT NULL
    )
    """)
    conn.commit()
    conn.close()

# -----------------------
# Health classification
# -----------------------
def classify_health(power_w, efficiency_pct, temperature_c):
    """
    Return status string: 'normal', 'warning', or 'fault'.
    Yellow (warning) explicitly means 'intervene before failure'.
    """
    # Fault conditions (highest priority)
    if efficiency_pct <= THRESHOLDS["efficiency_fault"] or temperature_c >= THRESHOLDS["temp_fault"] or power_w <= THRESHOLDS["power_fault"]:
        return "fault"
    # Warning conditions (preventive)
    if efficiency_pct <= THRESHOLDS["efficiency_warning"] or temperature_c >= THRESHOLDS["temp_warning"]:
        return "warning"
    else:
        return "normal"
    # Otherwise normal
    # return "normal"

# -----------------------
# Simulation logic
# -----------------------
import random

def simulate_panel_reading(panel_name):
    """
    Generate a plausible reading for a panel.
    This is deterministic-ish but uses randomness to create trends.
    """
    # Base values per panel to create variety
    base_power = {"Panel A": 300, "Panel B": 280, "Panel C": 250}
    base_eff = {"Panel A": 90.0, "Panel B": 88.0, "Panel C": 85.0}
    base_temp = {"Panel A": 35.0, "Panel B": 37.0, "Panel C": 40.0}

    # Random fluctuation
    power = max(0.0, base_power.get(panel_name, 200) * random.uniform(0.6, 1.05))
    efficiency = max(10.0, base_eff.get(panel_name, 80.0) * random.uniform(0.6, 1.02))
    temperature = base_temp.get(panel_name, 35.0) + random.uniform(-5.0, 15.0)

    # Introduce occasional degrading events to demonstrate warning/fault
    event_roll = random.random()
    if event_roll < 0.02:
        # sudden fault (e.g., shading or damage)
        efficiency *= random.uniform(0.2, 0.5)
        power *= random.uniform(0.0, 0.2)
    elif event_roll < 0.08:
        # warning trend (e.g., dirt, partial shading)
        efficiency *= random.uniform(0.5, 0.8)
        power *= random.uniform(0.4, 0.8)
    # Round values for display
    return round(power, 2), round(efficiency, 2), round(temperature, 1)

def write_reading_to_db(panel_name, power, efficiency, temperature, status):
    """Insert a reading row into the DB."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO readings (panel_name, power_w, efficiency_pct, temperature_c, status, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (panel_name, power, efficiency, temperature, status, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()

def simulation_loop(stop_event):
    """
    Background thread loop that simulates readings every SIM_INTERVAL_SECONDS.
    Uses its own DB connections to avoid cross-thread issues.
    """
    while not stop_event.is_set():
        for panel in PANELS:
            power, eff, temp = simulate_panel_reading(panel)
            status = classify_health(power, eff, temp)
            write_reading_to_db(panel, power, eff, temp, status)
        # Sleep but allow early exit
        stop_event.wait(SIM_INTERVAL_SECONDS)

# -----------------------
# API endpoints
# -----------------------
@app.route("/")
def index():
    """Render the dashboard page."""
    return render_template("index.html", panels=PANELS)

@app.route("/api/latest")
def api_latest():
    """
    Return latest reading per panel and small history for charts.
    Response JSON:
    {
      "latest": { panel_name: {power, efficiency, temperature, status, timestamp}, ... },
      "history": { panel_name: [ {timestamp, power, efficiency, temperature, status}, ... ] }
    }
    """
    db = get_db()
    c = db.cursor()
    latest = {}
    history = {}
    for panel in PANELS:
        # latest reading
        c.execute("SELECT * FROM readings WHERE panel_name = ? ORDER BY timestamp DESC LIMIT 1", (panel,))
        row = c.fetchone()
        if row:
            latest[panel] = dict(row)
        else:
            latest[panel] = None
        # recent history for charting
        c.execute("SELECT timestamp, power_w, efficiency_pct, temperature_c, status FROM readings WHERE panel_name = ? ORDER BY timestamp DESC LIMIT ?", (panel, HISTORY_POINTS))
        rows = c.fetchall()
        # return in chronological order
        history[panel] = [dict(r) for r in reversed(rows)]
    return jsonify({"latest": latest, "history": history})

@app.route("/export/csv")
def export_csv():
    """
    Export all readings as CSV. This endpoint returns a CSV file for download.
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, panel_name, power_w, efficiency_pct, temperature_c, status, timestamp FROM readings ORDER BY timestamp ASC")
    rows = c.fetchall()
    conn.close()

    # Build CSV in-memory
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "panel_name", "power_w", "efficiency_pct", "temperature_c", "status", "timestamp"])
    for r in rows:
        writer.writerow(r)
    csv_data = output.getvalue()
    output.close()

    # Return as attachment
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename=solar_readings_{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}.csv"}
    )

# -----------------------
# App startup: init DB and start simulation thread
# -----------------------
if __name__ == "__main__":
    init_db()
    # Start simulation background thread
    stop_event = threading.Event()
    sim_thread = threading.Thread(target=simulation_loop, args=(stop_event,), daemon=True)
    sim_thread.start()
    # Run Flask app (local-only)
    try:
        # debug=False to be closer to production behavior; accessible only on localhost
        app.run(host="127.0.0.1", port=5000, debug=False)
    finally:
        # signal thread to stop on shutdown
        stop_event.set()
        sim_thread.join(timeout=2)