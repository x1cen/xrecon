<template>
  <div class="h-screen w-full overflow-y-auto bg-slate-950 text-slate-100 selection:bg-indigo-600 selection:text-white">
    <!-- Atmospheric Background Glow -->
    <div class="fixed inset-0 overflow-hidden pointer-events-none">
      <div class="absolute -top-60 -right-60 w-[500px] h-[500px] bg-indigo-600/10 rounded-full blur-3xl"></div>
      <div class="absolute -bottom-60 -left-60 w-[400px] h-[400px] bg-purple-600/10 rounded-full blur-3xl"></div>
    </div>

    <!-- Navigation Header -->
    <header class="border-b border-slate-800/80 bg-slate-900/60 backdrop-blur-xl sticky top-0 z-30">
      <div class="max-w-4xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <div class="flex items-center space-x-3">
          <div class="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-500 via-indigo-600 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/25 text-white font-bold font-mono text-sm shrink-0">
            XR
          </div>
          <div>
            <span class="text-sm font-bold text-white tracking-wide block">XRecon Search API</span>
            <span class="text-[10px] text-indigo-400 font-mono">DEVELOPER INTEGRATION MANUAL</span>
          </div>
        </div>

        <div v-if="tokenUuid" class="flex items-center space-x-2.5">
          <router-link
            :to="`/token/${tokenUuid}/detail`"
            class="px-3.5 py-2 bg-gradient-to-r from-sky-600 to-indigo-600 hover:from-sky-500 hover:to-indigo-500 text-white rounded-xl text-xs font-semibold shadow-lg shadow-sky-600/20 transition-all flex items-center space-x-1.5"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/>
            </svg>
            <span>Live Quota & Telemetry</span>
          </router-link>
        </div>
      </div>
    </header>

    <div class="relative z-10 max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <!-- Loading State -->
      <div v-if="loading" class="flex flex-col items-center justify-center py-24 space-y-4">
        <div class="w-10 h-10 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
        <p class="text-slate-400 text-sm">Generating API manual and code templates...</p>
      </div>

      <!-- Error State -->
      <div v-else-if="error" class="bg-rose-500/10 border border-rose-500/30 rounded-2xl p-8 text-center space-y-3">
        <div class="w-12 h-12 rounded-xl bg-rose-500/20 text-rose-400 flex items-center justify-center mx-auto">
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
        </div>
        <h2 class="text-lg font-bold text-white">Documentation Unavailable</h2>
        <p class="text-xs text-rose-300 max-w-md mx-auto">{{ error }}</p>
      </div>

      <!-- Content -->
      <template v-else-if="doc">
        <!-- Hero Header -->
        <div class="bg-gradient-to-br from-slate-900 via-slate-900/80 to-indigo-950/40 border border-slate-800 rounded-3xl p-6 sm:p-8 shadow-xl space-y-6">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div class="flex items-center space-x-2.5">
                <h1 class="text-2xl font-bold text-white tracking-tight">{{ doc.token.name }}</h1>
                <span
                  :class="doc.token.is_active ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30' : 'bg-rose-500/15 text-rose-400 border-rose-500/30'"
                  class="px-2.5 py-0.5 rounded-full text-xs font-semibold border"
                >
                  {{ doc.token.is_active ? '● Active' : '● Inactive' }}
                </span>
                <span v-if="doc.token.is_unlimited" class="bg-purple-500/15 text-purple-300 border-purple-500/30 px-2.5 py-0.5 rounded-full text-xs font-semibold border">
                  ∞ Unlimited Quota
                </span>
              </div>
              <p class="text-xs text-slate-400 mt-1">
                Official API integration manual and production-ready code samples for this access token.
              </p>
            </div>

            <!-- Rate Limit Badges -->
            <div class="bg-slate-950/80 border border-slate-800 p-3 rounded-2xl flex items-center space-x-4 text-xs font-mono shrink-0">
              <div>
                <span class="text-slate-500 block text-[10px]">Hourly</span>
                <span class="text-amber-400 font-bold">{{ doc.token.rate_limit_hourly ? `${doc.token.rate_limit_hourly}/hr` : '∞' }}</span>
              </div>
              <div class="h-6 w-px bg-slate-800"></div>
              <div>
                <span class="text-slate-500 block text-[10px]">Daily</span>
                <span class="text-sky-400 font-bold">{{ doc.token.rate_limit_daily ? `${doc.token.rate_limit_daily}/day` : '∞' }}</span>
              </div>
              <div class="h-6 w-px bg-slate-800"></div>
              <div>
                <span class="text-slate-500 block text-[10px]">Weekly</span>
                <span class="text-purple-400 font-bold">{{ doc.token.rate_limit_weekly ? `${doc.token.rate_limit_weekly}/wk` : '∞' }}</span>
              </div>
            </div>
          </div>

          <!-- Quick Copy Keys Bar -->
          <div class="grid grid-cols-1 md:grid-cols-2 gap-3 pt-4 border-t border-slate-800/80 text-xs font-mono">
            <div class="bg-slate-950 border border-slate-800/90 rounded-xl p-3 flex items-center justify-between">
              <div class="min-w-0 pr-2">
                <span class="text-[10px] text-slate-500 block font-sans font-semibold">Token UUID (in URL path):</span>
                <span class="text-indigo-300 truncate block">{{ doc.token.token_uuid }}</span>
              </div>
              <button @click="copyText(doc.token.token_uuid, 'Token UUID')" class="p-1.5 hover:bg-slate-800 text-slate-400 hover:text-white rounded-lg transition-colors shrink-0">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg>
              </button>
            </div>

            <div class="bg-slate-950 border border-slate-800/90 rounded-xl p-3 flex items-center justify-between">
              <div class="min-w-0 pr-2">
                <span class="text-[10px] text-slate-500 block font-sans font-semibold">API Secret Key:</span>
                <span class="text-emerald-400 truncate block">{{ doc.token.api_key || doc.token.api_key_prefix }}</span>
              </div>
              <button v-if="doc.token.api_key" @click="copyText(doc.token.api_key, 'API Key')" class="p-1.5 hover:bg-slate-800 text-slate-400 hover:text-white rounded-lg transition-colors shrink-0">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg>
              </button>
            </div>
          </div>
        </div>

        <!-- Section 1: How to Authenticate -->
        <div class="space-y-4">
          <div class="flex items-center space-x-2">
            <span class="w-6 h-6 rounded-lg bg-indigo-500/20 text-indigo-400 flex items-center justify-center text-xs font-bold font-mono">1</span>
            <h2 class="text-lg font-bold text-white tracking-tight">Authentication</h2>
          </div>
          <p class="text-xs text-slate-400 leading-relaxed">
            All requests must provide your secret API key. You can authenticate using any of the 3 standard options:
          </p>

          <div class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs font-mono">
            <div class="bg-slate-900/80 border border-slate-800 p-4 rounded-2xl space-y-1.5">
              <span class="text-emerald-400 font-bold block font-sans">Option A (Standard)</span>
              <span class="text-slate-400 text-[11px] font-sans block">HTTP Header:</span>
              <div class="bg-slate-950 p-2 rounded-lg text-slate-200 border border-slate-800/80 text-[11px]">
                X-API-Key: {{ doc.token.api_key ? doc.token.api_key.substring(0, 14) + '...' : 'YOUR_API_KEY' }}
              </div>
            </div>

            <div class="bg-slate-900/80 border border-slate-800 p-4 rounded-2xl space-y-1.5">
              <span class="text-indigo-400 font-bold block font-sans">Option B (Bearer Token)</span>
              <span class="text-slate-400 text-[11px] font-sans block">Authorization Header:</span>
              <div class="bg-slate-950 p-2 rounded-lg text-slate-200 border border-slate-800/80 text-[11px]">
                Authorization: Bearer {{ doc.token.api_key ? doc.token.api_key.substring(0, 10) + '...' : 'YOUR_KEY' }}
              </div>
            </div>

            <div class="bg-slate-900/80 border border-slate-800 p-4 rounded-2xl space-y-1.5">
              <span class="text-purple-400 font-bold block font-sans">Option C (Query String)</span>
              <span class="text-slate-400 text-[11px] font-sans block">URL Query Param:</span>
              <div class="bg-slate-950 p-2 rounded-lg text-slate-200 border border-slate-800/80 text-[11px] truncate">
                ?api_key={{ doc.token.api_key ? doc.token.api_key.substring(0, 10) + '...' : 'YOUR_KEY' }}
              </div>
            </div>
          </div>
        </div>

        <!-- Section 2: Interactive Code Templates -->
        <div class="space-y-4">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div class="flex items-center space-x-2">
              <span class="w-6 h-6 rounded-lg bg-indigo-500/20 text-indigo-400 flex items-center justify-center text-xs font-bold font-mono">2</span>
              <h2 class="text-lg font-bold text-white tracking-tight">Interactive Code Templates</h2>
            </div>

            <!-- Target Dataset Picker -->
            <div v-if="doc.available_datasets.length > 0" class="flex items-center space-x-2 text-xs">
              <span class="text-slate-400">Target Dataset:</span>
              <select
                v-model="selectedDatasetId"
                class="px-3 py-1.5 bg-slate-900 border border-slate-700 rounded-xl text-white text-xs font-mono focus:outline-none focus:border-indigo-500"
              >
                <option v-for="d in doc.available_datasets" :key="d.dataset_id" :value="d.dataset_id">
                  {{ d.display_name }} ({{ d.dataset_id }})
                </option>
              </select>
            </div>
          </div>

          <!-- Code Card -->
          <div class="bg-slate-900/90 border border-slate-800 rounded-2xl overflow-hidden shadow-2xl">
            <!-- Language Tabs & Prominent High-Visibility Copy Button Header -->
            <div class="px-4 py-2.5 bg-slate-950 border-b border-slate-800/80 flex items-center justify-between gap-3">
              <div class="flex items-center space-x-3 overflow-x-auto min-w-0 pr-2">
                <!-- Mac Terminal Dots -->
                <div class="hidden sm:flex items-center space-x-1.5 shrink-0 pl-1 mr-1">
                  <span class="w-2.5 h-2.5 rounded-full bg-rose-500/80"></span>
                  <span class="w-2.5 h-2.5 rounded-full bg-amber-500/80"></span>
                  <span class="w-2.5 h-2.5 rounded-full bg-emerald-500/80"></span>
                </div>

                <div class="flex space-x-1.5 shrink-0">
                  <button
                    v-for="tab in codeTabs"
                    :key="tab.id"
                    @click="activeCodeTab = tab.id"
                    :class="[
                      activeCodeTab === tab.id
                        ? 'bg-indigo-600 text-white font-semibold shadow-md'
                        : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60',
                      'px-3 py-1.5 rounded-lg transition-all font-mono text-[11px]'
                    ]"
                  >
                    {{ tab.label }}
                  </button>
                </div>
              </div>

              <!-- Prominent High-Visibility Copy Button -->
              <button
                @click="copyActiveCode"
                :class="copiedCode ? 'bg-emerald-600 hover:bg-emerald-500 shadow-emerald-600/30' : 'bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 shadow-indigo-600/30'"
                class="px-4 py-2 text-white rounded-xl text-xs font-bold shadow-lg flex items-center space-x-2 shrink-0 transition-all hover:scale-105 active:scale-95 cursor-pointer"
                title="Copy current code snippet to clipboard"
              >
                <svg v-if="!copiedCode" class="w-4 h-4 text-indigo-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
                </svg>
                <svg v-else class="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/>
                </svg>
                <span>{{ copiedCode ? 'Copied!' : 'Copy Code' }}</span>
              </button>
            </div>

            <!-- Code Block Area with Syntax Colors -->
            <div class="p-5 bg-slate-950 font-mono text-xs overflow-x-auto max-h-[440px]">
              <pre class="leading-relaxed whitespace-pre-wrap selection:bg-indigo-500/40" v-html="highlightedCodeHtml"></pre>
            </div>
          </div>
        </div>

        <!-- Section 3: Available Datasets & Fields Schema Reference -->
        <div v-if="doc.available_datasets.length > 0" class="space-y-4">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div class="flex items-center space-x-2">
              <span class="w-6 h-6 rounded-lg bg-indigo-500/20 text-indigo-400 flex items-center justify-center text-xs font-bold font-mono">3</span>
              <h2 class="text-lg font-bold text-white tracking-tight">Available Datasets & Field Reference</h2>
            </div>

            <!-- Dataset Dropdown Selector (Scales effortlessly to 100+ datasets) -->
            <div class="flex items-center space-x-2">
              <span class="text-slate-400 text-xs">Dataset:</span>
              <select
                v-model="selectedDatasetId"
                class="px-3 py-1.5 bg-slate-900 border border-slate-700 rounded-xl text-white text-xs font-mono focus:outline-none focus:border-indigo-500 max-w-[240px] truncate"
              >
                <option v-for="d in doc.available_datasets" :key="d.dataset_id" :value="d.dataset_id">
                  {{ d.display_name }} ({{ d.dataset_id }})
                </option>
              </select>
            </div>
          </div>

          <!-- Dataset Card Overview & Fields Table -->
          <div v-if="currentDatasetObj" class="bg-slate-900/80 border border-slate-800 rounded-2xl overflow-hidden shadow-xl space-y-4 p-5">
            <!-- Header bar of selected dataset -->
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-800/80">
              <div class="space-y-1">
                <div class="flex items-center space-x-2.5">
                  <h3 class="text-base font-bold text-white">{{ currentDatasetObj.display_name }}</h3>
                  <code class="px-2 py-0.5 rounded bg-slate-950 text-indigo-300 font-mono text-xs border border-slate-800">
                    dataset_id="{{ currentDatasetObj.dataset_id }}"
                  </code>
                  <button
                    @click="copyText(currentDatasetObj.dataset_id, 'dataset_id')"
                    class="p-1 text-slate-500 hover:text-indigo-400 rounded transition-colors cursor-pointer"
                    title="Copy dataset_id"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/></svg>
                  </button>
                </div>
                <p v-if="currentDatasetObj.description" class="text-xs text-slate-400">
                  {{ currentDatasetObj.description }}
                </p>
              </div>

              <!-- Stats & Summary Badges -->
              <div class="flex items-center space-x-2 text-xs font-mono">
                <span class="px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 text-slate-300">
                  <strong class="text-white">{{ formatNumber(currentDatasetObj.total_rows) }}</strong> rows
                </span>
                <span class="px-2.5 py-1 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                  {{ currentDatasetObj.indexed_columns?.length || 0 }} Searchable Fields
                </span>
              </div>
            </div>

            <!-- Field search & filter bar -->
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
              <div class="flex items-center space-x-2 flex-1 max-w-md">
                <div class="relative flex-1">
                  <input
                    v-model="columnSearch"
                    type="text"
                    placeholder="Filter fields by name or type..."
                    class="w-full pl-8 pr-7 py-1.5 bg-slate-950 border border-slate-700/80 rounded-xl text-white placeholder-slate-500 text-xs font-mono focus:outline-none focus:border-indigo-500 transition-colors"
                  />
                  <svg class="w-3.5 h-3.5 text-slate-500 absolute left-2.5 top-2.5 pointer-events-none" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
                  </svg>
                  <button
                    v-if="columnSearch"
                    @click="columnSearch = ''"
                    class="absolute right-2.5 top-2 text-slate-500 hover:text-white cursor-pointer"
                  >
                    ✕
                  </button>
                </div>

                <!-- Filter toggle: All vs Searchable Only -->
                <button
                  type="button"
                  @click="onlySearchable = !onlySearchable"
                  :class="onlySearchable ? 'bg-indigo-600/30 text-indigo-300 border-indigo-500/50' : 'bg-slate-950 text-slate-400 border-slate-800 hover:border-slate-700'"
                  class="px-2.5 py-1.5 rounded-xl border text-[11px] font-medium whitespace-nowrap transition-colors cursor-pointer"
                >
                  Searchable Only
                </button>
              </div>

              <span class="text-slate-400 text-[11px] font-mono">
                Showing {{ (fieldsPage - 1) * fieldsPageSize + 1 }} to {{ Math.min(fieldsPage * fieldsPageSize, filteredDatasetColumns.length) }} of {{ filteredDatasetColumns.length }} fields
              </span>
            </div>

            <!-- Fields Schema Table -->
            <div class="overflow-x-auto rounded-xl border border-slate-800/90 bg-slate-950/60">
              <table class="w-full text-left text-xs">
                <thead class="bg-slate-950 text-slate-400 font-semibold border-b border-slate-800">
                  <tr>
                    <th class="py-2.5 px-4 font-mono">Field Name</th>
                    <th class="py-2.5 px-3">Data Type</th>
                    <th class="py-2.5 px-3">Search Support (&field=)</th>
                    <th class="py-2.5 px-4">Sample Values</th>
                    <th class="py-2.5 px-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-800/60 font-mono text-[11px]">
                  <tr
                    v-for="col in paginatedDatasetColumns"
                    :key="col.name"
                    class="hover:bg-slate-800/40 transition-colors"
                  >
                    <!-- Column Name -->
                    <td class="py-2.5 px-4">
                      <div class="flex items-center space-x-2">
                        <span class="font-bold text-white text-xs select-all">{{ col.name }}</span>
                        <span
                          v-if="isColumnSearchable(col.name)"
                          class="px-1.5 py-0.2 rounded text-[9px] font-sans font-bold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30"
                        >
                          INDEXED
                        </span>
                      </div>
                    </td>

                    <!-- Type -->
                    <td class="py-2.5 px-3 text-purple-300 font-mono text-[11px]">
                      {{ col.clickhouse_type || col.type || 'String' }}
                    </td>

                    <!-- Searchable Badge -->
                    <td class="py-2.5 px-3">
                      <span
                        v-if="isColumnSearchable(col.name)"
                        class="inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                      >
                        <span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                        <span>Searchable</span>
                      </span>
                      <span
                        v-else
                        class="text-slate-500 text-[10px] font-sans"
                      >
                        Output Only
                      </span>
                    </td>

                    <!-- Sample Data Values (Clean pills, click to copy) -->
                    <td class="py-2.5 px-4 max-w-xs text-slate-400">
                      <div v-if="col.sample_values?.length" class="flex flex-wrap gap-1">
                        <span
                          v-for="(val, vIdx) in col.sample_values"
                          :key="vIdx"
                          @click="copyText(val, `Sample value`)"
                          class="px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-300 font-mono text-[10px] truncate max-w-[200px] cursor-pointer hover:border-indigo-500/50 hover:text-white transition-colors"
                          :title="`Click to copy: ${val}`"
                        >
                          {{ val }}
                        </span>
                      </div>
                      <span v-else class="text-slate-600 italic font-sans text-[11px]">-</span>
                    </td>

                    <!-- Copy action -->
                    <td class="py-2.5 px-3 text-right whitespace-nowrap">
                      <button
                        @click="copyText(col.name, `Field '${col.name}'`)"
                        class="p-1 text-slate-500 hover:text-indigo-400 hover:bg-slate-800 rounded transition-colors cursor-pointer"
                        :title="`Copy field name: ${col.name}`"
                      >
                        <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
                        </svg>
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <!-- Fields Table Pagination -->
            <div v-if="fieldsTotalPages > 1" class="p-3 border-t border-slate-800/80 bg-slate-950/60 rounded-xl flex items-center justify-between text-xs font-mono">
              <div class="flex items-center space-x-2 text-slate-400 text-[11px]">
                <span>Per page:</span>
                <select
                  v-model.number="fieldsPageSize"
                  class="px-2 py-0.5 bg-slate-900 border border-slate-800 rounded-lg text-white font-mono text-xs focus:border-indigo-500"
                >
                  <option :value="10">10</option>
                  <option :value="20">20</option>
                  <option :value="50">50</option>
                </select>
              </div>

              <div class="flex items-center space-x-1.5">
                <button
                  type="button"
                  @click="fieldsPage = Math.max(1, fieldsPage - 1)"
                  :disabled="fieldsPage <= 1"
                  class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 disabled:opacity-30 cursor-pointer text-xs"
                >
                  &lt; Prev
                </button>
                <span class="px-2 text-xs text-slate-400">{{ fieldsPage }} / {{ fieldsTotalPages }}</span>
                <button
                  type="button"
                  @click="fieldsPage = Math.min(fieldsTotalPages, fieldsPage + 1)"
                  :disabled="fieldsPage >= fieldsTotalPages"
                  class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 disabled:opacity-30 cursor-pointer text-xs"
                >
                  Next &gt;
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- Section 4: Parameter Reference -->
        <div class="space-y-4">
          <div class="flex items-center space-x-2">
            <span class="w-6 h-6 rounded-lg bg-indigo-500/20 text-indigo-400 flex items-center justify-center text-xs font-bold font-mono">4</span>
            <h2 class="text-lg font-bold text-white tracking-tight">Request Parameter Reference</h2>
          </div>

          <div class="bg-slate-900/80 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
            <div class="overflow-x-auto">
              <table class="w-full text-left text-xs">
                <thead class="bg-slate-950 text-slate-400 font-semibold border-b border-slate-800">
                  <tr>
                    <th class="py-3 px-4">Parameter</th>
                    <th class="py-3 px-4">Type</th>
                    <th class="py-3 px-4">Required</th>
                    <th class="py-3 px-4">Description</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-800/80 font-mono text-[11px]">
                  <tr class="hover:bg-slate-800/30">
                    <td class="py-2.5 px-4 text-indigo-400 font-bold">dataset_id</td>
                    <td class="py-2.5 px-4 text-purple-400">string</td>
                    <td class="py-2.5 px-4 text-amber-400 font-sans font-bold">Required</td>
                    <td class="py-2.5 px-4 text-slate-300 font-sans">Target dataset slug identifier (e.g. <code class="text-indigo-300">{{ selectedDatasetId || 'bank_mellat' }}</code>).</td>
                  </tr>
                  <tr class="hover:bg-slate-800/30">
                    <td class="py-2.5 px-4 text-indigo-400 font-bold">q / query</td>
                    <td class="py-2.5 px-4 text-purple-400">string</td>
                    <td class="py-2.5 px-4 text-amber-400 font-sans font-bold">Required</td>
                    <td class="py-2.5 px-4 text-slate-300 font-sans">Search string, phone number, national code, card, username or keyword.</td>
                  </tr>
                  <tr class="hover:bg-slate-800/30">
                    <td class="py-2.5 px-4 text-indigo-400 font-bold">field</td>
                    <td class="py-2.5 px-4 text-purple-400">string</td>
                    <td class="py-2.5 px-4 text-slate-500 font-sans">Optional</td>
                    <td class="py-2.5 px-4 text-slate-300 font-sans">Specific indexed column to filter on. If omitted, searches all indexed columns.</td>
                  </tr>
                  <tr class="hover:bg-slate-800/30">
                    <td class="py-2.5 px-4 text-indigo-400 font-bold">match_type</td>
                    <td class="py-2.5 px-4 text-purple-400">string</td>
                    <td class="py-2.5 px-4 text-slate-500 font-sans">Optional</td>
                    <td class="py-2.5 px-4 text-slate-300 font-sans"><code class="text-slate-200">contains</code> (substring, default), <code class="text-slate-200">exact</code> (=), or <code class="text-slate-200">prefix</code>.</td>
                  </tr>
                  <tr class="hover:bg-slate-800/30">
                    <td class="py-2.5 px-4 text-indigo-400 font-bold">page</td>
                    <td class="py-2.5 px-4 text-purple-400">integer</td>
                    <td class="py-2.5 px-4 text-slate-500 font-sans">Optional</td>
                    <td class="py-2.5 px-4 text-slate-300 font-sans">Page number starting from 1 (default: 1).</td>
                  </tr>
                  <tr class="hover:bg-slate-800/30">
                    <td class="py-2.5 px-4 text-indigo-400 font-bold">page_size</td>
                    <td class="py-2.5 px-4 text-purple-400">integer</td>
                    <td class="py-2.5 px-4 text-slate-500 font-sans">Optional</td>
                    <td class="py-2.5 px-4 text-slate-300 font-sans">Results per page (default: 25, max: 1000).</td>
                  </tr>
                  <tr class="hover:bg-slate-800/30">
                    <td class="py-2.5 px-4 text-indigo-400 font-bold">sort_by</td>
                    <td class="py-2.5 px-4 text-purple-400">string</td>
                    <td class="py-2.5 px-4 text-slate-500 font-sans">Optional</td>
                    <td class="py-2.5 px-4 text-slate-300 font-sans">Column name to sort by (defaults to dataset's primary key).</td>
                  </tr>
                  <tr class="hover:bg-slate-800/30">
                    <td class="py-2.5 px-4 text-indigo-400 font-bold">sort_order</td>
                    <td class="py-2.5 px-4 text-purple-400">string</td>
                    <td class="py-2.5 px-4 text-slate-500 font-sans">Optional</td>
                    <td class="py-2.5 px-4 text-slate-300 font-sans"><code class="text-slate-200">asc</code> or <code class="text-slate-200">desc</code> (default: <code class="text-slate-200">asc</code>).</td>
                  </tr>
                  <tr class="hover:bg-slate-800/30">
                    <td class="py-2.5 px-4 text-indigo-400 font-bold">columns</td>
                    <td class="py-2.5 px-4 text-purple-400">string / list</td>
                    <td class="py-2.5 px-4 text-slate-500 font-sans">Optional</td>
                    <td class="py-2.5 px-4 text-slate-300 font-sans">Comma-separated projected columns to return in result rows.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <!-- Section 5: Headers & Response Codes -->
        <div class="space-y-4">
          <div class="flex items-center space-x-2">
            <span class="w-6 h-6 rounded-lg bg-indigo-500/20 text-indigo-400 flex items-center justify-center text-xs font-bold font-mono">5</span>
            <h2 class="text-lg font-bold text-white tracking-tight">Rate Limit Headers & Status Codes</h2>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div class="bg-slate-900/80 border border-slate-800 p-5 rounded-2xl space-y-3">
              <h3 class="font-bold text-white">Rate Limit Headers in Every Response</h3>
              <p class="text-slate-400 text-[11px] leading-relaxed">
                Response headers report remaining capacity so your backend can throttle requests accordingly:
              </p>
              <div class="bg-slate-950 p-3 rounded-xl font-mono text-[11px] space-y-1 text-slate-300 border border-slate-800">
                <div><span class="text-indigo-400">X-RateLimit-Limit-Hour:</span> {{ doc.token.rate_limit_hourly || '0' }}</div>
                <div><span class="text-indigo-400">X-RateLimit-Remaining-Hour:</span> {{ doc.token.remaining_hourly ?? doc.token.rate_limit_hourly ?? '0' }}</div>
                <div><span class="text-indigo-400">X-RateLimit-Limit-Day:</span> {{ doc.token.rate_limit_daily || '0' }}</div>
                <div><span class="text-indigo-400">X-RateLimit-Remaining-Day:</span> {{ doc.token.remaining_daily ?? doc.token.rate_limit_daily ?? '0' }}</div>
                <div><span class="text-indigo-400">X-RateLimit-Limit-Week:</span> {{ doc.token.rate_limit_weekly || '0' }}</div>
                <div><span class="text-indigo-400">X-RateLimit-Remaining-Week:</span> {{ doc.token.remaining_weekly ?? doc.token.rate_limit_weekly ?? '0' }}</div>
              </div>
            </div>

            <div class="bg-slate-900/80 border border-slate-800 p-5 rounded-2xl space-y-3">
              <h3 class="font-bold text-white">HTTP Status Codes</h3>
              <div class="space-y-2.5 font-mono text-[11px]">
                <div class="flex items-start space-x-2">
                  <span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 font-bold shrink-0">200 OK</span>
                  <span class="text-slate-300 font-sans text-xs">Query executed in ClickHouse and matches returned.</span>
                </div>
                <div class="flex items-start space-x-2">
                  <span class="px-2 py-0.5 rounded bg-amber-500/20 text-amber-400 font-bold shrink-0">401 Auth</span>
                  <span class="text-slate-300 font-sans text-xs">Missing or invalid API key. Verify header or key.</span>
                </div>
                <div class="flex items-start space-x-2">
                  <span class="px-2 py-0.5 rounded bg-amber-500/20 text-amber-400 font-bold shrink-0">403 Forbidden</span>
                  <span class="text-slate-300 font-sans text-xs">Token inactive or unauthorized for the requested dataset.</span>
                </div>
                <div class="flex items-start space-x-2">
                  <span class="px-2 py-0.5 rounded bg-rose-500/20 text-rose-400 font-bold shrink-0">429 Limited</span>
                  <span class="text-slate-300 font-sans text-xs">Quota limit exceeded. Please back off until the window resets.</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Footer -->
        <div class="text-center text-[11px] text-slate-600 font-mono pb-8 pt-2">
          XRecon Analytical Search Platform • Developer Manual
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useToast } from '../composables/useToast'
import api from '../api/client'

