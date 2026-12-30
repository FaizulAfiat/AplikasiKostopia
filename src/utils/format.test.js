import { describe, expect, it, vi, afterEach } from 'vitest'
import {
  firstName,
  formatDate,
  formatDateTime,
  formatDecimal,
  formatLongDate,
  formatMonth,
  formatRelative,
  formatRupiah,
  formatRupiahShort,
  formatShortDate,
  initials,
  statusTone,
  timeGreeting,
  todayISO,
} from './format'

describe('format', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('memformat rupiah dan desimal', () => {
    expect(formatRupiah(1000000)).toBe('Rp 1.000.000')
    expect(formatRupiah(0)).toBe('Rp 0')
    expect(formatDecimal(14.25, 2)).toBe('14,25')
    expect(formatRupiahShort(15400000)).toBe('Rp 15,4 jt')
    expect(formatRupiahShort(950000)).toBe('Rp 950 rb')
    expect(formatRupiahShort(500)).toBe('Rp 500')
  })

  it('mengambil inisial dan nama depan', () => {
    expect(initials('Budi Utomo')).toBe('BU')
    expect(initials('  ')).toBe('')
    expect(initials('Fajar Nugraha Saputra')).toBe('FN')
    expect(firstName('Fajar Nugraha')).toBe('Fajar')
    expect(firstName('')).toBe('')
  })

  it('menentukan salam berdasarkan jam', () => {
    expect(timeGreeting(new Date(2026, 0, 1, 7))).toBe('Selamat pagi')
    expect(timeGreeting(new Date(2026, 0, 1, 12))).toBe('Selamat siang')
    expect(timeGreeting(new Date(2026, 0, 1, 16))).toBe('Selamat sore')
    expect(timeGreeting(new Date(2026, 0, 1, 20))).toBe('Selamat malam')
  })

  it('memformat tanggal dan periode', () => {
    expect(formatShortDate('2026-11-04')).toBe('4 Nov')
    expect(formatLongDate('2026-11-08')).toBe('Minggu, 8 November 2026')
    expect(formatDate('2026-11-10')).toBe('10 Nov 2026')
    expect(formatDate(null)).toBe('—')
    expect(formatDateTime(null)).toBe('—')
    expect(formatMonth('2026-11')).toBe('November 2026')
    expect(formatMonth(null)).toBe('—')
  })

  it('memformat waktu relatif', () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-11-10T12:00:00Z'))
    expect(formatRelative(null)).toBe('')
    expect(formatRelative('2026-11-10T11:59:40Z')).toBe('baru saja')
    expect(formatRelative('2026-11-10T11:35:00Z')).toBe('25 menit lalu')
    expect(formatRelative('2026-11-10T10:00:00Z')).toBe('2 jam lalu')
    expect(formatRelative('2026-11-09T12:00:00Z')).toBe('kemarin')
    expect(formatRelative('2026-11-07T12:00:00Z')).toBe('3 hari lalu')
    expect(formatRelative('2026-11-01T12:00:00Z')).toBe('1 minggu lalu')
  })

  it('mengembalikan tanggal hari ini dengan offset', () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date(2026, 10, 10, 9))
    expect(todayISO()).toBe('2026-11-10')
    expect(todayISO(2)).toBe('2026-11-12')
    expect(todayISO(-1)).toBe('2026-11-09')
  })

  it('memetakan status ke tone badge', () => {
    expect(statusTone('Lunas')).toBe('success')
    expect(statusTone('Menunggu Verifikasi')).toBe('warning')
    expect(statusTone('Ditolak')).toBe('danger')
    expect(statusTone('Sedang Diproses')).toBe('info')
    expect(statusTone('Sudah Keluar')).toBe('neutral')
    expect(statusTone('Tidak Dikenal')).toBe('neutral')
  })
})
