import { describe, expect, it } from 'vitest'
import { buildMonthOptions, billMeta, monthRange, periodeOf } from './keuangan'

describe('utils keuangan', () => {
  it('memformat periode YYYY-MM', () => {
    expect(periodeOf(new Date(2026, 0, 15))).toBe('2026-01')
    expect(periodeOf(new Date(2026, 10, 1))).toBe('2026-11')
  })

  it('membuat pilihan bulan terbaru dulu', () => {
    const options = buildMonthOptions(new Date(2026, 0, 15), 3)
    expect(options.map((o) => o.value)).toEqual(['2026-01', '2025-12', '2025-11'])
    expect(options[0].label).toBe('Januari 2026')
  })

  it('menghitung rentang bulan berjalan', () => {
    expect(monthRange(new Date(2026, 1, 10))).toEqual({
      dari: '2026-02-01',
      sampai: '2026-02-28',
    })
    expect(monthRange(new Date(2024, 1, 10)).sampai).toBe('2024-02-29')
    expect(monthRange(new Date(2026, 11, 1))).toEqual({
      dari: '2026-12-01',
      sampai: '2026-12-31',
    })
  })

  it('menyusun metadata tagihan', () => {
    expect(billMeta({ kamar: 'A01', periode: '2026-11', periode_label: 'November 2026' }))
      .toBe('Kamar A01 · November 2026')
    expect(billMeta({ kamar: null, periode: '2026-11' }))
      .toBe('Kamar — · November 2026')
    expect(billMeta({
      kamar: 'A01',
      periode: '2026-11',
      tanggal_unggah: new Date().toISOString(),
    })).toContain('baru saja')
  })
})