const route = useRoute()
const { success } = useToast()

const loading = ref(true)
const error = ref(null)
const doc = ref(null)

const activeCodeTab = ref('curl_get')
const selectedDatasetId = ref('')
const columnSearch = ref('')
const onlySearchable = ref(false)

const fieldsPage = ref(1)
const fieldsPageSize = ref(10)

const currentDatasetObj = computed(() => {
  if (!doc.value?.available_datasets || doc.value.available_datasets.length === 0) return null
  return doc.value.available_datasets.find((d) => d.dataset_id === selectedDatasetId.value) || doc.value.available_datasets[0]
})

const currentDatasetColumns = computed(() => {
  const ds = currentDatasetObj.value
  if (!ds) return []
  if (ds.schema_info && ds.schema_info.length > 0) {
    return ds.schema_info
  }
  const indexed = ds.indexed_columns || []
  return indexed.map((c) => ({
    name: c,
    type: 'string',
    clickhouse_type: 'String',
    sample_values: []
  }))
})

const filteredDatasetColumns = computed(() => {
  let list = currentDatasetColumns.value
  if (onlySearchable.value) {
    const indexed = currentDatasetObj.value?.indexed_columns || []
    list = list.filter((c) => indexed.includes(c.name))
  }
  const q = columnSearch.value.trim().toLowerCase()
  if (q) {
    list = list.filter((c) =>
      c.name.toLowerCase().includes(q) ||
      (c.type && c.type.toLowerCase().includes(q)) ||
      (c.clickhouse_type && c.clickhouse_type.toLowerCase().includes(q))
    )
  }
  return list
})

