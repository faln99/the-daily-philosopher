# Panduan Deploy The Daily Philosopher (100% gratis, tanpa kartu kredit)

Aplikasi ini adalah **Flask backend** (bukan static site).  
**GitHub Pages** dan **Cloudflare Pages** **tidak cocok** karena hanya menyajikan file HTML/JS statis.

---

## Rekomendasi terbaik (Desember 2026)

| Urutan | Platform | Cocok? | Catatan penting |
|--------|----------|--------|-----------------|
| **1** | **Render** (Web Service Free) | ✅ Paling direkomendasikan | Tidak perlu kartu. Sleep setelah 15 menit idle (~1 menit cold start). 750 jam/bulan. Env vars aman untuk API key. |
| **2** | **PythonAnywhere** (Beginner) | ⚠️ Bisa, tapi terbatas | Mudah untuk Flask+SQLite. Outbound internet di-whitelist (banyak API AI & situs sumber bisa diblokir). Scheduler terbatas di akun baru. |
| **3** | Railway Free | ⚠️ | Credit kecil / sleep. Bisa tanpa kartu di awal. |
| — | GitHub Pages / Cloudflare Pages | ❌ | Hanya static. Tidak bisa menjalankan Python/Flask/DB/scheduler. |

**Pilihan utama: Render.**

---

## Kenapa bukan pure static?

Aplikasi ini membutuhkan:

- Server Python (Flask + SQLAlchemy)
- Database (SQLite atau PostgreSQL)
- Panggilan ke Tavily + provider AI (Gemini / Groq / OpenRouter)
- Scheduler harian (`scheduler.py`)
- Auth user + session cookie

Semua itu hanya bisa dijalankan di platform yang mendukung **web service / container Python**.

---

## Persiapan sebelum deploy (wajib)

1. **Jangan pernah commit file `.env`**  
   Sudah ada di `.gitignore`. API key hanya diisi di dashboard hosting.

2. **Buat repository GitHub privat atau publik** (disarankan privat jika berisi data sensitif, meski key tidak di repo).

3. File yang sudah disiapkan di repo ini:
   - `requirements.txt` → sudah termasuk `gunicorn`
   - `Procfile` → perintah start untuk platform PaaS
   - `render.yaml` → blueprint opsional Render
   - `runtime.txt` → pin Python 3.12
   - `run.py` → sudah export `app = create_app()` (siap dipakai gunicorn)

---

## Langkah deploy ke Render (gratis, tanpa kartu)

### 1. Push kode ke GitHub

```bash
cd The_Daily_Philosopher_v0.6.0   # atau folder hasil extract
git init
git add .
git commit -m "Cloud-ready: gunicorn + Procfile + render.yaml"
# buat repo di GitHub, lalu:
git remote add origin https://github.com/USERNAME/the-daily-philosopher.git
git branch -M main
git push -u origin main
```

Pastikan `.env` **tidak** ikut ter-commit (`git status` harus bersih dari `.env`).

### 2. Buat Web Service di Render

