import { describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { defineComponent } from 'vue'
import { useResource } from './useResource'

function deferred() {
  let resolve
  let reject
  const promise = new Promise((res, rej) => {
    resolve = res
    reject = rej
  })
  return { promise, resolve, reject }
}

function withSetup(composable) {
  let result
  const wrapper = mount(defineComponent({
    setup() {
      result = composable()
      return () => null
    },
  }))
  return { result, wrapper }
}

describe('useResource', () => {
  it('memuat data otomatis saat mount', async () => {
    const fetcher = vi.fn(async () => [{ id: 1 }])
    const { result } = withSetup(() => useResource(fetcher))

    expect(result.loading.value).toBe(true)
    await Promise.resolve()
    await Promise.resolve()

    expect(fetcher).toHaveBeenCalledTimes(1)
    expect(result.data.value).toEqual([{ id: 1 }])
    expect(result.loading.value).toBe(false)
    expect(result.error.value).toBeNull()
  })

  it('tidak memuat otomatis jika immediate false', () => {
    const fetcher = vi.fn(async () => [])
    const { result } = withSetup(() => useResource(fetcher, { immediate: false, initial: [] }))
    expect(fetcher).not.toHaveBeenCalled()
    expect(result.data.value).toEqual([])
  })

  it('menyimpan error dan mengembalikan null saat gagal', async () => {
    const boom = new Error('gagal')
    const fetcher = vi.fn(async () => {
      throw boom
    })
    const { result } = withSetup(() => useResource(fetcher, { immediate: false }))

    const value = await result.reload()
    expect(value).toBeNull()
    expect(result.error.value).toBe(boom)
    expect(result.loading.value).toBe(false)
  })

  it('hanya memakai hasil request terbaru saat ada balapan', async () => {
    const first = deferred()
    const second = deferred()
    const fetcher = vi.fn()
      .mockReturnValueOnce(first.promise)
      .mockReturnValueOnce(second.promise)
    const { result } = withSetup(() => useResource(fetcher, { immediate: false }))

    const p1 = result.reload()
    const p2 = result.reload()

    second.resolve('baru')
    await p2
    expect(result.data.value).toBe('baru')
    expect(result.loading.value).toBe(false)

    first.resolve('lama')
    await p1
    expect(result.data.value).toBe('baru')
  })

  it('mengabaikan error dari request lama', async () => {
    const first = deferred()
    const second = deferred()
    const fetcher = vi.fn()
      .mockReturnValueOnce(first.promise)
      .mockReturnValueOnce(second.promise)
    const { result } = withSetup(() => useResource(fetcher, { immediate: false }))

    const p1 = result.reload()
    const p2 = result.reload()
    second.resolve('terbaru')
    await p2

    first.reject(new Error('lama gagal'))
    await p1
    expect(result.error.value).toBeNull()
    expect(result.data.value).toBe('terbaru')
  })
})
