"""Pengujian keamanan: rate limit login, otorisasi kepemilikan, validasi input."""
from tests.conftest import daftar, login


# ---------- Rate limit login ----------

def test_login_dibatasi_setelah_lima_kegagalan(client):
    daftar(client, "Andi", "andi@sukabirus.id")
    body = {"email": "andi@sukabirus.id", "password": "salah123"}
    for _ in range(5):
        assert client.post("/api/v1/auth/login", json=body).status_code == 401

    r = client.post("/api/v1/auth/login", json=body)
    assert r.status_code == 429
    assert "Terlalu banyak percobaan" in r.json()["detail"]

    # Email lain tetap bisa login dari klien yang sama
    daftar(client, "Budi", "budi@sukabirus.id")
    login(client, "budi@sukabirus.id")


def test_login_berhasil_mereset_penghitung_rate_limit(client):
    daftar(client, "Andi", "andi@sukabirus.id")
    salah = {"email": "andi@sukabirus.id", "password": "salah123"}
    for _ in range(4):
        assert client.post("/api/v1/auth/login", json=salah).status_code == 401

    login(client, "andi@sukabirus.id")

    for _ in range(5):
        assert client.post("/api/v1/auth/login", json=salah).status_code == 401
    assert client.post("/api/v1/auth/login", json=salah).status_code == 429


# ---------- Otorisasi kepemilikan ----------

def test_penghuni_lain_tidak_bisa_unggah_bukti_tagihan_orang(client, sewa):
    daftar(client, "Andi", "andi@sukabirus.id")
    ha = login(client, "andi@sukabirus.id")
    t = client.get("/api/v1/tagihan", headers=sewa["fajar_h"]).json()[0]

    r = client.post(
        f"/api/v1/tagihan/{t['id']}/bukti",
        headers=ha,
        json={"bukti_bayar_url": "/uploads/bukti.jpg"},
    )
    assert r.status_code == 403


def test_pemilik_tidak_bisa_unggah_bukti_dan_bukan_pemilik_tidak_bisa_verifikasi(client, sewa):
    h, hp = sewa["fajar_h"], sewa["pemilik"]
    t = client.get("/api/v1/tagihan", headers=h).json()[0]
    r = client.post(
        f"/api/v1/tagihan/{t['id']}/bukti",
        headers=hp,
        json={"bukti_bayar_url": "/uploads/bukti.jpg"},
    )
    assert r.status_code == 403

    r = client.post(f"/api/v1/tagihan/{t['id']}/verifikasi", headers=h, json={"disetujui": True})
    assert r.status_code == 403


def test_penghuni_lain_tidak_bisa_selesaikan_barang_hilang(client, kos):
    h = kos["fajar_h"]
    r = client.post("/api/v1/barang-hilang", headers=h, json={
        "jenis": "Hilang", "judul_barang": "Kunci kamar", "lokasi": "Dapur"})
    assert r.status_code == 201
    barang_id = r.json()["id"]

    daftar(client, "Andi", "andi@sukabirus.id")
    ha = login(client, "andi@sukabirus.id")
    r = client.post(f"/api/v1/barang-hilang/{barang_id}/selesai", headers=ha)
    assert r.status_code == 403
    assert client.post(f"/api/v1/barang-hilang/{barang_id}/selesai", headers=h).status_code == 200


def test_penghuni_tidak_bisa_akses_menu_pemilik(client, sewa):
    h = sewa["fajar_h"]
    endpoints = [
        ("GET", "/api/v1/penghuni", None),
        ("GET", "/api/v1/keuangan/ringkasan", None),
        ("GET", "/api/v1/keuangan/transaksi", None),
        ("GET", "/api/v1/keuangan/rekap.xlsx", None),
        ("POST", "/api/v1/kamar", {"nomor_kamar": "Z9", "harga_dasar": 1000}),
        ("POST", "/api/v1/pengumuman", {"judul": "x", "isi_pengumuman": "y"}),
        ("GET", "/api/v1/dasbor/pemilik", None),
        ("GET", "/api/v1/kendaraan/ringkasan", None),
    ]
    for method, path, payload in endpoints:
        r = client.request(method, path, headers=h, json=payload)
        assert r.status_code == 403, f"{method} {path} -> {r.status_code}"


def test_pemilik_tidak_bisa_akses_menu_penghuni(client, sewa):
    hp = sewa["pemilik"]
    for method, path, payload in [
        ("GET", "/api/v1/dasbor/penghuni", None),
        ("POST", "/api/v1/aspirasi", {"judul": "x", "kategori": "Saran", "deskripsi_kendala": "y"}),
        ("POST", "/api/v1/izin", {
            "jenis_izin": "Pulang Kampung", "tanggal_mulai": "2026-11-10",
            "tanggal_selesai": "2026-11-11", "alasan": "Acara"}),
        ("POST", "/api/v1/penilaian", {"skor_bintang": 5, "aspek": "Umum"}),
    ]:
        r = client.request(method, path, headers=hp, json=payload)
        assert r.status_code == 403, f"{method} {path} -> {r.status_code}"


# ---------- Validasi input ----------

def test_login_email_tidak_valid_422(client):
    r = client.post("/api/v1/auth/login", json={"email": "bukan-email", "password": "rahasia123"})
    assert r.status_code == 422


def test_register_nama_spasi_ditolak_422(client):
    r = client.post("/api/v1/auth/register", json={
        "nama_lengkap": "   ", "email": "spasi@kostopia.id", "password": "rahasia123"})
    assert r.status_code == 422


def test_bukti_bayar_url_harus_path_uploads(client, sewa):
    h = sewa["fajar_h"]
    t = client.get("/api/v1/tagihan", headers=h).json()[0]
    for url in ("https://contoh.com/bukti.jpg", "/uploads/../app/main.py", "/lain/bukti.jpg"):
        r = client.post(f"/api/v1/tagihan/{t['id']}/bukti", headers=h, json={"bukti_bayar_url": url})
        assert r.status_code == 422, url
    # Tagihan tetap belum menunggu verifikasi setelah input ditolak
    assert client.get(f"/api/v1/tagihan/{t['id']}", headers=h).json()["status_tagihan"] == "Belum Bayar"
