"""Pengujian INTEGRASI untuk dokumen DUPL (BA05-DUPL-01).

Setiap fungsi menguji satu butir uji pada proses DFD Level 1 / use case SKPL melalui
RESTful API FastAPI (TestClient) dengan basis data SQLite in-memory.
Penamaan: test_dupl<proses>_<butir>_<kasus>.
"""
from datetime import date, timedelta

import pytest

from tests.conftest import daftar, login

HARI_INI = date.today()


def _sewa(client, kos, lama_bulan=6):
    r = client.post(f"/api/v1/penghuni/{kos['fajar']['id']}/sewa", headers=kos["pemilik"], json={
        "room_id": kos["kamar"][0]["id"], "tanggal_mulai": HARI_INI.isoformat(), "lama_bulan": lama_bulan})
    assert r.status_code == 201, r.text
    return r.json()


def _tagihan(client, kos):
    return client.get("/api/v1/tagihan", headers=kos["fajar_h"]).json()[0]


# ===========================================================================
# DUPL-01  Proses 1.0 Manajemen Akun & Autentikasi
# ===========================================================================

def test_dupl01_01_registrasi_penghuni_valid(client):
    r = client.post("/api/v1/auth/register", json={
        "nama_lengkap": "Fajar Nugraha", "email": "fajar@sukabirus.id",
        "nomor_telepon": "081222451274", "password": "rahasia123"})
    assert r.status_code == 201 and r.json()["peran"] == "Penghuni"


def test_dupl01_01_registrasi_email_terdaftar(client):
    daftar(client, "Fajar", "fajar@sukabirus.id")
    r = client.post("/api/v1/auth/register", json={
        "nama_lengkap": "Fajar 2", "email": "fajar@sukabirus.id", "password": "rahasia123"})
    assert r.status_code == 400
    assert r.json()["detail"] == "Email sudah terdaftar, silakan gunakan email lain"


def test_dupl01_01_registrasi_sandi_pendek(client):
    r = client.post("/api/v1/auth/register", json={
        "nama_lengkap": "X", "email": "x@sukabirus.id", "password": "123"})
    assert r.status_code == 422


def test_dupl01_01_registrasi_pemilik_kedua(client):
    assert client.get("/api/v1/auth/status-registrasi").json() == {"pemilik_terdaftar": False}
    daftar(client, "Budi Utomo", "budi@kostopia.id", "Pemilik", "pemilik2026")
    assert client.get("/api/v1/auth/status-registrasi").json() == {"pemilik_terdaftar": True}
    r = client.post("/api/v1/auth/register", json={
        "nama_lengkap": "Pemilik Lain", "email": "lain@kostopia.id", "password": "rahasia123", "peran": "Pemilik"})
    assert r.status_code == 400


def test_dupl01_02_login_pemilik(client):
    daftar(client, "Budi Utomo", "budi@kostopia.id", "Pemilik", "pemilik2026")
    r = client.post("/api/v1/auth/login", json={"email": "budi@kostopia.id", "password": "pemilik2026"})
    assert r.status_code == 200
    assert r.json()["role"] == "Pemilik" and r.json()["token_type"] == "bearer"


def test_dupl01_02_login_penghuni(client):
    daftar(client, "Fajar", "fajar@sukabirus.id")
    r = client.post("/api/v1/auth/login", json={"email": "fajar@sukabirus.id", "password": "rahasia123"})
    assert r.status_code == 200 and r.json()["role"] == "Penghuni"


def test_dupl01_02_login_kredensial_salah(client):
    daftar(client, "Fajar", "fajar@sukabirus.id")
    r = client.post("/api/v1/auth/login", json={"email": "fajar@sukabirus.id", "password": "salahsalah"})
    assert r.status_code == 401 and r.json()["detail"] == "Email atau kata sandi salah"
    r = client.post("/api/v1/auth/login", json={"email": "aaa@aaa.id", "password": "aaa"})
    assert r.status_code == 401


def test_dupl01_03_hak_akses_penghuni_ke_fitur_pemilik(client, pemilik):
    daftar(client, "Fajar", "fajar@sukabirus.id")
    h = login(client, "fajar@sukabirus.id")
    assert client.get("/api/v1/dasbor/pemilik", headers=h).status_code == 403
    assert client.post("/api/v1/kamar", headers=h, json={"nomor_kamar": "Z1", "harga_dasar": 1}).status_code == 403
    assert client.get("/api/v1/keuangan/ringkasan", headers=h).status_code == 403
    assert client.get("/api/v1/dasbor/pemilik", headers=pemilik).status_code == 200