1. Buka [https://dashboard.render.com](https://dashboard.render.com) → Sign up (GitHub / Google, **tanpa kartu**).
2. **New → Web Service**.
3. Hubungkan repo GitHub Anda.
4. Isi:
   - **Name**: `the-daily-philosopher` (bebas)
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn "run:app" --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`
   - **Instance Type**: **Free**
5. Klik **Advanced** → tambahkan **Environment Variables** (lihat tabel di bawah).
6. Create Web Service.

Render akan build dan memberi URL seperti `https://the-daily-philosopher-xxxx.onrender.com`.

### 3. Environment Variables yang harus diisi di dashboard Render

| Key | Nilai contoh / catatan |
|-----|------------------------|
| `SECRET_KEY` | String acak ≥ 32 karakter (bisa pakai tombol Generate di Render) |
| `SESSION_COOKIE_SECURE` | `true` |
| `ADMIN_EMAIL` | email admin Anda |
| `ADMIN_PASSWORD` | password kuat (≥ 12 karakter) |
| `ALLOW_REGISTRATION` | `true` atau `false` |
| `APP_TIMEZONE` | `Asia/Jakarta` |
| `DATABASE_URL` | Lihat bagian Database di bawah |
| `TAVILY_API_KEY` | key Tavily Anda |
| `AI_PROVIDER` | `gemini` / `groq` / `openrouter` |
| `GEMINI_API_KEY` (atau GROQ / OPENROUTER) | key provider yang dipilih |
| `GEMINI_MODEL` (dll.) | model ID yang Anda pakai |
| `TRUSTED_HOSTS` | hostname Render Anda, contoh: `the-daily-philosopher-xxxx.onrender.com` (opsional tapi disarankan) |

**Jangan** taruh nilai asli di `render.yaml` atau di Git.

### 4. Database di tier gratis

**Masalah:**  
Filesystem Render Free bersifat **ephemeral**. File SQLite di disk hilang setiap kali service sleep / redeploy / restart.

**Opsi realistis (semua gratis):**

| Opsi | Cara | Kelebihan | Kekurangan |
|------|------|-----------|------------|
| **A. SQLite di `/tmp`** | `DATABASE_URL=sqlite:////tmp/daily_philosopher.db` | Paling sederhana | Data hilang saat sleep/redeploy. Cocok untuk demo. |
| **B. Neon Postgres (disarankan)** | Buat project gratis di [neon.tech](https://neon.tech) → copy connection string → set `DATABASE_URL=postgresql+psycopg://...` + install driver | Data tahan lama, gratis | Perlu 1 langkah ekstra |
| **C. Render Postgres Free** | New → Postgres → Free | Terintegrasi | **Kedaluwarsa 30 hari** |

Untuk opsi B (Neon):

```bash
# di requirements.txt sudah ada file terpisah
pip install -r requirements-postgresql.txt
# atau tambahkan ke requirements.txt:
# psycopg[binary]>=3.1,<4
```

Lalu set `DATABASE_URL` di Render ke connection string Neon (format `postgresql+psycopg://user:pass@host/db?sslmode=require`).

### 5. Scheduler harian (daily generation)

Render Free **tidak** menyediakan background worker / cron gratis.

Cara gratis:

1. Buat endpoint admin yang memicu riset (jika belum ada, bisa ditambahkan kemudian), atau
2. Pakai layanan cron eksternal gratis:
   - [https://cron-job.org](https://cron-job.org) (gratis)
   - Atau GitHub Actions `schedule` (gratis untuk repo publik)
3. Cron memanggil URL protected (dengan token rahasia di header/query) sekali sehari sekitar jam 05:30 WIB.

Alternatif sementara: jalankan `python scheduler.py` di komputer lokal yang selalu nyala, atau nonaktifkan auto-generate dan generate manual dari panel admin.

### 6. Setelah live

- Buka URL → daftar / login sebagai admin.
- Cek **Pengaturan** apakah provider AI terdeteksi (status, bukan nilai key).
- Test generate satu entri dari panel admin.
- Set `ALLOW_REGISTRATION=false` setelah akun admin siap jika tidak ingin orang lain daftar.

---

## PythonAnywhere (alternatif cepat)

1. Daftar di [pythonanywhere.com](https://www.pythonanywhere.com) (Beginner free).
2. Upload / git clone kode.
3. Buat virtualenv, install `requirements.txt`.
4. Konfigurasi WSGI file mengarah ke `run:app` atau `app:create_app()`.
5. Set environment variables di Web tab / `.env` di home (jangan commit).
6. **Penting:** free account punya **whitelist outbound**. Banyak domain AI & sumber filsafat mungkin diblokir. Ajukan permintaan whitelist di forum mereka.
7. Scheduler harian tidak tersedia di akun free baru (setelah Jan 2026).

Karena riset AI + scraping sumber sangat bergantung pada outbound bebas, **Render + Neon biasanya lebih andal**.

---

## Keamanan (wajib dibaca)

- Semua API key **hanya** hidup di Environment Variables platform.
- `SECRET_KEY` harus panjang & acak.
- Setelah production: `SESSION_COOKIE_SECURE=true`.
- Jangan expose endpoint admin tanpa autentikasi.
- Backup database secara berkala (Neon punya branch / export; atau fitur backup bawaan app).

---

## Ringkasan langkah tercepat

1. Push kode (tanpa `.env`) ke GitHub.
2. Render → New Web Service → Free → isi env vars.
3. Pakai Neon gratis untuk Postgres (atau SQLite `/tmp` untuk uji coba).
4. Cron eksternal untuk trigger harian (opsional).
5. Selesai — aplikasi live di `*.onrender.com`.

Jika Anda ingin, saya bisa lanjutkan dengan:
- menambahkan endpoint trigger harian yang aman (token-based),
- menyesuaikan path SQLite / instance agar lebih ramah cloud,
- atau menyiapkan GitHub Action untuk scheduled generation.
