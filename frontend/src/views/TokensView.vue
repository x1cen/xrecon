<template>
  <div class="space-y-5">
    <!-- Page Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-white tracking-tight">API Tokens & Quota Management</h1>
        <p class="text-xs text-slate-400 mt-1">
          Manage secure client access tokens with UUID path routing, rate quotas, and live analytics
        </p>
      </div>
      <div class="flex items-center space-x-2.5">
        <button
          @click="loadTokens"
          class="p-2.5 bg-slate-800/80 hover:bg-slate-700 text-slate-300 rounded-xl border border-slate-700/60 transition-colors"
          title="Refresh token list"
        >
          <svg class="w-4 h-4" :class="{ 'animate-spin': tokenStore.isLoading }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
          </svg>
        </button>
        <button
          @click="openCreateModal"
          class="px-4 py-2.5 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white text-xs font-semibold rounded-xl flex items-center space-x-1.5 shadow-lg shadow-indigo-600/25 transition-all"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"/>
          </svg>
          <span>Create New Token</span>
        </button>
      </div>
    </div>

    <!-- API Endpoint Format Banner -->
    <div class="p-3 bg-gradient-to-r from-indigo-950/40 via-slate-900/60 to-purple-950/20 border border-indigo-500/20 rounded-2xl flex flex-col md:flex-row md:items-center justify-between gap-2.5 text-xs">
      <div class="flex items-center space-x-2.5 min-w-0">
        <div class="p-1.5 bg-indigo-500/15 text-indigo-400 rounded-xl shrink-0">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
          </svg>
        </div>
        <div class="flex items-center space-x-2 min-w-0">
          <span class="text-slate-400 font-medium shrink-0 text-xs">Path Format:</span>
          <code class="text-indigo-300 bg-slate-950/90 px-2.5 py-1 rounded-lg border border-indigo-500/30 text-[11px] font-mono truncate">
            GET /api/v1/{token_uuid}/search?dataset_id={id}&q={query}
          </code>
        </div>
      </div>
      <div class="flex items-center space-x-1.5 text-[11px] font-mono bg-slate-950/60 border border-slate-800 px-2.5 py-1 rounded-lg shrink-0 self-start md:self-auto">
        <span class="text-slate-500 font-sans">Auth:</span>
        <code class="text-emerald-400">X-API-Key: {secret_key}</code>
      </div>
    </div>

    <!-- Search, Filter & Bulk Actions Bar -->
    <div class="bg-slate-900/80 border border-slate-800 rounded-2xl p-3.5 space-y-3 shadow-lg">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <!-- Search Input -->
        <div class="relative flex-1 max-w-md">
          <input
            v-model="searchQuery"
            type="text"
            placeholder="Search tokens by name, UUID, key..."
            class="w-full pl-9 pr-8 py-2 bg-slate-950 border border-slate-700/80 rounded-xl text-white placeholder-slate-500 text-xs font-mono focus:outline-none focus:border-indigo-500 transition-colors"
          />
          <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-500">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
            </svg>
          </div>
          <button
            v-if="searchQuery"
            @click="searchQuery = ''"
            class="absolute inset-y-0 right-0 pr-2.5 flex items-center text-slate-500 hover:text-white"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
            </svg>
          </button>
        </div>

        <!-- Filter Dropdowns & Layout Controls -->
        <div class="flex flex-wrap items-center gap-2 text-xs">
          <!-- Status Filter -->
          <select
            v-model="statusFilter"
            class="px-3 py-2 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-300 text-xs focus:border-indigo-500"
          >
            <option value="all">All Statuses</option>
            <option value="active">Active Only</option>
            <option value="inactive">Inactive Only</option>
          </select>

          <!-- Type Filter -->
          <select
            v-model="typeFilter"
            class="px-3 py-2 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-300 text-xs focus:border-indigo-500"
          >
            <option value="all">All Quotas</option>
            <option value="unlimited">Unlimited Only</option>
            <option value="limited">Rate-Limited Only</option>
          </select>

          <!-- View Mode Toggle -->
          <div class="bg-slate-950 p-1 border border-slate-800 rounded-xl flex items-center space-x-1 shrink-0">
            <button
              @click="viewMode = 'compact'"
              :class="viewMode === 'compact' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'"
              class="p-1.5 rounded-lg transition-colors"
              title="Compact Table View"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16"/>
              </svg>
            </button>
            <button
              @click="viewMode = 'cards'"
              :class="viewMode === 'cards' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'"
              class="p-1.5 rounded-lg transition-colors"
              title="Card Grid View"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"/>
              </svg>
            </button>
          </div>
        </div>
      </div>

      <!-- Bulk Actions Toolbar (Conditional) -->
      <transition
        enter-active-class="transition duration-200 ease-out"
        enter-from-class="opacity-0 -translate-y-1"
        enter-to-class="opacity-100 translate-y-0"
        leave-active-class="transition duration-150 ease-in"
        leave-from-class="opacity-100 translate-y-0"
        leave-to-class="opacity-0 -translate-y-1"
      >
        <div
          v-if="selectedIds.length > 0"
          class="p-2.5 bg-indigo-950/40 border border-indigo-500/40 rounded-xl flex flex-wrap items-center justify-between gap-2 text-xs"
        >
          <div class="flex items-center space-x-2">
            <span class="w-2 h-2 rounded-full bg-indigo-400 animate-pulse"></span>
            <span class="font-semibold text-white">{{ selectedIds.length }}</span>
            <span class="text-slate-400">of {{ filteredTokens.length }} tokens selected</span>
          </div>

          <div class="flex items-center space-x-2">
            <button
              @click="handleBulkAction('activate')"
              :disabled="isBulkProcessing"
              class="px-2.5 py-1 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 border border-emerald-500/40 rounded-lg font-medium transition-colors flex items-center space-x-1"
            >
              <span>Activate</span>
            </button>
            <button
              @click="handleBulkAction('deactivate')"
              :disabled="isBulkProcessing"
              class="px-2.5 py-1 bg-amber-600/20 hover:bg-amber-600/30 text-amber-300 border border-amber-500/40 rounded-lg font-medium transition-colors flex items-center space-x-1"
            >
              <span>Deactivate</span>
            </button>
            <button
              @click="handleBulkAction('delete')"
              :disabled="isBulkProcessing"
              class="px-2.5 py-1 bg-rose-600/20 hover:bg-rose-600/30 text-rose-300 border border-rose-500/40 rounded-lg font-medium transition-colors flex items-center space-x-1"
            >
              <span>Delete</span>
            </button>
            <button
              @click="selectedIds = []"
              class="px-2 py-1 text-slate-400 hover:text-white transition-colors"
            >
              Cancel
            </button>
          </div>
        </div>
      </transition>
    </div>

    <!-- Loading State -->
    <div v-if="tokenStore.isLoading && tokenStore.tokens.length === 0" class="py-16 text-center">
      <div class="inline-block animate-spin w-8 h-8 border-4 border-indigo-500 border-t-transparent rounded-full mb-3"></div>
      <p class="text-sm text-slate-400">Loading tokens...</p>
    </div>

    <!-- Empty State -->
    <div v-else-if="filteredTokens.length === 0" class="bg-slate-900/50 border border-dashed border-slate-800 rounded-2xl p-12 text-center">
      <div class="w-14 h-14 mx-auto mb-3 rounded-2xl bg-indigo-500/10 flex items-center justify-center text-indigo-400">
        <svg class="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z"/>
        </svg>
      </div>
      <h3 class="text-base font-bold text-white mb-1">No tokens match your filter</h3>
      <p class="text-xs text-slate-400 max-w-sm mx-auto mb-4">
        Try adjusting your search query or status filter to see other registered API keys.
      </p>
      <button @click="resetFilters" class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-semibold">
        Reset Filters
      </button>
    </div>

    <!-- ================= COMPACT TABLE VIEW (DEFAULT FOR SCALE) ================= -->
    <div v-else-if="viewMode === 'compact'" class="bg-slate-900/70 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead class="bg-slate-950 text-slate-400 font-semibold border-b border-slate-800 select-none">
            <tr>
              <th class="py-3 px-3 w-10 text-center">
                <input
                  type="checkbox"
                  :checked="isAllSelected"
                  :indeterminate="isIndeterminate"
                  @change="toggleSelectAll"
                  class="cursor-pointer"
                  title="Select all on this page"
                />
              </th>
              <th class="py-3 px-3">Token Name</th>
              <th class="py-3 px-3">Token UUID</th>
              <th class="py-3 px-3">API Key</th>
              <th class="py-3 px-3">Quotas & Limits</th>
              <th class="py-3 px-3">Recent Usage</th>
              <th class="py-3 px-3">Total Requests</th>
              <th class="py-3 px-3">Status</th>
              <th class="py-3 px-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-800/70">
            <tr
              v-for="token in paginatedTokens"
              :key="token.id"
              :class="selectedIds.includes(token.id) ? 'bg-indigo-950/20' : 'hover:bg-slate-800/40'"
              class="transition-colors group"
            >
              <!-- Checkbox -->
              <td class="py-2.5 px-3 text-center">
                <input
                  type="checkbox"
                  :value="token.id"
                  v-model="selectedIds"
                  class="cursor-pointer"
                />
              </td>

              <!-- Token Name & Badges -->
              <td
                @click="copyText(token.name, 'Token Name')"
                class="py-2.5 px-3 font-semibold text-white whitespace-nowrap cursor-pointer hover:bg-indigo-500/15 transition-colors select-none"
                title="Click to copy token name"
              >
                <div class="flex items-center space-x-1.5">
                  <span class="truncate max-w-[140px]" :title="token.name">{{ token.name }}</span>
                  <span v-if="token.is_unlimited" class="text-[9px] px-1.5 py-0.2 rounded bg-purple-500/20 text-purple-300 font-mono">∞</span>
                </div>
                <div class="text-[10px] text-slate-500 font-mono truncate max-w-[150px]">
                  {{ token.allowed_datasets?.length ? token.allowed_datasets.join(', ') : 'All Datasets' }}
                </div>
              </td>

              <!-- UUID -->
              <td
                @click="copyText(token.token_uuid, 'Token UUID')"
                class="py-2.5 px-3 font-mono text-slate-300 cursor-pointer hover:bg-indigo-500/15 transition-colors select-none"
                title="Click to copy UUID"
              >
                <div class="flex items-center space-x-1.5">
                  <span class="truncate max-w-[120px] text-[11px] text-indigo-300" :title="token.token_uuid">
                    {{ token.token_uuid }}
                  </span>
                  <button @click.stop="copyText(token.token_uuid)" class="p-1 text-slate-500 hover:text-indigo-400 rounded transition-colors" title="Copy UUID">
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
                    </svg>
                  </button>
                </div>
              </td>

              <!-- Key (hashed server-side; only the prefix is ever shown) -->
              <td
                @click="copyText(token.api_key_prefix, 'API Key Prefix')"
                class="py-2.5 px-3 font-mono text-slate-400 cursor-pointer hover:bg-indigo-500/15 transition-colors select-none"
                title="Click to copy the key prefix — the full key is stored hashed; use Revoke Key to issue a new one"
              >
                <div class="flex items-center space-x-1">
                  <span class="text-[11px] truncate max-w-[100px] text-emerald-400/90 font-mono">
                    {{ token.api_key_prefix }}
                  </span>
                  <svg class="w-3 h-3 shrink-0 text-slate-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/></svg>
                </div>
              </td>

              <!-- Quotas -->
              <td
                @click="copyText(token.is_unlimited ? 'Unlimited' : `${token.rate_limit_hourly}/h · ${token.rate_limit_daily}/d · ${token.rate_limit_weekly}/w`, 'Token Quotas')"
                class="py-2.5 px-3 cursor-pointer hover:bg-indigo-500/15 transition-colors select-none"
                title="Click to copy quotas"
              >
                <div v-if="token.is_unlimited" class="text-[11px] font-mono text-purple-400">
                  ∞ Unlimited
                </div>
                <div v-else class="text-[11px] font-mono text-slate-400 space-y-0.5">
                  <span class="text-amber-300">{{ token.rate_limit_hourly ? `${token.rate_limit_hourly}/h` : '∞' }}</span>
                  <span class="text-slate-600 mx-1">·</span>
                  <span class="text-sky-300">{{ token.rate_limit_daily ? `${token.rate_limit_daily}/d` : '∞' }}</span>
                  <span class="text-slate-600 mx-1">·</span>
                  <span class="text-purple-300">{{ token.rate_limit_weekly ? `${token.rate_limit_weekly}/w` : '∞' }}</span>
                </div>
              </td>

              <!-- Recent Usage (1h/24h/7d) -->
              <td
                @click="copyText(`${token.current_hourly_usage} / ${token.current_daily_usage} / ${token.current_weekly_usage}`, 'Usage Stats')"
                class="py-2.5 px-3 font-mono text-[11px] whitespace-nowrap cursor-pointer hover:bg-indigo-500/15 transition-colors select-none"
                title="Click to copy usage counts"
              >
                <span class="text-amber-400">{{ token.current_hourly_usage }}</span>
                <span class="text-slate-600"> / </span>
                <span class="text-sky-400">{{ token.current_daily_usage }}</span>
                <span class="text-slate-600"> / </span>
                <span class="text-purple-400">{{ token.current_weekly_usage }}</span>
              </td>

              <!-- Total Requests -->
              <td
                @click="copyText(String(token.total_requests || 0), 'Total Requests')"
                class="py-2.5 px-3 font-mono font-semibold text-slate-200 cursor-pointer hover:bg-indigo-500/15 transition-colors select-none"
                title="Click to copy total requests"
              >
                {{ formatNumber(token.total_requests) }}
              </td>

              <!-- Status Badge & Quick Toggle -->
              <td class="py-2.5 px-3 whitespace-nowrap">
                <button
                  @click="toggleTokenStatus(token)"
                  :class="token.is_active ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30 hover:bg-emerald-500/20' : 'bg-rose-500/10 text-rose-400 border-rose-500/30 hover:bg-rose-500/20'"
                  class="px-2.5 py-0.5 rounded-full text-[10px] font-medium border cursor-pointer transition-all flex items-center space-x-1"
                  :title="token.is_active ? 'Click to deactivate token' : 'Click to activate token'"
                >
                  <span class="w-1.5 h-1.5 rounded-full" :class="token.is_active ? 'bg-emerald-400' : 'bg-rose-400'"></span>
                  <span>{{ token.is_active ? 'Active' : 'Inactive' }}</span>
                </button>
              </td>

              <!-- Action Icons -->
              <td class="py-2.5 px-3 text-right whitespace-nowrap">
                <div class="flex items-center justify-end space-x-1">
                  <!-- 1. Dedicated Quick Active/Inactive Toggle Button -->
                  <button
                    @click="toggleTokenStatus(token)"
                    :class="token.is_active ? 'text-emerald-400 hover:text-amber-400 hover:bg-amber-500/10' : 'text-slate-500 hover:text-emerald-400 hover:bg-emerald-500/10'"
                    class="p-1.5 rounded-lg transition-colors"
                    :title="token.is_active ? 'Deactivate Token' : 'Activate Token'"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5.636 18.364a9 9 0 010-12.728m12.728 0a9 9 0 010 12.728m-9.9-2.829a5 5 0 010-7.07m7.072 0a5 5 0 010 7.07M12 3v9"/>
                    </svg>
                  </button>

                  <!-- 2. Copy Docs/Usage Link Button -->
                  <button
                    @click="copyTokenUrl(token.token_uuid, 'usage')"
                    class="p-1.5 text-slate-400 hover:text-emerald-400 hover:bg-emerald-500/10 rounded-lg transition-colors"
                    title="Copy Public Docs & Usage URL"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"/>
                    </svg>
                  </button>

                  <!-- 3. Copy Telemetry/Detail Link Button -->
                  <button
                    @click="copyTokenUrl(token.token_uuid, 'detail')"
                    class="p-1.5 text-slate-400 hover:text-sky-400 hover:bg-sky-500/10 rounded-lg transition-colors"
                    title="Copy Public Telemetry & Quota URL"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"/>
                    </svg>
                  </button>

                  <!-- 4. Edit Button (Kept next to Delete) -->
                  <button
                    @click="openEditModal(token)"
                    class="p-1.5 text-slate-400 hover:text-amber-400 hover:bg-amber-500/10 rounded-lg transition-colors"
                    title="Edit token limits and datasets"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/>
                    </svg>
                  </button>

                  <!-- 5. Delete Button (Kept next to Edit) -->
                  <button
                    @click="handleDeleteToken(token.id, token.name)"
                    class="p-1.5 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-colors"
                    title="Revoke and delete token"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/>
                    </svg>
                  </button>

                  <!-- 6. Three-Dots Menu Button -->
                  <button
                    @click.stop="toggleActionMenu(token, $event)"
                    class="p-1.5 text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg transition-colors"
                    :class="{ 'bg-slate-800 text-white': activeMenuToken?.id === token.id }"
                    title="More actions"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z"/>
                    </svg>
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ================= CARDS VIEW (ALTERNATIVE) ================= -->
    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <div
        v-for="token in paginatedTokens"
        :key="token.id"
        class="bg-slate-900/70 border border-slate-800 rounded-2xl p-4 flex flex-col justify-between space-y-3 transition-all"
      >
        <div class="space-y-2.5">
          <div class="flex items-center justify-between">
            <span class="font-bold text-white text-sm truncate max-w-[160px]">{{ token.name }}</span>
            <span :class="token.is_active ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30' : 'bg-rose-500/10 text-rose-400 border-rose-500/30'"
              class="px-2 py-0.5 rounded-full text-[10px] font-medium border">
              {{ token.is_active ? 'Active' : 'Inactive' }}
            </span>
          </div>

          <div class="bg-slate-950 p-2 rounded-xl border border-slate-800/80 font-mono text-[11px] space-y-1">
            <div class="flex items-center justify-between text-indigo-300">
              <span class="truncate max-w-[180px]">{{ token.token_uuid }}</span>
              <button @click="copyText(token.token_uuid)" class="text-slate-500 hover:text-white p-0.5">
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg>
              </button>
            </div>
            <div class="flex items-center justify-between text-emerald-400">
              <span class="truncate max-w-[180px]">{{ token.api_key_prefix }}</span>
              <button @click="copyText(token.api_key_prefix)" class="text-slate-500 hover:text-white p-0.5" title="Copy key prefix">
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg>
              </button>
            </div>
          </div>

          <div class="flex items-center justify-between text-[11px] font-mono text-slate-400">
            <span>Requests: <strong class="text-white">{{ formatNumber(token.total_requests) }}</strong></span>
            <span v-if="token.is_unlimited" class="text-purple-300 font-bold">∞ Unlimited</span>
            <span v-else class="text-amber-300">{{ token.rate_limit_hourly || '∞' }}/hr</span>
          </div>
        </div>

        <div class="flex items-center justify-between pt-3 border-t border-slate-800 text-xs">
          <!-- Quick Status Toggle -->
          <button
            @click="toggleTokenStatus(token)"
            :class="token.is_active ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30 hover:bg-emerald-500/20' : 'bg-rose-500/10 text-rose-400 border-rose-500/30 hover:bg-rose-500/20'"
            class="px-2.5 py-0.5 rounded-full text-[10px] font-medium border flex items-center space-x-1 transition-colors"
            :title="token.is_active ? 'Click to deactivate' : 'Click to activate'"
          >
            <span class="w-1.5 h-1.5 rounded-full" :class="token.is_active ? 'bg-emerald-400' : 'bg-rose-400'"></span>
            <span>{{ token.is_active ? 'Active' : 'Inactive' }}</span>
          </button>

          <!-- Actions -->
          <div class="flex items-center space-x-1">
            <!-- Copy Docs/Usage Link -->
            <button
              @click="copyTokenUrl(token.token_uuid, 'usage')"
              class="p-1.5 text-slate-400 hover:text-emerald-400 hover:bg-emerald-500/10 rounded-lg transition-colors"
              title="Copy Public Docs & Usage URL"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"/>
              </svg>
            </button>

            <!-- Copy Telemetry/Detail Link -->
            <button
              @click="copyTokenUrl(token.token_uuid, 'detail')"
              class="p-1.5 text-slate-400 hover:text-sky-400 hover:bg-sky-500/10 rounded-lg transition-colors"
              title="Copy Public Telemetry & Quota URL"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"/>
              </svg>
            </button>

            <!-- Edit -->
            <button
              @click="openEditModal(token)"
              class="p-1.5 text-slate-400 hover:text-amber-400 hover:bg-amber-500/10 rounded-lg transition-colors"
              title="Edit Token"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
            </button>

            <!-- Delete -->
            <button
              @click="handleDeleteToken(token.id, token.name)"
              class="p-1.5 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-colors"
              title="Delete Token"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
            </button>

            <!-- 3 Dots Button in Card -->
            <button
              @click.stop="toggleActionMenu(token, $event)"
              class="p-1.5 text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg transition-colors"
              :class="{ 'bg-slate-800 text-white': activeMenuToken?.id === token.id }"
              title="More actions"
            >
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z"/>
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ================= PAGINATION CONTROLS ================= -->
    <div
      v-if="filteredTokens.length > 0"
      class="bg-slate-900/60 border border-slate-800/80 rounded-2xl p-3.5 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs"
    >
      <div class="flex items-center space-x-3 text-slate-400 font-mono text-[11px]">
        <span>Showing <strong class="text-white">{{ paginationRange.start }}</strong> to <strong class="text-white">{{ paginationRange.end }}</strong> of <strong class="text-white">{{ filteredTokens.length }}</strong> tokens</span>
        <span class="text-slate-700">|</span>
        <div class="flex items-center space-x-1.5">
          <span>Per page:</span>
          <select
            v-model.number="pageSize"
            class="px-2 py-1 bg-slate-950 border border-slate-800 rounded-lg text-white font-mono text-xs focus:border-indigo-500"
          >
            <option :value="10">10</option>
            <option :value="25">25</option>
            <option :value="50">50</option>
            <option :value="100">100</option>
          </select>
        </div>
      </div>

      <div class="flex items-center space-x-1.5">
        <button
          @click="currentPage = 1"
          :disabled="currentPage === 1"
          class="px-2.5 py-1.5 bg-slate-950 border border-slate-800 hover:bg-slate-800 text-slate-300 rounded-lg disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
          title="First Page"
        >
          ««
        </button>
        <button
          @click="currentPage--"
          :disabled="currentPage === 1"
          class="px-3 py-1.5 bg-slate-950 border border-slate-800 hover:bg-slate-800 text-slate-300 rounded-lg disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
        >
          Prev
        </button>

        <span class="px-3 py-1.5 bg-slate-950 border border-slate-800 rounded-lg font-mono text-white text-xs">
          {{ currentPage }} / {{ totalPages }}
        </span>

        <button
          @click="currentPage++"
          :disabled="currentPage >= totalPages"
          class="px-3 py-1.5 bg-slate-950 border border-slate-800 hover:bg-slate-800 text-slate-300 rounded-lg disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
        >
          Next
        </button>
        <button
          @click="currentPage = totalPages"
          :disabled="currentPage >= totalPages"
          class="px-2.5 py-1.5 bg-slate-950 border border-slate-800 hover:bg-slate-800 text-slate-300 rounded-lg disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
          title="Last Page"
        >
          »»
        </button>
      </div>
    </div>

    <!-- ================= CREATE TOKEN MODAL ================= -->
    <teleport to="body">
      <div v-if="showCreateModal" class="fixed inset-0 z-[9999] flex items-center justify-center bg-black/80 backdrop-blur-xl p-4">
        <div class="bg-slate-900 border border-slate-700/80 rounded-2xl max-w-lg w-full shadow-2xl flex flex-col max-h-[90vh] overflow-hidden">
        <div class="shrink-0 p-5 border-b border-slate-800 flex items-center justify-between">
          <div class="flex items-center space-x-3">
            <div class="p-2 bg-indigo-500/10 text-indigo-400 rounded-xl">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"/></svg>
            </div>
            <div>
              <h2 class="text-base font-bold text-white">Create New API Token</h2>
              <p class="text-xs text-slate-400">Configure access credentials and rate limits</p>
            </div>
          </div>
          <button @click="showCreateModal = false" class="text-slate-400 hover:text-white p-1 rounded-lg"><svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg></button>
        </div>

        <div class="flex-1 overflow-y-auto p-5 space-y-4">
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Token Name / Client Label: <span class="text-rose-400">*</span></label>
            <input v-model="tokenForm.name" type="text" required placeholder="e.g. Mobile App, Analytics Bot"
              class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white placeholder-slate-600 text-xs"/>
          </div>

          <!-- Unlimited Toggle (Mathematically Aligned Switch) -->
          <div class="p-3.5 bg-slate-950/70 border border-slate-800 rounded-xl flex items-center justify-between">
            <div>
              <span class="text-xs font-semibold text-white block">Unlimited Rate (No Quotas)</span>
              <span class="text-[11px] text-slate-400">Bypasses hourly, daily, and weekly rate limiting</span>
            </div>
            <button
              type="button"
              @click="tokenForm.unlimited = !tokenForm.unlimited"
              :class="tokenForm.unlimited ? 'bg-purple-600 border-purple-500' : 'bg-slate-800 border-slate-700'"
              class="relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 transition-colors duration-200 ease-in-out p-0.5 items-center"
            >
              <span
                :class="tokenForm.unlimited ? 'translate-x-5 bg-white' : 'translate-x-0 bg-slate-400'"
                class="pointer-events-none inline-block h-4 w-4 transform rounded-full shadow transition duration-200 ease-in-out"
              />
            </button>
          </div>

          <!-- Rate Limits (when not unlimited) -->
          <div v-if="!tokenForm.unlimited" class="p-3.5 bg-slate-950/70 border border-slate-800 rounded-xl space-y-3">
            <span class="text-xs font-semibold text-indigo-400 block">Rate Limit Quotas <span class="text-slate-500 font-normal">(0 = unlimited)</span></span>
            <div class="grid grid-cols-3 gap-2.5">
              <div>
                <label class="block text-[11px] text-slate-400 mb-1">Per Hour:</label>
                <input v-model.number="tokenForm.rate_limit_hourly" type="number" min="0" placeholder="0"
                  class="w-full px-2.5 py-2 bg-slate-900 border border-slate-700 rounded-lg text-white font-mono text-xs"/>
              </div>
              <div>
                <label class="block text-[11px] text-slate-400 mb-1">Per Day:</label>
                <input v-model.number="tokenForm.rate_limit_daily" type="number" min="0" placeholder="0"
                  class="w-full px-2.5 py-2 bg-slate-900 border border-slate-700 rounded-lg text-white font-mono text-xs"/>
              </div>
              <div>
                <label class="block text-[11px] text-slate-400 mb-1">Per Week:</label>
                <input v-model.number="tokenForm.rate_limit_weekly" type="number" min="0" placeholder="0"
                  class="w-full px-2.5 py-2 bg-slate-900 border border-slate-700 rounded-lg text-white font-mono text-xs"/>
              </div>
            </div>
          </div>

          <!-- Allowed Datasets -->
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Allowed Datasets:</label>
            <label class="flex items-center space-x-2 text-xs text-slate-300 cursor-pointer mb-2">
              <input type="checkbox" v-model="allDatasetsAllowed" class="cursor-pointer"/>
              <span>Allow all datasets</span>
            </label>
            <div v-if="!allDatasetsAllowed" class="grid grid-cols-2 gap-2 p-2 bg-slate-950 border border-slate-800 rounded-xl max-h-36 overflow-y-auto">
              <label v-for="ds in datasetStore.datasets" :key="ds.dataset_id"
                class="flex items-center space-x-2 text-xs text-slate-300 p-1.5 rounded hover:bg-slate-900 cursor-pointer">
                <input type="checkbox" :value="ds.dataset_id" v-model="tokenForm.allowed_datasets" class="cursor-pointer"/>
                <span class="truncate">{{ ds.display_name }}</span>
              </label>
            </div>
          </div>

          <!-- Expiry Date -->
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Expiry Date (Optional):</label>
            <input v-model="tokenForm.expires_at" type="datetime-local"
              class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-xs"/>
          </div>
        </div>

        <div class="shrink-0 p-4 border-t border-slate-800 flex justify-end space-x-3">
          <button type="button" @click="showCreateModal = false" class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-medium">Cancel</button>
          <button type="button" @click="submitCreateToken" :disabled="tokenStore.isCreating || !tokenForm.name.trim()"
            class="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold rounded-xl shadow-lg shadow-indigo-600/25 disabled:opacity-50">
            {{ tokenStore.isCreating ? 'Creating...' : 'Generate Token' }}
          </button>
        </div>
      </div>
    </div>
  </teleport>

  <!-- ================= EDIT TOKEN MODAL (READ-ONLY KEY + REVOKE BUTTON) ================= -->
  <teleport to="body">
    <div v-if="showEditModal && editingToken" class="fixed inset-0 z-[9999] flex items-center justify-center bg-black/80 backdrop-blur-xl p-4">
      <div class="bg-slate-900 border border-slate-700/80 rounded-2xl max-w-lg w-full shadow-2xl flex flex-col max-h-[90vh] overflow-hidden">
        <div class="shrink-0 p-5 border-b border-slate-800 flex items-center justify-between">
          <div class="flex items-center space-x-3">
            <div class="p-2 bg-amber-500/10 text-amber-400 rounded-xl">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
            </div>
            <div>
              <h2 class="text-base font-bold text-white">Edit API Token</h2>
              <p class="text-xs text-slate-400 font-mono truncate max-w-xs">{{ editingToken.token_uuid }}</p>
            </div>
          </div>
          <button @click="showEditModal = false" class="text-slate-400 hover:text-white p-1 rounded-lg"><svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg></button>
        </div>

        <div class="flex-1 overflow-y-auto p-5 space-y-4">
          <!-- Alert Feedback Banner -->
          <div v-if="editSuccessMessage" class="p-3 bg-emerald-500/15 border border-emerald-500/30 rounded-xl text-xs text-emerald-300 flex items-center space-x-2">
            <svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/></svg>
            <span>{{ editSuccessMessage }}</span>
          </div>

          <div v-if="editError" class="p-3 bg-rose-500/15 border border-rose-500/30 rounded-xl text-xs text-rose-300">
            {{ editError }}
          </div>

          <!-- Token Name -->
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Token Name:</label>
            <input v-model="editForm.name" type="text" required class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-xs"/>
          </div>

          <!-- Token UUID (Read Only) -->
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Token UUID (URL Path):</label>
            <div class="flex items-center space-x-2 bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5">
              <span class="flex-1 text-indigo-300 font-mono text-xs truncate">{{ editingToken.token_uuid }}</span>
              <button @click="copyText(editingToken.token_uuid)" class="text-slate-500 hover:text-indigo-400 shrink-0">
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg>
              </button>
            </div>
          </div>

          <!-- API Key: Read-Only with Revoke Button -->
          <div>
            <div class="flex items-center justify-between mb-1.5">
              <label class="block text-xs font-semibold text-slate-300">Secret API Key (Hashed):</label>
              <span class="text-[10px] text-slate-500 font-mono">Never displayed — Revoke Key issues a fresh one</span>
            </div>

            <div class="flex items-center space-x-2">
              <div class="flex-1 flex items-center bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 gap-2">
                <input
                  type="password"
                  readonly
                  value="••••••••••••••••••••  (stored as hash)"
                  class="flex-1 bg-transparent text-emerald-400 font-mono text-xs focus:outline-none cursor-default"
                />
                <button
                  type="button"
                  @click="copyText(editingToken.api_key_prefix)"
                  class="p-1 text-slate-500 hover:text-emerald-400 rounded transition-colors"
                  title="Copy key prefix"
                >
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg>
                </button>
              </div>

              <!-- Revoke Button -->
              <button
                type="button"
                @click="handleRevokeKeyInModal"
                :disabled="isRevoking"
                class="px-3 py-2.5 bg-rose-600/20 hover:bg-rose-600/30 text-rose-300 border border-rose-500/40 rounded-xl text-xs font-semibold flex items-center space-x-1.5 transition-colors shrink-0 disabled:opacity-50"
                title="Revoke old key and generate a fresh key immediately"
              >
                <span v-if="isRevoking" class="animate-spin w-3 h-3 border-2 border-rose-300 border-t-transparent rounded-full"></span>
                <span>{{ isRevoking ? 'Revoking...' : 'Revoke Key' }}</span>
              </button>
            </div>
            <p class="text-[10px] text-slate-500 mt-1">
              Revoking will invalidate the current secret key immediately and issue a new one.
            </p>
          </div>

          <!-- Unlimited Toggle (Mathematically Aligned Switch) -->
          <div class="p-3.5 bg-slate-950/70 border border-slate-800 rounded-xl flex items-center justify-between">
            <div>
              <span class="text-xs font-semibold text-white block">Unlimited Rate (No Quotas)</span>
              <span class="text-[11px] text-slate-400">Sets hourly, daily, and weekly limits to 0</span>
            </div>
            <button
              type="button"
              @click="editForm.unlimited = !editForm.unlimited"
              :class="editForm.unlimited ? 'bg-purple-600 border-purple-500' : 'bg-slate-800 border-slate-700'"
              class="relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 transition-colors duration-200 ease-in-out p-0.5 items-center"
            >
              <span
                :class="editForm.unlimited ? 'translate-x-5 bg-white' : 'translate-x-0 bg-slate-400'"
                class="pointer-events-none inline-block h-4 w-4 transform rounded-full shadow transition duration-200 ease-in-out"
              />
            </button>
          </div>

          <!-- Rate Limits (when not unlimited) -->
          <div v-if="!editForm.unlimited" class="p-3.5 bg-slate-950/70 border border-slate-800 rounded-xl space-y-3">
            <span class="text-xs font-semibold text-indigo-400 block">Rate Limits:</span>
            <div class="grid grid-cols-3 gap-2.5">
              <div>
                <label class="block text-[11px] text-slate-400 mb-1">Per Hour:</label>
                <input v-model.number="editForm.rate_limit_hourly" type="number" min="0"
                  class="w-full px-2.5 py-2 bg-slate-900 border border-slate-700 rounded-lg text-white font-mono text-xs"/>
              </div>
              <div>
                <label class="block text-[11px] text-slate-400 mb-1">Per Day:</label>
                <input v-model.number="editForm.rate_limit_daily" type="number" min="0"
                  class="w-full px-2.5 py-2 bg-slate-900 border border-slate-700 rounded-lg text-white font-mono text-xs"/>
              </div>
              <div>
                <label class="block text-[11px] text-slate-400 mb-1">Per Week:</label>
                <input v-model.number="editForm.rate_limit_weekly" type="number" min="0"
                  class="w-full px-2.5 py-2 bg-slate-900 border border-slate-700 rounded-lg text-white font-mono text-xs"/>
              </div>
            </div>
          </div>

          <!-- Allowed Datasets -->
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Allowed Datasets:</label>
            <label class="flex items-center space-x-2 text-xs text-slate-300 cursor-pointer mb-2">
              <input type="checkbox" v-model="editAllDatasetsAllowed" class="cursor-pointer"/>
              <span>Allow all datasets</span>
            </label>
            <div v-if="!editAllDatasetsAllowed" class="grid grid-cols-2 gap-2 p-2 bg-slate-950 border border-slate-800 rounded-xl max-h-32 overflow-y-auto">
              <label v-for="ds in datasetStore.datasets" :key="ds.dataset_id"
                class="flex items-center space-x-2 text-xs text-slate-300 p-1.5 rounded hover:bg-slate-900 cursor-pointer">
                <input type="checkbox" :value="ds.dataset_id" v-model="editForm.allowed_datasets" class="cursor-pointer"/>
                <span class="truncate">{{ ds.display_name }}</span>
              </label>
            </div>
          </div>

          <!-- Active Toggle (Mathematically Aligned Switch) -->
          <div class="p-3.5 bg-slate-950/70 border border-slate-800 rounded-xl flex items-center justify-between">
            <span class="text-xs font-semibold text-slate-300">Token Active Status</span>
            <button
              type="button"
              @click="editForm.is_active = !editForm.is_active"
              :class="editForm.is_active ? 'bg-emerald-600 border-emerald-500' : 'bg-slate-800 border-slate-700'"
              class="relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 transition-colors duration-200 ease-in-out p-0.5 items-center"
            >
              <span
                :class="editForm.is_active ? 'translate-x-5 bg-white' : 'translate-x-0 bg-slate-400'"
                class="pointer-events-none inline-block h-4 w-4 transform rounded-full shadow transition duration-200 ease-in-out"
              />
            </button>
          </div>

          <!-- Expiry -->
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Expiry Date (Optional):</label>
            <input v-model="editForm.expires_at" type="datetime-local"
              class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-xs"/>
          </div>
        </div>

        <div class="shrink-0 p-4 border-t border-slate-800 flex justify-end space-x-3">
          <button @click="showEditModal = false" class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-medium">Cancel</button>
          <button @click="submitEditToken" :disabled="tokenStore.isUpdating"
            class="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold rounded-xl shadow-lg shadow-indigo-600/25 disabled:opacity-50">
            {{ tokenStore.isUpdating ? 'Saving...' : 'Save Changes' }}
          </button>
        </div>
      </div>
    </div>
  </teleport>

    <!-- ================= DETAIL & ANALYTICS MODAL ================= -->
    <teleport to="body">
      <div v-if="showDetailModal && detailData" class="fixed inset-0 z-[9999] flex items-center justify-center bg-black/80 backdrop-blur-xl p-4">
        <div class="bg-slate-900 border border-slate-700/80 rounded-2xl w-full max-w-3xl shadow-2xl flex flex-col max-h-[92vh] overflow-hidden">
        <div class="shrink-0 p-5 border-b border-slate-800 flex items-center justify-between">
          <div class="flex items-center space-x-3">
            <div class="p-2 bg-indigo-500/10 text-indigo-400 rounded-xl">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/></svg>
            </div>
            <div>
              <h2 class="text-base font-bold text-white">{{ detailData.token.name }}</h2>
              <p class="text-[11px] text-slate-400 font-mono truncate max-w-xs">{{ detailData.token.token_uuid }}</p>
            </div>
          </div>
          <div class="flex items-center space-x-2">
            <!-- Documentation Link -->
            <router-link
              :to="`/token/${detailData.token.token_uuid}/usage`"
              class="px-2.5 py-1.5 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 border border-emerald-500/30 rounded-lg text-xs font-medium flex items-center space-x-1 transition-colors"
            >
              <span>Usage Docs</span>
            </router-link>

            <!-- Public Client View Link -->
            <a :href="`/token/${detailData.token.token_uuid}/detail`" target="_blank"
              class="px-2.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-sky-400 border border-slate-700 rounded-lg text-xs font-medium flex items-center space-x-1 transition-colors">
              <span>Client View</span>
            </a>
            <button @click="showDetailModal = false" class="text-slate-400 hover:text-white p-1 rounded-lg"><svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg></button>
          </div>
        </div>

        <div class="flex-1 overflow-y-auto p-5 space-y-5">
          <!-- Metric 4-Box Grid -->
          <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div class="bg-slate-950/60 border border-slate-800 rounded-xl p-3 text-center">
              <div class="text-[11px] text-slate-500 mb-1">Total Requests</div>
              <div class="text-lg font-bold font-mono text-white">{{ formatNumber(detailData.token.total_requests) }}</div>
            </div>
            <div class="bg-slate-950/60 border border-slate-800 rounded-xl p-3 text-center">
              <div class="text-[11px] text-slate-500 mb-1">Avg Latency</div>
              <div class="text-lg font-bold font-mono text-emerald-400">{{ detailData.avg_latency_ms }}ms</div>
            </div>
            <div class="bg-slate-950/60 border border-slate-800 rounded-xl p-3 text-center">
              <div class="text-[11px] text-slate-500 mb-1">24h Searches</div>
              <div class="text-lg font-bold font-mono text-indigo-400">{{ detailData.recent_searches.length }}</div>
            </div>
            <div class="bg-slate-950/60 border border-slate-800 rounded-xl p-3 text-center">
              <div class="text-[11px] text-slate-500 mb-1">Success Rate</div>
              <div class="text-lg font-bold font-mono text-purple-400">{{ computeSuccessRate(detailData.status_distribution) }}%</div>
            </div>
          </div>

          <!-- 24h Traffic Bar Chart -->
          <div class="bg-slate-950/60 border border-slate-800 rounded-xl p-4">
            <div class="text-xs font-semibold text-slate-300 mb-3">24-Hour Traffic Activity</div>
            <div v-if="detailData.hourly_traffic.length" class="flex items-end space-x-1 h-16 overflow-hidden">
              <template v-for="(pt, i) in detailData.hourly_traffic" :key="i">
                <div class="flex flex-col items-center flex-1 min-w-0 h-full justify-end">
                  <div
                    :style="{ height: maxHourlyCount ? `${Math.max(4, (pt.queries / maxHourlyCount) * 52)}px` : '4px' }"
                    :class="pt.queries > 0 ? 'bg-indigo-500' : 'bg-slate-800'"
                    class="w-full rounded-t-sm transition-all"
                    :title="`${pt.hour}: ${pt.queries} queries`"
                  ></div>
                </div>
              </template>
            </div>
            <div class="flex justify-between text-[10px] text-slate-600 mt-1">
              <span>24h ago</span>
              <span>now</span>
            </div>
          </div>

          <!-- Rate Limit Status -->
          <div v-if="!detailData.token.is_unlimited" class="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div v-for="period in ['hourly', 'daily', 'weekly']" :key="period" class="bg-slate-950/60 border border-slate-800 rounded-xl p-3">
              <div class="flex justify-between text-[11px] mb-2">
                <span class="text-slate-400 capitalize">{{ period }}</span>
                <span class="font-mono text-slate-300">
                  {{ detailData.token[`current_${period}_usage`] }} / {{ detailData.token[`rate_limit_${period}`] || '∞' }}
                </span>
              </div>
              <div v-if="detailData.token[`rate_limit_${period}`]" class="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                <div class="h-full rounded-full bg-indigo-500"
                  :style="{ width: usagePct(detailData.token[`current_${period}_usage`], detailData.token[`rate_limit_${period}`]) }"></div>
              </div>
            </div>
          </div>

          <!-- Last 100 Search Queries (Redis / DB cached) -->
          <div>
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-semibold text-slate-300">Recent Search Logs (Max 100 · 24h retention)</span>
              <span class="text-[11px] text-slate-500">{{ detailData.recent_searches.length }} records</span>
            </div>
            <div v-if="detailData.recent_searches.length === 0" class="text-center py-6 text-slate-500 text-xs bg-slate-950/40 border border-slate-800 rounded-xl">
              No search queries logged in the last 24 hours.
            </div>
            <div v-else class="bg-slate-950 border border-slate-800 rounded-xl overflow-hidden max-h-60 overflow-y-auto">
              <table class="w-full text-left text-[11px]">
                <thead class="bg-slate-900 text-slate-400 sticky top-0 border-b border-slate-800">
                  <tr>
                    <th class="py-2 px-3">Time</th>
                    <th class="py-2 px-3">Query</th>
                    <th class="py-2 px-3">Dataset</th>
                    <th class="py-2 px-3">Field</th>
                    <th class="py-2 px-3">Latency</th>
                    <th class="py-2 px-3">Status</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-800/60 font-mono">
                  <tr v-for="(log, i) in detailData.recent_searches" :key="i" class="hover:bg-slate-800/40">
                    <td @click="copyText(log.timestamp, 'Timestamp')" class="py-1.5 px-3 text-slate-500 whitespace-nowrap cursor-pointer hover:text-white hover:bg-indigo-500/15 transition-colors select-none" title="Click to copy timestamp">{{ formatLogTime(log.timestamp) }}</td>
                    <td @click="copyText(log.query, 'Query')" class="py-1.5 px-3 text-white max-w-[120px] truncate cursor-pointer hover:text-indigo-300 hover:bg-indigo-500/15 transition-colors select-none" :title="`Click to copy: ${log.query}`">{{ log.query }}</td>
                    <td @click="copyText(log.dataset_id, 'Dataset ID')" class="py-1.5 px-3 text-indigo-300 truncate max-w-[80px] cursor-pointer hover:underline hover:bg-indigo-500/15 transition-colors select-none" :title="`Click to copy: ${log.dataset_id}`">{{ log.dataset_id }}</td>
                    <td @click="copyText(log.field, 'Field')" class="py-1.5 px-3 text-slate-400 cursor-pointer hover:text-white hover:bg-indigo-500/15 transition-colors select-none" title="Click to copy field">{{ log.field }}</td>
                    <td @click="copyText(parseFloat(log.latency_ms || 0).toFixed(1) + 'ms', 'Latency')" class="py-1.5 px-3 text-emerald-400 cursor-pointer hover:text-emerald-300 hover:bg-indigo-500/15 transition-colors select-none" title="Click to copy latency">{{ parseFloat(log.latency_ms || 0).toFixed(1) }}ms</td>
                    <td @click="copyText(String(log.status_code), 'Status Code')" class="py-1.5 px-3 cursor-pointer hover:bg-indigo-500/15 transition-colors select-none" title="Click to copy status">
                      <span :class="log.status_code === 200 ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'">{{ log.status_code }}</span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Shareable Links -->
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div class="p-3 bg-slate-950 border border-slate-800 rounded-xl space-y-1">
              <span class="text-[10px] text-slate-500 block">Shareable Client Detail URL:</span>
              <div class="flex items-center space-x-1.5">
                <span class="text-sky-400 font-mono text-[11px] truncate flex-1">{{ clientDetailUrl }}</span>
                <button @click="copyText(clientDetailUrl)" class="px-2 py-0.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded text-[10px]">Copy</button>
              </div>
            </div>
            <div class="p-3 bg-slate-950 border border-slate-800 rounded-xl space-y-1">
              <span class="text-[10px] text-slate-500 block">Documentation / Usage URL:</span>
              <div class="flex items-center space-x-1.5">
                <span class="text-emerald-400 font-mono text-[11px] truncate flex-1">{{ clientUsageUrl }}</span>
                <button @click="copyText(clientUsageUrl)" class="px-2 py-0.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded text-[10px]">Copy</button>
              </div>
            </div>
          </div>
        </div>

        <div class="shrink-0 p-4 border-t border-slate-800 flex justify-end">
          <button @click="showDetailModal = false" class="px-5 py-2.5 bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold rounded-xl">Close</button>
        </div>
      </div>
    </div>
  </teleport>

  <!-- ================= TOKEN CREATED POPUP ================= -->
  <teleport to="body">
    <div v-if="tokenStore.newlyCreatedToken" class="fixed inset-0 z-[9999] flex items-center justify-center bg-black/80 backdrop-blur-xl p-4">
      <div class="bg-slate-900 border border-emerald-500/40 rounded-2xl max-w-xl w-full p-6 shadow-2xl">
      <div class="flex items-center space-x-3 mb-4">
        <div class="p-2.5 bg-emerald-500/20 text-emerald-400 rounded-xl">
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>
        </div>
        <div>
          <h2 class="text-base font-bold text-white">Token Successfully Created!</h2>
          <p class="text-xs text-amber-400 font-medium mt-0.5">Copy and save your secret API key below.</p>
        </div>
      </div>
      <div class="space-y-3">
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">Secret API Key:</label>
          <div class="flex items-center bg-slate-950 border border-slate-700 rounded-xl p-2.5 gap-2">
            <span class="flex-1 text-emerald-400 font-mono text-xs truncate">{{ tokenStore.newlyCreatedToken.api_key }}</span>
            <button @click="copyText(tokenStore.newlyCreatedToken.api_key)" class="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium rounded-lg shrink-0">Copy</button>
          </div>
        </div>
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">Token UUID (in URL):</label>
          <div class="flex items-center bg-slate-950 border border-slate-700 rounded-xl p-2.5 gap-2">
            <span class="flex-1 text-indigo-300 font-mono text-xs truncate">{{ tokenStore.newlyCreatedToken.token_uuid }}</span>
            <button @click="copyText(tokenStore.newlyCreatedToken.token_uuid, 'Token UUID')" class="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-medium rounded-lg shrink-0">Copy</button>
          </div>
        </div>
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">API Integration Manual URL (Share with Client):</label>
          <div class="flex items-center bg-slate-950 border border-slate-700 rounded-xl p-2.5 gap-2">
            <span class="flex-1 text-emerald-300 font-mono text-xs truncate">{{ createdUsageUrl }}</span>
            <button @click="copyText(createdUsageUrl, 'Documentation URL')" class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium rounded-lg shrink-0">Copy</button>
          </div>
        </div>
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">Live Telemetry & Quota URL (Share with Client):</label>
          <div class="flex items-center bg-slate-950 border border-slate-700 rounded-xl p-2.5 gap-2">
            <span class="flex-1 text-sky-300 font-mono text-xs truncate">{{ createdDetailUrl }}</span>
            <button @click="copyText(createdDetailUrl, 'Telemetry URL')" class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium rounded-lg shrink-0">Copy</button>
          </div>
        </div>
        <div class="pt-3 border-t border-slate-800 flex justify-end">
          <button @click="tokenStore.newlyCreatedToken = null" class="px-5 py-2.5 bg-slate-800 hover:bg-slate-700 text-white text-xs font-semibold rounded-xl">Done</button>
        </div>
      </div>
    </div>
  </div>
