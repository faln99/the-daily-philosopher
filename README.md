# The Daily Philosopher v0.6.0

Aplikasi web penemuan filsafat harian. Fokus editorialnya adalah sumber dan atribusi yang dapat ditelusuri, bukan kutipan motivasi.

## Status implementasi

Versi 0.5.0 mempertahankan fitur versi sebelumnya dan menambahkan Research Intelligence & Autonomous Curation yang dikendalikan administrator: Knowledge Map, analisis kekosongan cakupan, draft rencana riset, dan penemuan lead sumber. Buku besar revisi editorial manusia dari v0.2.9 tetap dipertahankan. Administrator dapat menyimpan parafrasa yang telah disetujui, mempertahankan teks lama, dan menelusuri bukti sumber yang berlaku saat keputusan dibuat. Fitur inti yang tersedia:

- Akun pengguna dengan kata sandi yang di-hash; setiap akun memiliki bookmark, riwayat baca, dan preferensi sendiri.
- Katalog awal filsuf Yunani-Romawi, Islam, Timur, Abad Pertengahan, Modern Awal, serta Modern/Kontemporer. Direktori juga memiliki penemuan pemikir tambahan secara berkala berbasis sumber akademis/primer.
- Kategori Modern dan Kontemporer **nonaktif secara bawaan** dan dapat diaktifkan administrator dari Pengaturan.
- Beranda satu entri per tanggal, arsip dengan pencarian/filter, direktori filsuf, bookmark, dan Explore Philosophy.
- Database SQLite secara default; dapat diarahkan ke PostgreSQL melalui `DATABASE_URL`.
- Riset otomatis menggunakan Tavily Search dan lapisan Multi-Provider AI: Google Gemini (API native), Groq, dan OpenRouter (Chat Completions kompatibel OpenAI). OpenAI lama tetap tersedia sebagai opsi kompatibilitas.
- Pemeriksaan kutipan langsung dengan pencocokan verbatim pada teks halaman yang berhasil diambil langsung dari URL sumber primer; cuplikan mesin pencari saja tidak cukup untuk status sumber. Parafrasa memerlukan bukti sumber primer atau sumber akademis sekunder yang diklasifikasikan secara konservatif.
- Setiap entri baru menyimpan URL bukti yang spesifik dan excerpt verbatim yang ditautkan ke URL tersebut. Link lain tetap menjadi konteks dan tidak boleh menggantikan sumber bukti.
- Metadata bahasa, penerjemah, dan edisi hanya disimpan jika klaimnya didukung excerpt metadata verbatim dari halaman sumber; tetap diberi catatan bahwa identitas edisi perlu diperiksa manusia.
- Penilaian kesetiaan semantik AI bersifat advisory. AI yang menilai gagasan tidak didukung dapat menolak kandidat; penilaian `faithful` tidak sama dengan persetujuan manusia.
- Tinjauan editorial manusia mencatat keputusan, catatan, waktu, dan administrator. Keputusan `needs_revision`/`rejected` menyembunyikan entri dari pembaca tanpa menghapus arsip dan tanpa mengubah status verifikasi sumber. Revisi teks menyimpan versi lama, teks baru, sumber, bukti, metadata, dan snapshot penilaian AI dalam tabel riwayat editorial yang hanya dapat dibaca administrator.
- Audit arsip membaca ulang sumber bukti tertaut terlebih dahulu, memeriksa klasifikasi sumber dan excerpt, serta memeriksa jejak metadata dan tinjauan manusia.
- **Source Intelligence:** setiap sumber yang dikumpulkan diberi tier heuristik berdasarkan apakah halaman berhasil dibaca langsung, klasifikasi otoritas, dan apakah excerpt bukti cocok. Tier mengurutkan bahan riset dan memberi transparansi; tier tidak pernah menjadi status Verified dan tidak menggantikan pemeriksaan bukti spesifik.
- **Philosophical Diversity:** penjadwalan mempertimbangkan jumlah publikasi per kategori, keluarga tradisi, dan filsuf dalam jendela waktu. Ada cooldown filsuf agar nama yang sama tidak terlalu sering muncul; pemilihan ini hanya mengurutkan kandidat dan tidak menurunkan standar bukti.
- **Research Memory:** kandidat yang diterbitkan, duplikat, kekurangan bukti, ditolak karena kesetiaan makna, atau gagal diriset dicatat secara privat untuk administrator. Memori digunakan sebagai konteks agar AI tidak mengulang proposisi yang sama dan agar kegagalan sumber dapat dihindari kecuali ditemukan bukti yang lebih kuat.
- **Knowledge Map:** AI dapat mengusulkan konsep per entri terbitan yang telah disetujui. Usulan selalu berstatus `proposed`; administrator harus menyetujui pemetaan sebelum masuk ke peta. Jangkar teks hanya disimpan jika cocok dengan teks entri atau excerpt sumber yang telah tercatat.
- **Provenance Graph:** konsep yang disetujui dihubungkan ke entri dan filsuf yang dirujuk. Hubungan adalah hubungan dokumenter (konsep dipetakan ke entri), bukan klaim kesepakatan, pengaruh, atau kesetaraan doktrin antar-filsuf.
- **Coverage Gap Analysis:** menampilkan kategori aktif, filsuf, dan konsep yang belum terwakili dalam entri yang dapat dilihat pembaca. Kekosongan adalah peluang eksplorasi, bukan penilaian nilai atau pentingnya suatu tradisi.
- **Research Planning:** AI dapat menyusun draft rencana untuk tanggal tertentu berdasarkan katalog aktif dan gap analysis. Hanya ID filsuf dari katalog yang diizinkan; administrator harus menyetujui draft sebelum rencana memengaruhi prioritas penelitian harian.
- **Source Discovery:** Tavily dapat menemukan calon halaman berdasarkan kueri rencana. Setiap hasil menjadi lead riset dengan klasifikasi dan status tinjauan; lead tidak otomatis menjadi sumber bukti atau menaikkan status verifikasi. Lead yang dipertahankan administrator dapat dipakai sebagai bahan pencarian tambahan saat rencana yang disetujui dijalankan. Tombol penemuan sumber dibatasi maksimal 6 kueri Tavily dan hingga 3 URL per kueri untuk dibaca langsung (maksimal 18 pengambilan halaman); gunakan hanya ketika diperlukan karena tindakan ini memakai kuota pencarian.
- **Editorial Analytics:** panel Research Intelligence merangkum status editorial, verifikasi, dan penilaian semantik di samping cakupan publikasi. Penilaian AI tetap advisory dan keputusan editorial tetap milik manusia.
- **Pemeriksaan kebaruan konseptual:** selain kemiripan teks/embedding, AI membandingkan proposisi spesifik dengan entri dan kandidat terdahulu. Kesamaan tema umum tidak cukup untuk menolak; duplikasi konseptual hanya dicatat jika AI menunjuk item pembanding dan keyakinan medium/tinggi. Penilaian ini bersifat advisory; ketidakpastian tidak otomatis menolak kandidat.
- **Panel administrator Research Quality & Diversity:** menampilkan distribusi kategori/tradisi/filsuf, tier kualitas sumber, outcome kandidat, dan memori riset dalam rentang 30–365 hari.
- **Research Intelligence & Autonomous Curation v0.4.0:** menyediakan peta konsep berbasis usulan AI dan persetujuan manusia, gap analysis, draft research plan untuk kandidat katalog aktif, penemuan lead sumber berbasis Tavily, dan metrik editorial. Tidak ada pemetaan, rencana, lead, atau publikasi yang disetujui otomatis.
- Administrator dapat menjalankan pemeriksaan khusus untuk *The Prince*, Chapter XVIII menggunakan halaman tetap Project Gutenberg eBook #1232; kegagalan fetch atau ketidakcocokan bukti tidak mengubah arsip.
- Worker penjadwal terpisah, dengan zona waktu awal `Asia/Jakarta` dan waktu publikasi yang dapat diubah administrator.
- API key dibaca hanya dari `.env`; tidak dikirim ke frontend. Provider AI aktif dipilih melalui `AI_PROVIDER`.

