"""Scoped HTTP forward proxy for authorized testing.

HTTP requests are visible and logged. HTTPS CONNECT is passed through as an
opaque TCP tunnel; this module does not decrypt TLS or install a CA certificate.
The listener is loopback-only to avoid exposing an unauthenticated proxy.
"""
from __future__ import annotations

import http.client
import ipaddress
import select
import socket
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

ALLOWED_PORTS = {80, 443, 8080, 8443}
MAX_BODY = 1024 * 1024
MAX_RESPONSE = 2 * 1024 * 1024


def _check_host(host: str, port: int, allowed_hosts: set[str]) -> list[str]:
    host = (host or "").strip(".").lower()
    if not host or host not in allowed_hosts:
        raise ValueError("Host tidak ada dalam allowlist proxy.")
    if port not in ALLOWED_PORTS:
        raise ValueError("Port tidak diizinkan oleh proxy.")
    rows = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    ips = sorted({row[4][0] for row in rows})
    if not ips:
        raise ValueError("Host tidak memiliki alamat IP.")
    for raw in ips:
        if not ipaddress.ip_address(raw).is_global:
            raise ValueError("Proxy menolak alamat IP privat/lokal/nonpublik.")
    return ips


class ScopedProxy:
    def __init__(self, hosts, port=8080):
        normalized = {h.strip().lower().rstrip(".") for h in hosts if h.strip()}
        if not normalized:
            raise ValueError("Allowlist minimal satu hostname wajib diisi.")
        if not 1024 <= int(port) <= 65535:
            raise ValueError("Port listener harus antara 1024 dan 65535.")
        self.allowed_hosts = normalized
        self.port = int(port)
        self.events = deque(maxlen=500)
        self._lock = threading.Lock()
        self._server = None
        self._thread = None

    def log(self, method, host, path, status):
        with self._lock:
            self.events.append({
                "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "method": method, "host": host, "path": path, "status": str(status)
            })

    def recent(self):
        with self._lock:
            return list(self.events)

    def start(self):
        if self._server:
            return
        owner = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *_):
                return

            def _reply(self, code, message):
                body = (message + "\n").encode()
                self.send_response(code)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True

            def do_CONNECT(self):
                host, sep, raw_port = self.path.rpartition(":")
                try:
                    port = int(raw_port) if sep else 443
                    ips = _check_host(host.strip("[]"), port, owner.allowed_hosts)
                    upstream = socket.create_connection((ips[0], port), timeout=8)
                    self.send_response(200, "Connection Established")
                    self.end_headers()
                    owner.log("CONNECT", host, "TLS tunnel (encrypted)", 200)
                    self.connection.settimeout(1.0)
                    upstream.settimeout(1.0)
                    sockets = [self.connection, upstream]
                    deadline = time.time() + 180
                    while time.time() < deadline:
                        readable, _, exceptional = select.select(sockets, [], sockets, 1)
                        if exceptional:
                            break
                        for source in readable:
                            data = source.recv(65536)
                            if not data:
                                return
                            destination = upstream if source is self.connection else self.connection
                            destination.sendall(data)
                except Exception as exc:
                    owner.log("CONNECT", self.path, "", "blocked/error")
                    try:
                        self._reply(403, str(exc))
                    except Exception:
                        pass
                finally:
                    try: upstream.close()
                    except Exception: pass

            def _forward(self):
                parsed = urlsplit(self.path)
                if parsed.scheme not in ("http", "https") or not parsed.hostname:
                    return self._reply(400, "Gunakan absolute URL HTTP melalui proxy.")
                port = parsed.port or (443 if parsed.scheme == "https" else 80)
                try:
                    ips = _check_host(parsed.hostname, port, owner.allowed_hosts)
                    length = int(self.headers.get("Content-Length", "0"))
                    if length < 0 or length > MAX_BODY:
                        return self._reply(413, "Request body melebihi batas 1 MiB.")
                    body = self.rfile.read(length) if length else None
                    conn_cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
                    conn = conn_cls(ips[0], port, timeout=8)
                    path = parsed.path or "/"
                    if parsed.query: path += "?" + parsed.query
                    headers = {k: v for k, v in self.headers.items()
                               if k.lower() not in ("proxy-connection", "connection", "keep-alive", "transfer-encoding")}
                    headers["Host"] = parsed.netloc
                    conn.request(self.command, path, body=body, headers=headers)
                    response = conn.getresponse()
                    data = response.read(MAX_RESPONSE)
                    self.send_response(response.status, response.reason)
                    for key, value in response.getheaders():
                        if key.lower() not in ("transfer-encoding", "connection", "keep-alive", "content-length"):
                            self.send_header(key, value)
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(data)
                    owner.log(self.command, parsed.hostname, path, response.status)
                    conn.close()
                    self.close_connection = True
                except Exception as exc:
                    owner.log(self.command, parsed.hostname or "", parsed.path, "error")
                    self._reply(502, "Upstream gagal atau diblokir: " + str(exc))

            do_GET = _forward
            do_HEAD = _forward
            do_POST = _forward
            do_PUT = _forward
            do_PATCH = _forward
            do_DELETE = _forward
            do_OPTIONS = _forward

        self._server = ThreadingHTTPServer(("127.0.0.1", self.port), Handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop(self):
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
            self._thread = None
