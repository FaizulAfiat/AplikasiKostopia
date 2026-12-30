import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@capacitor/core', () => ({
  Capacitor: { getPlatform: vi.fn(() => 'web') },
}))

import { ApiError, api, getToken, onUnauthorized, request, setToken } from './api'
import { TOKEN_KEY } from './config'

function jsonResponse(body, status = 200) {
  return new Response(body === null ? null : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('api client', () => {
  beforeEach(() => {
    localStorage.clear()
    setToken(null)
    onUnauthorized(null)
    vi.restoreAllMocks()
  })

  it('menyimpan dan menghapus token', () => {
    setToken('abc')
    expect(getToken()).toBe('abc')
    expect(localStorage.getItem(TOKEN_KEY)).toBe('abc')
    setToken(null)
    expect(getToken()).toBeNull()
  })

  it('mengirim query yang terisi saja dan header Authorization', async () => {
    setToken('token-123')
    const fetchMock = vi.fn(async () => jsonResponse([{ id: 1 }]))
    vi.stubGlobal('fetch', fetchMock)

    const data = await api.get('/tagihan', { status: 'Lunas', periode: '', bulan: undefined, q: null })

    expect(data).toEqual([{ id: 1 }])
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('http://localhost:8000/api/v1/tagihan?status=Lunas')
    expect(init.method).toBe('GET')
    expect(init.headers.Authorization).toBe('Bearer token-123')
    expect(init.body).toBeUndefined()
  })

  it('mengirim body JSON dengan Content-Type yang benar', async () => {
    const fetchMock = vi.fn(async () => jsonResponse({ ok: true }))
    vi.stubGlobal('fetch', fetchMock)

    await api.post('/auth/login', { email: 'a@b.c' })

    const [, init] = fetchMock.mock.calls[0]
    expect(init.headers['Content-Type']).toBe('application/json')
    expect(init.body).toBe('{"email":"a@b.c"}')
  })

  it('mengembalikan error jaringan dengan status 0', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => {
      throw new TypeError('network down')
    }))

    const error = await request('GET', '/health').catch((err) => err)
    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(0)
    expect(error.isNetwork).toBe(true)
  })

  it('mengambil pesan detail string/array/object dan status', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse({ detail: 'Email sudah terdaftar' }, 400)))
    await expect(api.post('/auth/register', {})).rejects.toMatchObject({
      status: 400,
      message: 'Email sudah terdaftar',
    })

    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse({
      detail: [{ msg: 'Value error, Nama barang wajib diisi' }],
    }, 422)))
    await expect(api.post('/barang-hilang', {})).rejects.toMatchObject({
      status: 422,
      message: 'Nama barang wajib diisi',
    })

    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse({ detail: { error: 'Kustom' } }, 400)))
    await expect(api.post('/x', {})).rejects.toMatchObject({ message: 'Kustom' })

    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse({ detail: [] }, 404)))
    await expect(api.get('/hilang')).rejects.toMatchObject({
      status: 404,
      message: expect.stringContaining('tidak ditemukan'),
    })

    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse(null, 500)))
    await expect(api.get('/rusak')).rejects.toMatchObject({
      status: 500,
      message: expect.stringContaining('kesalahan di server'),
    })
  })

  it('memanggil handler unauthorized saat 401 dan token ada', async () => {
    setToken('kedaluwarsa')
    const handler = vi.fn()
    onUnauthorized(handler)
    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse({ detail: 'Sesi berakhir' }, 401)))

    await expect(api.get('/auth/me')).rejects.toMatchObject({ status: 401 })
    expect(handler).toHaveBeenCalledTimes(1)
  })

  it('tidak memanggil handler unauthorized untuk login gagal tanpa token', async () => {
    const handler = vi.fn()
    onUnauthorized(handler)
    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse({ detail: 'Email atau kata sandi salah' }, 401)))

    await expect(api.post('/auth/login', {})).rejects.toMatchObject({
      status: 401,
      message: 'Email atau kata sandi salah',
    })
    expect(handler).not.toHaveBeenCalled()
  })

  it('mengembalikan Response mentah untuk download', async () => {
    const response = jsonResponse({ ignored: true })
    vi.stubGlobal('fetch', vi.fn(async () => response))
    const result = await api.download('/keuangan/rekap.xlsx', { bulan: 6 })
    expect(result).toBe(response)
    const [url] = fetch.mock.calls[0]
    expect(url).toContain('/keuangan/rekap.xlsx?bulan=6')
  })

  it('mengirim FormData tanpa mengubah Content-Type', async () => {
    const fetchMock = vi.fn(async () => jsonResponse({ url: '/uploads/a.jpg' }))
    vi.stubGlobal('fetch', fetchMock)
    const form = new FormData()
    form.append('file', new Blob(['x']), 'a.jpg')

    await api.upload('/files', form)
    const [, init] = fetchMock.mock.calls[0]
    expect(init.body).toBe(form)
    expect(init.headers['Content-Type']).toBeUndefined()
  })
})
