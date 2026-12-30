# AplikasiKostopia

Tugas Besar Implementasi dan Pengujian Perangkat Lunak - Kelompok "Bismillah A".

Aplikasi pengelolaan kos untuk **Pemilik Kos** dan **Penghuni Kos**: tagihan & verifikasi pembayaran, data penghuni dan kamar, kendaraan/parkir, aspirasi, perizinan, pengumuman, aturan, penilaian, barang hilang, dan laporan keuangan.

## Teknologi

| Bagian | Teknologi |
|---|---|
| Frontend | Vue 3, Pinia, Vue Router, Vite, Capacitor (Android) |
| Backend | FastAPI, SQLAlchemy 2, PostgreSQL, Alembic, JWT (PyJWT), bcrypt |
| Pengujian | pytest (backend), Vitest + Vue Test Utils (frontend), ESLint |

## Struktur Singkat

```
backend/   FastAPI + PostgreSQL (app/, migrations/, tests/, docs/API.md)
src/       Vue 3 (services/, stores/, composables/, components/, views/, utils/)
android/   Proyek Android Capacitor
Documents/ SKPL & DPPL
```

## Menjalankan Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env   # lalu isi DATABASE_URL dan SECRET_KEY
python -m app.seed            # data contoh (opsional)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Atau klik dua kali `backend\jalankan-server.bat`. Detail ada di [`backend/README.md`](backend/README.md).

## Menjalankan Frontend

```powershell
npm install
npm run dev
```

Buka `http://localhost:5173`. Baca [`README-APLIKASI.md`](README-APLIKASI.md) untuk build APK dan koneksi HP ke backend.

## Pengujian & Lint

```powershell
# Frontend
npm run lint
npm test
npm run coverage
npm run build

# Backend (dari folder backend)
.\.venv\Scripts\python.exe -m pytest -q
```

CI menjalankan seluruh pemeriksaan di atas pada setiap push/PR (`.github/workflows/ci.yml`).

## Migrasi Database (Alembic)

Skema awal tersedia di `backend/migrations/versions/`. Setelah mengubah model:

```powershell
cd backend
.\.venv\Scripts\alembic.exe revision --autogenerate -m "deskripsi perubahan"
.\.venv\Scripts\alembic.exe upgrade head
```

Untuk database yang sebelumnya dibuat lewat `Base.metadata.create_all` (development), tandai sebagai versi awal:

```powershell
.\.venv\Scripts\alembic.exe stamp head
```

## Catatan Keamanan

- `SECRET_KEY` wajib diisi lewat `.env` (minimal 32 karakter, tidak ada default di kode).
- CORS default dibatasi ke origin lokal; jangan gunakan `*` di produksi.
- Login dibatasi 5 percobaan gagal per email+klien per 60 detik.
- File di `/uploads/<nama>` wajib terautentikasi (header `Authorization: Bearer` atau `?token=`).
- Untuk produksi, gunakan HTTPS pada backend dan nonaktifkan cleartext/mixed content di Capacitor.