</teleport>

    <!-- ================= FLOATING THREE-DOTS MENU (TELEPORT TO BODY - NEVER OVERFLOWS) ================= -->
    <teleport to="body">
      <div
        v-if="activeMenuToken"
        @click.stop
        :style="{ top: `${menuPosition.top}px`, left: `${menuPosition.left}px` }"
        class="fixed w-60 bg-slate-900/95 border border-slate-700/90 rounded-2xl shadow-2xl py-1.5 z-[9999] font-sans divide-y divide-slate-800/80 text-xs backdrop-blur-xl animate-in fade-in zoom-in-95 duration-100 select-none"
      >
        <!-- Navigate to Public Views -->
        <div class="py-1">
          <router-link
            :to="`/token/${activeMenuToken.token_uuid}/usage`"
            @click="closeActionMenu"
            class="w-full text-left px-3.5 py-2 hover:bg-indigo-600/15 text-slate-200 hover:text-emerald-300 flex items-center space-x-2.5 transition-colors"
          >
            <svg class="w-3.5 h-3.5 text-emerald-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"/>
            </svg>
            <span class="truncate">Open Docs/Usage Page</span>
          </router-link>

          <a
            :href="`/token/${activeMenuToken.token_uuid}/detail`"
            target="_blank"
            @click="closeActionMenu"
            class="w-full text-left px-3.5 py-2 hover:bg-indigo-600/15 text-slate-200 hover:text-sky-300 flex items-center space-x-2.5 transition-colors"
          >
            <svg class="w-3.5 h-3.5 text-sky-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"/>
            </svg>
            <span class="truncate">Open Telemetry Page</span>
          </a>

          <button
            @click="openDetailModal(activeMenuToken); closeActionMenu()"
            class="w-full text-left px-3.5 py-2 hover:bg-indigo-600/15 text-slate-200 hover:text-purple-300 flex items-center space-x-2.5 transition-colors"
          >
            <svg class="w-3.5 h-3.5 text-purple-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/>
            </svg>
            <span class="truncate">View Telemetry & Logs Modal</span>
          </button>
        </div>

        <!-- Copy Public URLs -->
        <div class="py-1">
          <button
            @click="copyTokenUrl(activeMenuToken.token_uuid, 'usage')"
            class="w-full text-left px-3.5 py-2 hover:bg-indigo-600/15 text-slate-200 hover:text-emerald-300 flex items-center space-x-2.5 transition-colors"
          >
            <svg class="w-3.5 h-3.5 text-emerald-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
            </svg>
            <span class="truncate">Copy Docs/Usage Link</span>
          </button>

          <button
            @click="copyTokenUrl(activeMenuToken.token_uuid, 'detail')"
            class="w-full text-left px-3.5 py-2 hover:bg-indigo-600/15 text-slate-200 hover:text-sky-300 flex items-center space-x-2.5 transition-colors"
          >
            <svg class="w-3.5 h-3.5 text-sky-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"/>
            </svg>
            <span class="truncate">Copy Telemetry/Detail Link</span>
          </button>
        </div>

        <!-- Copy Credentials -->
        <div class="py-1 font-mono text-[11px]">
          <button
            @click="copyText(activeMenuToken.token_uuid, 'Token UUID'); closeActionMenu()"
            class="w-full text-left px-3.5 py-2 hover:bg-indigo-600/15 text-slate-300 hover:text-indigo-300 flex items-center space-x-2.5 transition-colors"
          >
            <svg class="w-3.5 h-3.5 text-indigo-400 shrink-0 font-sans" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"/>
            </svg>
            <span class="truncate font-sans">Copy Token UUID</span>
          </button>

          <button
            v-if="activeMenuToken.api_key"
            @click="copyText(activeMenuToken.api_key_prefix, 'API Key Prefix'); closeActionMenu()"
            class="w-full text-left px-3.5 py-2 hover:bg-indigo-600/15 text-slate-300 hover:text-emerald-300 flex items-center space-x-2.5 transition-colors"
          >
            <svg class="w-3.5 h-3.5 text-emerald-400 shrink-0 font-sans" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z"/>
            </svg>
            <span class="truncate font-sans">Copy API Key</span>
          </button>
        </div>
      </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { useTokenStore } from '../stores/tokens'
