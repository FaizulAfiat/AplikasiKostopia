import { describe, expect, it } from 'vitest'
import { h, nextTick } from 'vue'
import { createRouter, createMemoryHistory } from 'vue-router'
import { mount, flushPromises } from '@vue/test-utils'
import { defineComponent } from 'vue'
import { useQueryTab } from './useQueryTab'

function setupRouter(initial = '/') {
  const Blank = { template: '<div />' }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: Blank },
      { path: '/layanan', component: Blank },
    ],
  })
  router.push(initial)
  return router
}

function mountTab(allowed, fallback, options) {
  let result
  const Comp = defineComponent({
    setup() {
      result = useQueryTab(allowed, fallback, options)
      return () => h('div')
    },
  })
  const router = setupRouter('/layanan')
  const wrapper = mount(Comp, { global: { plugins: [router] } })
  return { result, router, wrapper }
}

describe('useQueryTab', () => {
  it('memakai tab dari query dan fallback jika tidak dikenal', async () => {
    const router = setupRouter()
    await router.push('/layanan?tab=izin')
    await router.isReady()
    let result
    const Comp = defineComponent({
      setup() {
        result = useQueryTab(['aspirasi', 'izin', 'barang'], 'aspirasi')
        return () => h('div')
      },
    })
    mount(Comp, { global: { plugins: [router] } })
    expect(result.tab.value).toBe('izin')

    await router.replace('/layanan?tab=tidak-ada')
    await nextTick()
    expect(result.tab.value).toBe('aspirasi')
  })

  it('menulis tab ke query URL', async () => {
    const { result, router } = mountTab(['pengumuman', 'aturan'], 'pengumuman')
    await router.isReady()

    result.tab.value = 'aturan'
    await nextTick()
    await flushPromises()
    expect(router.currentRoute.value.query.tab).toBe('aturan')
  })

  it('menghapus query tab saat kembali ke default', async () => {
    const { result, router } = mountTab(['pengumuman', 'aturan'], 'pengumuman')
    await router.replace('/layanan?tab=aturan')
    await nextTick()
    expect(result.tab.value).toBe('aturan')

    result.tab.value = 'pengumuman'
    await nextTick()
    await flushPromises()
    expect(router.currentRoute.value.query.tab).toBeUndefined()
  })

  it('mempertahankan tab default di query jika omitDefault false', async () => {
    const { result, router } = mountTab(['a', 'b'], 'a', { omitDefault: false })
    await router.isReady()
    result.tab.value = 'b'
    await nextTick()
    await flushPromises()
    expect(router.currentRoute.value.query.tab).toBe('b')
    result.tab.value = 'a'
    await nextTick()
    await flushPromises()
    expect(router.currentRoute.value.query.tab).toBe('a')
  })
})
