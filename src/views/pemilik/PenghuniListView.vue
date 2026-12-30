<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { kendaraanApi, penghuniApi } from '@/services/endpoints'
import { formatDate, statusTone } from '@/utils/format'
import StateBlock from '@/components/app/StateBlock.vue'
import AppIcon from '@/components/AppIcon.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import UserAvatar from '@/components/UserAvatar.vue'

const route = useRoute()

const search = ref(typeof route.query.q === 'string' ? route.query.q : '')
const q = ref(search.value.trim())
const status = ref('Semua')

const rows = ref([])
const loading = ref(false)
const error = ref(null)
let reqId = 0

async function load() {
  const id = ++reqId
  loading.value = true
  error.value = null
  try {
    const result = await penghuniApi.list({ q: q.value || undefined })
    if (id === reqId) rows.value = result
  } catch (err) {
    if (id === reqId) error.value = err
  } finally {
    if (id === reqId) loading.value = false
  }
}

// Pencarian (debounce 350 ms) → parameter q
let timer = null
watch(search, (value) => {
  clearTimeout(timer)
  timer = setTimeout(() => (q.value = value.trim()), 350)
})
watch(q, load)
onBeforeUnmount(() => clearTimeout(timer))

// Ringkasan parkir
const parking = ref(null)

onMounted(() => {
  load()
  kendaraanApi.summary().then((s) => (parking.value = s)).catch(() => {})
})

const counts = computed(() => {
  const c = { Semua: rows.value.length, Aktif: 0, 'Masa Tenggang': 0, 'Sudah Keluar': 0 }
  rows.value.forEach((r) => {
    const s = r.sewa?.status_sewa
    if (s in c) c[s] += 1
  })
  return c
})

const activeCount = computed(() => counts.value.Aktif + counts.value['Masa Tenggang'])
const graceCount = computed(() => counts.value['Masa Tenggang'])

const tabs = computed(() =>
  ['Semua', 'Aktif', 'Masa Tenggang', 'Sudah Keluar'].map((value) => ({
    value,
    label: value,
    count: counts.value[value],
  })),
)

const filtered = computed(() =>
  status.value === 'Semua' ? rows.value : rows.value.filter((r) => r.sewa?.status_sewa === status.value),
)

function onStatusPillClick() {
  status.value = graceCount.value > 0 ? 'Masa Tenggang' : 'Aktif'
}

function plates(row) {
  return (row.kendaraan ?? []).map((k) => k.nomor_polisi).join(', ')
}
</script>

<template>
  <div>
    <header class="penghuni-hero">
      <p class="penghuni-hero__eyebrow">{{ activeCount }} penghuni aktif</p>
      <h1 class="penghuni-hero__title">Penghuni &amp; Kamar</h1>
      <button
        type="button"
        class="penghuni-pill"
        :class="{ 'is-calm': !graceCount }"
        @click="onStatusPillClick"
      >
        <span class="penghuni-pill__dot" aria-hidden="true" />
        <span v-if="graceCount > 0">{{ graceCount }} masa tenggang</span>
        <span v-else>Semua status aktif</span>
      </button>
    </header>

    <div class="app-page penghuni-page">
      <div class="mini-stats" aria-label="Ringkasan penghuni">
        <div class="mini-stat"><span>Aktif</span><strong>{{ counts.Aktif }}</strong></div>
        <div class="mini-stat"><span>Tenggang</span><strong class="is-warn">{{ counts['Masa Tenggang'] }}</strong></div>
        <div class="mini-stat">
          <span>Motor</span>
          <strong>{{ parking ? `${parking.motor_terpakai}/${parking.motor_kapasitas}` : '—' }}</strong>
        </div>
        <div class="mini-stat">
          <span>Mobil</span>
          <strong>{{ parking ? `${parking.mobil_terpakai}/${parking.mobil_kapasitas}` : '—' }}</strong>
        </div>
      </div>

      <label class="search">
        <span class="sr-only">Cari penghuni</span>
        <AppIcon name="search" class="search__icon" />
        <input v-model="search" type="search" class="input" placeholder="Cari nama, kamar, atau plat nomor...">
      </label>

      <div class="pill-scroll" role="tablist" aria-label="Filter status sewa">
        <button
          v-for="tab in tabs"
          :key="tab.value"
          type="button"
          role="tab"
          class="pill"
          :class="{ 'is-active': status === tab.value }"
          :aria-selected="status === tab.value"
          @click="status = tab.value"
        >
          {{ tab.label }}<span class="pill__count">{{ tab.count }}</span>
        </button>
      </div>

      <StateBlock
        :loading="loading"
        :error="error"
        :has-data="rows.length > 0"
        :empty="!filtered.length"
        empty-icon="users"
        :empty-title="q ? 'Tidak ditemukan' : 'Belum ada penghuni'"
        :empty-text="q ? `Tidak ada penghuni yang cocok dengan “${q}”.` : 'Tambahkan penghuni yang sudah mendaftar di aplikasi ke kamar yang tersedia.'"
        @retry="load"
      >
        <div class="card-list">
          <RouterLink
            v-for="row in filtered"
            :key="row.user.id"
            :to="{ name: 'pemilik-penghuni-detail', params: { userId: row.user.id } }"
            class="list-card tenant-card"
            :class="{ 'is-out': row.sewa?.status_sewa === 'Sudah Keluar' }"
          >
            <UserAvatar :name="row.user.nama_lengkap" :size="44" tone="peach" />
            <div class="tenant-card__body">
              <div class="list-card__head">
                <p class="tenant-card__name">{{ row.user.nama_lengkap }}</p>
                <StatusBadge v-if="row.sewa" :tone="statusTone(row.sewa.status_sewa)">{{ row.sewa.status_sewa }}</StatusBadge>
              </div>
              <p class="list-card__meta">
                Kamar {{ row.sewa?.kamar ?? '—' }}<template v-if="row.sewa"> · Sewa s/d {{ formatDate(row.sewa.tanggal_jatuh_tempo) }}</template>
              </p>
              <div class="tenant-card__foot">
                <span v-if="plates(row)" class="plate"><AppIcon name="vehicle" :size="13" /> {{ plates(row) }}</span>
                <span v-if="row.tagihan_bulan_ini" class="bill">
                  Tagihan: <StatusBadge :tone="statusTone(row.tagihan_bulan_ini)">{{ row.tagihan_bulan_ini }}</StatusBadge>
                </span>
              </div>
            </div>
          </RouterLink>
        </div>
      </StateBlock>
    </div>

    <RouterLink :to="{ name: 'pemilik-penghuni-tambah' }" class="fab">
      <AppIcon name="plus" :size="18" :stroke-width="2.4" /> Tambah Penghuni
    </RouterLink>
  </div>
