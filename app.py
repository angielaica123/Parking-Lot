import csv
import io
from contextlib import redirect_stdout
from pathlib import Path

from flask import Flask, jsonify, request, send_file, Response

import parking_garage as pg
from github_sync import save_to_github

app = Flask(__name__)
pg.load()   

def last_time(plate, word):
    for row in reversed(pg.history):
        if row["plate"] == plate and row["activity"].startswith(word):
            return row["date_time"]
    return ""

def state(message=""):
    return jsonify(
        message=message,
        types=pg.TYPES,
        garage=[{"plate": p, "type": pg.types[p]} for p in pg.garage],
        waiting=[{"plate": p, "type": pg.types[p]} for p in pg.waiting],
        records=[
            {
                "plate": p,
                "type": pg.types[p],
                **r,
                "inside": p in pg.garage,
                "last_arrival": max(last_time(p, "Arrived"), last_time(p, "Returned")),
                "last_departure": last_time(p, "Departed"),
            }
            for p, r in pg.records.items()
        ],
        log=pg.history[-100:],
    )

@app.get("/")
def home():
    return send_file(Path(__file__).with_name("index.html"))

@app.get("/style.css")
def stylesheet():
    return send_file(Path(__file__).with_name("style.css"), mimetype="text/css")

@app.get("/state")
def get_state():
    return state()

@app.get("/export/<text>")
def export(text):
    plate = pg.clean_plate(text)
    rows = [r for r in pg.history if r["plate"] == plate]
    if not rows:
        return "No records for that plate number.", 404

    counts = pg.records.get(plate, {"arrivals": 0, "departures": 0})
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Plate number", plate])
    writer.writerow(["Vehicle type", pg.types[plate]])
    writer.writerow(["Total arrivals", counts["arrivals"]])
    writer.writerow(["Total departures", counts["departures"]])
    writer.writerow([])
    writer.writerow(["Date and time", "Vehicle type", "Activity"])
    for r in rows:
        writer.writerow([r["date_time"], r["vehicle_type"], r["activity"]])
    
    save_to_github(plate, output.getvalue())
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={plate}_records.csv"},
    )

@app.post("/<action>")
def move(action):
    if action not in ("arrive", "depart"):
        return state("Unknown action."), 404

    data = request.get_json(silent=True) or {}
    plate = pg.clean_plate(str(data.get("plate", "")))
    if not plate:
        return state("Invalid plate. Use 3 letters and 4 numbers, like ABC1234.")
    if action == "arrive" and data.get("type") not in pg.TYPES:
        return state("Choose a vehicle type.")

    output = io.StringIO()
    before = len(pg.history)
    with redirect_stdout(output):
        if action == "arrive":
            pg.arrive(plate, data["type"])
        else:
            pg.depart(plate)

    lines = [l for l in output.getvalue().splitlines() if not l.startswith("  ")]
    done = [l for l in lines if l.startswith(f"{plate} has ")]
    message = done[0] if done else lines[-1]

    if len(pg.history) > before:
        try:
            pg.save()
        except OSError:
            message += " WARNING: not saved. Close garage_data.csv; the next action will save it."
    return state(message)

if __name__ == "__main__":
    app.run(threaded=False)