Belum termasuk pada versi ini: terjemahan antarmuka Bahasa Inggris penuh, notifikasi push/background ketika browser tertutup, login sosial/email verification, editor untuk menambahkan kategori/filsuf lewat UI, dan deploy publik yang sudah dikonfigurasi. Pengingat browser hanya berjalan saat pengguna membuka aplikasi pada perangkat tersebut. Katalog filsuf awal adalah metadata direktori, bukan contoh konten harian.

## Kebutuhan

- Python 3.10 atau lebih baru (Python 3.11/3.12 direkomendasikan).
- Akses internet pada komputer server untuk memasang dependensi dan menjalankan riset.
- API key Tavily Search dan salah satu provider AI cloud: Google Gemini, Groq, atau OpenRouter. Komputer hanya menjalankan aplikasi web dan permintaan HTTP; model AI berjalan di server penyedia, bukan secara lokal.

## Menjalankan di Windows

1. Ekstrak folder proyek.
2. Salin `.env.example` menjadi `.env`.
3. Edit `.env`:
   - Isi `SECRET_KEY` dengan string acak panjang.
   - Isi `ADMIN_EMAIL` dan `ADMIN_PASSWORD`. Password admin minimal 12 karakter.
   - Isi `TAVILY_API_KEY` untuk pencarian web.
   - Biarkan `AI_PROVIDER=gemini` atau ubah menjadi `groq` / `openrouter`.
   - Isi API key dan ID model untuk provider yang dipilih. Template Gemini menggunakan `gemini-3.5-flash-lite` mengikuti respons model yang disarankan oleh API pada instalasi yang melaporkan model lama tidak tersedia. ID model tetap harus diperiksa di Google AI Studio untuk akun dan region Anda. Untuk Groq dan OpenRouter, masukkan ID model persis dari dashboard/katalog mereka.
   - Biarkan `APP_TIMEZONE=Asia/Jakarta` untuk zona waktu awal.
   - Simpan `.env`, lalu mulai ulang aplikasi.
4. Jalankan `run.bat`.
5. Buka `http://127.0.0.1:5000`.
6. Masuk menggunakan akun administrator dari `.env`.

`run.bat` yang disertakan dalam versi 0.2.1 (diperkenalkan pada perbaikan Windows 0.1.1) membuat virtual environment bila belum ada, memasang paket melalui interpreter virtual environment secara langsung, menjalankan `run_scheduler.bat` pada jendela terminal terpisah, lalu menjalankan aplikasi web melalui Waitress. Pemisahan skrip scheduler ini menghindari masalah kutip bertingkat pada Windows. Jika hanya ingin membuka aplikasi tanpa penjadwal otomatis, jalankan `waitress-serve --listen=127.0.0.1:5000 run:app` setelah dependensi terpasang.

Jika Anda sebelumnya memakai versi 0.1.0 dan mendapat `SyntaxError: Non-UTF-8 code ... python.exe`, ganti `run.bat` dengan versi terbaru dan tambahkan `run_scheduler.bat` dari paket 0.1.1. Jangan menghapus `.env` atau file database. Jika error interpreter tetap muncul, tutup semua jendela aplikasi, hapus hanya folder `.venv`, lalu jalankan `run.bat` untuk membangun ulang virtual environment.

### Memperbarui dari versi 0.2.0 ke 0.2.1

1. Tutup jendela server dan scheduler versi lama.
2. Ekstrak paket v0.2.1 ke folder baru.
3. Salin file `.env` dari folder versi 0.2.0 ke folder v0.2.1. Jangan mengganti `.env` dengan `.env.example` dan jangan membagikan file `.env`.
4. Salin folder `instance/` dari versi lama ke lokasi yang sama pada folder v0.2.1 agar database SQLite dan berkas lokal yang terkait tetap terbawa. Bila `DATABASE_URL` menunjuk ke lokasi lain, pertahankan database di lokasi tersebut dan jangan mengubah URL.
5. Pertahankan nilai `GEMINI_MODEL=gemini-3.5-flash-lite` yang sudah Anda atur, atau gunakan ID model yang saat ini tersedia pada Google AI Studio. Tambahkan `AI_REQUEST_RETRIES=3` ke `.env` bila belum ada (opsional; default aplikasi juga 3).
6. Jalankan `run.bat` dari folder v0.2.1. `.venv` baru akan dibuat otomatis; jangan menyalin `.venv` versi lama.

Paket 0.2.1 tidak menyertakan `.env` atau database pengguna. Dengan demikian, kredensial, pengaturan, dan arsip lama tidak tertimpa saat ekstraksi ke folder baru.

### Memperbarui dari v0.3.0 ke v0.4.0

