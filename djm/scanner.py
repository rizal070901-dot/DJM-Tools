"""Pemeriksaan audit non-destruktif. Tidak melakukan eksploitasi."""
import re, socket, ssl
from datetime import datetime, timezone
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from .scope import normalize_target, resolve_public_target, validate_lab_target

COMMON_PORTS = [21,22,25,53,80,110,143,443,445,3306,3389,5432,5900,6379,8080,8443]
SUBDOMAINS = ["www","api","dev","staging","test","mail","cdn","static","blog","shop"]
PATHS = ["/robots.txt","/sitemap.xml","/.well-known/security.txt","/security.txt",
         "/.git/HEAD","/.env","/backup.zip","/phpinfo.php","/server-status","/swagger.json","/openapi.json"]
HEADER_GUIDANCE = {
 "strict-transport-security":("medium","HSTS tidak ditemukan","Pertimbangkan HSTS jika seluruh situs siap menggunakan HTTPS."),
 "content-security-policy":("medium","Content-Security-Policy tidak ditemukan","CSP membantu membatasi sumber konten."),
 "x-content-type-options":("low","X-Content-Type-Options tidak ditemukan","Pertimbangkan nilai nosniff."),
 "referrer-policy":("low","Referrer-Policy tidak ditemukan","Tentukan kebijakan referrer yang sesuai."),
 "permissions-policy":("info","Permissions-Policy tidak ditemukan","Batasi fitur browser yang tidak diperlukan.")
}
def utcnow(): return datetime.now(timezone.utc).isoformat()
def add(findings,severity,title,detail,category="Konfigurasi"):
    findings.append({"severity":severity,"title":title,"detail":detail,"category":category})
