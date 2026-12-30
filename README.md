# Kostopia — Aplikasi Manajemen Operasional Kos

Tugas Besar Implementasi dan Pengujian Perangkat Lunak (IMPAL) — Kelompok **"Bismillah A"**

Kostopia adalah aplikasi mobile manajemen kos untuk **Pemilik Kos** dan **Penghuni Kos** yang dibangun menggunakan **Vue 3**, **Capacitor (Android)**, dan backend **FastAPI + PostgreSQL**.

---

## Fitur Utama

### Pemilik Kos
- **Dasbor & Keuangan:** Ringkasan pemasukan, pemantauan tagihan, dan verifikasi bukti pembayaran sewa.
- **Manajemen Penghuni & Kamar:** Data penghuni, penempatan kamar, dan status ketersediaan kamar.
- **Layanan & Informasi:** Pengelolaan pengumuman, aturan kos, tanggapan aspirasi/keluhan, persetujuan izin, papan barang hilang (*Lost & Found*), dan rekap penilaian kos.

### Penghuni Kos
- **Beranda & Tagihan:** Informasi masa sewa, riwayat pembayaran, dan unggah bukti bayar tagihan bulanan.
- **Layanan Penghuni:** Pengajuan aspirasi/keluhan, permohonan izin, serta pelaporan barang hilang/ditemukan.
- **Informasi & Profil:** Pengumuman, aturan kos, penilaian fasilitas, serta manajemen data diri dan kendaraan.

---

## Teknologi yang Digunakan

| Bagian | Teknologi |
| :--- | :--- |
| **Frontend & Mobile** | Vue 3, Pinia, Vue Router, Vite, Capacitor 7 (Android) |
| **Backend API** | Python 3.12, FastAPI, SQLAlchemy, Pydantic, JWT Auth |
| **Database** | PostgreSQL (SQLite didukung untuk pengujian lokal) |
| **Testing** | Pytest (Backend API & Fitur) |

---

## Panduan Menjalankan Proyek

1. **Menjalankan Backend (FastAPI):**
   - Lihat panduan lengkap persiapan database, *seed* data contoh, dan akun login di [`backend/README-RUN-LOGIN.md`](backend/README-RUN-LOGIN.md).
   - Setelah `.venv` dan `.env` siap, klik dua kali `backend\jalankan-server.bat` (berjalan di `http://localhost:8000`).

2. **Menjalankan Frontend & Build APK Android:**
   - Lihat panduan lengkap menjalankan di browser maupun membuat file `.apk` di [`README-APLIKASI.md`](README-APLIKASI.md).
   - Untuk pengembangan cepat di browser:
     ```powershell
     npm install
     npm run dev
     ```
     Buka `http://localhost:5173`.

---

## Dokumen Perangkat Lunak

- **SKPL:** [`Documents/SKPL/Spesifikasi Kebutuhan Perangkat Lunak Kostopia.pdf`](Documents/SKPL/Spesifikasi%20Kebutuhan%20Perangkat%20Lunak%20Kostopia.pdf)
- **DPPL:** [`Documents/DPPL/Deskripsi Perancangan Perangat Lunak Kostopia.pdf`](Documents/DPPL/Deskripsi%20Perancangan%20Perangat%20Lunak%20Kostopia.pdf)
- **Kontrak API:** [`backend/docs/API.md`](backend/docs/API.md)
