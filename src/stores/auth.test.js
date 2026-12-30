import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

vi.mock('@/services/endpoints', () => ({
  authApi: {
    login: vi.fn(),
    me: vi.fn(),
    updateMe: vi.fn(),
  },
}))

import { authApi } from '@/services/endpoints'
import { useAuthStore } from './auth'

const userPenghuni = {
  id: 2,
  nama_lengkap: 'Fajar Nugraha',
  email: 'fajar@sukabirus.id',
  peran: 'Penghuni',
}

describe('auth store', () => {
  beforeEach(() => {
    localStorage.clear()
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('awal tanpa sesi', () => {
    const auth = useAuthStore()
    expect(auth.isAuthenticated).toBe(false)
    expect(auth.role).toBeNull()
    expect(auth.homeRoute).toBe('login')
  })

  it('login menyimpan token dan user', async () => {
    authApi.login.mockResolvedValue({ access_token: 'jwt-1', user: userPenghuni })
    const auth = useAuthStore()

    await auth.login('fajar@sukabirus.id', 'rahasia123')

    expect(authApi.login).toHaveBeenCalledWith('fajar@sukabirus.id', 'rahasia123')
    expect(auth.isAuthenticated).toBe(true)
    expect(auth.role).toBe('Penghuni')
    expect(auth.isOwner).toBe(false)
    expect(auth.homeRoute).toBe('penghuni-beranda')
    expect(localStorage.getItem('kostopia.token')).toBe('jwt-1')
    expect(JSON.parse(localStorage.getItem('kostopia.user'))).toEqual(userPenghuni)
  })

  it('menentukan beranda pemilik berdasarkan peran', async () => {
    authApi.login.mockResolvedValue({
      access_token: 'jwt-2',
      user: { ...userPenghuni, id: 1, peran: 'Pemilik' },
    })
    const auth = useAuthStore()
    await auth.login('budi@kostopia.id', 'pemilik2026')
    expect(auth.isOwner).toBe(true)
    expect(auth.homeRoute).toBe('pemilik-beranda')
  })

  it('refresh memuat ulang profil dari server', async () => {
    authApi.login.mockResolvedValue({ access_token: 'jwt-1', user: userPenghuni })
    authApi.me.mockResolvedValue({ ...userPenghuni, nama_lengkap: 'Fajar Baru' })
    const auth = useAuthStore()
    await auth.login('fajar@sukabirus.id', 'rahasia123')

    const fresh = await auth.refresh()
    expect(fresh.nama_lengkap).toBe('Fajar Baru')
    expect(auth.user.nama_lengkap).toBe('Fajar Baru')
  })

  it('refresh tanpa token mengembalikan null', async () => {
    const auth = useAuthStore()
    expect(await auth.refresh()).toBeNull()
    expect(authApi.me).not.toHaveBeenCalled()
  })

  it('updateProfile memperbarui user', async () => {
    authApi.login.mockResolvedValue({ access_token: 'jwt-1', user: userPenghuni })
    authApi.updateMe.mockResolvedValue({ ...userPenghuni, nomor_telepon: '0812' })
    const auth = useAuthStore()
    await auth.login('fajar@sukabirus.id', 'rahasia123')

    const updated = await auth.updateProfile({ nomor_telepon: '0812' })
    expect(updated.nomor_telepon).toBe('0812')
    expect(auth.user.nomor_telepon).toBe('0812')
  })

  it('logout membersihkan sesi dan localStorage', async () => {
    authApi.login.mockResolvedValue({ access_token: 'jwt-1', user: userPenghuni })
    const auth = useAuthStore()
    await auth.login('fajar@sukabirus.id', 'rahasia123')

    auth.logout()
    expect(auth.isAuthenticated).toBe(false)
    expect(auth.user).toBeNull()
    expect(localStorage.getItem('kostopia.token')).toBeNull()
    expect(localStorage.getItem('kostopia.user')).toBeNull()
  })

  it('memulihkan sesi dari localStorage yang valid', () => {
    localStorage.setItem('kostopia.token', 'jwt-lama')
    localStorage.setItem('kostopia.user', JSON.stringify(userPenghuni))
    const auth = useAuthStore()
    expect(auth.isAuthenticated).toBe(true)
    expect(auth.role).toBe('Penghuni')
  })

  it('mengabaikan cache user yang rusak', () => {
    localStorage.setItem('kostopia.token', 'jwt-lama')
    localStorage.setItem('kostopia.user', '{rusak')
    const auth = useAuthStore()
    expect(auth.user).toBeNull()
    expect(auth.isAuthenticated).toBe(false)
  })
})
