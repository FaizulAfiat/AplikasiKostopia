<script setup>
import { computed, ref } from 'vue'
import AppHeader from '@/components/app/AppHeader.vue'
import SegmentedTabs from '@/components/app/SegmentedTabs.vue'
import LostFoundPanel from '@/components/lostfound/LostFoundPanel.vue'

const tab = ref('Aktif')
const counts = ref({ active: 0, done: 0 })

const tabs = computed(() => [
  { value: 'Aktif', label: 'Aktif', count: counts.value.active || undefined },
  { value: 'Selesai', label: 'Selesai', count: counts.value.done || undefined },
])
</script>

<template>
  <div>
    <AppHeader hero title="Barang Hilang">
      <SegmentedTabs v-model="tab" :options="tabs" dark label="Filter laporan" />
    </AppHeader>
    <div class="app-page">
      <LostFoundPanel
        v-model:tab="tab"
        hide-tabs
        :create-route="{ name: 'penghuni-barang-hilang-baru' }"
        @counts="(value) => (counts = value)"
      />
    </div>
  </div>
</template>
