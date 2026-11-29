# Arsitektur DJM-Tools v3.0

- `djm/scanner.py`: audit pasif/non-destruktif.
- `djm/scope.py`: normalisasi URL dan pembatasan target.
- `djm/database.py`: SQLite untuk proyek dan riwayat.
- `djm/webapp.py`: server dashboard lokal.
- `djm/cli.py`: perintah terminal.
- `djm/lab.py`: fixture latihan lokal.
- `web/index.html`: antarmuka dashboard dark.

Dashboard default bind ke 127.0.0.1. Jangan mengeksposnya ke jaringan publik tanpa autentikasi, TLS, pembatasan akses, dan peninjauan keamanan.
