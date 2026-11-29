"""Validasi target dan pembatasan jaringan untuk DJM-Tools."""
import ipaddress
import socket
from urllib.parse import urlparse

ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_PORTS = {80, 443, 8080, 8443}

def normalize_target(value: str, allow_lab: bool = False) -> str:
    value = (value or "").strip()
    if not value:
        raise ValueError("Target wajib diisi.")
    if "://" not in value:
        value = "https://" + value
    p = urlparse(value)
    if p.scheme not in ALLOWED_SCHEMES or not p.hostname:
        raise ValueError("Hanya URL HTTP/HTTPS yang valid yang didukung.")
    if p.username or p.password:
        raise ValueError("URL tidak boleh memuat username/password.")
    port = p.port or (443 if p.scheme == "https" else 80)
    if port not in ALLOWED_PORTS and not (allow_lab and port == 8766):
        raise ValueError("Port target tidak termasuk daftar yang diizinkan.")
    return value.rstrip("/")

def resolve_public_target(url: str):
    p = urlparse(normalize_target(url, allow_lab=True))
    host = p.hostname
    try:
        rows = socket.getaddrinfo(host, p.port or (443 if p.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError(f"DNS gagal: {exc}")
    ips = sorted({row[4][0] for row in rows})
    if not ips:
        raise ValueError("Target tidak memiliki alamat IP.")
    for raw in ips:
        ip = ipaddress.ip_address(raw)
        if not ip.is_global:
            raise ValueError("Target mengarah ke IP privat/lokal/nonpublik. Gunakan mode laboratorium lokal.")
    return p, ips

def validate_lab_target(url: str):
    p = urlparse(normalize_target(url, allow_lab=True))
    host = (p.hostname or "").lower()
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Mode laboratorium hanya menerima localhost.")
    return p
