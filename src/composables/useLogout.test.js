import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

const router = vi.hoisted(() => ({ replace: vi.fn() }))
vi.mock('vue-router', () => ({ useRouter: () => router }))

import { useLogout } from './useLogout'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'

describe('useLogout', () => {
  beforeEach(() => {
    localStorage.clear()
    setActivePinia(createPinia())
    router.replace.mockClear()
  })

  it('membersihkan sesi, menampilkan toast, dan kembali ke halaman login', () => {
    localStorage.setItem('kostopia.token', 'jwt')
    localStorage.setItem('kostopia.user', JSON.stringify({
      id: 1, nama_lengkap: 'Budi', email: 'budi@kostopia.id', peran: 'Pemilik',
    }))
    const auth = useAuthStore()
    const ui = useUiStore()
    const logout = useLogout()

    expect(auth.isAuthenticated).toBe(true)
    logout()

    expect(auth.isAuthenticated).toBe(false)
    expect(localStorage.getItem('kostopia.token')).toBeNull()
    expect(ui.toast).toMatchObject({ visible: true, message: 'Anda telah keluar dari akun' })
    expect(router.replace).toHaveBeenCalledWith({ name: 'login' })
  })
})
