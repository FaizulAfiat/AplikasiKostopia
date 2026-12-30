<script setup>
import { computed, onMounted, ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { dasborApi, pengumumanApi } from '@/services/endpoints'
import { useResource } from '@/composables/useResource'
import { firstName, formatDate, formatRupiah, formatShortDate, statusTone, timeGreeting, todayISO } from '@/utils/format'
import BottomSheet from '@/components/app/BottomSheet.vue'
import StateBlock from '@/components/app/StateBlock.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import AppIcon from '@/components/AppIcon.vue'

const auth = useAuthStore()
const { data, loading, error, reload } = useResource(() => dasborApi.penghuni())

const greeting = computed(() => {
  const sapaan = timeGreeting().replace(/\b\w/g, (ch) => ch.toUpperCase())
  return `${sapaan}, ${firstName(auth.user?.nama_lengkap) || 'Penghuni'}`
})

const hasRoom = computed(() => Boolean(data.value?.kamar) && data.value?.status_sewa !== 'Sudah Keluar')

const roomInfo = computed(() => {
  const parts = [data.value?.nama_kos]
  const kamar = data.value?.kamar ?? auth.user?.kamar
  if (kamar && hasRoom.value) parts.push(`Kamar ${kamar}`)
  return parts.filter(Boolean).join(' · ')
})

const bill = computed(() => data.value?.tagihan_aktif ?? null)
const billOpen = computed(() => bill.value && bill.value.status_tagihan !== 'Lunas')
const today = todayISO()
const pastDue = computed(() => billOpen.value && bill.value.jatuh_tempo < today)

const lease = computed(() => {
  const mulai = data.value?.sewa_mulai
  const sampai = data.value?.sewa_sampai
  if (!mulai || !sampai) return null
  const start = new Date(`${mulai}T00:00:00`).getTime()
  const end = new Date(`${sampai}T00:00:00`).getTime()
  const now = Date.now()
  const progress = end > start ? Math.min(1, Math.max(0, (now - start) / (end - start))) : 1
  const daysLeft = Math.ceil((end - now) / 86400000)
  return { sampai, progress: Math.round(progress * 100), daysLeft }
})

const shortcuts = computed(() => [
  { label: 'Lapor aspirasi', note: 'Keluhan & saran', icon: 'chat', to: { name: 'penghuni-aspirasi-baru' } },
  { label: 'Ajukan izin', note: 'Pulang / menginap', icon: 'calendar', to: { name: 'penghuni-izin-baru' } },
  { label: 'Beri penilaian', note: 'Bagikan pengalaman', icon: 'star', to: { name: 'penghuni-info', query: { tab: 'penilaian' } } },
  {
    label: 'Aturan kos',
    note: `${data.value?.jumlah_aturan_aktif ?? 0} aturan aktif`,
    icon: 'book',
    to: { name: 'penghuni-info', query: { tab: 'aturan' } },
  },
])

const requests = computed(() => data.value?.permintaan ?? [])

// ---------- Notifikasi pengumuman ----------
const notifOpen = ref(false)
const announcements = ref([])
const notifLoading = ref(false)
const notifLoaded = ref(false)
const notifError = ref(null)

const latestAnnouncement = computed(() => data.value?.pengumuman_terbaru ?? null)
const notifItems = computed(() => {
  if (announcements.value.length) return announcements.value.slice(0, 5)
  return latestAnnouncement.value ? [latestAnnouncement.value] : []
})
const hasUnreadNotif = computed(() => {
  if (notifLoaded.value) return announcements.value.some((item) => !item.sudah_dibaca)
  return Boolean(latestAnnouncement.value)
})

async function fetchAnnouncements() {
  notifLoading.value = true
  notifError.value = null
  try {
    announcements.value = await pengumumanApi.list()
    notifLoaded.value = true
  } catch (err) {
    notifError.value = err
  } finally {
    notifLoading.value = false
  }
}

async function openNotifications() {
  notifOpen.value = true
  await fetchAnnouncements()
  const unread = announcements.value.filter((item) => !item.sudah_dibaca)
  if (!unread.length) return
  await Promise.allSettled(unread.map((item) => pengumumanApi.markRead(item.id)))
  announcements.value = announcements.value.map((item) => ({ ...item, sudah_dibaca: true }))
}

onMounted(() => {
  fetchAnnouncements()
})

function requestRoute(item) {
  return { name: 'penghuni-layanan', query: item.jenis === 'Izin' ? { tab: 'izin' } : {} }
}
</script>

<template>
  <div>
    <header class="beranda-top">
      <RouterLink :to="{ name: 'penghuni-profil' }" class="beranda-top__profile" aria-label="Profil saya">
        <span class="beranda-top__avatar">
          <UserAvatar :name="auth.user?.nama_lengkap" :size="44" tone="crimson" />
        </span>
        <div class="beranda-top__text">
          <span class="beranda-top__hello">Halo,</span>
          <h1 class="beranda-top__greeting">{{ greeting }}</h1>
        </div>
      </RouterLink>

      <button
        type="button"
        class="beranda-top__notif"
        aria-label="Notifikasi pengumuman terbaru"
        @click="openNotifications"
      >
        <span class="beranda-top__bell">
          <AppIcon name="bell" :size="20" />
          <span v-if="hasUnreadNotif" class="beranda-top__dot" aria-hidden="true" />
        </span>
      </button>
    </header>

    <div class="app-page">
      <StateBlock :loading="loading" :error="error" :has-data="Boolean(data)" @retry="reload">
        <template v-if="data">
          <!-- Belum ditempatkan di kamar -->
          <section v-if="!hasRoom" class="panel beranda__noroom">
            <span class="beranda__noroom-icon"><AppIcon name="door" :size="26" /></span>
            <h2 class="panel-title">Anda belum menempati kamar</h2>
            <p class="panel-desc">
              Akun Anda sudah terdaftar. Pemilik kos perlu menempatkan Anda di kamar terlebih dahulu —
              setelah itu tagihan dan masa sewa akan tampil di sini.
            </p>
            <button type="button" class="button button--outline button--sm" :disabled="loading" @click="reload">
              <AppIcon name="refresh" :size="14" /> {{ loading ? 'Memeriksa…' : 'Periksa lagi' }}
            </button>
          </section>

          <template v-else>
            <!-- Tagihan -->
            <section class="panel" aria-labelledby="bill-title">
              <template v-if="bill">
                <div class="beranda__bill-head">
                  <p id="bill-title" class="section-label">Tagihan {{ bill.periode_label }}</p>
                  <StatusBadge :tone="statusTone(bill.status_tagihan)">{{ bill.status_tagihan }}</StatusBadge>
                </div>
                <p class="beranda__amount">{{ formatRupiah(bill.jumlah_tagihan) }}</p>
                <p v-if="billOpen" class="beranda__due">
                  Jatuh tempo {{ formatShortDate(bill.jatuh_tempo) }} ·
                  <span :class="{ 'is-urgent': pastDue }">masa tenggang berakhir {{ formatDate(bill.batas_tenggang) }}</span>
                </p>
                <p v-else class="beranda__due">
                  Lunas{{ bill.diverifikasi_at ? ` · disetujui ${formatDate(bill.diverifikasi_at)}` : '' }}. Terima kasih!
                </p>
                <div class="beranda__bill-actions">
                  <RouterLink :to="{ name: 'penghuni-tagihan-detail', params: { id: bill.id } }" class="button button--outline">
                    Lihat rincian
                  </RouterLink>
                  <RouterLink
                    v-if="['Belum Bayar', 'Ditolak'].includes(bill.status_tagihan)"
                    :to="{ name: 'penghuni-tagihan-detail', params: { id: bill.id } }"
                    class="button button--primary"
                  >
                    Bayar &amp; Unggah Bukti
                  </RouterLink>
                </div>
              </template>
              <div v-else class="beranda__nobill">
                <p id="bill-title" class="section-label">Tagihan</p>
                <p class="beranda__nobill-text">Tidak ada tagihan aktif 🎉</p>
              </div>
            </section>

            <!-- Masa sewa -->
            <section v-if="lease" class="panel" aria-label="Masa sewa">
              <div class="beranda__lease-head">
                <div>
                  <p class="section-label">Masa sewa</p>
                  <p v-if="roomInfo" class="beranda__room-info">{{ roomInfo }}</p>
                </div>
                <StatusBadge v-if="data.status_sewa" :tone="statusTone(data.status_sewa)">{{ data.status_sewa }}</StatusBadge>
              </div>
              <p class="beranda__lease">s/d {{ formatDate(lease.sampai) }}</p>
              <div class="beranda__progress" role="progressbar" :aria-valuenow="lease.progress" aria-valuemin="0" aria-valuemax="100">
                <span :style="{ width: `${lease.progress}%` }" />
              </div>
              <p class="beranda__lease-note">
                <template v-if="lease.daysLeft > 0">Sisa {{ lease.daysLeft }} hari · </template>
                <template v-else>Masa sewa sudah berakhir · </template>
                Diperpanjang otomatis 1 bulan setelah pembayaran disetujui.
              </p>
            </section>
          </template>

          <!-- Pintasan -->
          <nav class="beranda__shortcuts" aria-label="Pintasan">
            <RouterLink v-for="item in shortcuts" :key="item.label" :to="item.to" class="beranda__tile">
              <span class="beranda__tile-icon"><AppIcon :name="item.icon" :size="20" /></span>
              <span class="beranda__tile-label">{{ item.label }}</span>
              <span class="beranda__tile-note">{{ item.note }}</span>
            </RouterLink>
          </nav>

          <!-- Permintaan saya -->
          <section aria-labelledby="req-title">
            <div class="section-title">
              <h2 id="req-title" class="section-label">Permintaan saya</h2>
              <RouterLink :to="{ name: 'penghuni-layanan' }" class="text-link">Riwayat →</RouterLink>
            </div>
            <p v-if="!requests.length" class="beranda__empty">Belum ada aspirasi atau izin yang Anda ajukan.</p>
            <ul v-else class="beranda__requests">
              <li v-for="item in requests" :key="`${item.jenis}-${item.id}`">
                <RouterLink :to="requestRoute(item)" class="list-card beranda__request">
                  <div class="list-card__head">
                    <span class="beranda__chip">{{ item.jenis }}</span>
                    <StatusBadge :tone="statusTone(item.status)">{{ item.status }}</StatusBadge>
                  </div>
                  <p class="list-card__title">{{ item.judul }}</p>
                  <p class="list-card__meta">{{ formatDate(item.created_at) }}</p>
                </RouterLink>
              </li>
            </ul>
          </section>
        </template>
      </StateBlock>
    </div>

    <BottomSheet
      v-model:open="notifOpen"
      title="Pengumuman Terbaru"
      description="Informasi terbaru dari pemilik kos."
    >
      <StateBlock
        :loading="notifLoading && !notifItems.length"
        :error="!notifItems.length ? notifError : null"
        :empty="!notifItems.length"
        empty-icon="bell"
        empty-title="Belum ada pengumuman"
        empty-text="Pengumuman terbaru dari pemilik kos akan tampil di sini."
        @retry="fetchAnnouncements"
      >
        <ul class="notif-list">
          <li v-for="item in notifItems" :key="item.id" class="notif-item" :class="{ 'is-pinned': item.disematkan }">
            <div class="notif-item__head">
              <span v-if="item.disematkan" class="notif-item__pin">Disematkan</span>
              <time :datetime="item.created_at">{{ formatDate(item.created_at) }}</time>
            </div>
            <h3 class="notif-item__title">{{ item.judul }}</h3>
            <p class="notif-item__body">{{ item.isi_pengumuman }}</p>
          </li>
        </ul>
        <RouterLink :to="{ name: 'penghuni-info' }" class="button button--outline button--block notif-more" @click="notifOpen = false">
          Lihat semua pengumuman
        </RouterLink>
      </StateBlock>
    </BottomSheet>
  </div>
</template>

<style scoped>
.beranda-top {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: calc(20px + env(safe-area-inset-top)) 16px 22px;
  background: var(--maroon);
  border-bottom-left-radius: 26px;
  border-bottom-right-radius: 26px;
  color: #fff;
}

.beranda-top__profile {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.beranda-top__avatar {
  flex-shrink: 0;
  display: inline-flex;
  border-radius: 999px;
  box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.35);
}

.beranda-top__text {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.beranda-top__hello {
  font-size: 12px;
  font-weight: 500;
  line-height: 1.2;
  color: rgba(255, 255, 255, 0.72);
}

.beranda-top__greeting {
  margin-top: 2px;
  overflow: hidden;
  font-family: var(--font-editorial);
  font-size: 22px;
  font-weight: 400;
  line-height: 1.2;
  color: #fff;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.beranda-top__notif {
  flex-shrink: 0;
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.14);
  color: #fff;
  transition: background-color 0.15s ease, transform 0.1s ease;
}

.beranda-top__notif:hover {
  background: rgba(255, 255, 255, 0.22);
}

.beranda-top__notif:active {
  transform: scale(0.96);
}

.beranda-top__bell {
  position: relative;
  display: inline-flex;
}

.beranda-top__dot {
  position: absolute;
  top: -1px;
  right: -1px;
  width: 9px;
  height: 9px;
  border-radius: 999px;
  background: #f43f5e;
  border: 2px solid var(--maroon);
}

.beranda__lease-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.beranda__room-info {
  margin-top: 3px;
  font-size: 12px;
  color: var(--slate);
}

.beranda__bill-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.beranda__amount {
  margin-top: 10px;
  font-family: var(--font-editorial);
  font-size: 38px;
  font-weight: 400;
  line-height: 1.1;
}

.beranda__due {
  margin-top: 6px;
  font-size: 13px;
  line-height: 1.5;
  color: var(--slate);
}

.beranda__due .is-urgent {
  font-weight: 600;
  color: var(--crimson);
}

.beranda__bill-actions {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 10px;
  margin-top: 18px;
}

.beranda__bill-actions .button {
  padding: 12px 14px;
  white-space: normal;
  text-align: center;
}

.beranda__nobill-text {
  margin-top: 8px;
  font-family: var(--font-editorial);
  font-size: 22px;
}

.beranda__noroom {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}

.beranda__noroom .panel-desc {
  margin-bottom: 8px;
  line-height: 1.5;
}

.beranda__noroom-icon {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 999px;
  background: var(--mist);
  color: var(--crimson);
}

.beranda__lease {
  margin-top: 8px;
  font-family: var(--font-editorial);
  font-size: 26px;
}

.beranda__progress {
  height: 8px;
  margin-top: 12px;
  overflow: hidden;
  border-radius: 999px;
  background: var(--mist);
}

.beranda__progress span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--crimson);
}