1. Tutup jendela server dan scheduler v0.3.0.
2. Buat cadangan folder `instance/` atau database eksternal yang dipakai oleh `DATABASE_URL`.
3. Ekstrak v0.4.0 ke folder baru.
4. Salin `.env` dari v0.3.0 ke folder baru.
5. Salin folder `instance/` dari v0.3.0, atau pertahankan `DATABASE_URL` yang menunjuk ke database lama.
6. Jangan menyalin `.venv`; biarkan `run.bat` membuat lingkungan virtual baru.
7. Jalankan `run.bat`. `db.create_all()` membuat tabel `philosophical_concept`, `entry_concept`, `research_plan`, dan `source_discovery_lead` secara aditif. Tidak ada kolom tabel lama yang dihapus dan arsip, bookmark, akun, serta riwayat editorial tetap dipertahankan.

Tidak ada API key tambahan. Pembuatan peta konsep dan rencana membutuhkan provider AI yang sudah dikonfigurasi. Ekstraksi konsep dapat menjalankan hingga lima permintaan AI (satu per entri); pembuatan rencana menggunakan satu permintaan AI. Penemuan sumber membutuhkan `TAVILY_API_KEY` dan menjalankan maksimal enam kueri Tavily serta hingga 18 pengambilan halaman langsung. Semua tindakan ini dijalankan atas permintaan administrator agar kuota tidak dipakai tanpa kendali.

Rencana riset dibuat sebagai draft untuk tanggal hari ini atau mendatang (default: besok). Setelah administrator menyetujuinya, rencana hanya memengaruhi tanggal target yang sama: filsuf kandidat diberi prioritas dalam antrian, kueri rencana menggantikan kueri pencarian sekunder umum, dan lead sumber yang dipertahankan dapat ditambahkan sebagai bahan pencarian. Semua sumber tetap diambil ulang dan diverifikasi oleh pipeline publikasi biasa. Rencana tidak memublikasikan konten sendiri.

### Memperbarui dari v0.2.9 ke v0.3.0

1. Tutup jendela server dan scheduler v0.2.9.
2. Buat cadangan folder `instance/` atau database eksternal yang dipakai oleh `DATABASE_URL`.
3. Ekstrak v0.3.0 ke folder baru.
4. Salin `.env` dari v0.2.9 ke folder baru. Pertahankan seluruh API key dan konfigurasi yang sudah berjalan.
5. Salin folder `instance/` dari v0.2.9, atau pastikan `DATABASE_URL` tetap menunjuk pada database lama.
6. Jangan menyalin `.venv`; biarkan `run.bat` membuat lingkungan virtual baru.
7. Jalankan `run.bat`. Startup menambahkan kolom `tradition_family` dan kualitas sumber secara aditif serta membuat tabel `research_candidate_memory`. Tidak ada entri harian, bookmark, akun, ataupun riwayat editorial yang dihapus.

Pembaruan `.env` opsional (nilai default dipakai bila tidak ditambahkan):

```env
PHILOSOPHER_COOLDOWN_DAYS=30
DIVERSITY_BALANCING_WINDOW_DAYS=90
MAX_PHILOSOPHERS_PER_RUN=8
RESEARCH_FAILURE_COOLDOWN_DAYS=14
```

Semua nilai dibatasi rentang aman di backend. Jika kandidat nonduplikat dan bukti sumber yang memadai belum ditemukan, aplikasi tetap tidak menerbitkan konten. Audit dan Source Intelligence tidak menaikkan status verifikasi arsip lama secara otomatis.

Pemeriksaan kebaruan konseptual menambahkan satu permintaan AI pada kandidat yang telah lolos pemeriksaan bukti dan ketika sudah ada pemikiran terdahulu untuk dibandingkan. Ini dapat menambah penggunaan kuota. Jika AI menyatakan hasil tidak pasti, sistem tidak menolak kandidat hanya karena kesamaan tema; keputusan tetap mengikuti bukti tekstual dan pemeriksaan duplikasi deterministik.

## Menjalankan di Linux/macOS

```bash
cp .env.example .env
# Edit .env, lalu:
chmod +x run.sh
./run.sh
```

Untuk menjalankan scheduler terpisah pada terminal/layanan kedua:

```bash
python scheduler.py
```

Jangan menjalankan lebih dari satu worker scheduler untuk database yang sama. Skrip menjalankan server WSGI Waitress; untuk deployment Linux, Gunicorn juga dapat digunakan.

## Multi-Provider AI dan konfigurasi API

Provider dipilih dengan `AI_PROVIDER` di `.env`:

| Nilai | Penyedia | API |
|---|---|---|
| `gemini` | Google Gemini | API native `generateContent`; tidak memerlukan SDK tambahan |
| `groq` | Groq | OpenAI-compatible Chat Completions |
| `openrouter` | OpenRouter | OpenAI-compatible Chat Completions |
| `openai` | OpenAI lama | Dipertahankan untuk kompatibilitas instalasi lama |

Hanya key dan model provider terpilih yang diperlukan. `GEMINI_MODEL`, `GROQ_MODEL`, atau `OPENROUTER_MODEL` harus berisi ID model yang benar-benar tersedia pada dashboard provider saat digunakan. Daftar model, kuota gratis, dan dukungan JSON mode dapat berubah; periksa katalog/console penyedia sebelum mengisi model. Groq dan OpenRouter diminta mengembalikan JSON; aplikasi mencoba fallback tanpa `response_format` bila model menolak JSON mode, lalu tetap memvalidasi bahwa respons benar-benar JSON. Gemini menggunakan `responseMimeType=application/json`. Parser menormalkan daftar kandidat filsuf yang dikirim langsung sebagai array dan dapat mengambil object JSON saat model menambahkan code fence/pengantar singkat.

`AI_REQUEST_RETRIES=3` mengatur retry untuk respons provider sementara (429/5xx dan sejenisnya). Nilai dapat diatur 0–5; jeda menggunakan backoff eksponensial dan menghormati `Retry-After` bila tersedia. Gangguan sementara yang menetap menghentikan siklus harian saat itu, bukan mencoba semua filsuf berulang-ulang.

Tavily tetap menjadi layanan pencarian web terpisah dari model AI. Untuk riset harian maupun Explore, `TAVILY_API_KEY` dan konfigurasi AI terpilih sama-sama harus tersedia. Mengganti provider AI tidak otomatis mengganti Tavily.

