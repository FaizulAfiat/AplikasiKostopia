/** Ringkasan yang diturunkan dari data dasbor pemilik. */
export function pendingCount(data) {
  const p = data?.perlu_tindakan
  if (!p) return 0
  return p.bukti_menunggu + p.izin_pending + p.aspirasi_baru + p.sewa_berakhir_7_hari
}

export function occupancyPercent(data) {
  if (!data?.total_kamar) return 0
  return Math.round((data.kamar_terisi / data.total_kamar) * 100)
}

export function buildOwnerActions(data) {
  const p = data?.perlu_tindakan
  if (!p) return []
  return [
    { label: 'Bukti bayar menunggu verifikasi', count: p.bukti_menunggu, to: { name: 'pemilik-keuangan' } },
    { label: 'Permohonan izin pending', count: p.izin_pending, to: { name: 'pemilik-layanan', query: { tab: 'izin' } } },
    { label: 'Aspirasi baru', count: p.aspirasi_baru, to: { name: 'pemilik-layanan', query: { tab: 'aspirasi' } } },
    { label: 'Sewa berakhir dalam 7 hari', count: p.sewa_berakhir_7_hari, to: { name: 'pemilik-penghuni' } },
  ]
}

export function buildBars(rows = []) {
  const max = Math.max(1, ...rows.map((r) => r.total))
  return rows.map((r, i) => ({
    ...r,
    height: Math.max(4, Math.round((r.total / max) * 100)),
    last: i === rows.length - 1,
  }))
}