const fieldsTotalPages = computed(() => {
  return Math.max(1, Math.ceil(filteredDatasetColumns.value.length / fieldsPageSize.value))
})

const paginatedDatasetColumns = computed(() => {
  const start = (fieldsPage.value - 1) * fieldsPageSize.value
  return filteredDatasetColumns.value.slice(start, start + fieldsPageSize.value)
})

watch([selectedDatasetId, columnSearch, onlySearchable, fieldsPageSize], () => {
  fieldsPage.value = 1
})

const isColumnSearchable = (colName) => {
  return currentDatasetObj.value?.indexed_columns?.includes(colName)
}

const formatNumber = (n) => {
  if (!n) return '0'
  return Number(n).toLocaleString('en-US')
}

const tokenUuid = computed(() => route.params.token_uuid)

const codeTabs = [
  { id: 'curl_get', label: 'cURL (GET)' },
  { id: 'curl_post', label: 'cURL (POST)' },
  { id: 'python', label: 'Python (Requests)' },
  { id: 'python_httpx', label: 'Python (HTTPX Async)' },
  { id: 'js_fetch', label: 'JavaScript (Fetch)' },
  { id: 'node_axios', label: 'Node.js (Axios)' },
  { id: 'php', label: 'PHP (cURL)' },
  { id: 'go', label: 'Go (net/http)' },
]

