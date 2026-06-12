"""
server.py - Flask server for Render.com
Runs stock_sync.py as a subprocess and captures all output.
"""
import os
import threading
import subprocess
from flask import Flask, jsonify, Response
from datetime import datetime

app = Flask(__name__)

state = {
    "status": "idle",
    "started": None,
    "finished": None,
    "log": "",
    "returncode": None,
}
running = threading.Lock()

def run_sync():
    state["status"]  = "running"
    state["started"] = datetime.now().isoformat()
    state["log"]     = ""
    state["returncode"] = None

    proc = subprocess.Popen(
        ["python", "-u", "stock_sync.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    lines = []
    for line in proc.stdout:
        lines.append(line)
        # Keep last 200 lines
        if len(lines) > 200:
            lines.pop(0)
        state["log"] = "".join(lines)

    proc.wait()
    state["returncode"] = proc.returncode
    state["status"]     = "success" if proc.returncode == 0 else f"exit {proc.returncode}"
    state["finished"]   = datetime.now().isoformat()
    running.release()

@app.route("/")
def index():
    return jsonify({
        "service": "Stuttgart Spares Stock Sync",
        "status":  state["status"],
        "started": state["started"],
        "finished":state["finished"],
        "returncode": state["returncode"],
    })

@app.route("/cron")
def cron():
    if not running.acquire(blocking=False):
        return jsonify({"status": "already running"}), 200
    threading.Thread(target=run_sync, daemon=True).start()
    return jsonify({"status": "started", "time": datetime.now().isoformat()})

@app.route("/log")
def log():
    return Response(state["log"] or "(no output yet)", mimetype="text/plain")

@app.route("/status")
def status():
    return jsonify({
        "status":     state["status"],
        "started":    state["started"],
        "finished":   state["finished"],
        "returncode": state["returncode"],
        "log_tail":   state["log"][-2000:],
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
