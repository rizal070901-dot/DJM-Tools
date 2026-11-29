# Panduan modul

## DNS & subdomain
Mengambil A/AAAA dan mencoba nama subdomain dari daftar kecil. Ini bukan enumerasi menyeluruh.

## HTTP/TLS
Memeriksa header keamanan, atribut cookie, TLS, OPTIONS/CORS, dan banner server.

## Paparan publik
Meminta sejumlah path umum. Jika path sensitif merespons 200/206, scanner hanya mencatat status dan tidak menyimpan body.

## Form
Membaca markup halaman utama tanpa mengirim form. Form password dengan method GET diberi temuan.

## Port
Memeriksa koneksi TCP pada port umum terpilih. Tidak melakukan service exploitation atau pemindaian semua port.
