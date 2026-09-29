<template>
  <div class="fixed bottom-5 right-5 z-[10100] flex flex-col space-y-2.5 max-w-sm w-full pointer-events-none px-4 sm:px-0">
    <transition-group
      enter-active-class="transform ease-out duration-300 transition"
      enter-from-class="translate-y-2 opacity-0 sm:translate-y-0 sm:translate-x-4"
      enter-to-class="translate-y-0 opacity-100 sm:translate-x-0"
      leave-active-class="transition ease-in duration-200"
      leave-from-class="opacity-100"
      leave-to-class="opacity-0"
    >
      <div
        v-for="toast in toasts"
        :key="toast.id"
        class="pointer-events-auto w-full rounded-2xl p-4 shadow-2xl backdrop-blur-xl border flex items-start space-x-3 transition-all"
        :class="getToastClass(toast.type)"
      >
        <!-- Icon -->
        <div class="shrink-0 mt-0.5">
          <!-- Success -->
          <div v-if="toast.type === 'success'" class="w-6 h-6 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center">
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/>
            </svg>
          </div>
          <!-- Error -->
          <div v-else-if="toast.type === 'error'" class="w-6 h-6 rounded-full bg-rose-500/20 text-rose-400 flex items-center justify-center">
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12"/>
            </svg>
          </div>
          <!-- Warning -->
          <div v-else-if="toast.type === 'warning'" class="w-6 h-6 rounded-full bg-amber-500/20 text-amber-400 flex items-center justify-center">
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/>
            </svg>
          </div>
          <!-- Info -->
          <div v-else class="w-6 h-6 rounded-full bg-indigo-500/20 text-indigo-400 flex items-center justify-center">
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
            </svg>
          </div>
        </div>

        <!-- Message Body -->
        <div class="flex-1 min-w-0">
          <h4 v-if="toast.title" class="text-xs font-bold text-white mb-0.5">{{ toast.title }}</h4>
          <p class="text-xs text-slate-200 leading-snug break-words">{{ toast.message }}</p>
        </div>

        <!-- Dismiss button -->
        <button
          @click="removeToast(toast.id)"
          class="shrink-0 p-1 text-slate-400 hover:text-white rounded-lg transition-colors"
        >
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
          </svg>
        </button>
      </div>
    </transition-group>
  </div>
</template>

<script setup>
import { useToast } from '../composables/useToast'

const { toasts, removeToast } = useToast()

const getToastClass = (type) => {
  switch (type) {
    case 'success':
      return 'bg-slate-900/95 border-emerald-500/40 text-emerald-300 shadow-emerald-950/20'
    case 'error':
      return 'bg-slate-900/95 border-rose-500/40 text-rose-300 shadow-rose-950/20'
    case 'warning':
      return 'bg-slate-900/95 border-amber-500/40 text-amber-300 shadow-amber-950/20'
    case 'info':
    default:
      return 'bg-slate-900/95 border-indigo-500/40 text-indigo-300 shadow-indigo-950/20'
  }
}
</script>
