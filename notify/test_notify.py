"""Checks each request against the shape in the vendor's public API documentation, and the change logic against a local server."""
import base64, json, os, sys, tempfile, threading, unittest, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import litmiq_notify as N

RAW = {"full_name": "acme/mcp", "grade": "C", "score": 70, "severity_counts": {"critical": 0, "high": 1, "medium": 1, "low": 0}, "scorecard_url": "https://litmiq.com/score/acme/mcp/",
       "findings": [{"rule_id": "EXEC-004", "severity": "high", "category": "execution", "title": "subprocess called with shell=True", "file": "a/@channel<b>.py", "line": 3, "fix": "Use a list."},
                    {"rule_id": "EXEC-005", "severity": "medium", "category": "execution", "title": "Imports subprocess", "file": "a.py", "line": 1, "fix": "Check."}]}
ENV = dict(SPLUNK_HEC_URL="https://splunk.example:8088", SPLUNK_HEC_TOKEN="t", DD_API_KEY="k", ELASTIC_URL="https://es.example", ELASTIC_API_KEY="e", LOKI_URL="https://loki.example", LOKI_USER="1", LOKI_TOKEN="x",
           GRAFANA_URL="https://g.example", GRAFANA_TOKEN="g", SENTRY_DSN="https://abc@o1.ingest.sentry.io/42", TELEGRAM_BOT_TOKEN="1:a_b", TELEGRAM_CHAT_ID="-5", MATTERMOST_WEBHOOK_URL="https://mm.example/hooks/x",
           GOOGLE_CHAT_WEBHOOK_URL="https://chat.googleapis.com/v1/spaces/A/messages?key=k&token=t", ZULIP_URL="https://a.zulipchat.com", ZULIP_BOT_EMAIL="b@a", ZULIP_API_KEY="z", ZULIP_CHANNEL="security",
           SERVICENOW_INSTANCE="dev1", SERVICENOW_USER="u", SERVICENOW_PASSWORD="p", ASANA_TOKEN="a", ASANA_PROJECT="9", NOTION_TOKEN="n", NOTION_PAGE_ID="pid")


class Shapes(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(os.environ, ENV); p.start(); self.addCleanup(p.stop)
        self.r = N.shape(RAW)

    def go(self, name):
        u, h, b = N.TO[name](self.r); return u, h, b

    def test_all_https_and_no_mentions(self):
        for n in N.TO:
            u, h, b = self.go(n)
            self.assertTrue(u.startswith("https://"), n); self.assertNotIn(b"@channel", b, n); self.assertNotIn(b"<b>", b, n)

    def test_splunk(self):
        u, h, b = self.go("splunk"); ev = [json.loads(x) for x in b.split(b"\n")]
        self.assertEqual((u, h["Authorization"], len(ev)), ("https://splunk.example:8088/services/collector/event", "Splunk t", 3)); self.assertEqual(ev[1]["event"]["rule_id"], "EXEC-004")

    def test_datadog(self):
        u, h, b = self.go("datadog"); self.assertEqual(u, "https://http-intake.logs.datadoghq.com/api/v2/logs"); self.assertEqual(json.loads(b)[1]["status"], "error")
        with mock.patch.dict(os.environ, DD_SITE="evil.example"), self.assertRaises(N.Problem): self.go("datadog")

    def test_elastic(self):
        l = self.go("elastic")[2].split(b"\n"); self.assertEqual(l[-1], b""); self.assertEqual(json.loads(l[0]), {"create": {}}); self.assertIn("@timestamp", json.loads(l[1]))

    def test_loki(self):
        s = json.loads(self.go("loki")[2])["streams"]; self.assertEqual(s[0]["stream"]["app"], "litmiq"); self.assertIsInstance(s[0]["values"][0][0], str)

    def test_sentry(self):
        u, h, b = self.go("sentry"); self.assertEqual(u, "https://o1.ingest.sentry.io/api/42/envelope/"); self.assertIn("sentry_key=abc", h["X-Sentry-Auth"]); self.assertEqual(len(b.strip().split(b"\n")), 3)

    def test_others(self):
        self.assertEqual(json.loads(self.go("telegram")[2])["chat_id"], "-5")
        self.assertEqual(urllib.parse.parse_qs(self.go("zulip")[2].decode())["to"], ["security"])
        self.assertEqual(json.loads(self.go("servicenow")[2])["urgency"], "2")
        self.assertEqual(json.loads(self.go("asana")[2])["data"]["projects"], ["9"])
        self.assertEqual(json.loads(self.go("notion")[2])["parent"]["page_id"], "pid")
        self.assertIn("litmiq", json.loads(self.go("grafana")[2])["tags"])

    def test_hosts(self):
        for k, n in (("GOOGLE_CHAT_WEBHOOK_URL", "google-chat"), ("SPLUNK_HEC_URL", "splunk")):
            with mock.patch.dict(os.environ, {k: "http://evil.example/x"}), self.assertRaises(N.Problem): self.go(n)


class Flow(unittest.TestCase):
    def test_change(self):
        got, card, fail = [], dict(RAW), [False]

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(card).encode())
            def do_POST(self):
                b, bad = self.rfile.read(int(self.headers["Content-Length"])), fail[0]
                if not bad: got.append(json.loads(b)["text"])
                self.send_response(500 if bad else 200); self.end_headers()
        s = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d" % s.server_port
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, LITMIQ_API=base, MATTERMOST_WEBHOOK_URL=base + "/hooks/x"):
            run = lambda: N.main(["--repo", "acme/mcp", "--to", "mattermost", "--on", "change", "--state", t + "/s.json"])
            self.assertEqual((run(), run(), got), (0, 0, []))
            card.update(grade="D", score=55); fail[0] = True; self.assertEqual(run(), 1)
            fail[0] = False; self.assertEqual(run(), 0); self.assertIn("grade D (55/100), was C", got[0])
            self.assertEqual((run(), len(got)), (0, 1))
        s.shutdown(); s.server_close()


if __name__ == "__main__":
    unittest.main()