Embedding hanya optimasi tambahan. Gemini dapat memakai endpoint embedding bila `GEMINI_EMBEDDING_MODEL` diisi; OpenRouter/OpenAI kompatibel bila model embedding dikonfigurasi; Groq tidak diasumsikan memiliki endpoint embedding universal. Tanpa embedding, pendeteksian duplikasi berbasis teks tetap aktif.

Untuk mengubah provider, ubah `AI_PROVIDER`, isi key/model provider tujuan, simpan `.env`, lalu mulai ulang aplikasi dan scheduler. Jangan menaruh API key ke halaman web atau kode JavaScript.

## API key dan keamanan

Versi ini memerlukan Flask 3.1+ untuk validasi `TRUSTED_HOSTS` bawaan framework. Dependensi PostgreSQL bersifat opsional dan dipasang terpisah melalui `requirements-postgresql.txt`.


- `.env` tidak boleh dimasukkan ke Git atau dibagikan.
- Jangan gunakan `SECRET_KEY` bawaan atau password contoh.
- Saat deployment publik, gunakan HTTPS, PostgreSQL, `SESSION_COOKIE_SECURE=true`, batasi pendaftaran (`ALLOW_REGISTRATION=false` setelah akun tersedia), dan simpan secret di secret manager milik host.
- Akun admin awal dibuat otomatis jika `ADMIN_EMAIL` dan `ADMIN_PASSWORD` valid. Jika password kurang dari 12 karakter, bootstrap admin dilewati.
- API key hanya dibaca oleh backend. Halaman Pengaturan hanya menampilkan provider/model terpilih dan status konfigurasi, bukan nilai key.

## Mesin riset dan standar verifikasi

Alur generasi:

1. Worker membaca zona waktu dan tanggal lokal aplikasi.
2. Jika tanggal tersebut sudah memiliki entri, worker tidak membuat entri kedua.
3. Setiap 30 hari, sistem mencoba menemukan pemikir tambahan dari kategori yang aktif; kandidat baru harus didukung sumber primer atau akademis dan disimpan bersama referensinya.
4. Pemilihan filsuf mengikuti kategori aktif, mengutamakan filsuf/kategori yang paling lama tidak muncul, dan menghindari pengulangan filsuf dalam 21 hari jika pilihan lain tersedia.
5. Tavily mencari teks primer dan sumber akademis sekunder.
6. Provider AI yang dipilih (Gemini, Groq, atau OpenRouter) memilih kutipan langsung atau parafrasa berdasarkan materi sumber. Ketiga provider berjalan di cloud; tidak ada model AI lokal yang harus dijalankan di komputer pengguna.
7. Kutipan langsung hanya diterima bila teksnya cocok secara verbatim dengan teks pada repositori primer yang diklasifikasikan oleh backend. Jika tidak cocok, AI diberi satu kesempatan untuk menyusun parafrasa; parafrasa itu tetap harus menyertakan excerpt verbatim yang cocok dengan sumber primer (`verified`) atau sumber akademis sekunder (`partially_verified`). Bila bukti tetap tidak cocok, kandidat ditolak.
8. Pemeriksaan duplikasi memakai kemiripan teks dan, bila endpoint embedding tersedia, cosine similarity embedding.
9. Permintaan AI yang mendapat HTTP 408/425/429/500/502/503/504 dicoba ulang secara terbatas (default tiga retry). Jika layanan tetap sibuk, siklus dihentikan agar tidak menghabiskan kuota pada kandidat lain; scheduler akan mencoba kembali setelah jeda.
10. Hanya satu entri yang lolos yang disimpan. Kegagalan riset dicatat di log dan tidak menghasilkan konten.

Penting: klasifikasi repositori primer memakai daftar domain tepercaya di `app/research.py`. Daftar itu dapat ditambah setelah audit sumber. Tidak semua situs yang memuat teks klasik otomatis diklasifikasikan sebagai sumber primer. Pencocokan teks tidak menggantikan penilaian filologis manusia; karena itu hasil tetap menampilkan edisi, referensi, dan catatan batas verifikasi.

## Pengaturan kategori

Administrator membuka **Pengaturan → Cakupan dan publikasi**. Kategori Modern dan Kontemporer tersedia dalam daftar, tetapi nonaktif saat instalasi baru. Mengaktifkannya tidak menghapus atau mengubah arsip lama.

## Database

Default: SQLite (`daily_philosopher.db` pada folder `instance/` untuk konfigurasi relatif Flask-SQLAlchemy). Untuk PostgreSQL, pasang driver PostgreSQL terlebih dahulu (`pip install "psycopg[binary]>=3.2,<4"`), kemudian set:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME
```

Backup file database SQLite secara berkala. Untuk penggunaan multi-user di internet, PostgreSQL lebih disarankan.

## Pengujian

Setelah dependensi terpasang:

```bash
pytest -q
```

Test memakai provider tiruan untuk memastikan alur database dan verifikasi dapat diuji tanpa menghabiskan kuota API. Test ini **tidak** membuktikan bahwa API Tavily/provider AI aktif atau bahwa internet research nyata telah berjalan.

Pemeriksaan sintaks Python dan JavaScript dapat dilakukan dengan:

```bash
python -m compileall app run.py scheduler.py
node --check app/static/app.js
node --check app/static/home.js
node --check app/static/archive.js
node --check app/static/philosophers.js
node --check app/static/settings.js
node --check app/static/explore.js
```

## Struktur utama

```text
app/
  __init__.py       Flask app, routes, API, access control
  auth.py           registration/login/logout
  models.py         SQLAlchemy models
  seed.py           initial philosopher and category directory
  research.py       Tavily, AI synthesis, verification, deduplication
  templates/        responsive HTML templates
  static/           CSS and vanilla JavaScript
scheduler.py        daily scheduled worker
run.py              local web server entry point
run.bat / run.sh    startup scripts
 tests/             mocked verification and route tests
