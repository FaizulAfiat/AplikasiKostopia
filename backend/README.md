# Kostopia - FastAPI Backend

Backend FastAPI + PostgreSQL untuk aplikasi Kostopia dengan arsitektur berlapis (`endpoints → services → models/schemas`).

## Struktur Proyek

```text
backend/
├── .env.example          # Template konfigurasi (salin ke .env)
├── requirements.txt      # Dependency produksi (versi terkunci)
├── requirements-dev.txt  # Dependency pengujian
├── alembic.ini           # Konfigurasi migrasi database
├── migrations/           # Skrip migrasi Alembic (skema awal sudah tersedia)
├── app/
│   ├── main.py           # Entrypoint FastAPI, CORS, endpoint /uploads terautentikasi
│   ├── seed.py           # Data contoh idempoten
│   ├── core/             # config, database, security, rate_limit, waktu
│   ├── api/v1/           # api.py (router + /health) & endpoints/
│   ├── models/           # Model ORM SQLAlchemy
│   ├── schemas/          # Validasi Pydantic
│   └── services/         # Logika bisnis + paginasi
├── docs/API.md           # Kontrak API
└── tests/                # pytest (SQLite in-memory)
```

## Menjalankan

1. Aktifkan virtual environment (Windows PowerShell):
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
2. Pasang dependency:
   ```powershell
   pip install -r requirements-dev.txt
   ```
3. Salin `.env.example` menjadi `.env`, isi `DATABASE_URL` dan `SECRET_KEY` (min. 32 karakter acak):
   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
4. Jalankan server:
   ```powershell
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
5. Isi data contoh (opsional):
   ```powershell
   python -m app.seed           # jika database kosong
   python -m app.seed --reset   # hapus & buat ulang seluruh data
   ```

Endpoint penting:
- API Root: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- Health check (termasuk cek DB): http://127.0.0.1:8000/api/v1/health

## Migrasi Database

```powershell
alembic upgrade head                              # terapkan skema
alembic revision --autogenerate -m "perubahan"    # setelah mengubah model
alembic stamp head                                # untuk DB lama hasil create_all
```

## Pengujian

```powershell
python -m pytest -q
```

Test memakai SQLite in-memory dan meng-override dependency database, jadi tidak memerlukan PostgreSQL.
Cakupan mencakup autentikasi, guard peran/otorisasi kepemilikan, rate limit login, validasi upload
(magic bytes/ukuran/tipe), proteksi file, paginasi, alur tagihan/verifikasi, keuangan, aspirasi, izin,
pengumuman, penilaian, barang hilang, dan dasbor.

## Aturan Keamanan

- Login dibatasi 5 percobaan gagal per (klien, email) per 60 detik → `429`.
- `/uploads/<nama>` hanya bisa diakses user terautentikasi (header Bearer atau `?token=`).
- Upload dibatasi JPG/PNG/WEBP/PDF maks 5 MB, diverifikasi dengan magic bytes, nama file UUID.
- `bukti_bayar_url` wajib berupa path `/uploads/...` yang valid.
