import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useUiStore } from './ui'

describe('ui store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('menampilkan dan menyembunyikan toast otomatis', () => {
    const ui = useUiStore()
    ui.showToast('Tersimpan', 'success')
    expect(ui.toast).toMatchObject({ visible: true, message: 'Tersimpan', type: 'success' })

    vi.advanceTimersByTime(3499)
    expect(ui.toast.visible).toBe(true)
    vi.advanceTimersByTime(1)
    expect(ui.toast.visible).toBe(false)
  })

  it('menyembunyikan toast secara manual', () => {
    const ui = useUiStore()
    ui.showToast('Halo')
    ui.hideToast()
    expect(ui.toast.visible).toBe(false)
  })

  it('mengatur loading dan alert', () => {
    const ui = useUiStore()
    ui.showLoading('Memuat', 'Mohon tunggu')
    expect(ui.loading).toMatchObject({ visible: true, title: 'Memuat', description: 'Mohon tunggu' })
    ui.hideLoading()
    expect(ui.loading.visible).toBe(false)

    ui.showAlert('Gagal', 'Pesan')
    expect(ui.alert).toMatchObject({ visible: true, title: 'Gagal', description: 'Pesan', variant: 'error' })
    ui.closeAlert()
    expect(ui.alert.visible).toBe(false)
  })

  it('memilih variasi alert berdasarkan jenis error', () => {
    const ui = useUiStore()
    ui.showError({ isNetwork: true, message: 'Putus' })
    expect(ui.alert).toMatchObject({ visible: true, title: 'Koneksi Terputus', variant: 'network' })

    ui.showError(new Error('Boom'), 'Judul Kustom')
    expect(ui.alert).toMatchObject({ visible: true, title: 'Judul Kustom', description: 'Boom', variant: 'error' })

    ui.showError(null)
    expect(ui.alert.description).toBe('Terjadi kesalahan. Coba lagi.')
  })

  it('menyelesaikan dialog konfirmasi sesuai pilihan', async () => {
    const ui = useUiStore()
    const p1 = ui.confirm('Hapus?', 'Tidak bisa dibatalkan', { confirmLabel: 'Hapus', tone: 'danger' })
    expect(ui.confirmState).toMatchObject({ visible: true, title: 'Hapus?', confirmLabel: 'Hapus', tone: 'danger' })
    ui.resolveConfirm(true)
    await expect(p1).resolves.toBe(true)
    expect(ui.confirmState.visible).toBe(false)

    const p2 = ui.confirm('Keluar?')
    const p3 = ui.confirm('Baru?')
    await expect(p2).resolves.toBe(false)
    expect(ui.confirmState.title).toBe('Baru?')
    ui.resolveConfirm(false)
    await expect(p3).resolves.toBe(false)
  })
})
