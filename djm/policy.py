"""Target profiles and authorization guardrails for DJM-Tools."""
from urllib.parse import urlsplit

NASA_VDP_HOSTS = {
    "nasa.gov", "usgeo.gov", "globe.gov",
    "nspires.nasaprs.com", "nsc.nasa.gov",
}

def hostname(target):
    value = (target or "").strip()
    if "://" not in value:
        value = "https://" + value
    host = urlsplit(value).hostname
    if not host:
        raise ValueError("Hostname target tidak valid.")
    return host.lower().rstrip(".")

def validate_scan_profile(target, profile, authorization_note):
    profile = profile.lower().strip()
    host = hostname(target)
    if len((authorization_note or "").strip()) < 4:
        raise ValueError("Catatan izin/rujukan kebijakan wajib diisi.")
    if profile == "nasa-vdp":
        if not any(host == base or host.endswith("." + base) for base in NASA_VDP_HOSTS):
            raise ValueError("Host tidak cocok dengan daftar domain NASA VDP. Periksa scope resmi.")
        raise ValueError(
            "Profil NASA VDP tidak menjalankan pemindaian otomatis. "
            "Kebijakan NASA melarang laporan hasil scan otomatis tanpa demonstrasi "
            "eksploitabilitas. Gunakan alur dokumentasi/manual dan patuhi scope."
        )
    if profile == "go-id":
        if not host.endswith(".go.id"):
            raise ValueError("Profil .go.id hanya menerima hostname yang berakhiran .go.id.")
    elif profile == "com":
        if not host.endswith(".com"):
            raise ValueError("Profil .com hanya menerima hostname yang berakhiran .com.")
    elif profile != "authorized":
        raise ValueError("Profil tidak dikenal.")
    return host
