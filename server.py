"""
server.py - Minimal Flask server for Render.com
Keeps the instance alive and exposes a /run endpoint to trigger sync manually.
The cron job hits /cron every day to run the stock sync.
"""
import os
import threading
import subprocess
from flask import Flask, jsonify
from datetime import datetime

app = Flask(__name__)
last_run = {"status": "never", "time": None, "log": ""}
running = [False]

def run_sync():
    running[0] = True
    last_run["time"] = datetime.utcnow().isoformat()
    last_run["status"] = "running"
    try:
        result = subprocess.run(
            ["python", "stock_sync.py"],
            capture_output=True, text=True, timeout=3600
        )
        last_run["log"]    = result.stdout[-3000:] + result.stderr[-1000:]
        last_run["status"] = "success" if result.returncode == 0 else f"exit {result.returncode}"
    except Exception as e:
        last_run["status"] = f"error: {e}"
        last_run["log"]    = str(e)
    finally:
        running[0] = False

@app.route("/")
def index():
    return jsonify({
        "service": "Stuttgart Spares Stock Sync",
        "last_run": last_run,
        "running": running[0],
    })

@app.route("/cron")
def cron():
    if running[0]:
        return jsonify({"status": "already running"}), 200
    threading.Thread(target=run_sync, daemon=True).start()
    return jsonify({"status": "started", "time": datetime.utcnow().isoformat()})

@app.route("/status")
def status():
    return jsonify(last_run)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
