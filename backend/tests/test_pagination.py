"""Pengujian paginasi opsional (skip/limit) di endpoint daftar."""
from tests.conftest import daftar, login


def test_paginasi_pengumuman(client, sewa):
    hp = sewa["pemilik"]
    for i in range(3):
        r = client.post("/api/v1/pengumuman", headers=hp, json={
            "judul": f"Info {i}", "isi_pengumuman": "isi", "disematkan": False})
        assert r.status_code == 201

    semua = client.get("/api/v1/pengumuman", headers=hp).json()
    assert len(semua) == 3

    halaman1 = client.get("/api/v1/pengumuman?limit=2", headers=hp).json()
    assert len(halaman1) == 2
    halaman2 = client.get("/api/v1/pengumuman?skip=2&limit=2", headers=hp).json()
    assert len(halaman2) == 1
    assert halaman2[0]["id"] == semua[2]["id"]
    assert client.get("/api/v1/pengumuman?skip=10", headers=hp).json() == []


def test_paginasi_barang_hilang(client, kos):
    h = kos["fajar_h"]
    for i in range(3):
        r = client.post("/api/v1/barang-hilang", headers=h, json={
            "jenis": "Hilang", "judul_barang": f"Barang {i}", "lokasi": "Teras"})
        assert r.status_code == 201

    assert len(client.get("/api/v1/barang-hilang", headers=h).json()) == 3
    assert len(client.get("/api/v1/barang-hilang?limit=2", headers=h).json()) == 2
    assert len(client.get("/api/v1/barang-hilang?skip=1&limit=2", headers=h).json()) == 2
    assert len(client.get("/api/v1/barang-hilang?skip=2&limit=2", headers=h).json()) == 1


def test_paginasi_tagihan_dan_aturan(client, sewa):
    h, hp = sewa["fajar_h"], sewa["pemilik"]
    tagihan = client.get("/api/v1/tagihan", headers=h).json()
    assert len(tagihan) == 1
    assert client.get("/api/v1/tagihan?limit=1", headers=h).json() == tagihan
    assert client.get("/api/v1/tagihan?skip=1", headers=h).json() == []

    for i in range(2):
        assert client.post("/api/v1/aturan", headers=hp, json={
            "judul": f"Aturan {i}", "status_aktif": True}).status_code == 201
    assert len(client.get("/api/v1/aturan?limit=1", headers=hp).json()) == 1
    assert len(client.get("/api/v1/aturan?skip=1&limit=1", headers=hp).json()) == 1


def test_paginasi_parameter_tidak_valid_422(client, kos):
    h = kos["fajar_h"]
    assert client.get("/api/v1/barang-hilang?limit=0", headers=h).status_code == 422
    assert client.get("/api/v1/barang-hilang?limit=201", headers=h).status_code == 422
    assert client.get("/api/v1/barang-hilang?skip=-1", headers=h).status_code == 422
    assert client.get("/api/v1/tagihan?limit=abc", headers=h).status_code == 422


def test_paginasi_penghuni_dan_keuangan(client, sewa):
    hp = sewa["pemilik"]
    assert len(client.get("/api/v1/penghuni?limit=1", headers=hp).json()) == 1
    assert client.get("/api/v1/penghuni?skip=1", headers=hp).json() == []
    # transaksi keuangan kosong tetap valid dengan paginasi
    assert client.get("/api/v1/keuangan/transaksi?limit=5", headers=hp).json() == []
    assert client.get("/api/v1/keuangan/pengeluaran?limit=5", headers=hp).json() == []