import { useDatasetStore } from '../stores/datasets'
import { useToast } from '../composables/useToast'
import { useConfirm } from '../composables/useConfirm'

const route = useRoute()
const tokenStore = useTokenStore()
const datasetStore = useDatasetStore()
const { success, error: toastError } = useToast()
const { ask } = useConfirm()

const activeBasePath = computed(() => route.params.basePath || localStorage.getItem('xrecon_base_path') || 'dash_xrecon')

// Search & Filter state
const searchQuery = ref('')
const statusFilter = ref('all') // all | active | inactive
const typeFilter = ref('all') // all | unlimited | limited
const viewMode = ref('compact') // compact | cards

// Selection & Bulk state
const selectedIds = ref([])
const isBulkProcessing = ref(false)

// Action Dropdown Menu state (teleported to body to eliminate table overflow)
const activeMenuToken = ref(null)
const menuPosition = ref({ top: 0, left: 0 })

const toggleActionMenu = (token, event) => {
  if (activeMenuToken.value?.id === token.id) {
    closeActionMenu()
    return
  }

  const rect = event.currentTarget.getBoundingClientRect()
  const dropdownWidth = 240
  const dropdownHeight = 240

  let left = rect.right - dropdownWidth
  if (left < 10) left = 10
  if (left + dropdownWidth > window.innerWidth - 10) {
    left = window.innerWidth - dropdownWidth - 10
  }

  let top = rect.bottom + 6
  if (top + dropdownHeight > window.innerHeight - 10) {
    top = Math.max(10, rect.top - dropdownHeight - 6)
  }

  menuPosition.value = { top, left }
  activeMenuToken.value = token
}