.beranda__lease-note {
  margin-top: 10px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--slate);
}

.beranda__shortcuts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.beranda__tile {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-height: 112px;
  padding: 16px;
  background: var(--mist);
  border-radius: 20px;
}

.beranda__tile:active {
  background: #ebe5e4;
}

.beranda__tile-icon {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: auto;
  border-radius: 12px;
  background: #fff;
  color: var(--crimson);
}

.beranda__tile-label {
  margin-top: 12px;
  font-size: 14px;
  font-weight: 600;
}

.beranda__tile-note {
  font-size: 12px;
  color: var(--slate);
}

.notif-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.notif-item {
  padding: 16px;
  background: var(--fog);
  border: 1px solid var(--border);
  border-radius: 16px;
}

.notif-item.is-pinned {
  background: var(--peach);
  border-color: var(--peach-border);
}

.notif-item__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 11px;
  color: var(--slate);
}

.notif-item.is-pinned .notif-item__head {
  color: var(--sienna);
}

.notif-item__pin {
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(112, 0, 32, 0.12);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--crimson);
}

.notif-item__title {
  margin-top: 6px;
  font-family: var(--font-editorial);
  font-size: 18px;
  font-weight: 600;
  line-height: 1.25;
  color: var(--ink);
}

.notif-item__body {
  margin-top: 6px;
  font-size: 13px;
  line-height: 1.5;
  color: var(--slate);
  white-space: pre-line;
}

.notif-item.is-pinned .notif-item__body {
  color: var(--sienna);
}

.notif-more {
  width: 100%;
  margin-top: 16px;
  text-align: center;
}

.beranda__requests {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 10px 0 0;
  padding: 0;
  list-style: none;
}

.beranda__chip {
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--mist);
  font-size: 11px;
  font-weight: 600;
  color: var(--slate);
}

.beranda__empty {
  margin-top: 10px;
  padding: 18px;
  border: 1px dashed var(--border);
  border-radius: 20px;
  font-size: 13px;
  color: var(--slate);
  text-align: center;
}
</style>
