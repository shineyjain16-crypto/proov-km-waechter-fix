# service_radar.py
# ServiceRadar: a ranking of the fleet by service risk, built on the KM-Waechter code.
#
# READ THIS FIRST: the risk score is a RANKING AID, not a proven breakdown prediction. It helps the
# fleet team decide which cars to look at first. It was built from the same 120 historical cars it
# ranks, so it has not been tested on new cars.
#
# Run it with:  python service_radar.py   then open  http://127.0.0.1:8000/   (nothing to install)

import contextlib
import html
import io
import math
import os
from http.server import BaseHTTPRequestHandler, HTTPServer


from analyze import add_risk_scores, compare_columns, load_cars, usable_columns
from fleet_report import fleet_summary
from km_wachter import SERVICE_INTERVAL_KM, needs_service, wear_percent

EARLY_WARNING_RISK = 60.0               # PROVISIONAL: risk at or above this, not yet flagged by the 80% rule
HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fleet_history.csv")
HOST = "127.0.0.1"
PORT = 8000

STYLE = """
body { font-family: sans-serif; margin: 2rem; color: #222; }
.note { background: #fff8e1; border-left: 4px solid #f9a825; padding: .6rem 1rem; max-width: 60rem; }
.strip { display: flex; gap: 1rem; margin: 1.2rem 0; }
.card { border: 1px solid #ccc; border-radius: 6px; padding: .6rem 1.2rem; }
.card b { display: block; font-size: 1.6rem; }
table { border-collapse: collapse; }
th, td { border-bottom: 1px solid #ddd; padding: .3rem .8rem; text-align: right; }
th:nth-child(2), td:nth-child(2) { text-align: left; }
tr.early { background: #ffe0b2; }
.bar { display: inline-block; width: 100px; height: .7rem; background: #eee; vertical-align: middle; }
.bar span { display: block; height: 100%; background: #c62828; }
.bar.wear span { background: #1565c0; }
"""


def to_fleet_car(car: dict) -> dict:
    """Turn a history row into the car shape used by km_wachter and fleet_report."""
    return {
        "id": car["car_id"],
        "odometer": car["odometer_km"],
        "last_service_km": car["odometer_km"] - car["km_since_service"],
    }


def build_radar(cars: list[dict]) -> list[dict]:
    """Return one row per car, highest risk first. The input cars are not changed."""
    cars = [dict(car) for car in cars]
    broke_count = sum(car["broke_down"] for car in cars)
    if broke_count < 2 or len(cars) - broke_count < 2:
        raise ValueError("Need at least 2 cars that broke down and 2 that did not.")

    with contextlib.redirect_stdout(io.StringIO()):     # compare_columns prints a table; hide it
        effects = compare_columns(cars)
    add_risk_scores(cars, usable_columns(cars, effects))

    rows = []
    for car in cars:
        flagged = needs_service(to_fleet_car(car))
        rows.append({
            "car_id": car["car_id"],
            "risk": car["risk"],
            "wear": wear_percent(car["km_since_service"], SERVICE_INTERVAL_KM),
            "km_since_service": car["km_since_service"],
            "flagged": flagged,
            "early_warning": car["risk"] >= EARLY_WARNING_RISK and not flagged,
            "broke_down": car["broke_down"] == 1,
        })
    return sorted(rows, key=lambda row: row["risk"], reverse=True)


def number(value: float, spec: str) -> str:
    """Format value as a number for the page. Text, NaN and infinity raise, so they never reach the HTML."""
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"not a finite number: {value}")
    return format(value, spec)


def whole(value: float) -> str:
    """Format value as a whole number (a count or a rank). Text, NaN, infinity and fractions raise."""
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"not a finite number: {value}")
    if value != int(value):
        raise ValueError(f"not a whole number: {value}")
    return str(int(value))


BAR_KINDS = ("risk", "wear")