const closeActionMenu = () => {
  activeMenuToken.value = null
}

const copyTokenUrl = (tokenUuid, type) => {
  const url = type === 'usage'
    ? `${window.location.origin}/token/${tokenUuid}/usage`
    : `${window.location.origin}/token/${tokenUuid}/detail`
  copyText(url, type === 'usage' ? 'Docs/Usage URL' : 'Telemetry/Detail URL')
  closeActionMenu()
}

// Pagination state
const currentPage = ref(1)
const pageSize = ref(10)

// Password show toggle per token
const showKeys = ref({})

// Create Modal state
const showCreateModal = ref(false)
const allDatasetsAllowed = ref(true)
const tokenForm = ref({
  name: '',
  rate_limit_hourly: 100,
  rate_limit_daily: 1000,
  rate_limit_weekly: 5000,
  allowed_datasets: [],
  unlimited: false,
  expires_at: ''
})

// Edit Modal state
const showEditModal = ref(false)
const editingToken = ref(null)
const editError = ref('')
const editSuccessMessage = ref('')
const showEditKey = ref(false)
const isRevoking = ref(false)
const editAllDatasetsAllowed = ref(true)
const editForm = ref({
  name: '',
  rate_limit_hourly: 0,
  rate_limit_daily: 0,
  rate_limit_weekly: 0,
  unlimited: false,
  is_active: true,
  allowed_datasets: [],
  expires_at: ''
})