```


## Pembaruan v0.2.2

Versi ini memperbaiki tombol Keluar untuk akun dengan sesi "remember me". Sebelumnya, penghapusan seluruh sesi dapat menghapus penanda internal Flask-Login sebelum cookie login persisten kedaluwarsa. Sekarang proses logout mempertahankan penanda tersebut agar cookie dapat dicabut oleh Flask-Login.


## Pembaruan v0.2.3 dan audit kualitas

Paket v0.2.3 dapat dipasang berdampingan dengan v0.2.2. Tutup aplikasi dan scheduler lama, ekstrak versi baru, lalu salin `.env` dan folder `instance/` dari v0.2.2 ke folder baru. Jangan menyalin `.venv`. Jalankan `run.bat`. Tidak ada perubahan skema database; arsip, akun, bookmark, dan preferensi tetap berada di database lama.

Pada v0.2.3, mesin publikasi tidak lagi menganggap teks dari snippet hasil pencarian sebagai bukti verifikasi. Sistem mencoba mengambil teks langsung dari URL sumber. Jika halaman tidak dapat dibaca langsung atau excerpt tidak cocok verbatim, sumber tersebut tidak dapat menaikkan status publikasi menjadi `verified`/`partially_verified`. Ini dapat mengurangi jumlah kandidat yang lolos, tetapi menjaga standar atribusi. Daftar domain repositori primer juga lebih konservatif; domain hosting umum seperti Archive.org tidak otomatis dianggap sebagai sumber primer.

Administrator dapat membuka **Pengaturan → Integritas Konten dan Arsip → Audit integritas arsip**. Audit ini memeriksa struktur seluruh arsip dan membaca ulang sumber entri terbaru (maksimal delapan URL yang tersimpan). Hasil audit bersifat baca-saja: tidak mengubah status verifikasi maupun menghapus entri lama. Jika sumber tidak dapat dijangkau pada saat audit, hasilnya ditandai perlu tinjauan manusia; ini tidak otomatis berarti konten historis salah karena server sumber dapat sementara memblokir permintaan.

Audit teknis tidak dapat memastikan secara otomatis ketepatan edisi kritis atau kesetiaan makna terjemahan/parafrasa. Aplikasi sekarang menyatakan secara eksplisit bahwa terjemahan/parafrasa AI belum ditinjau independen oleh manusia. Penelaahan bahasa dan konteks tetap menjadi bagian dari kontrol editorial.


## Pembaruan v0.2.4 — otoritas sumber, jejak bukti, dan tinjauan konteks

### Memperbarui dari v0.2.3

1. Tutup jendela server dan scheduler versi lama.
2. Buat salinan cadangan folder `instance/` (atau database di lokasi eksternal jika `DATABASE_URL` menunjuk ke tempat lain).
3. Ekstrak paket v0.2.4 ke folder baru.
4. Salin file `.env` dari versi 0.2.3 ke folder baru. Jangan membagikan file tersebut.
5. Salin folder `instance/` dari versi lama ke folder baru, atau pastikan `DATABASE_URL` tetap menunjuk ke database lama yang sudah dicadangkan.
6. Jangan menyalin `.venv`; biarkan `run.bat` membangun virtual environment baru.
7. Jalankan `run.bat`. Pada startup, migrasi aditif menambahkan kolom provenance/review yang diperlukan tanpa menghapus isi arsip.

**Penting:** migrasi versi ini menambah kolom database. Cadangkan database sebelum pertama kali menjalankan v0.2.4. Entri lama tetap ada; status teks dan atribusinya tidak ditimpa. Entri lama diberi penanda `legacy_not_assessed`/`pending_human_review` pada kolom baru agar tidak seolah-olah pernah melewati pemeriksaan versi ini. Audit terbaru dapat menunjukkan kekurangan bukti lama, tetapi tidak mengedit atau menghapus entri tersebut.

### Apa yang berubah

- **Source Authority:** sumber diklasifikasikan sebagai repositori teks primer, referensi akademis sekunder, publikasi akademis universitas, repositori universitas yang belum dinilai, atau web pendukung. Domain universitas generik tidak otomatis dianggap akademis. Dokumen yang mengidentifikasi diri sebagai tugas mahasiswa/proyek kelas—termasuk pola judul seperti “ARP Final”—diklasifikasikan sebagai repositori yang belum dinilai dan tidak mendukung `partially_verified`.
- **Evidence Traceability:** entri baru menyimpan satu `evidence_source_url`, judul sumber, dan excerpt verbatim yang cocok pada teks yang diambil langsung dari URL tersebut. Pada audit, hanya URL tersebut yang dapat mengonfirmasi ulang bukti utama. Sumber pendukung lain tidak dapat menggantikannya hanya karena memuat kata-kata yang sama.
- **Metadata edisi dan bahasa:** bahasa asli, bahasa teks yang diperiksa, nama penerjemah, dan detail edisi dikosongkan kecuali nilainya benar-benar tercantum di dalam excerpt metadata yang cocok verbatim pada halaman sumber. Ini tidak membuktikan mutu edisi kritis; pemeriksaan manusia tetap diperlukan.
- **Contextual Verification:** AI menilai apakah terjemahan/parafrasa setia pada konteks teks yang diambil langsung. Hasil AI bersifat saran, bukan fakta atau persetujuan. `unsupported` menolak kandidat. `faithful`, `partly_faithful`, dan `insufficient_context` tetap memerlukan tinjauan manusia. Jika provider gagal, penilaian ditandai tidak tersedia dan tidak dinaikkan menjadi persetujuan.
- **Tinjauan editorial:** administrator dapat membuka **Pengaturan → Integritas Konten dan Arsip → Audit integritas arsip**, memeriksa sumber, lalu mencatat `approved`, `needs_revision`, atau `rejected` beserta catatan minimal 15 karakter. Persetujuan editorial tidak mengubah `verification_status`. Entri `needs_revision` dan `rejected` disembunyikan dari tampilan publik, tetapi tetap tersimpan di database untuk riwayat.
- **Label beranda:** badge menyebut “Bukti sumber primer cocok” atau “Bukti sumber sekunder cocok” agar tidak disalahartikan sebagai persetujuan keseluruhan terhadap terjemahan/parafrasa.

Pemeriksaan semantik menambah satu permintaan AI per kandidat yang telah lolos pemeriksaan bukti; penggunaan kuota dapat meningkat. Apabila pemeriksaan semantik tidak tersedia, aplikasi menandai tinjauan manusia tetap diperlukan.

### Batas pengujian paket

Paket ini memuat test regresi untuk klasifikasi sumber, tautan bukti, metadata, pemeriksaan semantik, dan keputusan editorial. Jalankan `pytest -q` pada komputer setelah dependensi terpasang. Dalam lingkungan pembuatan paket ini, pemeriksaan sintaks dan JavaScript dapat dilakukan, tetapi pytest penuh dan permintaan API nyata tidak dapat diklaim lulus karena Flask/dependensi aplikasi dan kredensial eksternal tidak tersedia di sana.


## v0.2.5 — Perbaikan visibilitas arsip administrator

Entri yang berstatus `needs_revision` atau `rejected` tetap disembunyikan dari pembaca biasa, tetapi kini tetap terlihat oleh administrator pada halaman Arsip. Administrator dapat memfilter status editorial dan membuka entri tersebut untuk ditinjau. Perubahan ini tidak mengubah atau menghapus data lama dan tidak memerlukan migrasi database.


## Pembaruan v0.2.6 — verifikasi sumber primer Machiavelli

Versi ini menambahkan tindakan administrator yang khusus untuk entri Niccolò Machiavelli tanggal 24 Desember 2026 yang merujuk pada *The Prince*, Chapter XVIII. Buka **Pengaturan → Verifikasi Sumber Primer Khusus** dan jalankan **Verifikasi sumber primer Machiavelli** untuk tanggal entri tersebut.

Tindakan ini hanya mengambil URL tetap Project Gutenberg eBook #1232 (`https://www.gutenberg.org/files/1232/1232-h/1232-h.htm`). Aplikasi memeriksa judul/penulis, penanda Chapter XVIII dan Chapter XIX, serta rentang kata pembuka dan penutup bagian yang mendukung topik kesetiaan pada janji. Jika halaman tidak dapat dibaca atau bukti tidak cocok, data arsip tidak diubah.