class _NoRedirect(HTTPRedirectHandler):
    """Jangan ikuti redirect: setiap hop wajib ditinjau dan divalidasi ulang."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def fetch(url, method="GET", timeout=6, limit=16000):
    req=Request(url,method=method,headers={"User-Agent":"DJM-Tools/3.0 Authorized-Audit","Accept":"*/*"})
    opener=build_opener(_NoRedirect)
    try:
        with opener.open(req,timeout=timeout) as r:
            return {"status":r.status,"headers":dict(r.headers.items()),"body":r.read(limit).decode("utf-8","replace"),"url":r.geturl()}
    except HTTPError as e:
        # HTTP 3xx dikembalikan sebagai metadata; lokasi redirect tidak pernah diminta.
        return {"status":e.code,"headers":dict(e.headers.items()),"body":e.read(limit).decode("utf-8","replace"),"url":e.geturl()}
def check_dns(host):
    out={}
    for kind,typ in [("A",socket.AF_INET),("AAAA",socket.AF_INET6)]:
        try: out[kind]=sorted({x[4][0] for x in socket.getaddrinfo(host,None,typ,socket.SOCK_STREAM)})
        except OSError: out[kind]=[]
    return out
def scan_tls(host,port):
    ctx=ssl.create_default_context()
    with socket.create_connection((host,port),timeout=6) as raw:
        with ctx.wrap_socket(raw,server_hostname=host) as s:
            cert=s.getpeercert()
            return {"version":s.version(),"cipher":s.cipher()[0] if s.cipher() else None,
                    "subject":cert.get("subject"),"issuer":cert.get("issuer"),"not_after":cert.get("notAfter"),"verified":True}
def port_check(host,port,timeout=1.0):
    try:
        with socket.create_connection((host,port),timeout=timeout): return True
    except OSError: return False
def passive_forms(html):
    forms=[]
    for match in re.finditer(r"<form\b([^>]*)>(.*?)</form\s*>",html,re.I|re.S):
        attrs,body=match.group(1),match.group(2)
        action=re.search(r'\baction\s*=\s*["\']([^"\']*)',attrs,re.I)
        method=re.search(r'\bmethod\s*=\s*["\']?([a-z]+)',attrs,re.I)
        forms.append({"action":action.group(1) if action else "",
          "method":(method.group(1).upper() if method else "GET"),
          "has_password":bool(re.search(r'type\s*=\s*["\']password',body,re.I)),
          "csrf_marker_detected":bool(re.search(r"csrf|xsrf|authenticity_token",body,re.I))})
    return forms[:25]
def run_scan(target, mode="public"):
    if mode=="lab":
        parsed=validate_lab_target(target); target=parsed.geturl(); ips=["127.0.0.1"]
    else:
        target=normalize_target(target); parsed,ips=resolve_public_target(target)
    host=parsed.hostname; origin=f"{parsed.scheme}://{parsed.netloc}"; started=utcnow()
    report={"tool":"DJM-Tools","version":"3.0.0","mode":mode,"target":origin,"host":host,
      "resolved_ips":ips,"started_at":started,"checks":{},"findings":[],"limitations":[
      "Pengujian bersifat non-destruktif dan tidak mengeksploitasi kerentanan.",
      "Hasil adalah indikasi awal; false positive/negative mungkin terjadi.",
      "Port dan subdomain yang diperiksa terbatas pada daftar kecil.",
      "Gunakan hanya pada aset milik sendiri atau yang memiliki izin tertulis."]}
    findings=report["findings"]; report["checks"]["dns"]=check_dns(host)
    subs=[]
    if mode=="public":
        for label in SUBDOMAINS:
            name=f"{label}.{host}"
            try:
                found=socket.getaddrinfo(name,None,socket.AF_UNSPEC,socket.SOCK_STREAM)
                subs.append({"name":name,"addresses":sorted({x[4][0] for x in found})})
            except OSError: pass
    report["checks"]["subdomains"]=subs
    try:
        main=fetch(origin+"/"); report["checks"]["http"]={"status":main["status"],"url":main["url"],"headers":main["headers"]}
        h={k.lower():v for k,v in main["headers"].items()}
        for key,(sev,title,detail) in HEADER_GUIDANCE.items():
            if key not in h: add(findings,sev,title,detail,"HTTP")
        if parsed.scheme=="http": add(findings,"high","Target menggunakan HTTP","Koneksi tidak dilindungi TLS.","Transport")
        if "x-frame-options" not in h and "frame-ancestors" not in h.get("content-security-policy","").lower():
            add(findings,"medium","Perlindungan framing tidak terdeteksi","Tinjau X-Frame-Options atau CSP frame-ancestors.","HTTP")
        if h.get("server"): add(findings,"info","Banner server terungkap",h["server"][:120],"Informasi")
        cookies=main["headers"].get("Set-Cookie",main["headers"].get("set-cookie",""))
        if isinstance(cookies,str): cookies=[cookies]
        for cookie in cookies if isinstance(cookies,list) else []:
            name=cookie.split("=")[0]
            if parsed.scheme=="https" and "secure" not in cookie.lower(): add(findings,"low",f"Cookie {name} tanpa Secure","Cookie HTTPS sebaiknya memakai Secure.","Cookie")
            if "httponly" not in cookie.lower(): add(findings,"low",f"Cookie {name} tanpa HttpOnly","Pertimbangkan HttpOnly untuk cookie sesi.","Cookie")
            if "samesite" not in cookie.lower(): add(findings,"info",f"Cookie {name} tanpa SameSite","Tinjau atribut SameSite.","Cookie")
        forms=passive_forms(main["body"]); report["checks"]["forms"]=forms
        for f in forms:
            if f["has_password"] and f["method"]=="GET":
                add(findings,"high","Form kata sandi menggunakan GET","Data sensitif berpotensi masuk URL atau log.","Form")
            if f["method"]=="POST" and not f["csrf_marker_detected"]:
                add(findings,"info","Token CSRF tidak terdeteksi pada form","Pemeriksaan pola HTML saja; verifikasi mekanisme CSRF secara manual.","Form")
        for pattern in [r"SQL syntax.*MySQL",r"Traceback \(most recent call last\)",r"PHP Warning:",r"Uncaught exception"]:
            if re.search(pattern,main["body"],re.I):
                add(findings,"medium","Indikasi pesan debug/error","Halaman memuat pola pesan error teknis.","Informasi"); break
    except Exception as e:
        report["checks"]["http"]={"error":str(e)}; add(findings,"high","Pemeriksaan HTTP gagal",str(e),"Konektivitas")
    if parsed.scheme=="https":
        try: report["checks"]["tls"]=scan_tls(host,parsed.port or 443)
        except Exception as e:
            report["checks"]["tls"]={"error":str(e)}; add(findings,"high","TLS tidak dapat diverifikasi",str(e),"TLS")
    paths=[]
    for path in PATHS:
        try:
            r=fetch(origin+path); paths.append({"path":path,"status":r["status"],"content_type":r["headers"].get("Content-Type","")})
            if path in ["/.git/HEAD","/.env","/backup.zip","/phpinfo.php","/server-status"] and r["status"] in (200,206):
                add(findings,"high",f"Path sensitif merespons {r['status']}",f"{path} dapat diakses. Isi respons tidak disimpan; verifikasi dan batasi akses.","Paparan")
        except Exception as e: paths.append({"path":path,"error":str(e)})
    report["checks"]["public_paths"]=paths
    try:
        opt=fetch(origin+"/","OPTIONS"); cors={k.lower():v for k,v in opt["headers"].items()}
        report["checks"]["http_options"]={"status":opt["status"],"allow":cors.get("allow"),"allow_origin":cors.get("access-control-allow-origin"),"allow_credentials":cors.get("access-control-allow-credentials")}
        if cors.get("access-control-allow-origin")=="*" and cors.get("access-control-allow-credentials","").lower()=="true":
            add(findings,"medium","Konfigurasi CORS perlu ditinjau","Wildcard origin dan credentials memerlukan pemeriksaan konfigurasi lebih lanjut.","CORS")
    except Exception as e: report["checks"]["http_options"]={"error":str(e)}
    ports=[]
    for port in COMMON_PORTS:
        if port_check(ips[0],port): ports.append({"port":port,"open":True})
    report["checks"]["open_common_ports"]=ports; report["finished_at"]=utcnow()
    report["summary"]={"total":len(findings),"high":sum(x["severity"]=="high" for x in findings),
      "medium":sum(x["severity"]=="medium" for x in findings),"low":sum(x["severity"]=="low" for x in findings),
      "info":sum(x["severity"]=="info" for x in findings)}
    return report
