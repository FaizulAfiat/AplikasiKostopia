import { formatMonth, formatRelative } from './format'

/** Tanggal → "YYYY-MM". */
export function periodeOf(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`
}

/** Pilihan 6 bulan terakhir (terbaru dulu) untuk filter periode. */
export function buildMonthOptions(now = new Date(), count = 6) {
  return Array.from({ length: count }, (_, i) => {
    const value = periodeOf(new Date(now.getFullYear(), now.getMonth() - i, 1))
    return { value, label: formatMonth(value) }
  })
}

/** Rentang awal-akhir bulan berjalan dalam format YYYY-MM-DD. */
export function monthRange(now = new Date()) {
  const last = new Date(now.getFullYear(), now.getMonth() + 1, 0)
  const pad = (n) => String(n).padStart(2, '0')
  return {
    dari: `${now.getFullYear()}-${pad(now.getMonth() + 1)}-01`,
    sampai: `${last.getFullYear()}-${pad(last.getMonth() + 1)}-${pad(last.getDate())}`,
  }
}

/** Metadata singkat tagihan: kamar, periode, dan waktu unggah. */
export function billMeta(bill) {
  const parts = [`Kamar ${bill.kamar ?? '—'}`, bill.periode_label || formatMonth(bill.periode)]
  if (bill.tanggal_unggah) parts.push(formatRelative(bill.tanggal_unggah))
  return parts.join(' · ')
}