Jika pemeriksaan berhasil, URL Gutenberg menjadi sumber bukti primer yang secara eksplisit ditautkan ke entri. Sumber Bard lama tetap disimpan sebagai konteks dan tidak dihapus. Status bukti dapat berubah menjadi `verified` karena teks primer berhasil dicocokkan; hal tersebut **bukan** persetujuan editorial dan bukan jaminan bahwa parafrasa Indonesia sepenuhnya setia. Teks parafrasa tidak ditulis ulang oleh tindakan ini.

Teks Project Gutenberg yang diperiksa adalah terjemahan bahasa Inggris. Nama W. K. Marriott hanya dicatat jika label penerjemah dapat ditemukan di metadata halaman. Bahasa asli karya (Italia) sengaja dibiarkan belum dikonfirmasi oleh halaman terjemahan ini. Penilaian semantik AI bersifat advisory dan hanya dijalankan jika provider AI dikonfigurasi. Administrator tetap harus membaca sumber dan konteks, lalu mencatat keputusan editorial secara terpisah.

Tidak ada perubahan skema database pada v0.2.6. Saat memperbarui, tutup aplikasi/scheduler v0.2.5, ekstrak paket ke folder baru, lalu salin `.env` dan folder `instance` dari versi lama. Jangan menyalin `.venv`.


## v0.2.7 — Perbaikan pemeriksaan sumber Machiavelli

Pembaruan ini mencoba format teks biasa Project Gutenberg eBook #1232 terlebih dahulu, kemudian memakai URL HTML lama sebagai fallback. Pemeriksaan tetap mewajibkan penanda teks verbatim dan batas Chapter XVIII; tidak ada pencocokan fuzzy. Jika tidak cocok, administrator melihat cuplikan diagnostik bab yang secara eksplisit bukan bukti dan tidak disimpan. Gagalnya pemeriksaan tidak mengubah parafrasa, status verifikasi, tinjauan editorial, ataupun arsip.


## v0.2.8 — Machiavelli source verification fix

The specific Project Gutenberg check for *The Prince*, Chapter XVIII now reads up to 500,000 characters (the general web fetch default remains 100,000). This prevents the long eBook from being cut off immediately after the Chapter XVIII heading. Matching is scoped to Chapter XVIII, tolerates line wrapping/whitespace, and stores the original source slice rather than reconstructed text. No fuzzy word matching or bracket-gloss stripping is used. The entry's Indonesian paraphrase and editorial approval state are not rewritten or auto-approved.

## v0.2.9 — Revisi editorial manusia dan riwayat permanen

Versi ini menambahkan ruang kerja administrator untuk memperbarui parafrasa yang sudah memiliki bukti sumber primer `verified`. Setiap penyimpanan membuat satu rekaman `editorial_revision` yang memuat teks sebelumnya, teks baru, catatan keputusan, status editorial sebelumnya, identitas administrator, waktu, URL sumber primer, excerpt verbatim, bahasa asli dan bahasa teks sumber, penerjemah, metadata edisi, bukti metadata, serta snapshot penilaian AI pada saat keputusan dibuat.

Untuk entri Niccolò Machiavelli tanggal 24 Desember 2026, panel memuat usulan parafrasa berikut yang telah disetujui dalam peninjauan proyek. Teks ini hanya menjadi isian awal panel admin; database tidak berubah sampai administrator menekan tombol simpan dan mengonfirmasi tindakan:

> Setiap orang mengakui bahwa seorang penguasa patut dipuji apabila menepati janji, hidup dengan integritas, dan tidak menggunakan kelicikan. Namun, pengalaman menunjukkan bahwa para penguasa yang mencapai keberhasilan besar sering kali tidak terlalu mengindahkan kesetiaan pada janji. Mereka mengetahui cara mengelabui pikiran orang lain melalui kelicikan dan pada akhirnya mengalahkan mereka yang mengandalkan perkataan mereka.

Simpan revisi akan memperbarui teks yang dibaca pengguna, menetapkan status editorial `approved`, dan menyimpan teks sebelumnya serta bukti yang berlaku ke dalam buku besar revisi. Tindakan ini tidak mengubah `verification_status`, bahasa asli, atau metadata yang belum terbukti. Penilaian AI yang mengacu pada teks lama disimpan sebagai snapshot pada riwayat dan ditandai tidak berlaku untuk teks baru; AI tidak dinyatakan telah menilai parafrasa revisi. Bukti harus tetap berstatus `verified`, terhubung ke URL yang sama, memiliki sumber `primary_evidence`, excerpt identik, dan klasifikasi `primary_text_repository`. Pemeriksaan teks lama (optimistic concurrency) mencegah penyimpanan menimpa perubahan yang lebih baru.

### Memperbarui dari v0.2.8

1. Tutup server dan scheduler v0.2.8.
2. Buat salinan folder `instance` sebagai backup.
3. Ekstrak v0.2.9 ke folder baru.
4. Salin `.env` dan folder `instance` dari v0.2.8.
5. Jangan menyalin `.venv`.
6. Jalankan `run.bat`. `db.create_all()` akan membuat tabel `editorial_revision` yang baru; tabel dan baris arsip lama tidak ditimpa.

