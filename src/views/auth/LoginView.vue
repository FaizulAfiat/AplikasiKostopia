<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'
import { MIN_PASSWORD_LENGTH, isValidEmail } from '@/utils/validators'
import AppIcon from '@/components/AppIcon.vue'
import AppInput from '@/components/AppInput.vue'
import PageHeader from '@/components/PageHeader.vue'

const router = useRouter()
const auth = useAuthStore()
const ui = useUiStore()

// Panel akun contoh (data seed backend) hanya tampil saat development.
const showTestAccounts = import.meta.env.DEV

const TEST_ACCOUNTS = {
  penghuni: { email: 'fajar@sukabirus.id', password: 'rahasia123', message: 'Akun contoh Penghuni (Fajar - B02) dipilih' },
  pemilik: { email: 'budi@kostopia.id', password: 'pemilik2026', message: 'Akun contoh Pemilik (Pak Budi) dipilih' },
}

const form = reactive({ email: '', password: '' })
const selectedRole = ref(null)
const errors = reactive({ email: '', password: '' })
const submitting = ref(false)

function clearErrors() {
  errors.email = ''
  errors.password = ''
}

function pickTestAccount(role) {
  const account = TEST_ACCOUNTS[role]
  selectedRole.value = role
  form.email = account.email
  form.password = account.password
  clearErrors()
  ui.showToast(account.message)
}

function validate() {
  clearErrors()
  if (!isValidEmail(form.email)) errors.email = 'Email tidak boleh kosong dan harus berformat valid.'
  if (form.password.length < MIN_PASSWORD_LENGTH) errors.password = `Kata sandi minimal ${MIN_PASSWORD_LENGTH} karakter.`
  return !errors.email && !errors.password
}

async function onSubmit() {
  if (submitting.value || !validate()) return

  submitting.value = true
  ui.showLoading('Memverifikasi Akun', 'Menghubungkan ke server Kostopia & membaca token akses...')
  try {
    const user = await auth.login(form.email.trim().toLowerCase(), form.password)
    ui.showToast(`Berhasil masuk sebagai ${user.peran === 'Pemilik' ? 'Pemilik Kos' : 'Penghuni Kos'}`, 'success')
    router.replace({ name: auth.homeRoute })
  } catch (error) {
    if (error.isNetwork) {
      ui.showAlert('Koneksi Terputus', error.message, 'network')
    } else {
      ui.showAlert('Gagal Masuk', error.message)
    }
  } finally {
    ui.hideLoading()
    submitting.value = false
  }
}
</script>

<template>
  <main class="screen">
    <div>
      <PageHeader :back-to="{ name: 'splash' }">
        <span class="login__brand">KOSTOPIA</span>
      </PageHeader>

      <div class="login__intro">
        <span class="eyebrow">Selamat Datang</span>
        <h1 class="title-editorial login__title">Masuk ke Akun</h1>
        <p class="subtitle">Akses tagihan, kamar, perizinan, atau kelola kos Anda secara aman.</p>
      </div>

      <div v-if="showTestAccounts" class="login__quick-roles" aria-label="Pilih akun contoh">
        <button
          type="button"
          class="login__role-btn"
          :class="{ 'is-selected': selectedRole === 'penghuni' }"
          :aria-pressed="selectedRole === 'penghuni'"
          @click="pickTestAccount('penghuni')"
        >
          Penghuni
        </button>
        <button
          type="button"
          class="login__role-btn"
          :class="{ 'is-selected': selectedRole === 'pemilik' }"
          :aria-pressed="selectedRole === 'pemilik'"
          @click="pickTestAccount('pemilik')"
        >
          Pemilik
        </button>
      </div>

      <form class="form" novalidate @submit.prevent="onSubmit">
        <AppInput
          v-model="form.email"
          label="Alamat Email"
          type="email"
          icon="mail"
          required
          autocomplete="email"
          inputmode="email"
          placeholder="nama@email.com"
          :error="errors.email"
        />

        <AppInput
          v-model="form.password"
          label="Kata Sandi"
          type="password"
          icon="lock"
          required
          autocomplete="current-password"
          placeholder="Masukkan kata sandi Anda"
          :error="errors.password"
        >
          <template #label-action>
            <RouterLink :to="{ name: 'forgot-password' }" class="link">Lupa Sandi?</RouterLink>
          </template>
        </AppInput>

        <div class="login__options">
          <span class="login__secure">
            <AppIcon name="shield-check" :size="12" class="login__secure-icon" />
            Sesi aman dengan token JWT
          </span>
        </div>

        <button type="submit" class="btn btn-primary login__submit" :disabled="submitting">
          <span>Masuk Sekarang</span>
          <AppIcon name="arrow-right" />
        </button>
      </form>
    </div>

    <footer class="login__footer">
      <p class="login__signup">
        Belum memiliki akun terdaftar?
        <RouterLink :to="{ name: 'register' }" class="link">Daftar Akun Baru</RouterLink>
      </p>
    </footer>
  </main>
</template>

<style scoped>
.login__brand {
  font-family: var(--font-brand);
  font-size: 24px;
  letter-spacing: 0.05em;
  color: var(--maroon);
}

.login__intro {
  margin-bottom: 20px;
}

.login__title {
  margin-top: 4px;
  font-size: 30px;
}

.login__quick-roles {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-bottom: 24px;
}

.login__role-btn {
  padding: 10px 14px;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: var(--radius-field);
  font-size: 13px;
  font-weight: 600;
  color: var(--ink);
  transition: background-color 0.15s ease, border-color 0.15s ease, transform 0.1s ease;
}

.login__role-btn:hover {
  background: var(--mist);
}

.login__role-btn:active {
  transform: scale(0.99);
}

.login__role-btn.is-selected {
  background: var(--maroon);
  border-color: var(--maroon);
  color: #fff;
}

.login__role-btn.is-selected:hover {
  background: var(--maroon-hover);
  border-color: var(--maroon-hover);
}

.login__options {
  display: flex;
  justify-content: flex-end;
}

.login__secure {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: rgba(94, 81, 86, 0.7);
}

.login__secure-icon {
  color: var(--success);
}

.login__submit {
  margin-top: 12px;
}

.login__footer {
  padding-top: 24px;
  border-top: 1px solid var(--border);
  text-align: center;
}

.login__signup {
  font-size: 12px;
  color: var(--slate);
}

.login__signup .link {
  margin-left: 4px;
}
</style>