// Detail Modal state
const showDetailModal = ref(false)
const detailData = ref(null)
const detailLoading = ref(false)

onMounted(async () => {
  window.addEventListener('click', closeActionMenu)
  window.addEventListener('scroll', closeActionMenu, true)
  window.addEventListener('resize', closeActionMenu)
  await loadTokens()
  await datasetStore.fetchDatasets()
})

onUnmounted(() => {
  window.removeEventListener('click', closeActionMenu)
  window.removeEventListener('scroll', closeActionMenu, true)
  window.removeEventListener('resize', closeActionMenu)
})

const loadTokens = async () => {
  await tokenStore.fetchTokens()
}

// Filtered tokens computed
const filteredTokens = computed(() => {
  let list = tokenStore.tokens || []

  // Search filter
  const q = searchQuery.value.trim().toLowerCase()
  if (q) {
    list = list.filter((t) =>
      t.name.toLowerCase().includes(q) ||
      t.token_uuid.toLowerCase().includes(q) ||
      (t.api_key_prefix && t.api_key_prefix.toLowerCase().includes(q))
    )
  }

  // Status filter
  if (statusFilter.value === 'active') {
    list = list.filter((t) => t.is_active)
  } else if (statusFilter.value === 'inactive') {
    list = list.filter((t) => !t.is_active)
  }

  // Type filter
  if (typeFilter.value === 'unlimited') {
    list = list.filter((t) => t.is_unlimited)
  } else if (typeFilter.value === 'limited') {
    list = list.filter((t) => !t.is_unlimited)
  }

  return list
})