Penggunaan panel: masuk sebagai administrator → Pengaturan → Revisi dan Persetujuan Editorial → muat tanggal entri → periksa teks dan excerpt sumber → simpan revisi. Riwayat revisi hanya tersedia untuk administrator. Pengguna biasa hanya melihat teks terbaru yang telah disetujui.

## v0.5.0 — Philosophical Knowledge Library & Comparative Intelligence

Versi 0.5.0 menambahkan ruang perpustakaan filosofis yang terpisah dari beranda satu-pemikiran-per-hari.

- **Philosophical Relationship Mapping:** hubungan antar-filsuf dan konsep (pengaruh terdokumentasi, kritik, pertentangan, pengembangan, kemiripan tanpa klaim pengaruh, atau konteks bersama). Hubungan hanya tampil untuk pembaca setelah administrator menyetujui dan excerpt cocok secara verbatim dengan halaman sumber primer/akademis yang dibaca langsung. Klaim pengaruh tidak boleh disimpulkan hanya dari kemiripan tema.
- **Comparative Philosophy:** pengguna dapat membandingkan 2–4 filsuf berdasarkan pertanyaan yang diajukan sendiri. Hasil, pertanyaan, dan riwayat disimpan privat per akun. Fakta historis/tekstual serta klaim persamaan, perbedaan, dan konteks tanpa nomor sumber yang valid dikeluarkan dari bagian tersebut. Pembacaan interpretatif tetap diberi label sebagai interpretasi. Hasil penelusuran web bukan bukti yang otomatis terverifikasi.
- **Historical Intellectual Timeline:** peristiwa kehidupan, karya, publikasi, dan konteks historis/intelektual. Hanya peristiwa yang disetujui manusia setelah sumber dibaca langsung dan excerpt cocok yang tampil untuk pembaca. Tahun SM/BCE disimpan sebagai angka negatif.
- **Original Text Exploration:** panduan membaca karya atas inisiatif pengguna, dengan identifikasi karya, ketersediaan teks, konteks, istilah, dan batasan. Sumber pencarian disimpan sebagai lead riset privat, bukan edisi/teks primer terverifikasi. AI tidak boleh merekonstruksi bahasa asli atau mengarang penerjemah/edisi.
- **Personal Knowledge Collections:** koleksi privat per pengguna untuk entri harian yang sudah boleh dibaca, filsuf aktif, konsep yang disetujui, studi perbandingan, dan eksplorasi karya milik sendiri. Pemeriksaan akses diterapkan saat item ditambahkan.
- **Admin curation:** administrator dapat mengusulkan hubungan dan peristiwa linimasa. Persetujuan melakukan pengambilan ulang URL langsung, exact excerpt match, klasifikasi sumber, dan pengecekan status entitas. Lead pencarian atau cuplikan mesin pencari tidak cukup.

### Memperbarui dari v0.4.0 ke v0.5.0

1. Tutup server dan scheduler v0.4.0.
2. Buat cadangan folder `instance/` atau database eksternal yang ditunjuk `DATABASE_URL`.
3. Ekstrak v0.5.0 ke folder baru.
4. Salin `.env` dan folder `instance/` dari v0.4.0. Bila memakai PostgreSQL, pertahankan `DATABASE_URL` yang sama.
5. Jangan salin `.venv`; jalankan `run.bat` untuk membuat lingkungan virtual baru dan memasang dependensi.
6. `db.create_all()` membuat tabel tambahan `intellectual_relation`, `intellectual_timeline_event`, `comparison_study`, `original_text_exploration`, `knowledge_collection`, dan `knowledge_collection_item`. Tidak ada tabel atau arsip lama yang dihapus.

Tidak ada API key baru. Perbandingan dan eksplorasi teks memerlukan provider AI dan Tavily yang sudah dikonfigurasi. Perbandingan menggunakan satu pencarian Tavily dan satu permintaan AI per permintaan pengguna. Eksplorasi teks menggunakan satu pencarian Tavily dan satu permintaan AI. Kedua fitur dijalankan atas inisiatif pengguna dan hasilnya privat. Fitur kurasi relasi/linimasa tidak memakai AI secara otomatis; administrator memasukkan kandidat dan sistem memverifikasi excerpt langsung saat persetujuan.

**Batasan interpretasi:** status/klasifikasi sumber tidak sama dengan verifikasi penuh semua klaim dalam perbandingan. Nomor sumber adalah jejak awal untuk diperiksa pembaca. Persetujuan hubungan/linimasa memverifikasi excerpt yang ditautkan, bukan otomatis membuktikan seluruh deskripsi atau interpretasi. Tinjauan manusia tetap diperlukan.


## v0.6.0 — Reliability, Security & User Experience

Versi 0.6.0 memperkuat pengoperasian sehari-hari tanpa mengubah alur editorial, riset, atau fitur perpustakaan yang telah diuji pada v0.5.0.

### Perlindungan dan keandalan database

- Pemeriksaan kesehatan database tersedia pada Pengaturan administrator. SQLite menjalankan `PRAGMA quick_check`; PostgreSQL menjalankan query konektivitas `SELECT 1` (ini bukan pemeriksaan korupsi penuh PostgreSQL).
- Backup manual tersedia bagi administrator melalui Pengaturan. SQLite memakai online backup API dan hasilnya diperiksa dengan `PRAGMA quick_check` sebelum ditawarkan untuk diunduh.
- Scheduler membuat backup otomatis harian (default `02:30` mengikuti zona waktu aplikasi) selama worker scheduler berjalan. Default retensi 14 backup, dibatasi 2–60 file.
- PostgreSQL memerlukan driver Python tambahan (`python -m pip install -r requirements-postgresql.txt`) serta `pg_dump` dan `pg_restore` dari PostgreSQL command-line tools. Hasil dump diperiksa dengan `pg_restore --list`. Kredensial tidak dimasukkan ke argumen command line; password diteruskan melalui environment proses.
- Backup disimpan pada `<instance>/backups` secara default; direktori dapat diubah dengan `DATABASE_BACKUP_DIR`. Backup tidak disimpan ke cloud/luar komputer secara otomatis. Salin berkala ke perangkat atau media terpisah.
- File backup belum dienkripsi oleh aplikasi. Folder diberi izin terbatas pada sistem POSIX; di Windows, lindungi folder dengan ACL akun dan enkripsi disk (misalnya BitLocker). Simpan salinan eksternal pada media terenkripsi.
- Skrip `restore_sqlite_backup.py` dan `restore_backup.bat` memulihkan SQLite secara offline. Aplikasi web dan scheduler harus dihentikan terlebih dahulu. Skrip memvalidasi file, membuat salinan database sebelum pemulihan, memeriksa salinan sementara, lalu mengganti database secara atomik. PostgreSQL dipulihkan manual menggunakan `pg_restore`; lihat langkah di bawah.

