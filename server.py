"""OnboardX web app. No extra packages needed (standard library only).

    python server.py              start and open the browser
    python server.py --port 9000  use another port
"""
from __future__ import annotations

import argparse
import json
import os
import threading
import webbrowser
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from graph import build_app, run_onboarding
from knowledge_base import get_kb
from samples import get_samples
from ui_helpers import SCENARIO_TEXT, blank_applicant, present

WEB = Path(__file__).parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml"}


# ----------------------------------------------------------------- API logic
def api_status() -> dict:
    return {
        "engine": build_app().engine,
        "retrieval": get_kb().backend,
        "slack_live": bool(os.getenv("N8N_WEBHOOK_URL")),
        "claude_summaries": bool(os.getenv("ANTHROPIC_API_KEY")),
    }


def api_samples() -> list[dict]:
    out = []
    for (icon, title, blurb), applicant in zip(SCENARIO_TEXT, get_samples().values()):
        out.append({"icon": icon, "title": title, "blurb": blurb, "applicant": applicant})
    out.append({
        "icon": "✍️", "title": "Enter my own",
        "blurb": "Fill in the details yourself with any customer you like.",
        "applicant": blank_applicant(),
    })
    return out


class BadRequest(Exception):
    pass


def api_check(applicant: dict) -> dict:
    if not isinstance(applicant, dict):
        raise BadRequest("Send the application as a JSON object.")
    if not str(applicant.get("name", "")).strip():
        raise BadRequest("Please enter the customer's name.")
    try:
        date.fromisoformat(applicant.get("dob", ""))
    except ValueError:
        raise BadRequest("Please enter a valid date of birth.")
    for d in applicant.get("documents", []):
        for key in ("expiry", "issue_date"):
            if d.get(key):
                try:
                    date.fromisoformat(d[key])
                except ValueError:
                    raise BadRequest(f"Invalid date for {d.get('type')}.")
    try:
        applicant["expected_monthly_volume"] = int(applicant.get("expected_monthly_volume") or 0)
    except (TypeError, ValueError):
        raise BadRequest("Monthly amount must be a number.")
    return present(run_onboarding(applicant))


# ----------------------------------------------------------------- HTTP layer
class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # quiet console
        pass

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, data) -> None:
        self._send(code, json.dumps(data).encode("utf-8"), "application/json")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/status":
            return self._json(200, api_status())
        if path == "/api/samples":
            return self._json(200, api_samples())
        name = "index.html" if path in ("/", "") else path.lstrip("/")
        f = (WEB / name).resolve()
        if WEB.resolve() in f.parents and f.is_file():
            return self._send(200, f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"))
        self._json(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/api/check":
            return self._json(404, {"error": "Not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            applicant = json.loads(self.rfile.read(length) or b"{}")
            return self._json(200, api_check(applicant))
        except BadRequest as e:
            return self._json(400, {"error": str(e)})
        except json.JSONDecodeError:
            return self._json(400, {"error": "That was not valid JSON."})
        except Exception as e:  # never crash the demo
            return self._json(500, {"error": f"Something went wrong: {e.__class__.__name__}: {e}"})


def make_server(port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args()

    server = None
    for port in range(args.port, args.port + 20):
        try:
            server = make_server(port)
            break
        except OSError:
            continue
    if server is None:
        raise SystemExit("Could not find a free port.")

    url = f"http://127.0.0.1:{server.server_address[1]}"
    s = api_status()
    print(f"OnboardX running at {url}")
    print(f"  Agent engine: {s['engine']} | Policy search: {s['retrieval']} | Slack: {'live' if s['slack_live'] else 'demo mode'}")
    print("  Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
