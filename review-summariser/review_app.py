"""Step 2: a person approves, edits or rejects every draft reply.

    python review_app.py          # then open http://127.0.0.1:8000
    python review_app.py --port 8080

Nothing is published by this tool. Approved replies are exported to
output/approved_responses.csv for a person to post. A reply can only be
approved when it passes every automatic check, including after editing.
"""

import argparse
import csv
import json
import os
import sys
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from review_summariser.drafting import addressed
from review_summariser.guardrails import check_reply, passed
from review_summariser.pipeline import DEFAULT_NAMES, ROOT
from review_summariser.redact import load_names

OUT = os.path.join(ROOT, "output")
DRAFTS = os.path.join(OUT, "drafts.json")
EXPORT = os.path.join(OUT, "approved_responses.csv")
PAGE = os.path.join(ROOT, "review_summariser", "static", "app.html")
LOCK = threading.Lock()


def load():
    with open(DRAFTS, encoding="utf-8") as fh:
        return json.load(fh)


def save(records):
    tmp = DRAFTS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(records, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, DRAFTS)


def export(records):
    approved = [r for r in records if r["status"] == "approved"]
    with open(EXPORT, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["review_id", "rating", "review_title", "reply", "edited_by_person", "approved_at"])
        for r in approved:
            w.writerow([r["review_id"], r["rating"], r["title"], r["final_reply"], r.get("edited", False), r.get("decided_at", "")])
    return len(approved)


def make_handler(names):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="application/json"):
            data = body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + ("; charset=utf-8" if "charset" not in ctype else ""))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _body(self):
            length = min(int(self.headers.get("Content-Length", 0)), 100_000)
            return json.loads(self.rfile.read(length) or b"{}")

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                with open(PAGE, encoding="utf-8") as fh:
                    self._send(200, fh.read(), "text/html")
            elif self.path == "/summary":
                path = os.path.join(OUT, "summary.html")
                if os.path.exists(path):
                    with open(path, encoding="utf-8") as fh:
                        self._send(200, fh.read(), "text/html")
                else:
                    self._send(404, "Run python summarise.py first.", "text/plain")
            elif self.path == "/api/drafts":
                with LOCK:
                    self._send(200, load())
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            try:
                body = self._body()
            except ValueError:
                self._send(400, {"error": "invalid JSON"})
                return
            with LOCK:
                records = load()
                if self.path == "/api/export":
                    n = export(records)
                    self._send(200, {"exported": n, "file": "output/approved_responses.csv"})
                    return
                rec = next((r for r in records if r["review_id"] == body.get("review_id")), None)
                if rec is None:
                    self._send(404, {"error": "unknown review_id"})
                    return
                text = str(body.get("text", rec["draft"]))
                checks = check_reply(text, rec["title"] + " " + rec["text"], addressed(rec["complaints"]), names)
                if self.path == "/api/check":
                    self._send(200, {"checks": checks, "passed": passed(checks)})
                    return
                if self.path != "/api/decision":
                    self._send(404, {"error": "not found"})
                    return
                action = body.get("action")
                if action == "approve":
                    if not passed(checks):
                        self._send(400, {"error": "This reply fails a check. Edit it first.", "checks": checks})
                        return
                    rec.update(status="approved", final_reply=text, edited=(text.strip() != rec["draft"].strip()))
                elif action == "reject":
                    rec.update(status="rejected", final_reply="", edited=False)
                elif action == "reset":
                    rec.update(status="pending", final_reply="", edited=False)
                else:
                    self._send(400, {"error": "action must be approve, reject or reset"})
                    return
                rec["decided_at"] = datetime.now().isoformat(timespec="seconds") if action != "reset" else ""
                rec["checks"], rec["checks_passed"] = checks, passed(checks)
                save(records)
                self._send(200, rec)

        def log_message(self, *args):
            pass  # keep review content out of the terminal

    return Handler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    if not os.path.exists(DRAFTS):
        sys.exit("No drafts yet. Run: python summarise.py")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(load_names(DEFAULT_NAMES)))
    print(f"Approval screen: http://127.0.0.1:{args.port}   (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Decisions are saved in output/drafts.json")


if __name__ == "__main__":
    main()