def bar(value: float, kind: str) -> str:
    """Return a small bar for value. The bar stops at 0 and 100; the number beside it is not capped."""
    if kind not in BAR_KINDS:
        raise ValueError(f"unknown bar kind: {kind!r}")
    value = float(value)
    width = 0.0 if math.isnan(value) else min(max(value, 0.0), 100.0)
    return f'<span class="bar {kind}"><span style="width:{width:.0f}%"></span></span>'


def render_page(rows: list[dict], summary: dict) -> str:
    """Return the ServiceRadar page as HTML. Text is escaped and every number is formatted as a number."""
    table_rows = []
    for rank, row in enumerate(rows, start=1):
        table_rows.append(
            f'<tr class="{"early" if row["early_warning"] else ""}">'
            f"<td>{whole(rank)}</td>"
            f"<td>{html.escape(str(row['car_id']))}</td>"
            f"<td>{bar(row['risk'], 'risk')} {number(row['risk'], '.1f')}</td>"
            f"<td>{bar(row['wear'], 'wear')} {number(row['wear'], '.1f')}%</td>"
            f"<td>{number(row['km_since_service'], ',.0f')}</td>"
            f"<td>{'FLAGGED' if row['flagged'] else '-'}</td>"
            f"<td>{'EARLY' if row['early_warning'] else ''}</td>"
            f"<td>{'yes' if row['broke_down'] else 'no'}</td>"
            f"</tr>"
        )
    rows_html = "".join(table_rows)
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>ServiceRadar</title><style>{STYLE}</style></head>
<body>
<h1>ServiceRadar</h1>
<p class="note"><b>The risk score is a ranking aid, not a proven breakdown prediction.</b>
It ranks the {whole(summary['count'])} historical cars so the fleet team knows whom to look at first.
It was built from these same cars and has not been tested on new ones. "EARLY" marks cars with a
risk of {number(EARLY_WARNING_RISK, '.0f')} or more that the 80% service rule has not flagged yet; this
cut-off is provisional.</p>
<div class="strip">
<div class="card"><b>{whole(summary['count'])}</b>cars</div>
<div class="card"><b>{whole(summary['due'])}</b>due under the 80% rule</div>
<div class="card"><b>{number(summary['average_wear'], '.1f')}%</b>average wear</div>
<div class="card"><b>{whole(summary['early_warning'])}</b>early warnings</div>
</div>
<table>
<tr><th>Rank</th><th>Car</th><th>Risk (0-100)</th><th>Wear</th><th>km since service</th>
<th>80% rule</th><th>Early warning</th><th>Broke down (history)</th></tr>
{rows_html}
</table>
</body>
</html>
"""


def build_page(path: str = HISTORY_FILE) -> str:
    """Read the history file and return the finished page."""
    cars = load_cars(path)
    rows = build_radar(cars)
    summary = fleet_summary([to_fleet_car(car) for car in cars])
    summary["early_warning"] = sum(row["early_warning"] for row in rows)
    return render_page(rows, summary)


class RadarHandler(BaseHTTPRequestHandler):
    """Serve the radar page at / and answer 404 everywhere else. Only GET is supported."""

    def do_GET(self) -> None:
        if self.path.split("?", 1)[0] not in ("/", "/index.html"):
            self.send_error(404)
            return
        try:
            status, content_type, body = 200, "text/html; charset=utf-8", build_page().encode("utf-8")
        except Exception as error:          # a bad history file must not drop the connection silently
            self.log_error("could not build the page: %s: %s", type(error).__name__, error)
            status, content_type = 500, "text/plain; charset=utf-8"
            body = b"ServiceRadar could not build the page. See the terminal for details.\n"
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def make_server(port: int = PORT) -> HTTPServer:
    """Create the web server, bound to this computer only (127.0.0.1)."""
    return HTTPServer((HOST, port), RadarHandler)


def main() -> None:
    """Start the local web server and keep it running until Ctrl+C."""
    try:
        server = make_server()
    except OSError as error:
        raise SystemExit(
            f"ServiceRadar could not start on http://{HOST}:{PORT}/ ({error}). Is it already running?"
        ) from error
    print(f"ServiceRadar is running at http://{HOST}:{PORT}/   (press Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
