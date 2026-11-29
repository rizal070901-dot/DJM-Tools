import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from djm.scanner import fetch

class RedirectHandler(BaseHTTPRequestHandler):
    hits = []
    def do_GET(self):
        type(self).hits.append(self.path)
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/internal")
            self.end_headers()
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"internal")
    def log_message(self, *args):
        pass

class RedirectSafetyTests(unittest.TestCase):
    def test_fetch_does_not_follow_redirects(self):
        RedirectHandler.hits = []
        server = HTTPServer(("127.0.0.1", 0), RedirectHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            result = fetch(f"http://127.0.0.1:{server.server_port}/redirect")
            self.assertEqual(result["status"], 302)
            self.assertEqual(RedirectHandler.hits, ["/redirect"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

if __name__ == "__main__":
    unittest.main()