def test_dupl01_03_tanpa_token_atau_token_palsu(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer token-palsu"}).status_code == 401


# ===========================================================================
# DUPL-02  Pengelolaan Akun, Masa Sewa & Parkir
# ===========================================================================

def test_dupl02_01_perbarui_biodata(client, kos):
    r = client.put("/api/v1/auth/me", headers=kos["fajar_h"], json={
        "nama_lengkap": "Fajar Nugraha", "kontak_darurat_nama": "Ibu Nugraha",
        "kontak_darurat_telepon": "081390012182"})
    assert r.status_code == 200 and r.json()["kontak_darurat_nama"] == "Ibu Nugraha"


def test_dupl02_01_perbarui_biodata_nama_kosong(client, kos):
    r = client.put("/api/v1/auth/me", headers=kos["fajar_h"], json={"nama_lengkap": ""})
    assert r.status_code == 422


def test_dupl02_02_ganti_sandi(client, kos):
    h = kos["fajar_h"]
    assert client.post("/api/v1/auth/ganti-sandi", headers=h,
                       json={"sandi_lama": "salah123", "sandi_baru": "barubaru1"}).status_code == 400
    assert client.post("/api/v1/auth/ganti-sandi", headers=h,
                       json={"sandi_lama": "rahasia123", "sandi_baru": "barubaru1"}).status_code == 200
    login(client, "fajar@sukabirus.id", "barubaru1")


def test_dupl02_03_daftar_kendaraan_valid(client, kos):
    r = client.post("/api/v1/kendaraan", headers=kos["fajar_h"], json={
        "nomor_polisi": "d 4521  fng", "jenis_kendaraan": "Motor", "merk_warna": "Honda Beat - Hitam"})
    assert r.status_code == 201 and r.json()["nomor_polisi"] == "D 4521 FNG"
    ring = client.get("/api/v1/kendaraan/ringkasan", headers=kos["pemilik"]).json()
    assert ring["motor_terpakai"] == 1


def test_dupl02_03_daftar_kendaraan_plat_duplikat(client, kos):
    h = kos["fajar_h"]
    client.post("/api/v1/kendaraan", headers=h, json={"nomor_polisi": "D 4521 FNG", "jenis_kendaraan": "Motor"})
    r = client.post("/api/v1/kendaraan", headers=h, json={"nomor_polisi": "D 4521 FNG", "jenis_kendaraan": "Motor"})
    assert r.status_code == 400 and r.json()["detail"] == "Nomor polisi sudah terdaftar"


def test_dupl02_03_daftar_kendaraan_kapasitas_penuh(client, kos):
    client.put("/api/v1/profil", headers=kos["pemilik"], json={"kapasitas_parkir_mobil": 1})
    h = kos["fajar_h"]
    assert client.post("/api/v1/kendaraan", headers=h, json={"nomor_polisi": "D 1 AA", "jenis_kendaraan": "Mobil"}).status_code == 201
    r = client.post("/api/v1/kendaraan", headers=h, json={"nomor_polisi": "D 2 BB", "jenis_kendaraan": "Mobil"})
    assert r.status_code == 400 and r.json()["detail"] == "Kapasitas parkir mobil sudah penuh"


def test_dupl02_04_atur_slot_parkir_bentrok(client, kos):
    h, hp = kos["fajar_h"], kos["pemilik"]
    k1 = client.post("/api/v1/kendaraan", headers=h, json={"nomor_polisi": "D 1 AA", "jenis_kendaraan": "Motor"}).json()
    k2 = client.post("/api/v1/kendaraan", headers=h, json={"nomor_polisi": "D 2 BB", "jenis_kendaraan": "Motor"}).json()
    assert client.patch(f"/api/v1/kendaraan/{k1['id']}", headers=hp, json={"slot_parkir": "M-01"}).json()["slot_parkir"] == "M-01"
    assert client.patch(f"/api/v1/kendaraan/{k2['id']}", headers=hp, json={"slot_parkir": "M-01"}).status_code == 400


def test_dupl02_05_penempatan_dan_masa_sewa(client, kos):
    p = _sewa(client, kos, lama_bulan=6)
    assert p["sewa"]["status_sewa"] == "Aktif" and p["sewa"]["kamar"] == "A01"
    d = client.get("/api/v1/dasbor/penghuni", headers=kos["fajar_h"]).json()
    assert d["kamar"] == "A01" and d["sewa_mulai"] == HARI_INI.isoformat()
    assert d["sewa_sampai"] == p["sewa"]["tanggal_jatuh_tempo"]


def test_dupl02_05_penempatan_kamar_tidak_tersedia(client, kos):
    _sewa(client, kos)
    daftar(client, "Andi", "andi@sukabirus.id")
    andi = client.get("/api/v1/penghuni/belum-ditempatkan", headers=kos["pemilik"]).json()[0]
    r = client.post(f"/api/v1/penghuni/{andi['id']}/sewa", headers=kos["pemilik"], json={
        "room_id": kos["kamar"][0]["id"], "tanggal_mulai": HARI_INI.isoformat(), "lama_bulan": 1})
    assert r.status_code == 400 and r.json()["detail"] == "Kamar A01 tidak tersedia"


def test_dupl02_05_penempatan_lama_sewa_nol(client, kos):
    r = client.post(f"/api/v1/penghuni/{kos['fajar']['id']}/sewa", headers=kos["pemilik"], json={
        "room_id": kos["kamar"][0]["id"], "tanggal_mulai": HARI_INI.isoformat(), "lama_bulan": 0})
    assert r.status_code == 422


def test_dupl02_06_ubah_status_penghuni_keluar(client, kos):
    _sewa(client, kos)
    r = client.patch(f"/api/v1/penghuni/{kos['fajar']['id']}/status", headers=kos["pemilik"],
                     json={"status_sewa": "Sudah Keluar"})
    assert r.status_code == 200 and r.json()["sewa"]["status_sewa"] == "Sudah Keluar"
    a01 = next(k for k in client.get("/api/v1/kamar", headers=kos["pemilik"]).json() if k["nomor_kamar"] == "A01")
    assert a01["status_ketersediaan"] == "Tersedia"


def test_dupl02_06_ubah_status_tidak_valid(client, kos):
    _sewa(client, kos)
    r = client.patch(f"/api/v1/penghuni/{kos['fajar']['id']}/status", headers=kos["pemilik"],
                     json={"status_sewa": "Diusir"})
    assert r.status_code == 422


# ===========================================================================
# DUPL-03  Proses 2.0 Pengelolaan Keuangan
# ===========================================================================

def test_dupl03_01_tarif_sewa_tanpa_parkir(client, kos):
    hp = kos["pemilik"]
    r = client.put(f"/api/v1/kamar/{kos['kamar'][0]['id']}", headers=hp, json={"harga_dasar": 1000000})
    assert r.status_code == 200 and r.json()["harga_dasar"] == 1000000
    profil = client.get("/api/v1/profil", headers=hp).json()
    assert "tarif_parkir_motor" not in profil and "tarif_parkir_mobil" not in profil
    client.post("/api/v1/kendaraan", headers=kos["fajar_h"], json={"nomor_polisi": "D 3 CC", "jenis_kendaraan": "Mobil"})
    _sewa(client, kos)
    t = _tagihan(client, kos)
    assert t["jumlah_tagihan"] == 1000000
    assert t["komponen"] == [{"nama": "Sewa kamar A01", "jumlah": 1000000}]


def test_dupl03_01_tarif_negatif(client, kos):
    r = client.put(f"/api/v1/kamar/{kos['kamar'][0]['id']}", headers=kos["pemilik"], json={"harga_dasar": -5})
    assert r.status_code == 422


def test_dupl03_02_tagihan_otomatis(client, kos):
    _sewa(client, kos)
    t1 = client.get("/api/v1/tagihan", headers=kos["fajar_h"]).json()
    t2 = client.get("/api/v1/tagihan", headers=kos["fajar_h"]).json()
    assert len(t1) == len(t2) == 1
    assert t1[0]["status_tagihan"] == "Belum Bayar" and t1[0]["periode"] == HARI_INI.strftime("%Y-%m")


def test_dupl03_03_unggah_bukti_bayar(client, kos):
    _sewa(client, kos)
    t = _tagihan(client, kos)
    r = client.post(f"/api/v1/tagihan/{t['id']}/bukti", headers=kos["fajar_h"], json={"bukti_bayar_url": "/uploads/bukti.jpg"})
    assert r.status_code == 200 and r.json()["status_tagihan"] == "Menunggu Verifikasi"


def test_dupl03_03_unggah_file_tidak_didukung(client, kos):
    r = client.post("/api/v1/files", headers=kos["fajar_h"], files={"file": ("bukti.txt", b"halo", "text/plain")})
    assert r.status_code == 422


def test_dupl03_04_validasi_setujui(client, kos):
    _sewa(client, kos)
    t = _tagihan(client, kos)
    client.post(f"/api/v1/tagihan/{t['id']}/bukti", headers=kos["fajar_h"], json={"bukti_bayar_url": "/uploads/bukti.jpg"})
    r = client.post(f"/api/v1/tagihan/{t['id']}/verifikasi", headers=kos["pemilik"], json={"disetujui": True})
    assert r.status_code == 200 and r.json()["status_tagihan"] == "Lunas"
    ring = client.get("/api/v1/keuangan/ringkasan", headers=kos["pemilik"]).json()
    assert ring["pemasukan"] == t["jumlah_tagihan"] and ring["jumlah_lunas"] == 1


def test_dupl03_04_validasi_tolak_dengan_alasan(client, kos):
    _sewa(client, kos)
    t = _tagihan(client, kos)
    client.post(f"/api/v1/tagihan/{t['id']}/bukti", headers=kos["fajar_h"], json={"bukti_bayar_url": "/uploads/bukti.jpg"})
    assert client.post(f"/api/v1/tagihan/{t['id']}/verifikasi", headers=kos["pemilik"],
                       json={"disetujui": False}).status_code == 422
    r = client.post(f"/api/v1/tagihan/{t['id']}/verifikasi", headers=kos["pemilik"],
                    json={"disetujui": False, "alasan": "Nominal tidak sesuai"})
    assert r.status_code == 200 and r.json()["status_tagihan"] == "Ditolak"


def test_dupl03_04_validasi_oleh_penghuni(client, kos):
    _sewa(client, kos)
    t = _tagihan(client, kos)
    client.post(f"/api/v1/tagihan/{t['id']}/bukti", headers=kos["fajar_h"], json={"bukti_bayar_url": "/uploads/bukti.jpg"})
    r = client.post(f"/api/v1/tagihan/{t['id']}/verifikasi", headers=kos["fajar_h"], json={"disetujui": True})
    assert r.status_code == 403


def test_dupl03_05_rekap_dan_pengeluaran(client, kos):
    hp = kos["pemilik"]
    assert client.post("/api/v1/keuangan/pengeluaran", headers=hp, json={
        "tanggal": HARI_INI.isoformat(), "keterangan": "Token listrik", "kategori": "Listrik", "nominal": 500000}).status_code == 201
    awal = HARI_INI.replace(day=1).isoformat()
    ring = client.get(f"/api/v1/keuangan/ringkasan?dari={awal}&sampai={HARI_INI.isoformat()}", headers=hp).json()
    assert ring["pengeluaran"] == 500000 and ring["laba_bersih"] == ring["pemasukan"] - 500000
    r = client.get(f"/api/v1/keuangan/rekap.xlsx?dari={awal}&sampai={HARI_INI.isoformat()}", headers=hp)
    assert r.status_code == 200 and r.content[:2] == b"PK"


def test_dupl03_05_pengeluaran_nominal_nol(client, kos):
    r = client.post("/api/v1/keuangan/pengeluaran", headers=kos["pemilik"], json={
        "tanggal": HARI_INI.isoformat(), "keterangan": "x", "kategori": "Listrik", "nominal": 0})
    assert r.status_code == 422


# ===========================================================================
# DUPL-04  Proses 3.0 Pengelolaan Aspirasi & Perizinan
# ===========================================================================

def test_dupl04_01_kirim_aspirasi(client, kos):
    r = client.post("/api/v1/aspirasi", headers=kos["fajar_h"], json={
        "judul": "Keran bocor", "kategori": "Kerusakan", "deskripsi_kendala": "Keran kamar mandi bocor",
        "lampiran_foto_urls": ["/uploads/a.jpg"]})
    assert r.status_code == 201 and r.json()["status_penanganan"] == "Menunggu"
    assert len(client.get("/api/v1/aspirasi", headers=kos["pemilik"]).json()) == 1


def test_dupl04_01_kirim_aspirasi_tidak_valid(client, kos):
    h = kos["fajar_h"]
    assert client.post("/api/v1/aspirasi", headers=h, json={
        "judul": " ", "kategori": "Kerusakan", "deskripsi_kendala": "Bocor"}).status_code == 422
    assert client.post("/api/v1/aspirasi", headers=h, json={
        "judul": "Foto", "kategori": "Kerusakan", "deskripsi_kendala": "x",
        "lampiran_foto_urls": ["/a.jpg", "/b.jpg", "/c.jpg", "/d.jpg"]}).status_code == 422


def test_dupl04_02_tanggapi_aspirasi(client, kos):
    a = client.post("/api/v1/aspirasi", headers=kos["fajar_h"], json={
        "judul": "Lampu mati", "kategori": "Fasilitas", "deskripsi_kendala": "Lampu lorong mati"}).json()
    r = client.patch(f"/api/v1/aspirasi/{a['id']}", headers=kos["pemilik"], json={
        "status_penanganan": "Sedang Diproses", "tanggapan_pemilik": "Diganti besok"})
    assert r.status_code == 200 and r.json()["tanggapan_pemilik"] == "Diganti besok"
    riwayat = client.get("/api/v1/aspirasi", headers=kos["fajar_h"]).json()
    assert riwayat[0]["status_penanganan"] == "Sedang Diproses"


def test_dupl04_02_tanggapi_aspirasi_oleh_penghuni(client, kos):
    a = client.post("/api/v1/aspirasi", headers=kos["fajar_h"], json={
        "judul": "Lampu mati", "kategori": "Fasilitas", "deskripsi_kendala": "x"}).json()
    assert client.patch(f"/api/v1/aspirasi/{a['id']}", headers=kos["fajar_h"],
                        json={"status_penanganan": "Selesai"}).status_code == 403


def test_dupl04_03_ajukan_izin(client, kos):
    r = client.post("/api/v1/izin", headers=kos["fajar_h"], json={
        "jenis_izin": "Pulang Kampung", "tanggal_mulai": HARI_INI.isoformat(),
        "tanggal_selesai": (HARI_INI + timedelta(days=4)).isoformat(), "alasan": "Acara keluarga"})
    assert r.status_code == 201 and r.json()["status_izin"] == "Pending" and r.json()["durasi"] == "5 hari"
    d = client.get("/api/v1/dasbor/pemilik", headers=kos["pemilik"]).json()
    assert d["perlu_tindakan"]["izin_pending"] == 1


def test_dupl04_03_ajukan_izin_tanggal_terbalik(client, kos):
    r = client.post("/api/v1/izin", headers=kos["fajar_h"], json={
        "jenis_izin": "Pulang Kampung", "tanggal_mulai": HARI_INI.isoformat(),
        "tanggal_selesai": (HARI_INI - timedelta(days=1)).isoformat(), "alasan": "x"})
    assert r.status_code == 422


def test_dupl04_04_putuskan_izin(client, kos):
    izin = client.post("/api/v1/izin", headers=kos["fajar_h"], json={
        "jenis_izin": "Menginap di Luar", "tanggal_mulai": HARI_INI.isoformat(),
        "tanggal_selesai": HARI_INI.isoformat(), "alasan": "Kerja kelompok"}).json()
    r = client.patch(f"/api/v1/izin/{izin['id']}", headers=kos["pemilik"],
                     json={"status_izin": "Disetujui", "catatan_pemilik": "Hati-hati"})
    assert r.status_code == 200 and r.json()["status_izin"] == "Disetujui"
    assert client.get("/api/v1/izin", headers=kos["fajar_h"]).json()[0]["catatan_pemilik"] == "Hati-hati"


def test_dupl04_04_putuskan_izin_dua_kali(client, kos):
    izin = client.post("/api/v1/izin", headers=kos["fajar_h"], json={
        "jenis_izin": "Lainnya", "tanggal_mulai": HARI_INI.isoformat(),
        "tanggal_selesai": HARI_INI.isoformat(), "alasan": "x"}).json()
    client.patch(f"/api/v1/izin/{izin['id']}", headers=kos["pemilik"], json={"status_izin": "Ditolak"})
    r = client.patch(f"/api/v1/izin/{izin['id']}", headers=kos["pemilik"], json={"status_izin": "Disetujui"})
    assert r.status_code == 400


# ===========================================================================
# DUPL-05  Proses 4.0 Layanan Informasi & Evaluasi
# ===========================================================================

def test_dupl05_01_siarkan_pengumuman(client, kos):
    _sewa(client, kos)
    r = client.post("/api/v1/pengumuman", headers=kos["pemilik"], json={
        "judul": "Pemadaman listrik", "isi_pengumuman": "Sabtu 09.00-12.00", "disematkan": True})
    assert r.status_code == 201
    d = client.get("/api/v1/dasbor/penghuni", headers=kos["fajar_h"]).json()
    assert d["pengumuman_terbaru"]["judul"] == "Pemadaman listrik"


def test_dupl05_01_pengumuman_oleh_penghuni(client, kos):
    r = client.post("/api/v1/pengumuman", headers=kos["fajar_h"], json={"judul": "x", "isi_pengumuman": "y"})
    assert r.status_code == 403


def test_dupl05_02_aturan_dinamis(client, kos):
    hp, h = kos["pemilik"], kos["fajar_h"]
    a = client.post("/api/v1/aturan", headers=hp, json={
        "judul": "Jam malam 23.00", "sanksi": "Teguran", "status_aktif": True}).json()
    r = client.put(f"/api/v1/aturan/{a['id']}", headers=hp, json={"judul": "Jam malam 22.00"})
    assert r.status_code == 200
    assert [x["judul"] for x in client.get("/api/v1/aturan", headers=h).json()] == ["Jam malam 22.00"]
    assert client.delete(f"/api/v1/aturan/{a['id']}", headers=hp).status_code == 204
    assert client.get("/api/v1/aturan", headers=h).json() == []


def test_dupl05_02_aturan_judul_kosong(client, kos):
    assert client.post("/api/v1/aturan", headers=kos["pemilik"], json={"judul": ""}).status_code == 422


def test_dupl05_03_lapor_barang_hilang(client, kos):
    r = client.post("/api/v1/barang-hilang", headers=kos["fajar_h"], json={
        "jenis": "Hilang", "judul_barang": "Payung lipat hitam", "lokasi": "Teras", "foto_url": "/uploads/p.jpg"})
    assert r.status_code == 201 and r.json()["status_barang"] == "Aktif"
    assert len(client.get("/api/v1/barang-hilang", headers=kos["pemilik"]).json()) == 1


def test_dupl05_03_lapor_barang_nama_kosong(client, kos):
    r = client.post("/api/v1/barang-hilang", headers=kos["fajar_h"], json={"jenis": "Hilang", "judul_barang": "  "})
    assert r.status_code == 422


def test_dupl05_04_pelapor_tandai_selesai(client, kos):
    b = client.post("/api/v1/barang-hilang", headers=kos["fajar_h"], json={"jenis": "Temuan", "judul_barang": "Kunci"}).json()
    r = client.post(f"/api/v1/barang-hilang/{b['id']}/selesai", headers=kos["fajar_h"])
    assert r.status_code == 200 and r.json()["status_barang"] == "Selesai"


@pytest.mark.xfail(
    strict=True,
    reason="Temuan DUPL-05_04 terhadap SKPL FR-LF-03: implementasi saat ini menolak Pemilik yang bukan pelapor (HTTP 403).",
)
def test_dupl05_04_pemilik_tandai_selesai_sesuai_skpl(client, kos):
    """FR-LF-03 (SKPL): pelapor ATAU pemilik kos dapat mengubah status laporan menjadi Selesai."""
    b = client.post("/api/v1/barang-hilang", headers=kos["fajar_h"], json={"jenis": "Hilang", "judul_barang": "Dompet"}).json()
    r = client.post(f"/api/v1/barang-hilang/{b['id']}/selesai", headers=kos["pemilik"])
    assert r.status_code == 200, r.json()


def test_dupl05_05_beri_penilaian(client, kos):
    h = kos["fajar_h"]
    for skor, aspek in ((5, "Kebersihan"), (4, "Keamanan")):
        assert client.post("/api/v1/penilaian", headers=h, json={
            "skor_bintang": skor, "aspek": aspek, "ulasan_feedback": "Nyaman"}).status_code == 201
    ring = client.get("/api/v1/penilaian/ringkasan", headers=kos["pemilik"]).json()
    assert ring["rata_rata"] == 4.5 and ring["jumlah"] == 2


def test_dupl05_05_penilaian_di_luar_rentang(client, kos):
    h = kos["fajar_h"]
    assert client.post("/api/v1/penilaian", headers=h, json={"skor_bintang": 6, "aspek": "Umum"}).status_code == 422
    assert client.post("/api/v1/penilaian", headers=h, json={"skor_bintang": 0, "aspek": "Umum"}).status_code == 422
    assert client.post("/api/v1/penilaian", headers=kos["pemilik"], json={"skor_bintang": 5, "aspek": "Umum"}).status_code == 403
