
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core.waktu import tambah_bulan
from app.models.domain import (
    Lease, PeranPengguna, Room, Transaction, User,
    SEWA_AKTIF, SEWA_KELUAR, SEWA_TENGGANG,
    TAGIHAN_BELUM, TAGIHAN_DITOLAK, TAGIHAN_LUNAS, TAGIHAN_MENUNGGU,
)
from app.schemas.user import UserRegister
from app.services import tagihan as svc
from app.services import user_services
from app.services.izin import hitung_durasi


# ---------------------------------------------------------------------------
# Data uji
# ---------------------------------------------------------------------------

def _siapkan(db, status_tagihan=TAGIHAN_MENUNGGU, status_sewa=SEWA_TENGGANG,
             jatuh_tempo_sewa=date(2026, 12, 15)):
    pemilik = User(nama_lengkap="Budi Utomo", email="budi@kostopia.id", password_hash="x",
                   peran=PeranPengguna.pemilik)
    penghuni = User(nama_lengkap="Fajar Nugraha", email="fajar@sukabirus.id", password_hash="x",
                    peran=PeranPengguna.penghuni)
    kamar = Room(nomor_kamar="A01", harga_dasar=950000, lantai=1)
    db.add_all([pemilik, penghuni, kamar])
    db.flush()
    lease = Lease(user_id=penghuni.id, room_id=kamar.id, tanggal_mulai=date(2026, 11, 15),
                  tanggal_jatuh_tempo=jatuh_tempo_sewa, status_sewa=status_sewa)
    db.add(lease)
    db.flush()
    tagihan = Transaction(lease_id=lease.id, periode="2026-12", jumlah_tagihan=950000,
                          komponen_biaya=[{"nama": "Sewa kamar A01", "jumlah": 950000}],
                          jatuh_tempo=date(2026, 12, 10), batas_tenggang=date(2026, 12, 15),
                          bukti_bayar_url="/uploads/bukti.jpg", status_tagihan=status_tagihan)
    db.add(tagihan)
    db.commit()
    return pemilik, penghuni, lease, tagihan


def _profil(**kw):
    base = dict(tarif_parkir_motor=50000, tarif_parkir_mobil=75000,
                tanggal_jatuh_tempo=10, masa_tenggang_hari=5)
    base.update(kw)
    return SimpleNamespace(**base)


def _lease_palsu(kendaraan, harga=950000, mulai=date(2026, 1, 1)):
    penyewa = SimpleNamespace(kendaraan=kendaraan)
    return SimpleNamespace(id=1, kamar=SimpleNamespace(nomor_kamar="B02", harga_dasar=harga),
                           penyewa=penyewa, tanggal_mulai=mulai)


def _kendaraan(i, jenis):
    return SimpleNamespace(id=i, jenis_kendaraan=jenis)


# ---------------------------------------------------------------------------
# A. WHITE BOX - basis path verifikasi()
# ---------------------------------------------------------------------------

def test_wb_p1_status_bukan_menunggu(db):
    """P1: 1-2-3-14 | tagihan berstatus Belum Bayar -> HTTP 400."""
    pemilik, _, _, t = _siapkan(db, status_tagihan=TAGIHAN_BELUM)
    with pytest.raises(HTTPException) as e:
        svc.verifikasi(db, t.id, pemilik, True, None)
    assert e.value.status_code == 400


def test_wb_p2_setujui_perpanjang_dan_aktifkan(db):
    """P2: 1-2-4-5-6-7-8-9-13-14 | disetujui, ada jatuh tempo, sewa Masa Tenggang."""
    pemilik, _, lease, t = _siapkan(db)
    hasil = svc.verifikasi(db, t.id, pemilik, True, None)
    assert hasil.status_tagihan == TAGIHAN_LUNAS and hasil.diverifikasi_at is not None
    db.refresh(lease)
    assert lease.tanggal_jatuh_tempo == date(2027, 1, 15)
    assert lease.status_sewa == SEWA_AKTIF


def test_wb_p3_setujui_tanpa_jatuh_tempo(db):
    """P3: 1-2-4-5-6-8-9-13-14 | disetujui, tanggal_jatuh_tempo sewa kosong."""
    pemilik, _, lease, t = _siapkan(db, jatuh_tempo_sewa=None)
    hasil = svc.verifikasi(db, t.id, pemilik, True, None)
    db.refresh(lease)
    assert hasil.status_tagihan == TAGIHAN_LUNAS
    assert lease.tanggal_jatuh_tempo is None and lease.status_sewa == SEWA_AKTIF


