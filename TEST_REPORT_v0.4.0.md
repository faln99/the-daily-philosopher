# The Daily Philosopher v0.4.0 — Test Report

## Cakupan rilis

v0.4.0 menambahkan Research Intelligence & Autonomous Curation yang dikendalikan administrator: Knowledge Map, provenance graph, coverage-gap analysis, draft research planning, Source Discovery, dan editorial analytics. Fitur editorial v0.2.9, Source Intelligence, Philosophical Diversity, serta Research Memory v0.3.0 dipertahankan.

## Pemeriksaan yang berhasil dilakukan di lingkungan pembuatan paket

| Pemeriksaan | Hasil | Catatan |
|---|---|---|
| Kompilasi sintaks Python | PASS | `app/*.py`, `run.py`, `scheduler.py`, dan `tests/*.py` berhasil dikompilasi. |
| Sintaks JavaScript | PASS | Seluruh `app/static/*.js` lulus `node --check`. |
| Parsing template HTML | PASS | 9 template HTML/Jinja berhasil dibaca oleh parser HTML; ini bukan pengganti render Flask/Jinja. |
| Helper Research Intelligence | PASS | 7 tes mandiri lulus: slug konsep, validasi ID kandidat terhadap katalog, filter kueri, gap report hanya dari publikasi pembaca, graph hanya dari pemetaan disetujui, integritas edge saat truncation, dan validasi anchor verbatim. |
| Integritas ZIP | PASS | CRC archive diperiksa setelah pengemasan. |
| Full pytest suite | NOT RUN | Flask tidak terpasang pada lingkungan pembuatan paket (`ModuleNotFoundError: No module named 'flask'`). |
| Flask route/database integration | NOT RUN | Flask, Flask-SQLAlchemy, Flask-Login, dan Flask-WTF tidak tersedia di lingkungan ini. Tes regresi route disertakan untuk dijalankan setelah dependensi terpasang. |
| Koneksi Tavily dan AI provider nyata | NOT RUN | Tidak ada permintaan API langsung dari lingkungan pembuatan paket. |
| Startup Windows dan scheduler | NOT RUN | Harus diuji pada komputer Windows pengguna. |

## Pengujian regresi yang disertakan

- Endpoint Research Intelligence hanya dapat diakses administrator.
- Usulan konsep AI tersimpan sebagai `proposed` sampai administrator menyetujuinya.
- Draft rencana riset tetap `draft` sampai disetujui administrator.
- Hasil Source Discovery tetap `pending_review`, tidak menjadi `Source`, dan tidak menjadi publikasi.
- Helper graph hanya mengeluarkan edge jika kedua node ada di dalam graph yang dikembalikan.

## Pengaman perilaku

- Knowledge Map tidak menyatakan pengaruh, kesepakatan, atau kesetaraan doktrin antara filsuf. Edge hanya merekam asosiasi dokumenter yang disetujui administrator.
- AI hanya mengusulkan pemetaan konsep; jangkar bukti disimpan hanya jika benar-benar muncul di teks publikasi atau excerpt bukti yang sudah tercatat.
- Draft rencana memakai ID filsuf dari katalog aktif, berlaku hanya pada tanggal target yang sama, dan harus disetujui administrator. Rencana hanya mengurutkan kandidat serta menambah kueri riset; pipeline verifikasi biasa tetap wajib.
- Source Discovery dibatasi maksimal enam kueri Tavily dan hingga tiga URL per kueri. Lead bukan bukti; bahkan lead yang dipertahankan harus dibaca dan diverifikasi ulang oleh pipeline publikasi.
- Tidak ada publikasi otomatis dari panel Research Intelligence. Publikasi harian tetap menghasilkan paling banyak satu entri per tanggal dan gagal secara aman jika bukti tidak memadai.
- Research Memory, rencana, lead, dan pemetaan konsep tetap berada di area administrator.
- Migrasi aditif membuat tabel `philosophical_concept`, `entry_concept`, `research_plan`, dan `source_discovery_lead`; tabel dan arsip lama tidak dihapus.

## Langkah smoke test yang disarankan pada Windows

1. Cadangkan `instance/` atau database eksternal dari `DATABASE_URL`.
2. Perbarui dari v0.3.0 menggunakan petunjuk README, salin `.env` dan `instance/`, jangan salin `.venv`.
3. Pastikan login, beranda, arsip, bookmark, Explore, dan riwayat revisi editorial Machiavelli tetap berfungsi.
4. Sebagai administrator, buka Pengaturan dan muat panel Research Intelligence.
5. Jalankan ekstraksi konsep; pastikan semua usulan berstatus menunggu dan baru masuk graph setelah disetujui manual.
6. Buat rencana untuk tanggal mendatang; pastikan status awal `draft`, lalu setujui secara manual.
7. Jalankan Source Discovery hanya bila siap memakai kuota Tavily; pastikan hasilnya hanya lead dan tidak mengubah publikasi/status verifikasi.
8. Periksa distribusi kategori/tradisi, filsuf yang belum terwakili, konsep yang belum dipetakan, dan status editorial.
9. Pastikan akun pembaca tidak dapat mengakses endpoint admin Research Intelligence.
10. Jalankan satu publikasi terkontrol untuk tanggal mendatang yang belum memiliki entri; periksa log, bukti sumber, Research Memory, serta apakah rencana yang disetujui untuk tanggal itu benar-benar digunakan.
