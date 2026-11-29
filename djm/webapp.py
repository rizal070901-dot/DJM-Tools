import json, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .scanner import run_scan
from .database import save_scan, recent_scans, get_scan, projects, create_project
ROOT=Path(__file__).resolve().parents[1]
PAGE=(ROOT/"web"/"index.html").read_bytes()
class Handler(BaseHTTPRequestHandler):
    def _send(self,status,body,ctype="application/json; charset=utf-8"):
        self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff");self.end_headers()
        self.wfile.write(body if isinstance(body,bytes) else json.dumps(body,ensure_ascii=False).encode())
    def do_GET(self):
        if self.path=="/": return self._send(200,PAGE,"text/html; charset=utf-8")
        if self.path=="/api/history": return self._send(200,recent_scans())
        if self.path=="/api/projects": return self._send(200,projects())
        if self.path.startswith("/api/report/"):
            try: r=get_scan(int(self.path.rsplit("/",1)[1]))
            except ValueError: r=None
            return self._send(200,r) if r else self._send(404,{"error":"Laporan tidak ditemukan."})
        self._send(404,{"error":"Rute tidak ditemukan."})
    def do_POST(self):
        if self.path not in ("/api/scan","/api/project"): return self._send(404,{"error":"Rute tidak ditemukan."})
        try:
            length=int(self.headers.get("Content-Length","0"))
            if length>12000: return self._send(413,{"error":"Permintaan terlalu besar."})
            data=json.loads(self.rfile.read(length) or b"{}")
            if data.get("authorized") is not True or len(str(data.get("authorization_note","")).strip())<4:
                return self._send(403,{"error":"Konfirmasi dan catatan izin wajib diisi."})
            if self.path=="/api/scan":
                report=run_scan(data.get("target",""),mode="lab" if data.get("mode")=="lab" else "public")
                sid=save_scan(report);return self._send(200,{"id":sid,"report":report})
            pid=create_project(str(data.get("name",""))[:100],str(data.get("target",""))[:500],str(data["authorization_note"])[:500])
            return self._send(200,{"id":pid})
        except Exception as e: return self._send(400,{"error":str(e)})
    def log_message(self,*args): pass
def serve(host="127.0.0.1",port=8787,open_browser=True):
    if host not in ("127.0.0.1","localhost","::1"):
        raise ValueError("Dashboard default hanya boleh bind ke loopback.")
    server=ThreadingHTTPServer((host,port),Handler)
    print(f"DJM-Tools v3.0 dashboard: http://{host}:{port}")
    if open_browser: threading.Timer(.7,lambda:webbrowser.open(f"http://{host}:{port}")).start()
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nDashboard dihentikan.")
    finally: server.server_close()
