<template>
  <div class="h-full w-full bg-slate-950 text-slate-100 font-sans antialiased selection:bg-indigo-600 selection:text-white relative" dir="ltr">
    <router-view />
    <ToastContainer />
    <ConfirmModal />
  </div>
</template>

<script setup>
import ToastContainer from './components/ToastContainer.vue'
import ConfirmModal from './components/ConfirmModal.vue'
</script>