// Reset current page when filters change
watch([searchQuery, statusFilter, typeFilter, pageSize], () => {
  currentPage.value = 1
  selectedIds.value = []
})

// Pagination computed
const totalPages = computed(() => {
  const count = filteredTokens.value.length
  return count > 0 ? Math.ceil(count / pageSize.value) : 1
})

const paginatedTokens = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredTokens.value.slice(start, start + pageSize.value)
})

const paginationRange = computed(() => {
  const total = filteredTokens.value.length
  if (total === 0) return { start: 0, end: 0 }
  const start = (currentPage.value - 1) * pageSize.value + 1
  const end = Math.min(start + pageSize.value - 1, total)
  return { start, end }
})

// Selection computed (for page select all)
const isAllSelected = computed(() => {
  const pageIds = paginatedTokens.value.map((t) => t.id)
  return pageIds.length > 0 && pageIds.every((id) => selectedIds.value.includes(id))
})

const isIndeterminate = computed(() => {
  const pageIds = paginatedTokens.value.map((t) => t.id)
  const selectedOnPage = pageIds.filter((id) => selectedIds.value.includes(id))
  return selectedOnPage.length > 0 && selectedOnPage.length < pageIds.length
})

const toggleSelectAll = () => {
  const pageIds = paginatedTokens.value.map((t) => t.id)
  if (isAllSelected.value) {
    selectedIds.value = selectedIds.value.filter((id) => !pageIds.includes(id))
  } else {
    const combined = new Set([...selectedIds.value, ...pageIds])
    selectedIds.value = Array.from(combined)
  }
}

