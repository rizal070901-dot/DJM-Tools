"""Laboratorium lokal berisi skenario edukasi yang sengaja disimulasikan."""
from http.server import BaseHTTPRequestHandler, HTTPServer
HTML = b"""<!doctype html><html><head><title>DJM Local Security Lab</title></head><body>
<h1>DJM Local Security Lab</h1><p>Fixture edukasi: konfigurasi header sengaja dibuat lemah.</p>
<form action='/lab/login' method='GET'><input type='password' name='password'><button>Demo</button></form>
<p>Jangan gunakan pola ini pada aplikasi produksi.</p></body></html>"""
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/lab/health"):
            body=b'{"status":"ok","lab":"local-only"}'
            self.send_response(200);self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body);return
        if self.path.startswith("/"):
            self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(HTML)));self.end_headers();self.wfile.write(HTML);return
        self.send_error(404)
    def log_message(self,*args): pass
def serve(host="127.0.0.1",port=8766):
    if host not in ("127.0.0.1","localhost","::1"):
        raise ValueError("Laboratorium hanya boleh bind ke loopback.")
    server=HTTPServer((host,port),Handler)
    print(f"Laboratorium DJM berjalan di http://{host}:{port} (lokal saja)")
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nLaboratorium dihentikan.")
    finally: server.server_close()
