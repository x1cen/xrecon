<template>
  <aside
    :class="[
      sidebarStore.isCollapsed ? 'w-20' : 'w-64',
      'h-full border-r border-slate-800/90 bg-slate-900/60 backdrop-blur-xl flex flex-col justify-between shrink-0 transition-all duration-300 relative select-none z-20 overflow-hidden'
    ]"
  >
    <div class="flex flex-col flex-1 min-h-0 overflow-hidden">
      <!-- Brand & Collapse Toggle Header -->
      <div
        class="h-16 border-b border-slate-800/90 flex items-center shrink-0 transition-all duration-300 overflow-hidden"
        :class="sidebarStore.isCollapsed ? 'justify-center px-2' : 'justify-between px-4'"
      >
        <!-- Expanded Header: Full Logo + Brand Name -->
        <div v-if="!sidebarStore.isCollapsed" class="flex items-center space-x-3 overflow-hidden min-w-0">
          <div class="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-500 via-indigo-600 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/25 text-white font-bold font-mono shrink-0">
            XR
          </div>
          <div class="min-w-0 overflow-hidden">
            <span class="text-base font-bold text-white tracking-wide block truncate whitespace-nowrap">XRecon</span>
            <span class="text-[9px] text-indigo-400 font-mono tracking-wider block truncate whitespace-nowrap">PARQUET & CLICKHOUSE</span>
          </div>
        </div>

        <!-- Collapsed Header: Centered Full Unclipped Logo -->
        <button
          v-else
          @click="sidebarStore.toggleCollapse()"
          class="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-500 via-indigo-600 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/25 text-white font-bold font-mono hover:scale-105 transition-all duration-200 shrink-0"
          title="Click to expand sidebar"
        >
          XR
        </button>

        <!-- Collapse Toggle Button (When expanded) -->
        <button
          v-if="!sidebarStore.isCollapsed"
          @click="sidebarStore.toggleCollapse()"
          class="hidden md:flex p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800/80 transition-all items-center justify-center shrink-0"
          title="Collapse Sidebar"
        >
          <svg
            class="w-4 h-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7"/>
          </svg>
        </button>
      </div>

      <!-- Navigation Links -->
      <nav class="p-3 space-y-1.5 flex-1 overflow-y-auto overflow-x-hidden">
        <router-link
          v-for="item in navItems"
          :key="item.name"
          :to="item.to"
          v-slot="{ isActive, href, navigate }"
          custom
        >
          <a
            :href="href"
            @click="navigate"
            :class="[
              isActive
                ? 'bg-gradient-to-r from-indigo-600/25 to-purple-600/10 text-indigo-300 border-indigo-500/50 shadow-md shadow-indigo-500/10 font-semibold'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 border-transparent',
              'group flex items-center rounded-xl border transition-all duration-200 cursor-pointer overflow-hidden',
              sidebarStore.isCollapsed ? 'justify-center p-3' : 'space-x-3 px-3.5 py-2.5 text-xs'
            ]"
            :title="sidebarStore.isCollapsed ? item.label : ''"
          >
            <!-- Nav Icon -->
            <component :is="item.icon" class="w-5 h-5 shrink-0 transition-colors" :class="isActive ? 'text-indigo-400' : 'text-slate-400 group-hover:text-slate-200'" />

            <!-- Nav Label (When expanded) -->
            <span v-show="!sidebarStore.isCollapsed" class="truncate font-medium whitespace-nowrap">
              {{ item.label }}
            </span>
          </a>
        </router-link>
      </nav>
    </div>

    <!-- Bottom Footer Status -->
    <div class="p-3 border-t border-slate-800/90 text-[11px] bg-slate-950/40 shrink-0 overflow-hidden">
      <div v-if="!sidebarStore.isCollapsed" class="space-y-1 text-slate-400 font-mono whitespace-nowrap overflow-hidden">
        <div class="flex items-center justify-between">
          <span class="text-slate-500">Engine:</span>
          <span class="text-indigo-400 font-semibold">ClickHouse</span>
        </div>
        <div class="flex items-center justify-between">
          <span class="text-slate-500">Status:</span>
          <span class="text-emerald-400 flex items-center space-x-1">
            <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
            <span>Online</span>
          </span>
        </div>
      </div>
      <div v-else class="flex justify-center py-1 text-emerald-400" title="ClickHouse & Backend Online">
        <span class="w-2.5 h-2.5 rounded-full bg-emerald-400 shadow-sm shadow-emerald-400/50 animate-pulse"></span>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { computed, h } from 'vue'
import { useRoute } from 'vue-router'
import { useSidebarStore } from '../stores/sidebar'

const route = useRoute()
const sidebarStore = useSidebarStore()

const activeBasePath = computed(() => {
  return route.params.basePath || localStorage.getItem('xrecon_base_path') || 'dash_xrecon'
})

// Icons
const DatasetsIcon = {
  render() {
    return h('svg', { fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' }, [
      h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M4 7v10c0 2 1.5 3 3.5 3h9c2 0 3.5-1 3.5-3V7c0-2-1.5-3-3.5-3h-9C5.5 4 4 5 4 7zM9 9h6M9 13h6M9 17h4' }),
    ])
  },
}

const TokensIcon = {
  render() {
    return h('svg', { fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' }, [
      h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z' }),
    ])
  },
}

const SearchIcon = {
  render() {
    return h('svg', { fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' }, [
      h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z' }),
    ])
  },
}

const SystemIcon = {
  render() {
    return h('svg', { fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' }, [
      h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z' }),
      h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M15 12a3 3 0 11-6 0 3 3 0 016 0z' }),
    ])
  },
}

const BotIcon = {
  render() {
    return h('svg', { fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' }, [
      h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z' }),
    ])
  },
}

const PaymentIcon = {
  render() {
    return h('svg', { fill: 'none', stroke: 'currentColor', viewBox: '0 0 24 24' }, [
      h('path', { 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-width': '2', d: 'M3 10h18M6 6h12a3 3 0 013 3v6a3 3 0 01-3 3H6a3 3 0 01-3-3V9a3 3 0 013-3zm1 9h4' }),
    ])
  },
}

const navItems = computed(() => [
  {
    name: 'Datasets',
    label: 'Datasets & Indexing',
    to: `/${activeBasePath.value}/datasets`,
    icon: DatasetsIcon,
  },
  {
    name: 'Tokens',
    label: 'API Tokens & Quotas',
    to: `/${activeBasePath.value}/tokens`,
    icon: TokensIcon,
  },
  {
    name: 'Search',
    label: 'Search Playground',
    to: `/${activeBasePath.value}/search`,
    icon: SearchIcon,
  },
  {
    name: 'Bot',
    label: 'Telegram Bot',
    to: `/${activeBasePath.value}/bot`,
    icon: BotIcon,
  },
  {
    name: 'Payments',
    label: 'Payment & Packages',
    to: `/${activeBasePath.value}/payments`,
    icon: PaymentIcon,
  },
  {
    name: 'System',
    label: 'System & Health',
    to: `/${activeBasePath.value}/system`,
    icon: SystemIcon,
  },
])
</script>
