import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

/**
 * Tab yang tersinkron dengan query URL (?tab=...).
 * Nilai tidak dikenal dikembalikan ke tab default.
 */
export function useQueryTab(allowedTabs, defaultTab, { queryKey = 'tab', omitDefault = true } = {}) {
  const route = useRoute()
  const router = useRouter()
  const allowed = Array.isArray(allowedTabs) ? allowedTabs : [...allowedTabs]
  const normalize = (value) => (allowed.includes(value) ? value : defaultTab)

  const tab = ref(normalize(route.query[queryKey]))

  watch(
    () => route.query[queryKey],
    (value) => {
      tab.value = normalize(value)
    },
  )

  watch(tab, (value) => {
    if (normalize(route.query[queryKey]) === value) return
    if (omitDefault && value === defaultTab) {
      const query = { ...route.query }
      delete query[queryKey]
      router.replace({ query })
    } else {
      router.replace({ query: { ...route.query, [queryKey]: value } })
    }
  })

  return { tab, normalize }
}
