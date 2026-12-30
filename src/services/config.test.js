import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@capacitor/core', () => ({
  Capacitor: { getPlatform: vi.fn(() => 'web') },
}))

import { Capacitor } from '@capacitor/core'
import {
  apiBaseUrl,
  defaultServerUrl,
  fileUrl,
  getServerUrl,
  setServerUrl,
  TOKEN_KEY,
} from './config'

describe('config service', () => {
  beforeEach(() => {
    localStorage.clear()
    Capacitor.getPlatform.mockReturnValue('web')
  })

  it('memilih URL default sesuai platform', () => {
    expect(defaultServerUrl()).toBe('http://localhost:8000')
    Capacitor.getPlatform.mockReturnValue('android')
    expect(defaultServerUrl()).toBe('http://10.0.2.2:8000')
  })

  it('membersihkan trailing slash dan suffix /api/v1', () => {
    setServerUrl('http://192.168.1.10:8000/api/v1/')
    expect(getServerUrl()).toBe('http://192.168.1.10:8000')
    expect(apiBaseUrl()).toBe('http://192.168.1.10:8000/api/v1')
  })

  it('kembali ke default jika URL disimpan kosong', () => {
    setServerUrl('http://192.168.1.10:8000')
    setServerUrl('   ')
    expect(getServerUrl()).toBe('http://localhost:8000')
  })

  it('tidak menerima URL yang tidak valid dengan aman saat storage error', () => {
    const spy = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked')
    })
    expect(getServerUrl()).toBe('http://localhost:8000')
    spy.mockRestore()
  })

  it('melengkapi URL file relatif dan membiarkan URL absolut', () => {
    expect(fileUrl('/uploads/a.jpg')).toBe('http://localhost:8000/uploads/a.jpg')
    expect(fileUrl('uploads/a.jpg')).toBe('http://localhost:8000/uploads/a.jpg')
    expect(fileUrl('https://cdn.example.com/a.jpg')).toBe('https://cdn.example.com/a.jpg')
    expect(fileUrl('data:image/png;base64,xx')).toBe('data:image/png;base64,xx')
    expect(fileUrl(null)).toBeNull()
  })

  it('menambahkan token pada URL file unggahan', () => {
    localStorage.setItem(TOKEN_KEY, 'rahasia token')
    expect(fileUrl('/uploads/a.jpg')).toBe(
      'http://localhost:8000/uploads/a.jpg?token=rahasia%20token',
    )
  })
})
