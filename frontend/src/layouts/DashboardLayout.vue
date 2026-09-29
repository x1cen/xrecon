<template>
  <div class="h-screen w-screen overflow-hidden bg-slate-950 text-slate-100 flex flex-col select-none">
    <!-- Navbar at Top (Fixed height, no shrink) -->
    <Navbar />

    <div class="flex-1 flex overflow-hidden relative">
      <!-- Desktop Sidebar -->
      <Sidebar class="hidden md:flex" />

      <!-- Mobile Sidebar Overlay Drawer -->
      <transition
        enter-active-class="transition-opacity duration-300 ease-out"
        enter-from-class="opacity-0"
        enter-to-class="opacity-100"
        leave-active-class="transition-opacity duration-200 ease-in"
        leave-from-class="opacity-100"
        leave-to-class="opacity-0"
      >
        <div
          v-if="sidebarStore.isMobileOpen"
          class="fixed inset-0 z-40 md:hidden bg-black/80 backdrop-blur-sm flex"
          @click="sidebarStore.closeMobile()"
        >
          <div class="w-64 h-full bg-slate-900 shadow-2xl border-r border-slate-800" @click.stop>
            <Sidebar />
          </div>
        </div>
      </transition>

      <!-- Main Content Area (Clean single vertical scroll without window overflow) -->
      <main class="flex-1 min-w-0 h-full overflow-y-auto overflow-x-hidden w-full">
        <div class="max-w-7xl mx-auto p-4 sm:p-6 lg:p-8 space-y-6 w-full min-w-0">
          <router-view />
        </div>
      </main>
    </div>

    <!-- Mandatory Password Change Modal -->
    <ForcePasswordChangeModal />
  </div>
</template>

<script setup>
import Navbar from '../components/Navbar.vue'
import Sidebar from '../components/Sidebar.vue'
import ForcePasswordChangeModal from '../components/ForcePasswordChangeModal.vue'
import { useSidebarStore } from '../stores/sidebar'

const sidebarStore = useSidebarStore()
</script>