### Keamanan

- Login menerapkan throttling berbasis kombinasi email/IP dan IP. Setelah 5 kegagalan pada pasangan email/IP dalam 15 menit, pasangan tersebut dibatasi selama 15 menit; ambang IP adalah 30 kegagalan per 15 menit. Alamat email/IP mentah tidak disimpan dalam tabel throttle; yang disimpan adalah HMAC SHA-256 dengan `SECRET_KEY`.
- Data throttle usang dibersihkan saat kegagalan login berikutnya. Rotasi `SECRET_KEY` mengakhiri kemampuan mengenali hash throttle lama, tetapi juga membatalkan sesi bertanda tangan dan cookie aplikasi yang bergantung pada secret lama.
- Sesi aktif menggunakan masa berlaku default 12 jam dan cookie remember 14 hari; keduanya dapat dikonfigurasi dan dibatasi rentangnya.
- Header keamanan menambahkan Content Security Policy, `nosniff`, anti-framing, Referrer Policy, dan Permissions Policy. HSTS hanya dikirim saat `SESSION_COOKIE_SECURE=true`.
- Aplikasi memerlukan Flask 3.1 atau lebih baru agar konfigurasi `TRUSTED_HOSTS` dapat divalidasi oleh framework. Jika `TRUSTED_HOSTS` kosong, pembatasan host tambahan tidak diaktifkan.
- Backup dan unduhannya hanya tersedia bagi administrator yang telah masuk. Pencarian global mengikuti aturan visibilitas konten pembaca; entri yang ditahan editorial tidak tampil untuk pembaca biasa.

### Pencarian dan pengalaman membaca

- Pencarian global menelusuri entri harian yang terlihat bagi pengguna, direktori filsuf aktif, konsep yang disetujui dan terhubung ke entri, serta sumber yang melekat pada entri yang boleh dibaca. Hasil dibatasi maksimal 7 per jenis.
- Pencarian memerlukan minimal 2 karakter dan membatasi masukan maksimal 100 karakter.
- Preferensi ukuran teks bacaan (kecil/sedang/besar) diterapkan di semua halaman setelah preferensi pengguna dimuat. Skip-link keyboard dan tata letak pencarian responsif ditambahkan.
- Permintaan arsip mengurangi query bookmark per entri menjadi satu query batch untuk halaman yang sedang dimuat. Indeks tambahan mempercepat arsip, relasi, sumber, bookmark, dan riwayat baca.

### Konfigurasi `.env` baru

```env
DATABASE_BACKUP_ENABLED=true
DATABASE_BACKUP_TIME=02:30
DATABASE_BACKUP_RETENTION=14
DATABASE_BACKUP_DIR=
PG_DUMP_PATH=pg_dump
PG_RESTORE_PATH=pg_restore
SESSION_LIFETIME_HOURS=12
REMEMBER_COOKIE_DAYS=14
TRUSTED_HOSTS=
```

Jika variabel ini tidak ditambahkan ke `.env` lama, nilai default aplikasi digunakan. Untuk deployment HTTPS, set `SESSION_COOKIE_SECURE=true`. Tetapkan `TRUSTED_HOSTS` ke hostname yang benar-benar digunakan, dipisahkan koma, bila aplikasi dipublikasikan di jaringan. Jangan mengisi hostname publik yang tidak dikontrol.

### Pemulihan SQLite

1. Hentikan jendela web server dan scheduler.
2. Pastikan file backup `tdp_backup_*.sqlite3` tersedia.
3. Jalankan `restore_backup.bat`, lalu tempel path lengkap file backup; atau jalankan `python restore_sqlite_backup.py "path\ke\backup.sqlite3"`.
4. Periksa pesan sukses dan lokasi salinan database sebelum pemulihan.
5. Jalankan `run.bat` kembali dan periksa arsip serta status aplikasi.

Jangan menjalankan skrip pemulihan saat aplikasi atau scheduler masih aktif. Skrip hanya mendukung SQLite berbasis file, bukan PostgreSQL atau SQLite `:memory:`. Untuk URL relatif standar `sqlite:///daily_philosopher.db`, Flask-SQLAlchemy menyimpan file di `<instance>/daily_philosopher.db`; skrip pemulihan mengikuti lokasi instance ini. URL SQLite absolut tetap mengikuti path absolut yang dikonfigurasi.

### Pemulihan PostgreSQL

Backup `.dump` dibuat dalam format custom. Setelah memilih database tujuan dan memastikan backup yang benar, gunakan PostgreSQL tools dengan contoh: `pg_restore --clean --if-exists --no-owner --no-privileges --dbname="postgresql://USER@HOST:5432/DATABASE" "path\\ke\\backup.dump"`. Masukkan kata sandi melalui prompt atau mekanisme `.pgpass` yang aman, bukan dalam teks perintah. Lakukan pemulihan terlebih dahulu ke database staging bila data produksi penting.

### Upgrade dari v0.5.0

1. Tutup aplikasi dan scheduler v0.5.0.
2. Buat cadangan folder `instance/` dan/atau database eksternal sebelum pembaruan.
3. Ekstrak v0.6.0 ke folder baru.
4. Salin `.env` v0.5.0 dan folder `instance/` (jika SQLite berada di folder itu) ke folder v0.6.0. Jangan salin `.venv`.
5. Tambahkan variabel backup/sesi baru ke `.env` bila ingin mengubah default.
6. Jalankan `run.bat`. Startup membuat tabel `auth_throttle` dan indeks tambahan secara aditif. Tidak ada tabel arsip, bookmark, koleksi, relasi pengetahuan, atau riwayat editorial yang dihapus.

Fitur backup otomatis hanya berjalan ketika proses scheduler hidup. Untuk PostgreSQL, pastikan executable `pg_dump`/`pg_restore` tersedia. Backup lokal pada disk yang sama bukan pengganti backup eksternal.
