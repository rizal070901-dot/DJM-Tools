"""Aplikasi mandiri DJM-Tools untuk Android dan Linux (Kivy)."""
import threading
from datetime import datetime
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import platform
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.core.window import Window

from .scanner import run_scan
from .database import save_scan, recent_scans, projects, create_project
from .proxy import ScopedProxy
from .policy import validate_scan_profile

BG = (0.035, 0.055, 0.09, 1)
PANEL = (0.07, 0.10, 0.15, 1)
ACCENT = (0.12, 0.78, 0.67, 1)
TEXT = (0.88, 0.92, 0.97, 1)
MUTED = (0.55, 0.63, 0.72, 1)

class DJMApp(App):
    title = "DJM-Tools Ultimate"

    def build(self):
        Window.clearcolor = BG
        self.root_box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        self.proxy_service = None
        header = BoxLayout(size_hint_y=None, height=dp(62), spacing=dp(8))
        brand = BoxLayout(orientation="vertical", spacing=dp(1))
        brand.add_widget(Label(text="[b]DJM-TOOLS[/b]", markup=True, color=ACCENT, halign="left", valign="middle", font_size="22sp"))
        brand.add_widget(Label(text="ULTIMATE  •  AUTHORIZED SECURITY AUDIT", color=MUTED, halign="left", font_size="10sp"))
        header.add_widget(brand)
        self.status = Label(text="HYBRID • LOCAL DATABASE", color=ACCENT, font_size="10sp", size_hint_x=None, width=dp(150))
        header.add_widget(self.status)
        self.root_box.add_widget(header)

        self.target = TextInput(hint_text="https://domain-milikmu.id atau http://127.0.0.1:8766",
            multiline=False, size_hint_y=None, height=dp(48), padding=dp(12),
            background_color=PANEL, foreground_color=TEXT, hint_text_color=MUTED, cursor_color=ACCENT)
        self.root_box.add_widget(self.target)
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self.mode = Button(text="MODE: PUBLIK", background_normal="", background_color=PANEL, color=TEXT)
        self.mode.bind(on_release=self.toggle_mode)
        self.scan_btn = Button(text="MULAI AUDIT", background_normal="", background_color=ACCENT, color=(0.02,0.06,0.08,1), bold=True)
        self.scan_btn.bind(on_release=self.start_scan)
        row.add_widget(self.mode); row.add_widget(self.scan_btn)
        self.root_box.add_widget(row)
        self.authorization = TextInput(hint_text="Catatan izin wajib: contoh Surat izin pemilik #123",
            multiline=False, size_hint_y=None, height=dp(44), padding=dp(10),
            background_color=PANEL, foreground_color=TEXT, hint_text_color=MUTED, cursor_color=ACCENT)
        self.root_box.add_widget(self.authorization)

        self.profile = Spinner(text="PROFILE: AUTHORIZED", values=("PROFILE: AUTHORIZED", "PROFILE: NASA VDP", "PROFILE: .GO.ID", "PROFILE: .COM"), size_hint_y=None, height=dp(42), background_color=PANEL, color=TEXT)
        self.root_box.add_widget(self.profile)

        nav = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        for label, callback in [("DASHBOARD", self.show_dashboard), ("RIWAYAT", self.show_history), ("PROYEK", self.show_projects), ("PROXY", self.show_proxy)]:
            b=Button(text=label, background_normal="", background_color=PANEL, color=TEXT, font_size="11sp")
            b.bind(on_release=callback); nav.add_widget(b)
        self.root_box.add_widget(nav)

        scroll = ScrollView(do_scroll_x=False)
        self.content = GridLayout(cols=1, spacing=dp(8), size_hint_y=None, padding=(0,dp(4)))
        self.content.bind(minimum_height=self.content.setter("height"))
        scroll.add_widget(self.content)
        self.root_box.add_widget(scroll)
        self.show_dashboard()
        return self.root_box

    def toggle_mode(self, *_):
        self.mode.text = "MODE: LAB LOKAL" if self.mode.text == "MODE: PUBLIK" else "MODE: PUBLIK"

    def clear_content(self):
        self.content.clear_widgets()

    def add_text(self, text, color=TEXT, height=dp(40), size="14sp"):
        label=Label(text=text, color=color, size_hint_y=None, height=height, font_size=size,
                    halign="left", valign="middle", markup=True)
        label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        self.content.add_widget(label)
        return label

    def card(self, title, body):
        box=BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(6), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))
        box.add_widget(Label(text=f"[b]{title}[/b]", markup=True, color=ACCENT, size_hint_y=None, height=dp(26), halign="left"))
        box.add_widget(Label(text=body, color=TEXT, size_hint_y=None, height=max(dp(45), dp(20)*(body.count("\n")+1)), halign="left", valign="top"))
        self.content.add_widget(box)

    def show_dashboard(self, *_):
        self.clear_content()
        self.add_text("[b]PUSAT KENDALI AUDIT[/b]", ACCENT, dp(34), "18sp")
        self.card("MODE HYBRID", "Pemindaian jaringan membutuhkan koneksi internet. Riwayat, proyek, dan lab lokal tersimpan di perangkat.")
        self.card("BATASAN KEAMANAN", "Gunakan hanya aset milik sendiri atau yang memiliki izin tertulis. Mode lab dibatasi ke localhost. Tidak ada eksploitasi otomatis.")
        rows=recent_scans(5)
        self.card("AUDIT TERAKHIR", "\n".join([f"#{x['id']}  {x['target']}  •  temuan {x['total']}" for x in rows]) if rows else "Belum ada pemindaian.")

    def start_scan(self, *_):
        target=self.target.text.strip()
        note=self.authorization.text.strip()
        if len(target)<4 or len(note)<4:
            self.popup("Data belum lengkap", "Masukkan target dan catatan izin yang valid.")
            return
        mode="lab" if self.mode.text.endswith("LAB LOKAL") else "public"
        profile_map={"PROFILE: AUTHORIZED":"authorized","PROFILE: NASA VDP":"nasa-vdp","PROFILE: .GO.ID":"go-id","PROFILE: .COM":"com"}
        try:
            validate_scan_profile(target, profile_map[self.profile.text], note)
        except Exception as exc:
            self.popup("Profil / cakupan", str(exc))
            return
        self.scan_btn.disabled=True; self.scan_btn.text="MEMERIKSA..."
        self.status.text="AUDIT BERJALAN"
        threading.Thread(target=self._scan_worker,args=(target,mode,note),daemon=True).start()

    def _scan_worker(self,target,mode,note):
        try:
            report=run_scan(target,mode=mode)
            report["authorization_note"]=note
            scan_id=save_scan(report)
            Clock.schedule_once(lambda dt:self._scan_done(scan_id,report),0)
        except Exception as exc:
            Clock.schedule_once(lambda dt, error=str(exc):self._scan_error(error),0)

    def _scan_done(self,scan_id,report):
        self.scan_btn.disabled=False; self.scan_btn.text="MULAI AUDIT"; self.status.text="AUDIT SELESAI"
        self.clear_content()
        s=report["summary"]
        self.add_text(f"[b]LAPORAN #{scan_id}[/b]",ACCENT,dp(34),"18sp")
        self.card("RINGKASAN",f"Target: {report['target']}\nTotal temuan: {s['total']}\nHIGH: {s['high']}  •  MEDIUM: {s['medium']}\nLOW: {s['low']}  •  INFO: {s['info']}")
        for f in report["findings"]:
            self.card(f"[{f['severity'].upper()}] {f['title']}",f["detail"])
        if not report["findings"]: self.card("HASIL","Tidak ada temuan dari pemeriksaan terbatas ini. Ini bukan jaminan bebas kerentanan.")

    def _scan_error(self,message):
        self.scan_btn.disabled=False; self.scan_btn.text="MULAI AUDIT"; self.status.text="AUDIT GAGAL"
        self.popup("Pemindaian gagal",message)

    def show_proxy(self, *_):
        self.clear_content()
        self.add_text("[b]SCOPED INTERCEPTING PROXY[/b]", ACCENT, dp(34), "18sp")
        self.card("CARA KERJA", "Proxy lokal untuk trafik yang diotorisasi. HTTP request dicatat; HTTPS CONNECT hanya tunnel terenkripsi dan tidak didekripsi.")
        self.card("BATAS KEAMANAN", "Hanya hostname allowlist, IP publik, dan port yang diizinkan. Listener hanya 127.0.0.1; jangan diekspos ke internet.")
        hosts = TextInput(hint_text="Allowlist hostname, pisahkan koma", multiline=False,
                          size_hint_y=None, height=dp(44), background_color=PANEL,
                          foreground_color=TEXT, hint_text_color=MUTED)
        port = TextInput(text="8080", hint_text="Port proxy", multiline=False,
                         size_hint_y=None, height=dp(44), input_filter="int",
                         background_color=PANEL, foreground_color=TEXT)
        self.content.add_widget(hosts); self.content.add_widget(port)
        status = self.add_text("Status: " + ("AKTIF" if self.proxy_service else "BERHENTI"), ACCENT)
        btn = Button(text="HENTIKAN PROXY" if self.proxy_service else "MULAI PROXY",
                     size_hint_y=None, height=dp(46), background_normal="",
                     background_color=ACCENT, color=BG)
        def toggle(*_):
            try:
                if self.proxy_service:
                    self.proxy_service.stop()
                    self.proxy_service = None
                    btn.text = "MULAI PROXY"; status.text = "Status: BERHENTI"
                else:
                    self.proxy_service = ScopedProxy(hosts.text.split(","), int(port.text or "8080"))
                    self.proxy_service.start()
                    btn.text = "HENTIKAN PROXY"; status.text = f"Status: AKTIF di 127.0.0.1:{self.proxy_service.port}"
                    self.card("ALLOWLIST AKTIF", ", ".join(sorted(self.proxy_service.allowed_hosts)))
            except Exception as exc:
                self.proxy_service = None
                self.popup("Proxy gagal", str(exc))
        btn.bind(on_release=toggle); self.content.add_widget(btn)
        self.card("KONFIGURASI PERANGKAT", "Atur proxy HTTP browser/perangkat ke 127.0.0.1 dan port yang dipilih. Browser yang berjalan di perangkat sama dapat memakai listener ini.")
        self.card("HTTPS", "Koneksi CONNECT tetap terenkripsi. Untuk melihat isi HTTPS diperlukan konfigurasi CA/intersepsi khusus; fitur itu tidak dipasang otomatis oleh DJM-Tools.")

    def show_history(self,*_):
        self.clear_content(); self.add_text("[b]RIWAYAT PEMINDAIAN[/b]",ACCENT,dp(34),"18sp")
        rows=recent_scans(100)
        if not rows: self.add_text("Belum ada riwayat."); return
        for r in rows: self.card(f"#{r['id']} • {r['target']}",f"{r['started_at']}\nMode: {r['mode']}  |  Temuan: {r['total']} (High {r['high']}, Medium {r['medium']})")

    def show_projects(self,*_):
        self.clear_content(); self.add_text("[b]PROYEK TERDAFTAR[/b]",ACCENT,dp(34),"18sp")
        for p in projects(): self.card(p["name"],f"{p['target']}\nIzin: {p['authorization_note']}")
        name=TextInput(hint_text="Nama proyek",multiline=False,size_hint_y=None,height=dp(44))
        target=TextInput(hint_text="URL target",multiline=False,size_hint_y=None,height=dp(44))
        note=TextInput(hint_text="Catatan izin",multiline=False,size_hint_y=None,height=dp(44))
        self.content.add_widget(name); self.content.add_widget(target); self.content.add_widget(note)
        btn=Button(text="SIMPAN PROYEK",size_hint_y=None,height=dp(44),background_normal="",background_color=ACCENT,color=BG)
        def save(*_):
            if not all(len(x.text.strip())>=4 for x in (name,target,note)):
                self.popup("Data belum lengkap","Nama, target, dan catatan izin wajib diisi."); return
            try:
                create_project(name.text.strip(),target.text.strip(),note.text.strip())
                self.show_projects()
            except Exception as exc: self.popup("Gagal menyimpan",str(exc))
        btn.bind(on_release=save); self.content.add_widget(btn)

    def on_stop(self):
        if self.proxy_service:
            self.proxy_service.stop()
            self.proxy_service = None

    def popup(self,title,message):
        box=BoxLayout(orientation="vertical",padding=dp(12),spacing=dp(10))
        box.add_widget(Label(text=message,color=TEXT))
        close=Button(text="TUTUP",size_hint_y=None,height=dp(42),background_normal="",background_color=ACCENT,color=BG)
        box.add_widget(close)
        pop=Popup(title=title,content=box,size_hint=(.88,.42))
        close.bind(on_release=pop.dismiss); pop.open()

if __name__ == "__main__":
    DJMApp().run()