const resetFilters = () => {
  searchQuery.value = ''
  statusFilter.value = 'all'
  typeFilter.value = 'all'
  currentPage.value = 1
}

// Bulk Actions
const handleBulkAction = async (action) => {
  if (selectedIds.value.length === 0) return

  if (action === 'delete') {
    const confirmed = await ask({
      title: 'Bulk Delete Tokens',
      message: `Are you sure you want to permanently delete ${selectedIds.value.length} selected tokens? This action cannot be undone.`,
      confirmText: 'Delete Selected',
      type: 'danger',
    })
    if (!confirmed) return
  }

  isBulkProcessing.value = true
  const res = await tokenStore.bulkAction(action, selectedIds.value)
  isBulkProcessing.value = false

  if (res.success) {
    const count = selectedIds.value.length
    selectedIds.value = []
    success(`Bulk ${action} completed on ${count} tokens!`)
  } else {
    toastError(res.error || `Bulk ${action} failed`)
  }
}

// Key display toggle
const toggleShowKey = (tokenId) => {
  showKeys.value[tokenId] = !showKeys.value[tokenId]
}

// Create handlers
const openCreateModal = () => {
  showCreateModal.value = true
  allDatasetsAllowed.value = true
  tokenForm.value = {
    name: '',
    rate_limit_hourly: 100,
    rate_limit_daily: 1000,
    rate_limit_weekly: 5000,
    allowed_datasets: [],
    unlimited: false,
    expires_at: ''
  }
}