def test_wb_p4_setujui_sewa_sudah_keluar(db):
    """P4: 1-2-4-5-6-7-8-13-14 | disetujui, sewa Sudah Keluar tidak diaktifkan kembali."""
    pemilik, _, lease, t = _siapkan(db, status_sewa=SEWA_KELUAR)
    svc.verifikasi(db, t.id, pemilik, True, None)
    db.refresh(lease)
    assert lease.status_sewa == SEWA_KELUAR


def test_wb_p5_tolak_tanpa_alasan(db):
    """P5: 1-2-4-10-11-14 | ditolak tanpa alasan -> HTTP 422."""
    pemilik, _, _, t = _siapkan(db)
    with pytest.raises(HTTPException) as e:
        svc.verifikasi(db, t.id, pemilik, False, None)
    assert e.value.status_code == 422


def test_wb_p5b_tolak_alasan_spasi(db):
    """P5 (cakupan kondisi): alasan hanya berisi spasi -> HTTP 422."""
    pemilik, _, _, t = _siapkan(db)
    with pytest.raises(HTTPException) as e:
        svc.verifikasi(db, t.id, pemilik, False, "   ")
    assert e.value.status_code == 422


def test_wb_p6_tolak_dengan_alasan(db):
    """P6: 1-2-4-10-12-13-14 | ditolak dengan alasan -> status Ditolak."""
    pemilik, _, _, t = _siapkan(db)
    hasil = svc.verifikasi(db, t.id, pemilik, False, "  Nominal tidak sesuai ")
    assert hasil.status_tagihan == TAGIHAN_DITOLAK
    assert hasil.alasan_tolak == "Nominal tidak sesuai"


# ---------------------------------------------------------------------------
# B. PENGUJIAN MODUL/KELAS
# ---------------------------------------------------------------------------

# --- services.tagihan.hitung_komponen ---

def test_cls_hitung_komponen_tanpa_kendaraan():
    komponen = svc.hitung_komponen(_lease_palsu([]), _profil())
    assert komponen == [{"nama": "Sewa kamar B02", "jumlah": 950000}]


def test_cls_hitung_komponen_motor_pertama_gratis():
    komponen = svc.hitung_komponen(_lease_palsu([_kendaraan(1, "Motor")]), _profil())
    assert komponen[1] == {"nama": "Parkir motor", "jumlah": 0}


def test_cls_hitung_komponen_dua_motor_satu_mobil():
    kend = [_kendaraan(1, "Motor"), _kendaraan(2, "Motor"), _kendaraan(3, "Mobil")]
    komponen = svc.hitung_komponen(_lease_palsu(kend), _profil())
    assert komponen[1] == {"nama": "Parkir motor (2)", "jumlah": 50000}
    assert komponen[2] == {"nama": "Parkir mobil", "jumlah": 75000}
    assert sum(k["jumlah"] for k in komponen) == 1075000


# --- services.tagihan.buat_tagihan ---

class _DbPalsu:
    def __init__(self):
        self.ditambah = []

    def add(self, obj):
        self.ditambah.append(obj)


def test_cls_buat_tagihan_jatuh_tempo_normal():
    db = _DbPalsu()
    t = svc.buat_tagihan(db, _lease_palsu([]), "2026-12", _profil())
    assert t.jatuh_tempo == date(2026, 12, 10) and t.batas_tenggang == date(2026, 12, 15)
    assert t.status_tagihan == TAGIHAN_BELUM and t.jumlah_tagihan == 950000
    assert db.ditambah == [t]


def test_cls_buat_tagihan_sewa_mulai_setelah_jatuh_tempo():
    t = svc.buat_tagihan(_DbPalsu(), _lease_palsu([], mulai=date(2026, 12, 20)), "2026-12", _profil())
    assert t.jatuh_tempo == date(2026, 12, 20) and t.batas_tenggang == date(2026, 12, 25)


# --- services.tagihan.get_tagihan & unggah_bukti ---

def test_cls_get_tagihan_tidak_ditemukan(db):
    pemilik, _, _, _ = _siapkan(db)
    with pytest.raises(HTTPException) as e:
        svc.get_tagihan(db, 9999, pemilik)
    assert e.value.status_code == 404