</template>

<style scoped>
.penghuni-hero {
  position: relative;
  padding: calc(22px + env(safe-area-inset-top)) 16px 56px;
  background: var(--maroon);
  border-bottom-left-radius: 26px;
  border-bottom-right-radius: 26px;
  color: #fff;
}

.penghuni-hero__eyebrow {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: rgba(255, 255, 255, 0.72);
}

.penghuni-hero__title {
  margin-top: 6px;
  font-family: var(--font-editorial);
  font-size: 28px;
  font-weight: 400;
  line-height: 1.2;
  color: #fff;
}

.penghuni-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-top: 14px;
  padding: 6px 14px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.12);
  font-size: 12.5px;
  font-weight: 500;
  color: rgba(255, 255, 255, 0.95);
  transition: background-color 0.15s ease, transform 0.1s ease;
}

.penghuni-pill:hover {
  background: rgba(255, 255, 255, 0.2);
}

.penghuni-pill:active {
  transform: scale(0.97);
}

.penghuni-pill__dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: #f6ad7b;
}

.penghuni-pill.is-calm .penghuni-pill__dot {
  background: #34d399;
}

.penghuni-page {
  position: relative;
  z-index: 2;
}

.mini-stats {
  position: relative;
  z-index: 3;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-top: -54px;
}

.mini-stat {
  display: flex;
  flex-direction: column;
  padding: 10px 12px;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 16px;
  box-shadow: 0 12px 24px -12px rgba(38, 2, 14, 0.24);
}

.mini-stat span {
  font-size: 11px;
  color: var(--slate);
}

.mini-stat strong {
  font-family: var(--font-editorial);
  font-size: 22px;
  font-weight: 400;
  white-space: nowrap;
}

.mini-stat .is-warn {
  color: var(--status-warning-text);
}

.pill-scroll {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  margin: 0 -16px;
  padding: 0 16px 2px;
  scrollbar-width: none;
}

.pill-scroll .pill {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.pill__count {
  min-width: 18px;
  padding: 0 6px;
  border-radius: 999px;
  background: var(--mist);
  color: var(--ink);
  font-size: 11px;
  text-align: center;
}

.pill.is-active .pill__count {
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
}

.search {
  position: relative;
}

.search .input {
  padding-left: 38px;
}

.search__icon {
  position: absolute;
  top: 50%;
  left: 14px;
  transform: translateY(-50%);
  color: var(--slate);
  pointer-events: none;
}

.card-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.tenant-card {
  display: flex;
  gap: 12px;
}

.tenant-card.is-out {
  opacity: 0.7;
}

.tenant-card__body {
  flex: 1;
  min-width: 0;
}

.tenant-card__name {
  overflow: hidden;
  font-size: 15px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tenant-card__foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  margin-top: 8px;
  font-size: 12px;
  color: var(--slate);
}

.plate {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 8px;
  background: var(--mist);
  font-weight: 600;
  color: var(--ink);
}

.bill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
</style>
