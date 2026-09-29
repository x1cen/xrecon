<template>
  <teleport to="body">
    <div
      v-if="authStore.mustChangePassword"
      class="fixed inset-0 z-[9999] flex items-center justify-center bg-black/80 backdrop-blur-xl p-4"
    >
      <div
        class="bg-slate-900 border border-amber-500/40 rounded-2xl p-6 sm:p-8 max-w-md w-full shadow-2xl shadow-amber-500/10"
      >
      <div class="flex items-center space-x-3 mb-6">
        <div class="p-3 bg-amber-500/20 text-amber-400 rounded-xl">
          <svg class="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/>
          </svg>
        </div>
        <div>
          <h2 class="text-xl font-bold text-white">Password Change Required</h2>
          <p class="text-sm text-slate-400 mt-0.5">
            Security policy requires you to change the initial password before proceeding.
          </p>
        </div>
      </div>

      <div
        v-if="errorMessage"
        class="mb-4 p-3 bg-rose-500/20 border border-rose-500/40 rounded-lg text-sm text-rose-300"
      >
        {{ errorMessage }}
      </div>

      <form @submit.prevent="handleSubmit" class="space-y-4">
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1.5">Current Password</label>
          <input
            v-model="currentPassword"
            type="password"
            required
            placeholder="Enter the initial password"
            class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 text-sm"
          />
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1.5">New Password</label>
          <input
            v-model="newPassword"
            type="password"
            required
            placeholder="Minimum 6 characters"
            class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 text-sm"
          />
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1.5">Confirm New Password</label>
          <input
            v-model="confirmPassword"
            type="password"
            required
            placeholder="Re-enter your new password"
            class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 text-sm"
          />
        </div>

        <div class="pt-2">
          <button
            type="submit"
            :disabled="isLoading"
            class="w-full py-2.5 px-4 bg-gradient-to-r from-amber-500 to-indigo-600 hover:from-amber-600 hover:to-indigo-700 text-white font-medium rounded-lg text-sm transition-all duration-200 shadow-lg shadow-indigo-500/20 disabled:opacity-50"
          >
            <span v-if="isLoading">Saving...</span>
            <span v-else>Save New Password & Continue</span>
          </button>
        </div>
      </form>
    </div>
  </div>
</teleport>
</template>

<script setup>
import { ref } from 'vue'
import { useAuthStore } from '../stores/auth'

const authStore = useAuthStore()
const currentPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const errorMessage = ref('')
const isLoading = ref(false)

const handleSubmit = async () => {
  errorMessage.value = ''
  if (newPassword.value !== confirmPassword.value) {
    errorMessage.value = 'New password and confirmation do not match'
    return
  }
  if (newPassword.value.length < 6) {
    errorMessage.value = 'Password must be at least 6 characters'
    return
  }

  isLoading.value = true
  const res = await authStore.changePassword(
    currentPassword.value,
    newPassword.value,
    confirmPassword.value
  )
  isLoading.value = false

  if (!res.success) {
    errorMessage.value = res.error
  } else {
    currentPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
  }
}
</script>
