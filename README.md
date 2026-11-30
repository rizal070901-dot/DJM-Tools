# DJM-Tools v3.0 Ultimate

Framework audit keamanan website berizin dengan dashboard dark, CLI, SQLite, dan laboratorium lokal. Mendukung Termux Android dan Linux. Menggunakan Python standard library saja.

## Persyaratan
- Python 3.9+
- Termux atau Linux
- Tidak perlu memasang paket Python eksternal.

## Instalasi Termux
```bash
pkg update && pkg upgrade -y
pkg install python git -y
git clone https://github.com/rizal070901-dot/DJM-Tools.git
cd DJM-Tools
python run.py
```
Buka browser: http://127.0.0.1:8787

## Instalasi Linux
```bash
sudo apt update
sudo apt install -y python3 git
git clone https://github.com/rizal070901-dot/DJM-Tools.git
cd DJM-Tools
python3 run.py
```

## CLI
```bash
python3 -m djm --help
python3 -m djm scan https://domain-milikmu.id --izin "Surat izin pemilik #123"
python3 -m djm history
python3 -m djm show 1
python3 -m djm project-add "Website utama" https://domain-milikmu.id --izin "Izin tertulis #123"
python3 -m djm projects
```

## Laboratorium lokal
Terminal pertama:
```bash
python3 -m djm lab --port 8766
```
Terminal kedua:
```bash
python3 -m djm scan http://127.0.0.1:8766 --lab --izin "Lab lokal milik sendiri"
```
Lab hanya bind ke loopback. Fixture sengaja menampilkan konfigurasi header lemah dan form kata sandi GET untuk latihan pemeriksaan pasif. Jangan publikasikan lab ke internet.

## Scoped Intercepting Proxy (HTTP + HTTPS CONNECT)

Proxy lokal tersedia untuk inspeksi trafik yang diotorisasi. Proxy hanya bind ke
127.0.0.1, menolak hostname di luar allowlist, menolak IP privat/nonpublik, dan
membatasi port tujuan. HTTP request/response metadata dicatat dalam memori.
HTTPS CONNECT diteruskan sebagai tunnel terenkripsi; isi TLS tidak didekripsi
dan tidak ada CA root yang dipasang otomatis.

Jalankan:
```bash
python -m djm proxy --allow domain-milikmu.id,api.domain-milikmu.id --port 8080
```
Atur proxy HTTP perangkat/browser ke `127.0.0.1:8080`. Hanya host yang
didaftarkan pada `--allow` yang dapat dilewati. Untuk HTTPS, proxy hanya
mencatat hostname dan koneksi CONNECT; gunakan fitur inspeksi TLS di browser
atau alat lokal yang memang dikonfigurasi dan diotorisasi. Proxy berhenti dengan
Ctrl+C. Jangan bind proxy ke alamat publik.

## Modul audit
- DNS A/AAAA dan enumerasi subdomain dari daftar kecil.
- HTTP security headers, cookie flags, dan server banner.
- TLS certificate verification dan cipher/protocol.
- OPTIONS metadata dan pemeriksaan CORS indikatif.
- Path publik umum dan indikator file sensitif; isi respons sensitif tidak disimpan.
- Analisis form HTML pasif; form tidak pernah dikirim.
- Pola error/debug yang tampak pada halaman utama.
- Pemeriksaan konektivitas port TCP umum terbatas.
- Dashboard, CLI, riwayat, proyek, SQLite, dan ekspor JSON.

## Pembatasan keselamatan
- Gunakan hanya pada aset milik sendiri atau dengan izin tertulis.
- Target publik harus resolve ke IP global; IP privat/loopback ditolak.
- Mode `--lab` hanya menerima localhost.
- Port yang diuji hanya daftar terbatas, dengan timeout.
- Tidak ada brute force, exploit otomatis, bypass autentikasi, pencurian data/kredensial, persistence, malware, atau evasi.
- Hasil bukan sertifikasi keamanan; lakukan verifikasi manual dan review profesional.

## Data
Database lokal: `data/djm-tools.sqlite3`. Laporan dapat diekspor dari dashboard sebagai JSON.

## Aplikasi mandiri Android dan Linux (v4.0)

Repositori ini juga menyediakan antarmuka aplikasi Kivy adaptif untuk Android dan Linux. Mesin audit dan SQLite tetap menggunakan modul inti DJM-Tools.

### Android APK melalui GitHub Actions
1. Buka tab **Actions** pada repositori.
2. Pilih workflow **Build DJM-Tools Apps**.
3. Tekan **Run workflow** pada branch `main`.
4. Setelah selesai, buka hasil workflow dan unduh artifact **DJM-Tools-Android-APK**.
5. Pasang APK hasil build pada perangkat Android. Izinkan pemasangan dari sumber yang Anda percayai bila diminta.

### Linux Desktop
Pada Linux dengan Python 3.9+:
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
git clone https://github.com/rizal070901-dot/DJM-Tools.git
cd DJM-Tools
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-app.txt
python run_desktop.py
```

Untuk paket Linux mandiri yang dapat dibangun:
```bash
pip install pyinstaller
pyinstaller --noconfirm --clean --windowed --name DJM-Tools run_desktop.py
``
Hasil berada di `dist/DJM-Tools/`.

### Build APK dari Linux (opsional)
Buildozer membutuhkan toolchain Android dan ruang disk yang cukup. Jalankan dari root repositori:
```bash
pip install --upgrade pip setuptools wheel
pip install cython==0.29.36 buildozer
buildozer -v android debug
``
APK akan dibuat di direktori `bin/`. Build pertama mengunduh Android SDK/NDK dan dapat memerlukan waktu lama.

### Data aplikasi
- Android: direktori privat aplikasi yang disediakan sistem.
- Linux: `~/.local/share/djm-tools/` (atau `$XDG_DATA_HOME/djm-tools/`).
- Opsional: atur variabel `DJM_DATA_DIR` untuk memilih direktori data sendiri.

### Mode hybrid
Antarmuka, proyek, riwayat, dan database berjalan lokal. Audit terhadap target publik memerlukan koneksi jaringan. Lab bawaan hanya untuk localhost. Aplikasi tidak memerlukan API key cloud.


## Profil Target: NASA VDP, .go.id, dan .com

Aplikasi menyediakan pemilih profil:
- `NASA VDP`: memeriksa nama host terhadap daftar domain yang tercantum pada kebijakan NASA, lalu **memblokir pemindaian otomatis**. Gunakan untuk alur dokumentasi dan riset manual yang sesuai kebijakan. NASA menyatakan pemindaian otomatis tanpa demonstrasi eksploitabilitas tidak diizinkan.
- `.go.id`: menerima hostname berakhiran `.go.id`; gunakan hanya jika ada izin tertulis dari pemilik aset.
- `.com`: menerima hostname berakhiran `.com`; gunakan hanya jika ada izin tertulis dari pemilik aset.
- `AUTHORIZED`: profil umum untuk target spesifik yang secara eksplisit diotorisasi.

Akhiran domain bukan bukti izin. Catatan izin di aplikasi adalah pencatatan mandiri, bukan verifikasi legal. Jangan memasukkan wildcard atau melakukan pemindaian massal terhadap seluruh domain dalam suatu TLD. Untuk NASA, ikuti kebijakan resmi:
https://www.nasa.gov/vulnerability-disclosure-policy/
