import { describe, expect, it } from 'vitest'
import { buildBars, buildOwnerActions, occupancyPercent, pendingCount } from './dasbor'

describe('utils dasbor', () => {
  it('menghitung total perlu tindakan', () => {
    expect(pendingCount(null)).toBe(0)
    expect(pendingCount({
      perlu_tindakan: { bukti_menunggu: 2, izin_pending: 1, aspirasi_baru: 3, sewa_berakhir_7_hari: 4 },
    })).toBe(10)
  })

  it('menghitung persentase okupansi', () => {
    expect(occupancyPercent(null)).toBe(0)
    expect(occupancyPercent({ total_kamar: 0, kamar_terisi: 0 })).toBe(0)
    expect(occupancyPercent({ total_kamar: 10, kamar_terisi: 7 })).toBe(70)
  })

  it('menyusun daftar aksi pemilik', () => {
    expect(buildOwnerActions(null)).toEqual([])
    const actions = buildOwnerActions({
      perlu_tindakan: { bukti_menunggu: 2, izin_pending: 1, aspirasi_baru: 0, sewa_berakhir_7_hari: 3 },
    })
    expect(actions).toHaveLength(4)
    expect(actions[0]).toEqual({
      label: 'Bukti bayar menunggu verifikasi',
      count: 2,
      to: { name: 'pemilik-keuangan' },
    })
    expect(actions[1].to).toEqual({ name: 'pemilik-layanan', query: { tab: 'izin' } })
  })

  it('menghitung tinggi batang pemasukan 6 bulan', () => {
    const bars = buildBars([])
    expect(bars).toEqual([])

    const result = buildBars([
      { periode: '2026-10', total: 0 },
      { periode: '2026-11', total: 500 },
      { periode: '2026-12', total: 1000 },
    ])
    expect(result.map((b) => b.height)).toEqual([4, 50, 100])
    expect(result.map((b) => b.last)).toEqual([false, false, true])
    expect(buildBars([{ periode: '2026-12', total: 0 }])[0].height).toBe(4)
  })
})