onMounted(async () => {
  try {
    const res = await api.get(`/tokens/public/${tokenUuid.value}/usage`)
    doc.value = res.data
    if (res.data.available_datasets?.length > 0) {
      selectedDatasetId.value = res.data.available_datasets[0].dataset_id
    }
  } catch (err) {
    error.value = err.response?.data?.detail || 'Failed to load token usage guide'
  } finally {
    loading.value = false
  }
})

const effectiveApiBase = computed(() => {
  if (doc.value?.api_base_url) return doc.value.api_base_url
  return window.location.origin
})

const effectiveKey = computed(() => {
  return doc.value?.token?.api_key || 'YOUR_SECRET_API_KEY'
})

const currentCodeSnippet = computed(() => {
  const ds = selectedDatasetId.value || 'sample_dataset'
  const base = effectiveApiBase.value
  const uuid = tokenUuid.value
  const key = effectiveKey.value

  if (activeCodeTab.value === 'curl_get') {
    return `curl -X GET "${base}/api/v1/${uuid}/search?dataset_id=${ds}&q=09121234567&match_type=contains&page=1&page_size=25" \\
     -H "X-API-Key: ${key}"`
  }

  if (activeCodeTab.value === 'curl_post') {
    return `curl -X POST "${base}/api/v1/${uuid}/search" \\
     -H "X-API-Key: ${key}" \\
     -H "Content-Type: application/json" \\
     -d '{
       "dataset_id": "${ds}",
       "query": "09121234567",
       "match_type": "contains",
       "page": 1,
       "page_size": 25
     }'`
  }

  if (activeCodeTab.value === 'python') {
    return `import requests

url = "${base}/api/v1/${uuid}/search"
headers = {
    "X-API-Key": "${key}",
    "Content-Type": "application/json"
}
payload = {
    "dataset_id": "${ds}",
    "query": "09121234567",
    "match_type": "contains",
    "page": 1,
    "page_size": 25
}

response = requests.post(url, json=payload, headers=headers)
data = response.json()

print(f"Status: {response.status_code} | Total: {data.get('total')} | Latency: {data.get('took_ms')}ms")
for record in data.get("results", []):
    print(record)`
  }

  if (activeCodeTab.value === 'python_httpx') {
    return `import asyncio
import httpx

async def search():
    url = "${base}/api/v1/${uuid}/search"
    headers = {
        "X-API-Key": "${key}",
        "Content-Type": "application/json"
    }
    payload = {
        "dataset_id": "${ds}",
        "query": "09121234567",
        "match_type": "contains"
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload, headers=headers)
        data = response.json()
        print(f"Results: {data.get('total')} records found in {data.get('took_ms')}ms")

asyncio.run(search())`
  }

  if (activeCodeTab.value === 'js_fetch') {
    return `// JavaScript / Browser Fetch API
const response = await fetch("${base}/api/v1/${uuid}/search", {
  method: "POST",
  headers: {
    "X-API-Key": "${key}",
    "Content-Type": "application/json"
  },
  body: JSON.stringify({
    dataset_id: "${ds}",
    query: "09121234567",
    match_type: "contains",
    page: 1,
    page_size: 25
  })
});

const data = await response.json();
console.log(\`Found \${data.total} records in \${data.took_ms}ms\`);
console.table(data.results);`
  }

  if (activeCodeTab.value === 'node_axios') {
    return `// Node.js with Axios
const axios = require('axios');

async function runSearch() {
  try {
    const { data } = await axios.post(
      '${base}/api/v1/${uuid}/search',
      {
        dataset_id: '${ds}',
        query: '09121234567',
        match_type: 'contains',
        page: 1,
        page_size: 25
      },
      {
        headers: {
          'X-API-Key': '${key}',
          'Content-Type': 'application/json'
        }
      }
    );
    console.log(\`Success: \${data.total} matches in \${data.took_ms}ms\`);
    console.log(data.results);
  } catch (error) {
    console.error('Search failed:', error.response?.data || error.message);
  }
}

runSearch();`
  }

  if (activeCodeTab.value === 'php') {
    return `<?php
// PHP cURL Example
$ch = curl_init();

$payload = json_encode([
    "dataset_id" => "${ds}",
    "query" => "09121234567",
    "match_type" => "contains",
    "page" => 1,
    "page_size" => 25
]);

curl_setopt_array($ch, [
    CURLOPT_URL => "${base}/api/v1/${uuid}/search",
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_POST => true,
    CURLOPT_POSTFIELDS => $payload,
    CURLOPT_HTTPHEADER => [
        "X-API-Key: ${key}",
        "Content-Type: application/json"
    ]
]);

$response = curl_exec($ch);
curl_close($ch);

$data = json_decode($response, true);
echo "Total records found: " . $data["total"] . "\\n";
print_r($data["results"]);
?>`
  }

  if (activeCodeTab.value === 'go') {
    return `package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
)

func main() {
	payload, _ := json.Marshal(map[string]interface{}{
		"dataset_id": "${ds}",
		"query":      "09121234567",
		"match_type": "contains",
		"page":       1,
		"page_size":  25,
	})

	req, _ := http.NewRequest("POST", "${base}/api/v1/${uuid}/search", bytes.NewBuffer(payload))
	req.Header.Set("X-API-Key", "${key}")
	req.Header.Set("Content-Type", "application/json")

	client := &http.Client{}
	resp, err := client.Do(req)
	if err != nil {
		panic(err)
	}
	defer resp.Body.Close()

	body, _ := io.ReadAll(resp.Body)
	fmt.Println("Response:", string(body))
}`
  }

  return ''
})

