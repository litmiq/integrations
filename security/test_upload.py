import base64, json, os, subprocess, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

TOOL = str(Path(__file__).with_name("litmiq_upload.py"))


class T(unittest.TestCase):
    def test_uploads(self):
        got = []

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b'{"bomFormat":"CycloneDX","specVersion":"1.6"}')
            def take(self):
                got.append((self.command, self.path, dict(self.headers), self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(200); self.end_headers(); self.wfile.write(b'{"token":"abc","test_id":7}')
            do_PUT = do_POST = take
        s = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
        b = "http://127.0.0.1:%d" % s.server_port
        env = dict(os.environ, DTRACK_URL=b, DTRACK_API_KEY="k", DEFECTDOJO_URL=b, DEFECTDOJO_TOKEN="t", LITMIQ_API=b)
        run = lambda *a, **e: subprocess.run([sys.executable, TOOL, *a], env=dict(env, **e), capture_output=True, text=True)
        r = run("dependency-track", "--repo", "acme/mcp"); self.assertEqual(r.returncode, 0, r.stderr)
        m, p, h, d = got[0]; d = json.loads(d)
        self.assertEqual((m, p, d["projectName"], d["autoCreate"]), ("PUT", "/api/v1/bom", "acme/mcp", True)); self.assertIn(b"CycloneDX", base64.b64decode(d["bom"]))
        with tempfile.NamedTemporaryFile("w", suffix=".sarif") as f:
            f.write('{"version":"2.1.0","runs":[]}'); f.flush()
            r = run("defectdojo", "--sarif", f.name, "--product", "Agents"); self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotEqual(run("dependency-track", "--bom", f.name, "--name", "x").returncode, 0)
        m, p, h, d = got[1]
        self.assertEqual((m, p, h["Authorization"]), ("POST", "/api/v2/reimport-scan/", "Token t")); self.assertIn(b'name="scan_type"\r\n\r\nSARIF', d); self.assertIn(b"litmiq-results.sarif", d)
        self.assertNotEqual(run("dependency-track", "--repo", "a/b", DTRACK_URL="http://evil.example").returncode, 0)
        s.shutdown(); s.server_close()


if __name__ == "__main__":
    unittest.main()