def test_cls_get_tagihan_milik_penghuni_lain(db):
    _, _, _, t = _siapkan(db)
    lain = User(nama_lengkap="Andi", email="andi@sukabirus.id", password_hash="x", peran=PeranPengguna.penghuni)
    db.add(lain)
    db.commit()
    with pytest.raises(HTTPException) as e:
        svc.get_tagihan(db, t.id, lain)
    assert e.value.status_code == 403


def test_cls_unggah_bukti_valid(db):
    _, penghuni, _, t = _siapkan(db, status_tagihan=TAGIHAN_DITOLAK)
    t.alasan_tolak = "Buram"
    db.commit()
    hasil = svc.unggah_bukti(db, t.id, penghuni, " /uploads/baru.jpg ")
    assert hasil.status_tagihan == TAGIHAN_MENUNGGU
    assert hasil.bukti_bayar_url == "/uploads/baru.jpg" and hasil.alasan_tolak is None


def test_cls_unggah_bukti_oleh_pemilik_ditolak(db):
    pemilik, _, _, t = _siapkan(db, status_tagihan=TAGIHAN_BELUM)
    with pytest.raises(HTTPException) as e:
        svc.unggah_bukti(db, t.id, pemilik, "/uploads/x.jpg")
    assert e.value.status_code == 403


def test_cls_unggah_bukti_tagihan_lunas_ditolak(db):
    _, penghuni, _, t = _siapkan(db, status_tagihan=TAGIHAN_LUNAS)
    with pytest.raises(HTTPException) as e:
        svc.unggah_bukti(db, t.id, penghuni, "/uploads/x.jpg")
    assert e.value.status_code == 400


def test_cls_unggah_bukti_url_kosong_ditolak(db):
    _, penghuni, _, t = _siapkan(db, status_tagihan=TAGIHAN_BELUM)
    with pytest.raises(HTTPException) as e:
        svc.unggah_bukti(db, t.id, penghuni, "   ")
    assert e.value.status_code == 422


# --- services.user_services ---

def test_cls_register_dan_autentikasi_valid(db):
    u = user_services.register_user(db, UserRegister(
        nama_lengkap=" Fajar ", email="Fajar@Sukabirus.id", password="rahasia123"))
    assert u.email == "fajar@sukabirus.id" and u.peran == PeranPengguna.penghuni
    assert u.password_hash != "rahasia123"
    assert user_services.authenticate_user(db, "FAJAR@sukabirus.id", "rahasia123").id == u.id


def test_cls_autentikasi_sandi_salah(db):
    user_services.register_user(db, UserRegister(
        nama_lengkap="Fajar", email="fajar@sukabirus.id", password="rahasia123"))
    assert user_services.authenticate_user(db, "fajar@sukabirus.id", "salahsalah") is False
    assert user_services.authenticate_user(db, "tidakada@x.id", "rahasia123") is False


def test_cls_register_pemilik_kedua_ditolak(db):
    user_services.register_user(db, UserRegister(
        nama_lengkap="Budi", email="budi@kostopia.id", password="pemilik2026", peran="Pemilik"))
    assert user_services.pemilik_sudah_ada(db) is True
    with pytest.raises(HTTPException) as e:
        user_services.register_user(db, UserRegister(
            nama_lengkap="Lain", email="lain@kostopia.id", password="pemilik2026", peran="Pemilik"))
    assert e.value.status_code == 400


def test_cls_ganti_sandi_lama_salah(db):
    u = user_services.register_user(db, UserRegister(
        nama_lengkap="Fajar", email="fajar@sukabirus.id", password="rahasia123"))
    with pytest.raises(HTTPException) as e:
        user_services.ganti_sandi(db, u, "keliru123", "barubaru1")
    assert e.value.status_code == 400


# --- services.izin.hitung_durasi & core.waktu.tambah_bulan ---

def test_cls_hitung_durasi_izin():
    assert hitung_durasi("Pulang Kampung", date(2026, 12, 20), date(2026, 12, 24)) == "5 hari"
    assert hitung_durasi("Pulang Larut", date(2026, 12, 20), date(2026, 12, 20)) == "1 malam"


def test_cls_tambah_bulan_akhir_bulan():
    assert tambah_bulan(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert tambah_bulan(date(2026, 12, 15), 1) == date(2027, 1, 15)
    assert tambah_bulan(date(2028, 1, 31), 1) == date(2028, 2, 29)
