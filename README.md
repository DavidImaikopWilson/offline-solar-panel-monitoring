# Offline Solar Panel Monitoring System

A local-only dashboard that simulates three solar panels and monitors their health
in real time. The project is designed to work entirely offline — no external
services, CDNs, or cloud dependencies.

The core idea is **prevention over cure**: readings are classified as
**normal**, **warning** (intervene before failure), or **fault** (immediate
attention required), so degrading panels can be flagged before they fail.

## Features

- Simulated readings for 3 panels (power, efficiency, temperature)
- Background thread writes a new reading for every panel every 5 seconds
- Health classification with configurable thresholds
- Live dashboard with status cards and per-panel canvas charts
- Auto-refresh every 4 seconds
- REST API for latest readings and history
- One-click CSV export of all stored readings
- Data persisted in a local SQLite database

## Tech Stack

- Python 3 / Flask
- SQLite
- Vanilla HTML, CSS, and JavaScript (no frontend frameworks or external libraries)

## Project Structure

```
.
├── project/
│   ├── app.py              # Flask app, simulation loop, API endpoints
│   └── templates/
│       └── index.html      # Dashboard page
├── static/
│   ├── script.js           # Polling, rendering, canvas charts
│   └── style.css           # Dashboard styling
├── database.db             # Created at runtime (not committed)
├── requirements.txt
└── README.md
```

## Getting Started

1. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

2. **Run the app**

   ```bash
   cd project
   python app.py
   ```

   The database (`database.db`) is created automatically on first run.

3. **Open the dashboard**

   Visit <http://127.0.0.1:5000> in your browser.

## API Endpoints

| Endpoint       | Description                                                            |
| -------------- | ---------------------------------------------------------------------- |
| `/`            | Dashboard page                                                         |
| `/api/latest`  | Latest reading per panel plus recent history for charts (JSON)         |
| `/export/csv`  | Download all readings as a CSV file                                    |

### Health Thresholds

Configured in `project/app.py` under `THRESHOLDS`:

| Status  | Condition                                                                 |
| ------- | ------------------------------------------------------------------------- |
| Fault   | efficiency ≤ 50%, temperature ≥ 75 °C, or power ≤ 5 W                      |
| Warning | efficiency ≤ 70% or temperature ≥ 55 °C                                    |
| Normal  | otherwise                                                                  |

## Notes

- The data is **simulated** for demonstration purposes; occasional degrading
  events deliberately trigger warning and fault states.
- Inverter and battery sections in the UI are intentional placeholders for
  future work.
- Everything runs locally — no internet connection is required.

## Author

Imaikop Wilson David
