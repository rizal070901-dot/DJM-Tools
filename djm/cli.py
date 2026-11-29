import argparse, json, sys
from .scanner import run_scan
from .database import save_scan, recent_scans, get_scan, create_project, projects
from .lab import serve

def main():
    p=argparse.ArgumentParser(prog="djm",description="DJM-Tools v3.0 — audit keamanan web berizin")
    sub=p.add_subparsers(dest="cmd")
    s=sub.add_parser("scan",help="Jalankan audit non-destruktif")
    s.add_argument("target");s.add_argument("--lab",action="store_true",help="Izinkan localhost untuk lab bawaan")
    s.add_argument("--izin",required=True,help="Nomor/rujukan izin atau pernyataan singkat otorisasi")
    sub.add_parser("history",help="Lihat riwayat pemindaian")
    g=sub.add_parser("show",help="Tampilkan laporan dari database");g.add_argument("id",type=int)
    l=sub.add_parser("lab",help="Jalankan lab lokal");l.add_argument("--port",type=int,default=8766)
    a=sub.add_parser("project-add",help="Daftarkan proyek berizin");a.add_argument("name");a.add_argument("target");a.add_argument("--izin",required=True)
    sub.add_parser("projects",help="Daftar proyek")
    args=p.parse_args()
    if args.cmd=="scan":
        if len(args.izin.strip())<4: p.error("--izin harus menjelaskan otorisasi (minimal 4 karakter).")
        try:
            report=run_scan(args.target,mode="lab" if args.lab else "public"); sid=save_scan(report)
            print(json.dumps({"scan_id":sid,"summary":report["summary"],"findings":report["findings"]},indent=2,ensure_ascii=False))
            print(f"\nLaporan tersimpan di database (ID {sid}).")
        except Exception as e: print(f"Pemindaian gagal: {e}",file=sys.stderr);sys.exit(2)
    elif args.cmd=="history": print(json.dumps(recent_scans(),indent=2,ensure_ascii=False))
    elif args.cmd=="show":
        r=get_scan(args.id);print(json.dumps(r,indent=2,ensure_ascii=False) if r else "ID tidak ditemukan.")
    elif args.cmd=="lab": serve(port=args.port)
    elif args.cmd=="project-add": print("Proyek dibuat dengan ID",create_project(args.name,args.target,args.izin))
    elif args.cmd=="projects": print(json.dumps(projects(),indent=2,ensure_ascii=False))
    else: p.print_help()
if __name__=="__main__": main()