const submitCreateToken = async () => {
  if (!tokenForm.value.name.trim()) return
  const payload = {
    name: tokenForm.value.name.trim(),
    rate_limit_hourly: tokenForm.value.unlimited ? 0 : (tokenForm.value.rate_limit_hourly || 0),
    rate_limit_daily: tokenForm.value.unlimited ? 0 : (tokenForm.value.rate_limit_daily || 0),
    rate_limit_weekly: tokenForm.value.unlimited ? 0 : (tokenForm.value.rate_limit_weekly || 0),
    unlimited_rate_limits: tokenForm.value.unlimited,
    allowed_datasets: allDatasetsAllowed.value ? null : tokenForm.value.allowed_datasets,
    expires_at: tokenForm.value.expires_at || null,
  }
  const res = await tokenStore.createToken(payload)
  if (res.success) showCreateModal.value = false
}

// Edit handlers
const openEditModal = (token) => {
  editingToken.value = token
  editError.value = ''
  editSuccessMessage.value = ''
  showEditKey.value = false
  editAllDatasetsAllowed.value = !token.allowed_datasets?.length
  editForm.value = {
    name: token.name,
    rate_limit_hourly: token.rate_limit_hourly || 0,
    rate_limit_daily: token.rate_limit_daily || 0,
    rate_limit_weekly: token.rate_limit_weekly || 0,
    unlimited: token.is_unlimited || false,
    is_active: token.is_active,
    allowed_datasets: token.allowed_datasets ? [...token.allowed_datasets] : [],
    expires_at: token.expires_at ? token.expires_at.substring(0, 16) : '',
  }
  showEditModal.value = true
}

const handleRevokeKeyInModal = async () => {
  const confirmed = await ask({
    title: 'Revoke & Regenerate API Key',
    message: 'Are you sure you want to revoke this API key? Any applications or services using the old key will stop working immediately.',
    confirmText: 'Revoke Key',
    type: 'warning',
  })
  if (!confirmed) return

  isRevoking.value = true
  editError.value = ''
  editSuccessMessage.value = ''

  const res = await tokenStore.revokeKey(editingToken.value.id)
  isRevoking.value = false

  if (res.success) {
    editingToken.value.api_key = res.data.api_key
    editingToken.value.api_key_prefix = res.data.api_key_prefix
    showEditKey.value = true
    editSuccessMessage.value = 'API key has been revoked and freshly regenerated!'
  } else {
    editError.value = res.error || 'Failed to revoke API key.'
  }
}

const submitEditToken = async () => {
  if (!editForm.value.name.trim()) {
    editError.value = 'Token name is required'
    return
  }
  editError.value = ''
  const payload = {
    name: editForm.value.name.trim(),
    is_active: editForm.value.is_active,
    unlimited_rate_limits: editForm.value.unlimited,
    rate_limit_hourly: editForm.value.unlimited ? 0 : (editForm.value.rate_limit_hourly || 0),
    rate_limit_daily: editForm.value.unlimited ? 0 : (editForm.value.rate_limit_daily || 0),
    rate_limit_weekly: editForm.value.unlimited ? 0 : (editForm.value.rate_limit_weekly || 0),
    allowed_datasets: editAllDatasetsAllowed.value ? null : editForm.value.allowed_datasets,
    expires_at: editForm.value.expires_at || null,
  }

  const res = await tokenStore.updateToken(editingToken.value.id, payload)
  if (res.success) {
    showEditModal.value = false
  } else {
    editError.value = res.error || 'Failed to save changes'
  }
}

// Detail handlers
const openDetailModal = async (token) => {
  showDetailModal.value = true
  detailData.value = null
  detailLoading.value = true
  const res = await tokenStore.fetchTokenDetail(token.id)
  detailLoading.value = false
  if (res.success) detailData.value = res.data
}

const maxHourlyCount = computed(() => {
  if (!detailData.value?.hourly_traffic) return 1
  return Math.max(1, ...detailData.value.hourly_traffic.map((p) => p.queries))
})

const clientDetailUrl = computed(() => {
  if (!detailData.value?.token?.token_uuid) return ''
  return `${window.location.origin}/token/${detailData.value.token.token_uuid}/detail`
})

const clientUsageUrl = computed(() => {
  if (!detailData.value?.token?.token_uuid) return ''
  return `${window.location.origin}/token/${detailData.value.token.token_uuid}/usage`
})

const createdDetailUrl = computed(() => {
  if (!tokenStore.newlyCreatedToken?.token_uuid) return ''
  return `${window.location.origin}/token/${tokenStore.newlyCreatedToken.token_uuid}/detail`
})

const createdUsageUrl = computed(() => {
  if (!tokenStore.newlyCreatedToken?.token_uuid) return ''
  return `${window.location.origin}/token/${tokenStore.newlyCreatedToken.token_uuid}/usage`
})

const computeSuccessRate = (dist) => {
  if (!dist) return 100
  const ok = dist['200'] || 0
  const total = Object.values(dist).reduce((a, v) => a + v, 0)
  if (!total) return 100
  return Math.round((ok / total) * 100)
}

// Status & Delete
const toggleTokenStatus = async (token) => {
  const newStatus = !token.is_active
  const res = await tokenStore.updateToken(token.id, { is_active: newStatus })
  if (res.success) {
    success(`Token "${token.name}" is now ${newStatus ? 'active' : 'inactive'}!`)
  } else {
    toastError(res.error || 'Failed to update token status')
  }
}

const handleDeleteToken = async (id, name) => {
  const confirmed = await ask({
    title: 'Delete Token',
    message: `Revoke and permanently delete token "${name}"? This cannot be undone.`,
    confirmText: 'Delete Token',
    type: 'danger',
  })
  if (!confirmed) return

  const res = await tokenStore.deleteToken(id)
  if (res.success) {
    success(`Token "${name}" deleted!`)
  } else {
    toastError(res.error || 'Failed to delete token')
  }
}

const usagePct = (used, limit) => {
  if (!limit || limit === 0) return '0%'
  return `${Math.min(100, Math.round((used / limit) * 100))}%`
}

const copyText = (text, label = 'Text') => {
  if (!text) return
  navigator.clipboard.writeText(text)
  success(`${label} copied to clipboard!`)
}

const formatNumber = (n) => {
  if (!n) return '0'
  return Number(n).toLocaleString('en-US')
}

const formatLogTime = (ts) => {
  if (!ts) return ''
  try {
    const d = new Date(ts)
    return d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false })
  } catch {
    return ts
  }
}
</script>
