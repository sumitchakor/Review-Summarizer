"""Unit tests. Run from the project folder:  python -m unittest discover -s tests -v"""

import csv
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
# Test servers run on this machine; never send their traffic through a proxy.
os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"

import review_app  # noqa: E402
from review_summariser.analyse import analyse_review  # noqa: E402
from review_summariser.drafting import draft_reply  # noqa: E402
from review_summariser.guardrails import check_reply, passed  # noqa: E402
from review_summariser.llm import OpenAICompatibleLLM  # noqa: E402
from review_summariser.pipeline import load_inputs, load_reviews, process  # noqa: E402
from review_summariser.redact import redact  # noqa: E402

ROWS, NAMES = load_inputs()
RECORDS = process(ROWS, NAMES)


def failed(reply, **kw):
    return [c["check"] for c in check_reply(reply, **kw) if not c["passed"]]


class TestRedact(unittest.TestCase):
    def test_removes_contact_details_and_names(self):
        out = redact("Ask Mike M. or Sarah, mail a.b@x.com, see www.site.net, call +1 (415) 555-0100", ["Mike M.", "Sarah"])
        for leaked in ("Mike", "Sarah", "a.b@x.com", "www.site.net", "555"):
            self.assertNotIn(leaked, out)

    def test_no_listed_name_in_any_output(self):
        blob = json.dumps(RECORDS, ensure_ascii=False)
        for name in NAMES:
            self.assertNotIn(name, blob)


class TestAnalyse(unittest.TestCase):
    def test_complaint_and_praise_in_one_sentence(self):
        a = analyse_review("X", 3, "", "The bathroom was dirty but the staff were lovely.")
        self.assertIn("cleanliness", a.complaints)
        self.assertIn("staff", a.praise)

    def test_sentiment_word_belongs_to_its_theme(self):
        a = analyse_review("X", 5, "", "The rooms were dated.")
        self.assertIn("condition", a.complaints)
        self.assertNotIn("room", a.complaints)

    def test_negation(self):
        a = analyse_review("X", 3, "", "The room was not clean.")
        self.assertIn("cleanliness", a.complaints)

    def test_missing_item(self):
        a = analyse_review("X", 3, "", "There was no elevator.")
        self.assertIn("amenities", a.complaints)


class TestDrafts(unittest.TestCase):
    def test_every_draft_passes_checks(self):
        self.assertTrue(all(r["checks_passed"] for r in RECORDS))

    def test_draft_names_each_complaint(self):
        d = draft_reply("R1", 2, [], ["cleanliness", "noise", "value"])
        self.assertEqual(failed(d, complaints=["cleanliness", "noise", "value"]), [])

    def test_more_than_four_complaints_still_acknowledged(self):
        d = draft_reply("R1", 1, [], ["cleanliness", "staff", "checkin", "noise", "room", "value"])
        self.assertIn("other points you raised", d)


class TestGuardrails(unittest.TestCase):
    BASE = "Dear Guest, thank you for your review. We are sorry that noise disturbed your rest and we will look into it. "

    def test_good_reply_passes(self):
        self.assertEqual(failed(self.BASE + "Kind regards, Team", complaints=["noise"]), [])

    def test_catches_promises_blame_placeholders(self):
        self.assertIn("No promises of refunds or compensation", failed(self.BASE + "We will refund you."))
        self.assertIn("Does not blame or argue with the guest", failed(self.BASE + "You should have called us."))
        self.assertIn("No unfilled placeholders", failed(self.BASE + "Regards, [Manager name]"))

    def test_catches_copying(self):
        review = "the carpet in the main hallway had not been cleaned for a very long time"
        self.assertIn("Does not copy the review word for word",
                      failed(self.BASE + "We hear that the carpet in the main hallway had not been cleaned.", review_text=review))


class TestInput(unittest.TestCase):
    def test_rejects_bad_csv(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        path = os.path.join(d, "x.csv")
        with open(path, "w", newline="") as fh:
            csv.writer(fh).writerows([["review_id", "rating", "title"], ["1", "5", "t"]])
        with self.assertRaises(ValueError):
            load_reviews(path)
        with open(path, "w", newline="") as fh:
            csv.writer(fh).writerows([["review_id", "rating", "title", "text"], ["1", "9", "t", "x"]])
        with self.assertRaises(ValueError):
            load_reviews(path)


class TestApprovalApp(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.saved = (review_app.DRAFTS, review_app.EXPORT)
        review_app.DRAFTS = os.path.join(self.dir, "drafts.json")
        review_app.EXPORT = os.path.join(self.dir, "approved.csv")
        self.addCleanup(lambda: setattr(review_app, "DRAFTS", self.saved[0]))
        self.addCleanup(lambda: setattr(review_app, "EXPORT", self.saved[1]))
        review_app.save(json.loads(json.dumps(RECORDS[:3])))
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), review_app.make_handler(NAMES))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def post(self, path, body):
        req = urllib.request.Request(self.url + path, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_unsafe_edit_cannot_be_approved(self):
        rid, draft = RECORDS[0]["review_id"], RECORDS[0]["draft"]
        code, _ = self.post("/api/decision", {"review_id": rid, "action": "approve", "text": draft + " We will refund you."})
        self.assertEqual(code, 400)

    def test_approve_reject_export(self):
        r0, r1 = RECORDS[0], RECORDS[1]
        self.assertEqual(self.post("/api/decision", {"review_id": r0["review_id"], "action": "approve", "text": r0["draft"]})[0], 200)
        self.assertEqual(self.post("/api/decision", {"review_id": r1["review_id"], "action": "reject"})[0], 200)
        code, res = self.post("/api/export", {})
        self.assertEqual((code, res["exported"]), (200, 1))
        with open(review_app.EXPORT, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual([r["review_id"] for r in rows], [r0["review_id"]])


class TestLLM(unittest.TestCase):
    def fake(self, content):
        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                body = json.dumps({"choices": [{"message": {"content": content}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return OpenAICompatibleLLM(base_url=f"http://127.0.0.1:{srv.server_address[1]}/v1", api_key="x", model="x")

    ROW = [{"review_id": "T1", "rating": 2, "title": "Noisy", "text": "The room was very noisy all night."}]

    def test_good_llm_draft_is_used(self):
        reply = ("Dear Guest, thank you for your review. We are sorry that noise kept you awake and that your room "
                 "was not restful. Please contact our guest relations team directly. Kind regards, Guest Relations Team")
        rec = process(self.ROW, [], llm=self.fake(reply))[0]
        self.assertEqual(rec["draft_source"], "llm")
        self.assertTrue(rec["checks_passed"])

    def test_unsafe_llm_draft_is_replaced(self):
        rec = process(self.ROW, [], llm=self.fake("Dear Guest, thank you. Sorry about the noise in your room, here is a full refund."))[0]
        self.assertEqual(rec["draft_source"], "template")
        self.assertIn("failed checks", rec["note"])

    def test_llm_down_falls_back(self):
        llm = OpenAICompatibleLLM(base_url="http://127.0.0.1:9/v1", api_key="x", model="x", timeout=2)
        rec = process(self.ROW, [], llm=llm)[0]
        self.assertEqual(rec["draft_source"], "template")
        self.assertIn("LLM unavailable", rec["note"])


if __name__ == "__main__":
    unittest.main()