const copiedCode = ref(false)

const escapeHtml = (text) => {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

const highlightedCodeHtml = computed(() => {
  const raw = currentCodeSnippet.value
  if (!raw) return ''

  // Single-pass tokenizer regex that preserves order of precedence:
  // 1. Strings (double, backtick, or single quoted)
  // 2. Comments (// or #, excluding http://)
  // 3. Flags (-X, -H, -d, etc.)
  // 4. HTTP Methods (GET, POST, etc.)
  // 5. Language Keywords
  // 6. Numbers
  // 7. Headers & Special terms
  const tokenRegex = /("(?:\\[\s\S]|[^"\\])*"|`(?:\\[\s\S]|[^`\\])*`|'[^']*')|((?:^|\s)(?:#|\/\/(?![\w:]))[^\n]*)|((?:^|\s)(?:-[a-zA-Z]|--[a-zA-Z0-9-]+)(?=\s|$))|(\b(?:GET|POST|PUT|DELETE|PATCH)\b)|(\b(?:curl|import|from|const|let|var|await|async|function|require|try|catch|def|package|func|defer|panic|if|else|return|as|with|echo|null|true|false)\b)|(\b\d+(?:\.\d+)?\b)|(\b(?:X-API-Key|Content-Type|application\/json)\b)/g

  let lastIndex = 0
  let result = ''

  for (const match of raw.matchAll(tokenRegex)) {
    const [fullMatch, str, comment, flag, method, keyword, number, header] = match
    const index = match.index

    if (index > lastIndex) {
      result += escapeHtml(raw.slice(lastIndex, index))
    }

    if (str) {
      result += `<span class="text-emerald-300 font-medium">${escapeHtml(str)}</span>`
    } else if (comment) {
      result += `<span class="text-slate-500 italic">${escapeHtml(comment)}</span>`
    } else if (flag) {
      result += `<span class="text-rose-400 font-semibold">${escapeHtml(flag)}</span>`
    } else if (method) {
      result += `<span class="text-sky-300 font-bold">${escapeHtml(method)}</span>`
    } else if (keyword) {
      result += `<span class="text-purple-400 font-semibold">${escapeHtml(keyword)}</span>`
    } else if (number) {
      result += `<span class="text-amber-300 font-mono">${escapeHtml(number)}</span>`
    } else if (header) {
      result += `<span class="text-cyan-300 font-semibold">${escapeHtml(header)}</span>`
    }

    lastIndex = index + fullMatch.length
  }

  if (lastIndex < raw.length) {
    result += escapeHtml(raw.slice(lastIndex))
  }

  return result
})

const copyText = (text, label = 'Text') => {
  if (!text) return
  navigator.clipboard.writeText(text)
  success(`${label} copied to clipboard!`)
}

const copyActiveCode = () => {
  copyText(currentCodeSnippet.value, 'Code snippet')
  copiedCode.value = true
  setTimeout(() => {
    copiedCode.value = false
  }, 2500)
}
</script>
