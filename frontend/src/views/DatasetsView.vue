<template>
  <div class="space-y-6">
    <!-- Page Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-white tracking-tight">Datasets & Parquet Indexer</h1>
        <p class="text-sm text-slate-400 mt-1">
          Manage local Parquet files, select search indexes, and stream into ClickHouse
        </p>
      </div>
      <div class="flex items-center space-x-3">
        <button
          @click="loadData"
          class="p-2.5 bg-slate-800/80 hover:bg-slate-700 text-slate-300 rounded-xl border border-slate-700/60 transition-colors"
          title="Refresh datasets"
        >
          <svg class="w-4 h-4" :class="{ 'animate-spin': datasetStore.isLoading }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
          </svg>
        </button>
        <button
          @click="openAutoIndexModal"
          class="px-3.5 py-2.5 bg-slate-800/90 hover:bg-slate-700 text-sky-300 hover:text-sky-200 border border-sky-500/30 rounded-xl text-xs sm:text-sm font-semibold flex items-center space-x-2 transition-all shadow-lg shadow-sky-950/20"
          title="Auto-index all local Parquet files in directory"
        >
          <svg class="w-4 h-4 text-sky-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
          </svg>
          <span class="hidden sm:inline">Auto-Index Directory</span>
          <span class="sm:hidden">Auto Index</span>
        </button>
        <button
          @click="openImportModal"
          class="px-4 py-2.5 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white text-sm font-semibold rounded-xl flex items-center space-x-2 shadow-lg shadow-indigo-600/25 transition-all"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"/>
          </svg>
          <span>Import Parquet Dataset</span>
        </button>
      </div>
    </div>

    <!-- ================= AUTO-DETECT UNINDEXED PARQUET PROMPT BANNER ================= -->
    <transition
      enter-active-class="transition duration-300 ease-out"
      enter-from-class="opacity-0 -translate-y-2"
      enter-to-class="opacity-100 translate-y-0"
      leave-active-class="transition duration-200 ease-in"
      leave-from-class="opacity-100 translate-y-0"
      leave-to-class="opacity-0 -translate-y-2"
    >
      <div
        v-if="!isAutoDetectDismissed && datasetStore.detectedUnindexedFiles.length > 0"
        class="p-4 sm:p-5 bg-gradient-to-r from-sky-950/80 via-slate-900/90 to-indigo-950/50 border border-sky-500/50 rounded-3xl shadow-xl relative overflow-hidden backdrop-blur-xl"
      >
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <!-- Left Info Section -->
          <div class="flex items-start space-x-3.5 min-w-0">
            <div class="w-10 h-10 rounded-2xl bg-sky-500/20 text-sky-400 border border-sky-500/30 flex items-center justify-center shrink-0 shadow-lg shadow-sky-500/10">
              <svg class="w-5 h-5 animate-pulse" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"/>
              </svg>
            </div>

            <div class="min-w-0 space-y-1">
              <div class="flex items-center space-x-2">
                <h3 class="text-sm font-bold text-white tracking-wide">
                  <span v-if="datasetStore.detectedUnindexedFiles.length === 1">
                    فایل Parquet ایندکس‌نشده شناسایی شد!
                  </span>
                  <span v-else>
                    {{ datasetStore.detectedUnindexedFiles.length }} فایل Parquet ایندکس‌نشده شناسایی شد!
                  </span>
                </h3>
                <span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-sky-500/20 text-sky-300 border border-sky-500/40">
                  Auto-Detect
                </span>
              </div>

              <!-- Question to user -->
              <p class="text-xs text-slate-300 leading-relaxed">
                <span v-if="datasetStore.detectedUnindexedFiles.length === 1">
                  فایل <code class="font-mono text-sky-300 bg-slate-950 px-1.5 py-0.5 rounded border border-slate-800">{{ datasetStore.detectedUnindexedFiles[0].filename }}</code>
                  ({{ datasetStore.detectedUnindexedFiles[0].size_formatted }}) در پوشه دیسک شناسایی شد. مایلید این فایل را در ClickHouse ایندکس کنم؟
                </span>
                <span v-else>
                  تعداد {{ datasetStore.detectedUnindexedFiles.length }} فایل جدید در پوشه شناسایی شده‌اند که هنوز وارد موتور سرچ نشده‌اند. مایلید این فایل‌ها ایندکس شوند؟
                </span>
              </p>

              <!-- Pill tags of detected files if multiple -->
              <div v-if="datasetStore.detectedUnindexedFiles.length > 1" class="flex flex-wrap gap-1.5 pt-1">
                <span
                  v-for="f in datasetStore.detectedUnindexedFiles.slice(0, 4)"
                  :key="f.file_path"
                  class="text-[10px] font-mono text-slate-300 bg-slate-950/80 px-2 py-0.5 rounded-md border border-slate-800 truncate max-w-[180px]"
                  :title="f.filename"
                >
                  <svg class="w-3 h-3 inline mr-1 shrink-0 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>{{ f.filename }} ({{ f.size_formatted }})
                </span>
                <span v-if="datasetStore.detectedUnindexedFiles.length > 4" class="text-[10px] text-slate-500 font-mono self-center">
                  +{{ datasetStore.detectedUnindexedFiles.length - 4 }} فایل دیگر
                </span>
              </div>
            </div>
          </div>

          <!-- Right Action Buttons -->
          <div class="flex items-center space-x-2 shrink-0 self-end md:self-center">
            <!-- If single file: Quick Index that file -->
            <template v-if="datasetStore.detectedUnindexedFiles.length === 1">
              <button
                @click="quickIndexSingleDetected(datasetStore.detectedUnindexedFiles[0])"
                :disabled="isQuickIndexingFile"
                class="px-4 py-2 bg-gradient-to-r from-sky-600 to-indigo-600 hover:from-sky-500 hover:to-indigo-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-sky-600/25 transition-all flex items-center space-x-1.5 disabled:opacity-50"
              >
                <span v-if="isQuickIndexingFile" class="animate-spin w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full"></span>
                <svg v-if="!isQuickIndexingFile" class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
                <span>{{ isQuickIndexingFile ? 'در حال ایندکس...' : 'بله، ایندکس کن' }}</span>
              </button>
              <button
                @click="openWizardWithFile(datasetStore.detectedUnindexedFiles[0])"
                class="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700/80 rounded-xl text-xs font-medium transition-colors"
                title="مشاهده مشخصات و تنظیمات سفارشی"
              >
                تنظیمات دستی
              </button>
            </template>

            <!-- If multiple files: Quick Index All or Review -->
            <template v-else>
              <button
                @click="quickIndexAllDetected"
                :disabled="isAutoIndexing"
                class="px-4 py-2 bg-gradient-to-r from-sky-600 to-indigo-600 hover:from-sky-500 hover:to-indigo-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-sky-600/25 transition-all flex items-center space-x-1.5 disabled:opacity-50"
              >
                <span v-if="isAutoIndexing" class="animate-spin w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full"></span>
                <svg v-if="!isAutoIndexing" class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
                <span>{{ isAutoIndexing ? 'در حال ایندکس...' : `بله، همه (${datasetStore.detectedUnindexedFiles.length}) را ایندکس کن` }}</span>
              </button>
              <button
                @click="openAutoIndexModal"
                class="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700/80 rounded-xl text-xs font-medium transition-colors"
              >
                بررسی فایل‌ها
              </button>
            </template>

            <!-- Dismiss Button -->
            <button
              @click="dismissAutoDetect"
              class="p-2 text-slate-500 hover:text-white rounded-xl hover:bg-slate-800/80 transition-colors"
              title="رد کردن این پیام"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
              </svg>
            </button>
          </div>
        </div>
      </div>
    </transition>

    <!-- Sleek Top Metrics Summary Bar -->
    <div v-if="datasetStore.datasets.length > 0" class="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
      <div class="bg-gradient-to-br from-slate-900/90 via-slate-900/50 to-indigo-950/20 border border-slate-800/80 rounded-2xl p-4 shadow-lg backdrop-blur-xl relative overflow-hidden group hover:border-indigo-500/40 transition-all">
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-medium text-slate-400">Total Datasets</span>
          <div class="w-8 h-8 rounded-xl bg-indigo-500/10 text-indigo-400 flex items-center justify-center">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 7v10c0 2 1.5 3 3.5 3h9c2 0 3.5-1 3.5-3V7c0-2-1.5-3-3.5-3h-9C5.5 4 4 5 4 7zM9 9h6M9 13h6M9 17h4"/>
            </svg>
          </div>
        </div>
        <div class="text-2xl font-bold font-mono text-white tracking-tight">
          {{ datasetStore.datasets.length }}
        </div>
        <div class="flex items-center space-x-1.5 text-[11px] text-emerald-400 mt-1 font-medium">
          <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 shadow-sm shadow-emerald-400/50"></span>
          <span>{{ readyDatasetsCount }} Ready for Search</span>
        </div>
      </div>

      <div class="bg-gradient-to-br from-slate-900/90 via-slate-900/50 to-purple-950/20 border border-slate-800/80 rounded-2xl p-4 shadow-lg backdrop-blur-xl relative overflow-hidden group hover:border-purple-500/40 transition-all">
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-medium text-slate-400">Total Records</span>
          <div class="w-8 h-8 rounded-xl bg-purple-500/10 text-purple-400 flex items-center justify-center">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/>
            </svg>
          </div>
        </div>
        <div class="text-2xl font-bold font-mono text-purple-300 tracking-tight">
          {{ formatNumber(totalRowsCount) }}
        </div>
        <div class="text-[11px] text-slate-500 mt-1 font-mono">
          Across {{ datasetStore.datasets.length }} local datasets
        </div>
      </div>

      <div class="bg-gradient-to-br from-slate-900/90 via-slate-900/50 to-sky-950/20 border border-slate-800/80 rounded-2xl p-4 shadow-lg backdrop-blur-xl relative overflow-hidden group hover:border-sky-500/40 transition-all">
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-medium text-slate-400">Query Engine</span>
          <div class="w-8 h-8 rounded-xl bg-sky-500/10 text-sky-400 flex items-center justify-center">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
            </svg>
          </div>
        </div>
        <div class="text-2xl font-bold font-mono text-sky-300 tracking-tight">
          ClickHouse
        </div>
        <div class="flex items-center space-x-1.5 text-[11px] text-sky-400 mt-1">
          <span class="w-1.5 h-1.5 rounded-full bg-sky-400 animate-pulse"></span>
          <span>MergeTree Sub-10ms</span>
        </div>
      </div>

      <div class="bg-gradient-to-br from-slate-900/90 via-slate-900/50 to-amber-950/20 border border-slate-800/80 rounded-2xl p-4 shadow-lg backdrop-blur-xl relative overflow-hidden group hover:border-amber-500/40 transition-all">
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-medium text-slate-400">Disk Storage</span>
          <div class="w-8 h-8 rounded-xl bg-amber-500/10 text-amber-400 flex items-center justify-center">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4"/>
            </svg>
          </div>
        </div>
        <div class="text-2xl font-bold font-mono text-white tracking-tight">
          {{ formatBytes(totalSizeBytes) }}
        </div>
        <div class="text-[11px] text-slate-500 mt-1">
          Local zero-upload mount
        </div>
      </div>
    </div>

    <!-- Datasets Search & Filter Toolbar -->
    <div v-if="datasetStore.datasets.length > 0" class="bg-slate-900/80 border border-slate-800 rounded-2xl p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs shadow-md">
      <div class="relative flex-1 max-w-sm">
        <input
          v-model="datasetSearch"
          type="text"
          placeholder="Filter datasets by name, slug or notes..."
          class="w-full pl-8 pr-7 py-2 bg-slate-950 border border-slate-700/80 rounded-xl text-white placeholder-slate-500 text-xs font-mono focus:outline-none focus:border-indigo-500 transition-colors"
        />
        <svg class="w-3.5 h-3.5 text-slate-500 absolute left-2.5 top-3 pointer-events-none" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/></svg>
        <button v-if="datasetSearch" @click="datasetSearch = ''" class="absolute right-2.5 top-2.5 text-slate-500 hover:text-white">✕</button>
      </div>

      <div class="flex items-center space-x-2">
        <select v-model="datasetStatusFilter" class="px-3 py-2 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-300 text-xs focus:border-indigo-500">
          <option value="all">All Statuses</option>
          <option value="ready">Ready</option>
          <option value="indexing">Indexing</option>
          <option value="failed">Failed</option>
          <option value="pending">Pending</option>
        </select>

        <select v-model="datasetSortBy" class="px-3 py-2 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-300 text-xs focus:border-indigo-500">
          <option value="created_at">Recently Added</option>
          <option value="name">Name (A-Z)</option>
          <option value="rows">Most Records</option>
          <option value="size">Largest Size</option>
        </select>

        <!-- View Mode Toggle -->
        <div class="flex items-center bg-slate-950 border border-slate-700/80 rounded-xl p-0.5 space-x-0.5">
          <button
            @click="dsViewMode = 'compact'"
            :class="dsViewMode === 'compact' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-white'"
            class="px-2.5 py-1.5 rounded-lg transition-all text-[11px] font-medium flex items-center space-x-1"
            title="Compact view"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16"/>
            </svg>
            <span class="hidden sm:inline">Compact</span>
          </button>
          <button
            @click="dsViewMode = 'detailed'"
            :class="dsViewMode === 'detailed' ? 'bg-indigo-600 text-white shadow' : 'text-slate-400 hover:text-white'"
            class="px-2.5 py-1.5 rounded-lg transition-all text-[11px] font-medium flex items-center space-x-1"
            title="Detailed cards view"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zm10 0a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zm10 0a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"/>
            </svg>
            <span class="hidden sm:inline">Detailed</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Datasets List -->
    <div v-if="datasetStore.isLoading && datasetStore.datasets.length === 0" class="py-16 text-center">
      <div class="inline-block animate-spin w-8 h-8 border-4 border-indigo-500 border-t-transparent rounded-full mb-3"></div>
      <p class="text-sm text-slate-400">Loading datasets...</p>
    </div>

    <div v-else-if="datasetStore.datasets.length === 0" class="bg-slate-900/50 border border-dashed border-slate-800 rounded-2xl p-12 text-center">
      <div class="w-16 h-16 mx-auto mb-4 rounded-2xl bg-indigo-500/10 flex items-center justify-center text-indigo-400">
        <svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 7v10c0 2 1.5 3 3.5 3h9c2 0 3.5-1 3.5-3V7c0-2-1.5-3-3.5-3h-9C5.5 4 4 5 4 7zM9 9h6M9 13h6M9 17h4"/>
        </svg>
      </div>
      <h3 class="text-lg font-bold text-white mb-1">No datasets registered yet</h3>
      <p class="text-sm text-slate-400 max-w-md mx-auto mb-6">
        Provide a local file path for any Parquet file to inspect columns, select indexes, and start streaming into ClickHouse.
      </p>
      <button
        @click="openImportModal"
        class="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold rounded-xl shadow-lg shadow-indigo-600/25 transition-all"
      >
        Import First Parquet File
      </button>
    </div>

    <div v-else-if="filteredDatasets.length === 0" class="bg-slate-900/50 border border-dashed border-slate-800 rounded-2xl p-10 text-center">
      <h3 class="text-base font-bold text-white mb-1">No datasets match your filter</h3>
      <p class="text-xs text-slate-400 mb-4">Try clearing your search query or choosing another status filter.</p>
      <button @click="datasetSearch = ''; datasetStatusFilter = 'all'" class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-semibold">
        Reset Filter
      </button>
    </div>

    <!-- ================= COMPACT LIST VIEW ================= -->
    <div v-else-if="dsViewMode === 'compact'" class="bg-slate-900/70 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
      <table class="w-full text-xs">
        <thead class="bg-slate-950/80 border-b border-slate-800 text-slate-400 font-semibold">
          <tr>
            <th class="py-3 px-4 text-left font-mono">Dataset</th>
            <th class="py-3 px-3 text-left hidden sm:table-cell">Status</th>
            <th class="py-3 px-3 text-right hidden md:table-cell font-mono">Rows</th>
            <th class="py-3 px-3 text-right hidden md:table-cell font-mono">Size</th>
            <th class="py-3 px-3 text-left hidden lg:table-cell">Searchable Fields</th>
            <th class="py-3 px-4 text-right">Actions</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-slate-800/60">
          <tr
            v-for="ds in paginatedDatasets"
            :key="ds.id"
            class="hover:bg-slate-800/30 transition-colors group"
          >
            <!-- Name & ID -->
            <td class="py-3 px-4">
              <div class="font-semibold text-white group-hover:text-indigo-300 transition-colors truncate max-w-[160px]" :title="ds.display_name">
                {{ ds.display_name }}
              </div>
              <div class="text-[11px] font-mono text-slate-500 truncate max-w-[160px]">{{ ds.dataset_id }}</div>
              <!-- Indexing progress inline -->
              <div v-if="ds.status === 'indexing'" class="mt-1 w-full bg-slate-800 rounded-full h-1 overflow-hidden">
                <div class="bg-sky-500 h-1 rounded-full transition-all" :style="{ width: `${ds.progress_percent}%` }"></div>
              </div>
            </td>

            <!-- Status -->
            <td class="py-3 px-3 hidden sm:table-cell whitespace-nowrap">
              <span v-if="ds.status === 'ready'" class="inline-flex items-center space-x-1 px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 text-[11px] font-medium">
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span><span>Ready</span>
              </span>
              <span v-else-if="ds.status === 'indexing'" class="inline-flex items-center space-x-1 px-2 py-0.5 rounded-full bg-sky-500/10 text-sky-400 border border-sky-500/30 text-[11px] font-medium">
                <span class="w-1.5 h-1.5 rounded-full bg-sky-400 animate-ping"></span><span>{{ ds.progress_percent }}%</span>
              </span>
              <span v-else-if="ds.status === 'failed'" class="inline-flex items-center space-x-1 px-2 py-0.5 rounded-full bg-rose-500/10 text-rose-400 border border-rose-500/30 text-[11px] font-medium">
                <span class="w-1.5 h-1.5 rounded-full bg-rose-400"></span><span>Failed</span>
              </span>
              <span v-else class="inline-flex items-center space-x-1 px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/30 text-[11px] font-medium">
                <span class="w-1.5 h-1.5 rounded-full bg-amber-400"></span><span>Pending</span>
              </span>
            </td>

            <!-- Rows -->
            <td class="py-3 px-3 text-right font-mono text-slate-300 hidden md:table-cell whitespace-nowrap">
              {{ formatNumber(ds.total_rows) }}
            </td>

            <!-- Size -->
            <td class="py-3 px-3 text-right font-mono text-slate-400 hidden md:table-cell whitespace-nowrap text-[11px]">
              {{ formatSize(ds.file_size_bytes) }}
            </td>

            <!-- Searchable Fields Pills -->
            <td class="py-3 px-3 hidden lg:table-cell">
              <div class="flex flex-wrap gap-1 max-w-[220px]">
                <span
                  v-for="col in (ds.indexed_columns || []).slice(0, 4)"
                  :key="col"
                  class="text-[10px] font-mono px-1.5 py-0.5 rounded bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 truncate max-w-[80px]"
                  :title="col"
                >{{ col }}</span>
                <span v-if="(ds.indexed_columns || []).length > 4" class="text-[10px] font-mono text-slate-500 px-1 py-0.5">
                  +{{ ds.indexed_columns.length - 4 }}
                </span>
              </div>
            </td>

            <!-- Actions -->
            <td class="py-3 px-4 text-right whitespace-nowrap">
              <div class="flex items-center justify-end space-x-1">
                <router-link
                  v-if="ds.status === 'ready'"
                  :to="`/${activeBasePath}/search?dataset_id=${ds.dataset_id}`"
                  class="p-1.5 text-slate-400 hover:text-indigo-400 hover:bg-indigo-500/10 rounded-lg transition-colors"
                  title="Search"
                >
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/></svg>
                </router-link>
                <button
                  v-else
                  @click="handleRetry(ds.dataset_id)"
                  class="p-1.5 text-slate-400 hover:text-amber-400 hover:bg-amber-500/10 rounded-lg transition-colors"
                  :title="ds.status === 'indexing' ? 'Restart' : 'Retry'"
                >
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>
                </button>

                <button
                  @click="handleReindex(ds)"
                  :disabled="reindexingMap[ds.dataset_id]"
                  class="p-1.5 text-slate-400 hover:text-sky-400 hover:bg-sky-500/10 rounded-lg transition-colors disabled:opacity-40"
                  title="Re-index"
                >
                  <svg class="w-3.5 h-3.5" :class="{ 'animate-spin': reindexingMap[ds.dataset_id] }" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>
                </button>

                <button
                  @click="openEditModal(ds)"
                  class="p-1.5 text-slate-400 hover:text-amber-400 hover:bg-amber-500/10 rounded-lg transition-colors"
                  title="Edit"
                >
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
                </button>

                <button
                  @click="handleDelete(ds.dataset_id, ds.display_name)"
                  class="p-1.5 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-colors"
                  title="Delete"
                >
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- ================= DETAILED CARDS VIEW ================= -->
    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
      <div
        v-for="ds in paginatedDatasets"
        :key="ds.id"
        class="bg-slate-900/70 border border-slate-800 hover:border-slate-700/80 rounded-2xl p-5 flex flex-col justify-between transition-all group"
      >
        <!-- Top Flowing Section -->
        <div class="flex-1 flex flex-col">
          <!-- Title & Status -->
          <div class="flex items-start justify-between mb-3">
            <div>
              <h3 class="font-bold text-base text-white group-hover:text-indigo-400 transition-colors">
                {{ ds.display_name }}
              </h3>
              <div class="text-xs font-mono text-slate-400 mt-0.5">
                {{ ds.dataset_id }}
              </div>
            </div>

            <!-- Status Badge -->
            <span
              v-if="ds.status === 'ready'"
              class="px-2.5 py-1 text-[11px] font-medium rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 flex items-center space-x-1.5"
            >
              <span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
              <span>Ready</span>
            </span>
            <span
              v-else-if="ds.status === 'indexing'"
              class="px-2.5 py-1 text-[11px] font-medium rounded-full bg-sky-500/10 text-sky-400 border border-sky-500/30 flex items-center space-x-1.5"
            >
              <span class="w-1.5 h-1.5 rounded-full bg-sky-400 animate-ping"></span>
              <span>Indexing ({{ ds.progress_percent }}%)</span>
            </span>
            <span
              v-else-if="ds.status === 'failed'"
              class="px-2.5 py-1 text-[11px] font-medium rounded-full bg-rose-500/10 text-rose-400 border border-rose-500/30 flex items-center space-x-1.5"
            >
              <span class="w-1.5 h-1.5 rounded-full bg-rose-400"></span>
              <span>Failed</span>
            </span>
            <span
              v-else
              class="px-2.5 py-1 text-[11px] font-medium rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/30"
            >
              Pending
            </span>
          </div>

          <!-- Status / Progress Dedicated Consistent Height Row (Prevents Layout Shifting) -->
          <div class="h-9 my-3 flex items-center">
            <!-- Indexing Progress Bar -->
            <div v-if="ds.status === 'indexing'" class="w-full">
              <div class="w-full bg-slate-950 rounded-full h-2 overflow-hidden border border-slate-800">
                <div
                  class="bg-gradient-to-r from-sky-500 to-indigo-500 h-2 rounded-full transition-all duration-300"
                  :style="{ width: `${ds.progress_percent}%` }"
                ></div>
              </div>
              <div class="flex justify-between text-[11px] text-slate-400 mt-1 font-mono">
                <span class="text-sky-400">{{ formatNumber(ds.indexed_rows) }} rows</span>
                <span>{{ ds.progress_percent }}% of {{ formatNumber(ds.total_rows) }}</span>
              </div>
            </div>

            <!-- Ready / Idle State Consistent Row -->
            <div v-else class="w-full flex items-center justify-between text-[11px] text-slate-500 font-mono bg-slate-950/40 px-2.5 py-1 rounded-lg border border-slate-800/60">
              <span class="flex items-center space-x-1.5">
                <span class="w-1.5 h-1.5 rounded-full" :class="ds.status === 'ready' ? 'bg-emerald-400' : (ds.status === 'failed' ? 'bg-rose-400' : 'bg-amber-400')"></span>
                <span class="capitalize text-slate-400">{{ ds.status === 'ready' ? 'MergeTree Indexed' : ds.status }}</span>
              </span>
              <span class="text-[10px] text-slate-500">{{ ds.indexed_at ? ds.indexed_at.substring(0, 10) : 'Active' }}</span>
            </div>
          </div>

          <!-- Stats Grid -->
          <div class="grid grid-cols-2 gap-2 mb-3 text-xs">
            <div class="bg-slate-950/60 border border-slate-800/80 p-2.5 rounded-xl">
              <span class="text-slate-500 block mb-0.5">Total Rows</span>
              <span class="font-mono font-semibold text-white">{{ formatNumber(ds.total_rows) }}</span>
            </div>
            <div class="bg-slate-950/60 border border-slate-800/80 p-2.5 rounded-xl">
              <span class="text-slate-500 block mb-0.5">ClickHouse Table</span>
              <span class="font-mono text-indigo-300 truncate block" :title="ds.clickhouse_table">{{ ds.clickhouse_table }}</span>
            </div>
          </div>

          <!-- Description Box (Consistent Min-Height Slot) -->
          <div class="min-h-[46px] text-xs rounded-xl p-2.5 mb-3 flex items-center"
            :class="ds.description ? 'bg-slate-950/50 border border-slate-800/90 text-slate-300' : 'bg-slate-950/20 border border-dashed border-slate-800/50 text-slate-600'"
          >
            <p v-if="ds.description" class="text-slate-300 text-xs line-clamp-2" :title="ds.description">
              {{ ds.description }}
            </p>
            <p v-else class="text-[11px] italic text-slate-500">
              No description set • Click Edit to add notes
            </p>
          </div>

          <!-- Configuration Badges (Flexibly occupies middle vertical space) -->
          <div class="space-y-2 mb-3 text-xs flex-1 flex flex-col justify-between">
            <!-- Searchable Columns with Overflow Protection -->
            <div>
              <div class="flex items-center justify-between text-[11px] text-slate-400 mb-1">
                <span>Searchable Fields ({{ ds.indexed_columns?.length || 0 }}):</span>
                <button
                  v-if="(ds.indexed_columns?.length || 0) > 6"
                  type="button"
                  @click.stop="toggleExpandFields(ds.dataset_id)"
                  class="text-[10px] text-indigo-400 hover:text-indigo-300 font-sans transition-colors cursor-pointer"
                >
                  {{ expandedFields[ds.dataset_id] ? 'Collapse' : `+${ds.indexed_columns.length - 6} more` }}
                </button>
              </div>

              <!-- Collapsed / Expanded Pills Container (Consistent min-height for uniform row alignment) -->
              <div
                class="flex flex-wrap gap-1.5 transition-all min-h-[30px]"
                :class="expandedFields[ds.dataset_id] ? 'max-h-36 overflow-y-auto pr-1' : 'max-h-[58px] overflow-hidden'"
              >
                <span
                  v-for="col in (expandedFields[ds.dataset_id] ? ds.indexed_columns : ds.indexed_columns?.slice(0, 6))"
                  :key="col"
                  class="text-[11px] font-mono px-2 py-0.5 rounded-md bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 truncate max-w-[140px]"
                  :title="col"
                >
                  {{ col }}
                </span>

                <button
                  v-if="!expandedFields[ds.dataset_id] && (ds.indexed_columns?.length || 0) > 6"
                  type="button"
                  @click.stop="toggleExpandFields(ds.dataset_id)"
                  class="text-[10px] font-mono px-2 py-0.5 rounded-md bg-slate-800 text-slate-400 hover:text-indigo-300 hover:bg-slate-700 cursor-pointer border border-slate-700/60 transition-colors"
                  :title="ds.indexed_columns?.slice(6).join(', ')"
                >
                  +{{ ds.indexed_columns.length - 6 }} more...
                </button>
              </div>
            </div>

            <!-- Sorting & Output Summary Grid -->
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
              <div class="bg-slate-950/40 border border-slate-800/70 p-2 rounded-lg text-[11px]">
                <span class="text-slate-500 block mb-0.5">Default Order:</span>
                <span class="font-mono text-amber-300 truncate block">
                  {{ ds.order_by_columns?.[0] ? `${ds.order_by_columns[0]} (${(ds.order_by_direction || 'asc').toUpperCase()})` : 'Auto (Default)' }}
                </span>
              </div>
              <div class="bg-slate-950/40 border border-slate-800/70 p-2 rounded-lg text-[11px]">
                <span class="text-slate-500 block mb-0.5">Visible Output Fields:</span>
                <span class="font-mono text-purple-300 truncate block">
                  {{ ds.display_columns?.length ? `${ds.display_columns.length} columns` : 'All Columns' }}
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- Bottom Anchored Section: File Path/Hash Box + Card Actions (100% Aligned Across Cards in the Same Row) -->
        <div class="mt-auto pt-2 space-y-3">
          <!-- File Path & SHA-256 Hash Box -->
          <div class="bg-slate-950/50 border border-slate-800/90 rounded-xl divide-y divide-slate-800/70 overflow-hidden">
            <!-- File Path Row -->
            <div class="flex items-center space-x-2 px-2.5 py-2">
              <svg class="w-3.5 h-3.5 shrink-0 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7a2 2 0 012-2h4l2 2h8a2 2 0 012 2v7a2 2 0 01-2 2H5a2 2 0 01-2-2V7z"/></svg>
              <span class="flex-1 text-[11px] text-slate-400 font-mono truncate" :title="ds.file_path">
                {{ ds.file_path }}
              </span>
              <button
                @click="copyText(ds.file_path, 'File path')"
                class="shrink-0 hover:text-indigo-400 text-slate-500 p-0.5 rounded transition-colors"
                title="Copy file path"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
                </svg>
              </button>
            </div>

            <!-- SHA-256 Hash Row -->
            <div v-if="ds.file_hash" class="flex items-center space-x-2 px-2.5 py-2 bg-emerald-500/5">
              <svg class="w-3.5 h-3.5 shrink-0 text-emerald-500/80" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/></svg>
              <span class="shrink-0 text-[10px] font-semibold text-emerald-500/80 uppercase tracking-wide">SHA-256</span>
              <span class="flex-1 text-[11px] text-emerald-300/90 font-mono truncate" :title="ds.file_hash">
                {{ ds.file_hash.substring(0, 20) }}…
              </span>
              <button
                @click="copyText(ds.file_hash, 'SHA-256 hash')"
                class="shrink-0 hover:text-emerald-300 text-emerald-500/70 p-0.5 rounded transition-colors"
                title="Copy full SHA-256 hash"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
                </svg>
              </button>
            </div>
          </div>

          <!-- Card Actions (Responsive Row) -->
          <div class="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-slate-800/80">
            <div class="flex items-center space-x-2">
              <router-link
                :to="`/${activeBasePath}/search?dataset_id=${ds.dataset_id}`"
                v-if="ds.status === 'ready'"
                class="text-xs text-indigo-400 hover:text-indigo-300 font-medium flex items-center space-x-1.5 py-1 px-2 rounded-lg hover:bg-indigo-500/10 transition-colors"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
                </svg>
                <span>Search</span>
              </router-link>
              <button
                v-else
                @click="handleRetry(ds.dataset_id)"
                class="text-xs text-amber-400 hover:text-amber-300 font-medium flex items-center space-x-1.5 py-1 px-2 rounded-lg hover:bg-amber-500/10 transition-colors"
                :title="ds.status === 'indexing' ? 'Click to restart indexing if stuck or interrupted' : 'Start / Retry indexing'"
              >
                <svg v-if="ds.status === 'indexing'" class="w-3 h-3 text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
                </svg>
                <span>{{ ds.status === 'indexing' ? 'Restart' : 'Retry' }}</span>
              </button>
            </div>

            <div class="flex items-center space-x-1.5">
              <!-- Re-index Button -->
              <button
                @click="handleReindex(ds)"
                :disabled="reindexingMap[ds.dataset_id]"
                class="px-2.5 py-1.5 bg-slate-800/90 hover:bg-slate-700 text-sky-300 hover:text-sky-200 rounded-lg text-xs font-medium flex items-center space-x-1.5 transition-colors border border-slate-700/60 disabled:opacity-50 cursor-pointer"
                title="Re-stream and re-index dataset from Parquet file"
              >
                <svg class="w-3.5 h-3.5" :class="{ 'animate-spin': reindexingMap[ds.dataset_id] }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
                </svg>
                <span>Re-index</span>
              </button>

              <!-- Edit Button -->
              <button
                @click="openEditModal(ds)"
                class="px-2.5 py-1.5 bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 hover:text-white rounded-lg text-xs font-medium flex items-center space-x-1.5 transition-colors border border-indigo-500/30"
                title="Edit dataset name, searchable fields, order by, display columns, and description"
              >
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/>
                </svg>
                <span>Edit</span>
              </button>

              <!-- Delete Button -->
              <button
                @click="handleDelete(ds.dataset_id, ds.display_name)"
                class="text-xs text-slate-500 hover:text-rose-400 p-1.5 rounded-lg hover:bg-rose-500/10 transition-colors"
                title="Delete dataset and drop ClickHouse table"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/>
                </svg>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ================= PAGINATION CONTROLS ================= -->
    <div
      v-if="filteredDatasets.length > 0"
      class="bg-slate-900/60 border border-slate-800/80 rounded-2xl p-3.5 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs"
    >
      <div class="flex items-center space-x-3 text-slate-400 font-mono text-[11px]">
        <span>
          Showing
          <strong class="text-white">{{ (dsCurrentPage - 1) * dsPageSize + 1 }}</strong>
          to
          <strong class="text-white">{{ Math.min(dsCurrentPage * dsPageSize, filteredDatasets.length) }}</strong>
          of
          <strong class="text-white">{{ filteredDatasets.length }}</strong>
          datasets
        </span>
        <span class="text-slate-700">|</span>
        <div class="flex items-center space-x-1.5">
          <span>Per page:</span>
          <select
            v-model.number="dsPageSize"
            class="px-2 py-1 bg-slate-950 border border-slate-800 rounded-lg text-white font-mono text-xs focus:border-indigo-500"
          >
            <option :value="6">6</option>
            <option :value="12">12</option>
            <option :value="24">24</option>
            <option :value="48">48</option>
          </select>
        </div>
      </div>

      <div class="flex items-center space-x-1">
        <!-- First -->
        <button
          @click="dsCurrentPage = 1"
          :disabled="dsCurrentPage <= 1"
          class="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
          title="First page"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 19l-7-7 7-7m8 14l-7-7 7-7"/>
          </svg>
        </button>

        <!-- Prev -->
        <button
          @click="dsCurrentPage--"
          :disabled="dsCurrentPage <= 1"
          class="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
          title="Previous page"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"/>
          </svg>
        </button>

        <!-- Page Numbers -->
        <div class="flex items-center space-x-1">
          <template v-for="p in dsTotalPages" :key="p">
            <button
              v-if="p === 1 || p === dsTotalPages || (p >= dsCurrentPage - 1 && p <= dsCurrentPage + 1)"
              @click="dsCurrentPage = p"
              :class="p === dsCurrentPage
                ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/30'
                : 'text-slate-400 hover:text-white hover:bg-slate-800'"
              class="w-7 h-7 rounded-lg text-xs font-mono font-semibold transition-all"
            >
              {{ p }}
            </button>
            <span
              v-else-if="p === dsCurrentPage - 2 || p === dsCurrentPage + 2"
              class="text-slate-600 text-xs px-0.5"
            >…</span>
          </template>
        </div>

        <!-- Next -->
        <button
          @click="dsCurrentPage++"
          :disabled="dsCurrentPage >= dsTotalPages"
          class="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
          title="Next page"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
          </svg>
        </button>

        <!-- Last -->
        <button
          @click="dsCurrentPage = dsTotalPages"
          :disabled="dsCurrentPage >= dsTotalPages"
          class="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
          title="Last page"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 5l7 7-7 7M5 5l7 7-7 7"/>
          </svg>
        </button>
      </div>
    </div>

    <!-- ================= MULTI-STEP IMPORT WIZARD MODAL (NO OVERFLOW) ================= -->
    <teleport to="body">
      <div
        v-if="showModal"
        class="fixed inset-0 z-[9999] flex items-center justify-center p-3 sm:p-6 bg-black/80 backdrop-blur-xl"
      >
        <div
          class="bg-slate-900 border border-slate-700/80 rounded-2xl w-full max-w-4xl max-h-[90vh] flex flex-col shadow-2xl overflow-hidden"
        >
        <!-- Modal Fixed Header -->
        <div class="shrink-0 p-5 border-b border-slate-800 flex items-center justify-between bg-slate-900">
          <div class="flex items-center space-x-3">
            <div class="p-2.5 bg-indigo-500/10 text-indigo-400 rounded-xl">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"/>
              </svg>
            </div>
            <div>
              <h2 class="text-lg font-bold text-white">Parquet Dataset Ingestion Wizard</h2>
              <p class="text-xs text-slate-400 mt-0.5">Stream large local Parquet files into ClickHouse with custom search indexing</p>
            </div>
          </div>
          <button
            @click="closeImportModal"
            class="text-slate-400 hover:text-white p-1 rounded-lg transition-colors"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
            </svg>
          </button>
        </div>

        <!-- Wizard Stepper Navigation Bar -->
        <div class="shrink-0 px-6 py-2.5 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between text-xs">
          <div class="flex items-center space-x-6">
            <!-- Step 1 Indicator -->
            <div
              class="flex items-center space-x-2"
              :class="wizardStep === 1 ? 'text-indigo-400 font-bold' : (wizardStep > 1 ? 'text-emerald-400' : 'text-slate-500')"
            >
              <div
                class="w-6 h-6 rounded-full flex items-center justify-center text-xs font-mono font-bold border"
                :class="wizardStep === 1 ? 'border-indigo-500 bg-indigo-500/20 text-indigo-400' : (wizardStep > 1 ? 'border-emerald-500 bg-emerald-500/20 text-emerald-400' : 'border-slate-700 bg-slate-800 text-slate-500')"
              >
                <svg v-if="wizardStep > 1" class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/></svg>
                <span v-else>1</span>
              </div>
              <span>Select File</span>
            </div>

            <div class="w-8 h-px bg-slate-800"></div>

            <!-- Step 2 Indicator -->
            <div
              class="flex items-center space-x-2"
              :class="wizardStep === 2 ? 'text-indigo-400 font-bold' : (wizardStep > 2 ? 'text-emerald-400' : 'text-slate-500')"
            >
              <div
                class="w-6 h-6 rounded-full flex items-center justify-center text-xs font-mono font-bold border"
                :class="wizardStep === 2 ? 'border-indigo-500 bg-indigo-500/20 text-indigo-400' : (wizardStep > 2 ? 'border-emerald-500 bg-emerald-500/20 text-emerald-400' : 'border-slate-700 bg-slate-800 text-slate-500')"
              >
                <svg v-if="wizardStep > 2" class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/></svg>
                <span v-else>2</span>
              </div>
              <span>Inspect & Verify</span>
            </div>

            <div class="w-8 h-px bg-slate-800"></div>

            <!-- Step 3 Indicator -->
            <div
              class="flex items-center space-x-2"
              :class="wizardStep === 3 ? 'text-indigo-400 font-bold' : 'text-slate-500'"
            >
              <div
                class="w-6 h-6 rounded-full flex items-center justify-center text-xs font-mono font-bold border"
                :class="wizardStep === 3 ? 'border-indigo-500 bg-indigo-500/20 text-indigo-400' : 'border-slate-700 bg-slate-800 text-slate-500'"
              >
                3
              </div>
              <span>Configure Indexing</span>
            </div>
          </div>

          <div class="text-[11px] text-slate-500 font-mono">
            Step {{ wizardStep }} of 3
          </div>
        </div>

        <!-- Scrollable Modal Content Body -->
        <div class="flex-1 overflow-y-auto p-6 space-y-5">
          <!-- ================= STEP 1: SELECT FILE ================= -->
          <div v-if="wizardStep === 1" class="space-y-4">
            <div class="flex items-center justify-between">
              <div>
                <h3 class="text-sm font-bold text-white">Choose a Local Parquet File</h3>
                <p class="text-xs text-slate-400">Select one of the files detected on disk, or enter an arbitrary local path below.</p>
              </div>
              <div class="relative w-64">
                <input
                  v-model="fileSearchQuery"
                  type="text"
                  placeholder="Filter files..."
                  class="w-full px-3 py-1.5 bg-slate-950 border border-slate-700 rounded-lg text-white text-xs focus:outline-none focus:border-indigo-500 font-mono"
                />
              </div>
            </div>

            <!-- Discovered Local Files List -->
            <div class="space-y-2 max-h-72 overflow-y-auto pr-1">
              <div
                v-for="f in filteredLocalFiles"
                :key="f.path"
                @click="selectLocalFile(f)"
                :class="[
                  selectedFileItem?.path === f.path
                    ? 'border-indigo-500 bg-indigo-950/40 shadow-lg shadow-indigo-500/10'
                    : 'border-slate-800 bg-slate-950/60 hover:border-slate-700 hover:bg-slate-900/60',
                  'p-3.5 rounded-xl border cursor-pointer transition-all flex items-center justify-between group'
                ]"
              >
                <div class="flex items-center space-x-3 min-w-0">
                  <div
                    class="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
                    :class="selectedFileItem?.path === f.path ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-400 group-hover:text-indigo-400'"
                  >
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
                    </svg>
                  </div>
                  <div class="min-w-0">
                    <div class="flex items-center space-x-2">
                      <span class="text-xs font-mono font-bold text-white truncate">{{ f.filename }}</span>
                      <span
                        v-if="isFileAlreadyImported(f)"
                        class="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                      >
                        Imported
                      </span>
                    </div>
                    <div class="text-[11px] text-slate-500 font-mono truncate">{{ f.relative_path || f.path }}</div>
                  </div>
                </div>

                <div class="flex items-center space-x-3 shrink-0">
                  <div class="text-right">
                    <span class="text-xs font-mono font-semibold text-slate-300 block">{{ f.size_formatted }}</span>
                    <span class="text-[10px] text-slate-500">{{ f.modified_at || 'Local' }}</span>
                  </div>
                  <div
                    class="w-5 h-5 rounded-full border flex items-center justify-center"
                    :class="selectedFileItem?.path === f.path ? 'border-indigo-500 bg-indigo-600 text-white' : 'border-slate-700 bg-slate-800 text-transparent'"
                  >
                    <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>
                  </div>
                </div>
              </div>
            </div>

            <!-- Custom Path Toggle / Input -->
            <div class="pt-3 border-t border-slate-800/80">
              <label class="block text-xs font-semibold text-slate-300 mb-1.5">Or specify a custom path manually:</label>
              <input
                v-model="customPathInput"
                @input="onCustomPathInput"
                type="text"
                placeholder="e.g., C:\datasets\dump.parquet or /data/custom.parquet"
                class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 text-xs font-mono"
              />
            </div>

            <div
              v-if="inspectError"
              class="p-3 bg-rose-500/15 border border-rose-500/30 rounded-xl text-xs text-rose-300"
            >
              {{ inspectError }}
            </div>
          </div>

          <!-- ================= STEP 2: INSPECT & VERIFY ================= -->
          <div v-if="wizardStep === 2" class="space-y-4">
            <div v-if="datasetStore.isInspecting" class="py-12 text-center space-y-3">
              <div class="inline-block animate-spin w-8 h-8 border-4 border-indigo-500 border-t-transparent rounded-full"></div>
              <p class="text-sm text-slate-300 font-medium">Computing SHA-256 and analyzing Parquet metadata...</p>
              <p class="text-xs text-slate-500">Checking row counts, data types, and previewing record samples</p>
            </div>

            <div v-else-if="datasetStore.inspectionResult" class="space-y-4">
              <!-- SHA-256 Checksum Card -->
              <div class="p-3.5 bg-slate-950 border border-indigo-500/30 rounded-xl space-y-1.5">
                <div class="flex items-center justify-between">
                  <div class="flex items-center space-x-2">
                    <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
                    <span class="text-xs font-semibold text-slate-300">Cryptographic Checksum (SHA-256):</span>
                  </div>
                  <button
                    @click="copyText(datasetStore.inspectionResult.sha256_hash)"
                    class="text-xs text-indigo-400 hover:text-indigo-300 font-medium flex items-center space-x-1"
                  >
                    <span>Copy Hash</span>
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
                    </svg>
                  </button>
                </div>
                <div class="font-mono text-xs text-emerald-400 bg-slate-900/90 p-2 rounded-lg break-all select-all border border-slate-800">
                  {{ datasetStore.inspectionResult.sha256_hash }}
                </div>
              </div>

              <!-- Duplicate File Warning if already imported -->
              <div
                v-if="datasetStore.inspectionResult.is_already_imported"
                class="p-4 bg-amber-500/15 border border-amber-500/40 rounded-xl space-y-2"
              >
                <div class="flex items-center space-x-2 text-amber-400 font-bold text-xs">
                  <svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/>
                  </svg>
                  <span>Duplicate File Detected (Already Imported)</span>
                </div>
                <p class="text-xs text-slate-300 leading-relaxed">
                  This exact Parquet file (SHA-256 match) is already indexed in ClickHouse as
                  <span class="font-bold text-white">{{ datasetStore.inspectionResult.existing_display_name }}</span>
                  (ID: <code class="font-mono text-amber-300 text-[11px] bg-slate-950 px-1 py-0.5 rounded">{{ datasetStore.inspectionResult.existing_dataset_id }}</code>).
                  Re-importing the same dataset is disabled to prevent duplicate data parts.
                </p>
                <div class="pt-1 flex flex-wrap items-center gap-2">
                  <router-link
                    :to="`/${activeBasePath}/search?dataset_id=${datasetStore.inspectionResult.existing_dataset_id}`"
                    @click="closeImportModal"
                    class="px-3.5 py-1.5 bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 border border-amber-500/40 rounded-lg text-xs font-semibold transition-colors flex items-center space-x-1"
                  >
                    <span>Search Existing Dataset</span>
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
                    </svg>
                  </router-link>
                  <button
                    type="button"
                    @click="editExistingFromDuplicate(datasetStore.inspectionResult.existing_dataset_id)"
                    class="px-3.5 py-1.5 bg-indigo-600/30 hover:bg-indigo-600/50 text-indigo-300 border border-indigo-500/40 rounded-lg text-xs font-semibold transition-colors flex items-center space-x-1"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/>
                    </svg>
                    <span>Edit Existing Dataset</span>
                  </button>
                </div>
              </div>

              <!-- Metadata Metrics 4-Box Grid -->
              <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                <div class="bg-slate-950/70 border border-slate-800 p-3 rounded-xl">
                  <span class="text-[11px] text-slate-500 block mb-0.5">Total Records</span>
                  <span class="text-sm font-mono font-bold text-indigo-400">{{ formatNumber(datasetStore.inspectionResult.total_rows) }}</span>
                </div>
                <div class="bg-slate-950/70 border border-slate-800 p-3 rounded-xl">
                  <span class="text-[11px] text-slate-500 block mb-0.5">Disk File Size</span>
                  <span class="text-sm font-mono font-bold text-white">{{ datasetStore.inspectionResult.file_size_formatted }}</span>
                </div>
                <div class="bg-slate-950/70 border border-slate-800 p-3 rounded-xl">
                  <span class="text-[11px] text-slate-500 block mb-0.5">Total Columns</span>
                  <span class="text-sm font-mono font-bold text-purple-400">{{ datasetStore.inspectionResult.columns.length }} Cols</span>
                </div>
                <div class="bg-slate-950/70 border border-slate-800 p-3 rounded-xl">
                  <span class="text-[11px] text-slate-500 block mb-0.5">Last Modified</span>
                  <span class="text-xs font-mono text-slate-300 block truncate" :title="datasetStore.inspectionResult.modified_at">{{ datasetStore.inspectionResult.modified_at }}</span>
                </div>
              </div>

              <!-- Editable Dataset ID & Display Name & Description -->
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 p-3.5 bg-slate-950/50 border border-slate-800 rounded-xl">
                <div>
                  <label class="block text-xs font-semibold text-slate-300 mb-1">Dataset Identifier (Slug):</label>
                  <input
                    v-model="newDatasetId"
                    type="text"
                    required
                    placeholder="bank_mellat"
                    class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-lg text-white text-xs font-mono focus:outline-none focus:border-indigo-500"
                  />
                  <p class="text-[10px] text-slate-500 mt-1">Unique alphanumeric identifier for API queries.</p>
                </div>
                <div>
                  <label class="block text-xs font-semibold text-slate-300 mb-1">Display Name:</label>
                  <input
                    v-model="newDisplayName"
                    type="text"
                    required
                    placeholder="Bank Mellat Dataset"
                    class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-lg text-white text-xs focus:outline-none focus:border-indigo-500"
                  />
                  <p class="text-[10px] text-slate-500 mt-1">Human-friendly name shown in dashboard.</p>
                </div>
                <div class="sm:col-span-2">
                  <label class="block text-xs font-semibold text-slate-300 mb-1">Description / Notes (Optional):</label>
                  <textarea
                    v-model="newDescription"
                    rows="2"
                    placeholder="Optional notes or context about this dataset..."
                    class="w-full px-3 py-2 bg-slate-900 border border-slate-700 rounded-lg text-white text-xs focus:outline-none focus:border-indigo-500 resize-none"
                  ></textarea>
                </div>
              </div>

              <!-- Live Data Preview Table (First 5 Rows) -->
              <div v-if="datasetStore.inspectionResult.preview_rows?.length" class="space-y-2">
                <div class="flex items-center justify-between">
                  <span class="text-xs font-semibold text-slate-300">Live Sample Data Preview (First {{ datasetStore.inspectionResult.preview_rows.length }} Records):</span>
                  <span class="text-[11px] text-slate-500">Extracted directly from Parquet header</span>
                </div>
                <div class="bg-slate-950 border border-slate-800 rounded-xl overflow-x-auto max-h-48">
                  <table class="w-full text-left text-xs">
                    <thead class="bg-slate-900 text-slate-400 font-mono text-[11px] border-b border-slate-800 sticky top-0">
                      <tr>
                        <th v-for="c in datasetStore.inspectionResult.columns" :key="c.name" class="py-2 px-3 whitespace-nowrap">
                          {{ c.name }}
                        </th>
                      </tr>
                    </thead>
                    <tbody class="divide-y divide-slate-800/80 font-mono text-[11px]">
                      <tr v-for="(row, rIdx) in datasetStore.inspectionResult.preview_rows" :key="rIdx" class="hover:bg-slate-900/40">
                        <td
                          v-for="c in datasetStore.inspectionResult.columns"
                          :key="c.name"
                          @click="copyText(String(row[c.name] ?? ''), c.name)"
                          class="py-1.5 px-3 whitespace-nowrap text-slate-300 max-w-xs truncate cursor-pointer hover:bg-indigo-500/15 hover:text-white transition-colors select-none"
                          :title="`Click to copy: ${row[c.name] ?? ''}`"
                        >
                          {{ row[c.name] ?? '-' }}
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>

          <!-- ================= STEP 3: CONFIGURE INDEXING ================= -->
          <div v-if="wizardStep === 3" class="space-y-4">
            <!-- Search & Filter Controls -->
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h3 class="text-sm font-bold text-white">Select Columns for Search Indexing</h3>
                <p class="text-xs text-slate-400">ClickHouse creates Bloom filter skip indexes and fast query paths for selected columns.</p>
              </div>
              <div class="flex items-center space-x-2">
                <button
                  type="button"
                  @click="smartSelectColumns"
                  class="px-2.5 py-1 bg-indigo-600/20 hover:bg-indigo-600/30 border border-indigo-500/40 text-indigo-300 text-xs rounded-lg transition-colors flex items-center space-x-1.5"
                >
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
                  <span>Smart Select</span>
                </button>
                <button
                  type="button"
                  @click="selectAllColumns"
                  class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded-lg transition-colors"
                >
                  Select All
                </button>
                <button
                  type="button"
                  @click="selectedColumns = []"
                  class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded-lg transition-colors"
                >
                  Clear All
                </button>
              </div>
            </div>

            <!-- Primary ORDER BY Key Selector & Direction -->
            <div class="p-3.5 bg-slate-950 border border-indigo-500/30 rounded-xl space-y-2">
              <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <span class="text-xs font-semibold text-white block">Primary Physical Sorting Key (ClickHouse ORDER BY):</span>
                  <p class="text-[11px] text-slate-400">The most frequently filtered search field for maximum throughput.</p>
                </div>
                <div class="flex items-center space-x-2">
                  <select
                    v-model="primaryKeyColumn"
                    class="px-3 py-1.5 bg-slate-900 border border-slate-700 rounded-lg text-indigo-300 text-xs font-mono focus:outline-none focus:border-indigo-500"
                  >
                    <option value="">Auto (First selected column)</option>
                    <option
                      v-for="c in selectedColumns"
                      :key="c"
                      :value="c"
                    >
                      {{ c }}
                    </option>
                  </select>
                  <button
                    type="button"
                    @click="newOrderByDirection = (newOrderByDirection === 'asc' ? 'desc' : 'asc')"
                    class="px-2.5 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-lg text-slate-200 text-xs font-mono font-bold"
                  >
                    {{ newOrderByDirection.toUpperCase() }} {{ newOrderByDirection === 'asc' ? '↑' : '↓' }}
                  </button>
                </div>
              </div>
            </div>

            <!-- Columns Grid List -->
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-64 overflow-y-auto p-1 bg-slate-950/60 rounded-xl border border-slate-800">
              <div
                v-for="col in datasetStore.inspectionResult.columns"
                :key="col.name"
                @click="toggleColumn(col.name)"
                :class="[
                  selectedColumns.includes(col.name)
                    ? 'bg-indigo-950/30 border-indigo-500/60 text-white'
                    : 'bg-slate-900/40 border-slate-800/80 text-slate-400 hover:border-slate-700',
                  'p-3 rounded-xl border cursor-pointer transition-all flex items-center justify-between'
                ]"
              >
                <div class="flex items-center space-x-2.5 min-w-0">
                  <input
                    type="checkbox"
                    :checked="selectedColumns.includes(col.name)"
                    @click.stop="toggleColumn(col.name)"
                    class="rounded-md shrink-0 cursor-pointer"
                  />
                  <div class="min-w-0">
                    <div class="flex items-center space-x-1.5">
                      <span class="text-xs font-mono font-medium truncate">{{ col.name }}</span>
                      <span v-if="primaryKeyColumn === col.name" class="text-[9px] bg-amber-500/20 text-amber-300 px-1 py-0.2 rounded font-sans">ORDER BY</span>
                    </div>
                    <div class="text-[10px] text-slate-500 font-mono">{{ col.clickhouse_type }}</div>
                  </div>
                </div>

                <div v-if="col.sample_values?.length" class="text-[11px] text-slate-500 truncate max-w-[120px] font-mono text-right" :title="col.sample_values.join(', ')">
                  {{ col.sample_values[0] }}
                </div>
              </div>
            </div>

            <!-- Visible Output Display Columns -->
            <div class="p-3.5 bg-slate-950 border border-purple-500/30 rounded-xl space-y-3">
              <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <span class="text-xs font-semibold text-white block">Fields Visible in Search Output (Display Columns):</span>
                  <p class="text-[11px] text-slate-400">Specify columns returned in queries. If empty, all columns are visible.</p>
                </div>
                <div class="flex items-center space-x-2">
                  <button
                    type="button"
                    @click="newDisplayColumns = datasetStore.inspectionResult.columns.map(c => c.name)"
                    class="px-2.5 py-1 bg-purple-600/20 hover:bg-purple-600/30 border border-purple-500/40 text-purple-300 text-xs rounded-lg transition-colors"
                  >
                    All Columns
                  </button>
                  <button
                    type="button"
                    @click="newDisplayColumns = [...selectedColumns]"
                    class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded-lg transition-colors"
                  >
                    Match Searchable
                  </button>
                  <button
                    type="button"
                    @click="newDisplayColumns = []"
                    class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded-lg transition-colors"
                  >
                    Clear (All)
                  </button>
                </div>
              </div>

              <div class="flex flex-wrap gap-1.5 max-h-32 overflow-y-auto p-1 bg-slate-900/50 rounded-lg border border-slate-800">
                <span
                  v-for="col in datasetStore.inspectionResult.columns"
                  :key="col.name"
                  @click="toggleNewDisplayColumn(col.name)"
                  :class="[
                    (newDisplayColumns.length === 0 || newDisplayColumns.includes(col.name))
                      ? 'bg-purple-950/40 border-purple-500/50 text-white'
                      : 'bg-slate-900 border-slate-800 text-slate-500',
                    'px-2 py-1 rounded-md border text-xs font-mono cursor-pointer transition-colors flex items-center space-x-1.5'
                  ]"
                >
                  <span>{{ col.name }}</span>
                  <svg v-if="newDisplayColumns.includes(col.name)" class="w-3 h-3 text-purple-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/></svg>
                </span>
              </div>
            </div>

            <!-- Target ClickHouse Table Summary Banner -->
            <div class="p-3 bg-slate-950/90 border border-slate-800 rounded-xl flex items-center justify-between text-xs">
              <div class="flex items-center space-x-2">
                <span class="text-slate-400">Target Table:</span>
                <code class="font-mono text-indigo-400 font-bold bg-indigo-950/60 px-2 py-0.5 rounded">ds_{{ newDatasetId || 'dataset' }}</code>
              </div>
              <div class="text-slate-400 font-mono">
                <span class="text-white font-bold">{{ selectedColumns.length }}</span> of {{ datasetStore.inspectionResult.columns.length }} columns indexed
              </div>
            </div>
          </div>
        </div>

        <!-- Modal Fixed Footer Controls -->
        <div class="shrink-0 p-4 border-t border-slate-800 bg-slate-900 flex items-center justify-between">
          <div>
            <button
              v-if="wizardStep > 1"
              type="button"
              @click="wizardStep--"
              class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-medium transition-colors"
            >
              Back
            </button>
          </div>

          <div class="flex items-center space-x-3">
            <button
              type="button"
              @click="closeImportModal"
              class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white rounded-xl text-xs font-medium transition-colors"
            >
              Cancel
            </button>

            <!-- Step 1 Button: Inspect & Next -->
            <button
              v-if="wizardStep === 1"
              type="button"
              @click="goToInspectionStep"
              :disabled="!effectiveFilePath"
              class="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold rounded-xl shadow-lg shadow-indigo-600/25 disabled:opacity-50 transition-all flex items-center space-x-1.5"
            >
              <span>Inspect File & Next</span>
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
              </svg>
            </button>

            <!-- Step 2 Button: Continue to Indexing -->
            <button
              v-if="wizardStep === 2"
              type="button"
              @click="goToIndexingStep"
              :disabled="!newDatasetId || !newDisplayName || datasetStore.isInspecting || datasetStore.inspectionResult?.is_already_imported"
              class="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold rounded-xl shadow-lg shadow-indigo-600/25 disabled:opacity-50 transition-all flex items-center space-x-1.5"
            >
              <span>Configure Indexes</span>
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"/>
              </svg>
            </button>

            <!-- Step 3 Button: Start Ingestion -->
            <button
              v-if="wizardStep === 3"
              type="button"
              @click="handleCreateDataset"
              :disabled="datasetStore.isCreating || selectedColumns.length === 0"
              class="px-6 py-2.5 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white text-xs font-bold rounded-xl shadow-lg shadow-indigo-600/25 disabled:opacity-50 flex items-center space-x-2 transition-all"
            >
              <span v-if="datasetStore.isCreating" class="animate-spin w-4 h-4 border-2 border-white border-t-transparent rounded-full"></span>
              <span>{{ datasetStore.isCreating ? 'Creating Table & Indexing...' : 'Start Ingestion in ClickHouse' }}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  </teleport>

  <!-- ================= EDIT DATASET MODAL ================= -->
  <teleport to="body">
    <div
      v-if="showEditModal"
      class="fixed inset-0 z-[9999] flex items-center justify-center p-3 sm:p-6 bg-black/80 backdrop-blur-xl"
    >
      <div
        class="bg-slate-900 border border-slate-700/80 rounded-2xl w-full max-w-4xl max-h-[90vh] flex flex-col shadow-2xl overflow-hidden"
      >
        <!-- Modal Fixed Header -->
        <div class="shrink-0 p-5 border-b border-slate-800 flex items-center justify-between bg-slate-900">
          <div class="flex items-center space-x-3">
            <div class="p-2.5 bg-indigo-500/10 text-indigo-400 rounded-xl">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/>
              </svg>
            </div>
            <div>
              <h2 class="text-lg font-bold text-white">Edit Dataset: {{ editingDataset?.display_name }}</h2>
              <p class="text-xs text-slate-400 font-mono mt-0.5">ID: {{ editingDataset?.dataset_id }} | Table: {{ editingDataset?.clickhouse_table }}</p>
            </div>
          </div>
          <button
            @click="closeEditModal"
            class="text-slate-400 hover:text-white p-1 rounded-lg transition-colors"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
            </svg>
          </button>
        </div>

        <!-- Navigation Tabs for Editing -->
        <div class="shrink-0 px-4 sm:px-6 bg-slate-950/80 border-b border-slate-800 flex space-x-2 overflow-x-auto text-xs py-2">
          <button
            type="button"
            @click="editTab = 'general'"
            :class="[
              editTab === 'general' ? 'bg-indigo-600/20 text-indigo-400 border-indigo-500/40' : 'text-slate-400 hover:text-slate-200 border-transparent',
              'px-3.5 py-1.5 rounded-lg border font-medium transition-colors shrink-0 flex items-center space-x-1.5'
            ]"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"/><circle cx="12" cy="12" r="3"/></svg>
            <span>General & File</span>
          </button>
          <button
            type="button"
            @click="editTab = 'searchable'"
            :class="[
              editTab === 'searchable' ? 'bg-indigo-600/20 text-indigo-400 border-indigo-500/40' : 'text-slate-400 hover:text-slate-200 border-transparent',
              'px-3.5 py-1.5 rounded-lg border font-medium transition-colors shrink-0 flex items-center space-x-1.5'
            ]"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/></svg>
            <span>Searchable Fields</span>
            <span class="px-1.5 py-0.2 rounded text-[10px] bg-indigo-500/30 text-indigo-300 font-mono">{{ editIndexedColumns.length }}</span>
          </button>
          <button
            type="button"
            @click="editTab = 'order'"
            :class="[
              editTab === 'order' ? 'bg-indigo-600/20 text-indigo-400 border-indigo-500/40' : 'text-slate-400 hover:text-slate-200 border-transparent',
              'px-3.5 py-1.5 rounded-lg border font-medium transition-colors shrink-0 flex items-center space-x-1.5'
            ]"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 4h13M3 8h9m-9 4h6m4 0l4-4m0 0l4 4m-4-4v12"/></svg>
            <span>Order By</span>
            <span v-if="editOrderByColumn" class="px-1.5 py-0.2 rounded text-[10px] bg-amber-500/20 text-amber-300 font-mono">{{ editOrderByColumn }}</span>
          </button>
          <button
            type="button"
            @click="editTab = 'display'"
            :class="[
              editTab === 'display' ? 'bg-indigo-600/20 text-indigo-400 border-indigo-500/40' : 'text-slate-400 hover:text-slate-200 border-transparent',
              'px-3.5 py-1.5 rounded-lg border font-medium transition-colors shrink-0 flex items-center space-x-1.5'
            ]"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"/></svg>
            <span>Visible Output Fields</span>
            <span class="px-1.5 py-0.2 rounded text-[10px] bg-purple-500/20 text-purple-300 font-mono">{{ editDisplayColumns.length ? editDisplayColumns.length : 'All' }}</span>
          </button>
        </div>

        <!-- Scrollable Edit Form Body -->
        <div class="flex-1 overflow-y-auto p-5 sm:p-6 space-y-4">
          <!-- Validation / Error Alert Box -->
          <div
            v-if="editError"
            class="p-3 bg-rose-500/15 border border-rose-500/30 rounded-xl text-xs text-rose-300 flex items-start space-x-2"
          >
            <svg class="w-4 h-4 text-rose-400 shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
            </svg>
            <span>{{ editError }}</span>
          </div>

          <!-- TAB 1: GENERAL & FILE INFO -->
          <div v-if="editTab === 'general'" class="space-y-4">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  Display Name: <span class="text-rose-400">*</span>
                </label>
                <input
                  v-model="editDisplayName"
                  type="text"
                  required
                  placeholder="e.g. Bank Mellat Dataset"
                  class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-xs focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">Dataset Identifier (Slug):</label>
                <input
                  :value="editingDataset?.dataset_id"
                  disabled
                  class="w-full px-3.5 py-2.5 bg-slate-950/60 border border-slate-800 rounded-xl text-slate-400 text-xs font-mono cursor-not-allowed"
                />
              </div>
            </div>

            <!-- Parquet File Path with Validation Checker -->
            <div>
              <div class="flex items-center justify-between mb-1.5">
                <label class="block text-xs font-semibold text-slate-300">
                  Parquet File Path: <span class="text-rose-400">*</span>
                </label>
                <button
                  type="button"
                  @click="checkEditFilePath"
                  :disabled="isCheckingPath"
                  class="text-xs text-indigo-400 hover:text-indigo-300 flex items-center space-x-1"
                >
                  <span v-if="isCheckingPath" class="animate-spin w-3 h-3 border border-indigo-400 border-t-transparent rounded-full"></span>
                  <span>{{ isCheckingPath ? 'Checking...' : 'Check & Verify File' }}</span>
                </button>
              </div>
              <div class="flex space-x-2">
                <input
                  v-model="editFilePath"
                  type="text"
                  required
                  placeholder="C:\...\file.parquet or ./parquets/file.parquet"
                  class="flex-1 px-3.5 py-2.5 bg-slate-950 border rounded-xl text-white text-xs font-mono focus:outline-none"
                  :class="[
                    pathCheckResult === 'valid' ? 'border-emerald-500/60 focus:border-emerald-500' :
                    pathCheckResult === 'invalid' ? 'border-rose-500/60 focus:border-rose-500' :
                    'border-slate-700 focus:border-indigo-500'
                  ]"
                />
              </div>
              <!-- File Checker feedback pill -->
              <div v-if="pathCheckMessage" class="mt-2 text-xs flex items-center space-x-1.5"
                :class="pathCheckResult === 'valid' ? 'text-emerald-400' : 'text-rose-400'"
              >
                <svg v-if="pathCheckResult === 'valid'" class="w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/></svg>
                <svg v-else class="w-3.5 h-3.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/></svg>
                <span>{{ pathCheckMessage }}</span>
              </div>
            </div>

            <!-- Description (Optional) -->
            <div>
              <div class="flex items-center justify-between mb-1.5">
                <label class="block text-xs font-semibold text-slate-300">Description / Notes (Optional):</label>
                <span class="text-[10px] text-slate-500">{{ editDescription.length }}/2000 chars</span>
              </div>
              <textarea
                v-model="editDescription"
                rows="3"
                maxlength="2000"
                placeholder="Optional notes or documentation for this dataset..."
                class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-xs focus:outline-none focus:border-indigo-500 resize-none leading-relaxed"
              ></textarea>
            </div>

            <!-- Metadata info box -->
            <div class="p-3 bg-slate-950/60 border border-slate-800 rounded-xl grid grid-cols-2 sm:grid-cols-4 gap-2 text-center text-xs">
              <div class="p-2">
                <span class="text-slate-500 text-[10px] block">Total Rows</span>
                <span class="font-mono font-bold text-white">{{ formatNumber(editingDataset?.total_rows) }}</span>
              </div>
              <div class="p-2">
                <span class="text-slate-500 text-[10px] block">File Size</span>
                <span class="font-mono font-bold text-indigo-300">{{ formatBytes(editingDataset?.file_size_bytes) }}</span>
              </div>
              <div class="p-2">
                <span class="text-slate-500 text-[10px] block">Total Columns</span>
                <span class="font-mono font-bold text-purple-300">{{ availableEditColumns.length }} cols</span>
              </div>
              <div class="p-2">
                <span class="text-slate-500 text-[10px] block">Status</span>
                <span class="font-mono font-bold capitalize" :class="editingDataset?.status === 'ready' ? 'text-emerald-400' : 'text-amber-400'">
                  {{ editingDataset?.status }}
                </span>
              </div>
            </div>
          </div>

          <!-- TAB 2: SEARCHABLE FIELDS -->
          <div v-if="editTab === 'searchable'" class="space-y-4">
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h4 class="text-xs font-bold text-white">Searchable Columns (Search Index)</h4>
                <p class="text-[11px] text-slate-400">Users and Search APIs can query these specific fields.</p>
              </div>
              <div class="flex items-center space-x-2">
                <button
                  type="button"
                  @click="smartSelectEditColumns"
                  class="px-2.5 py-1 bg-indigo-600/20 hover:bg-indigo-600/30 border border-indigo-500/40 text-indigo-300 text-xs rounded-lg transition-colors flex items-center space-x-1.5"
                >
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
                  <span>Smart Select</span>
                </button>
                <button
                  type="button"
                  @click="editIndexedColumns = availableEditColumns.map(c => c.name)"
                  class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded-lg transition-colors"
                >
                  Select All
                </button>
                <button
                  type="button"
                  @click="editIndexedColumns = []"
                  class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded-lg transition-colors"
                >
                  Clear All
                </button>
              </div>
            </div>

            <!-- Columns Grid List -->
            <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2 max-h-72 overflow-y-auto p-1 bg-slate-950/60 rounded-xl border border-slate-800">
              <div
                v-for="col in availableEditColumns"
                :key="col.name"
                @click="toggleEditIndexedColumn(col.name)"
                :class="[
                  editIndexedColumns.includes(col.name)
                    ? 'bg-indigo-950/30 border-indigo-500/60 text-white'
                    : 'bg-slate-900/40 border-slate-800/80 text-slate-400 hover:border-slate-700',
                  'p-3 rounded-xl border cursor-pointer transition-all flex items-center justify-between'
                ]"
              >
                <div class="flex items-center space-x-2.5 min-w-0">
                  <input
                    type="checkbox"
                    :checked="editIndexedColumns.includes(col.name)"
                    @click.stop="toggleEditIndexedColumn(col.name)"
                    class="rounded-md shrink-0 cursor-pointer"
                  />
                  <div class="min-w-0">
                    <span class="text-xs font-mono font-medium truncate block">{{ col.name }}</span>
                    <span class="text-[10px] text-slate-500 font-mono">{{ col.clickhouse_type || col.type }}</span>
                  </div>
                </div>
              </div>
            </div>

            <div class="p-3 bg-slate-950/90 border border-slate-800 rounded-xl flex items-center justify-between text-xs font-mono">
              <span class="text-slate-400">Total Searchable:</span>
              <span :class="editIndexedColumns.length > 0 ? 'text-indigo-400 font-bold' : 'text-rose-400 font-bold'">
                {{ editIndexedColumns.length }} of {{ availableEditColumns.length }} selected (At least 1 required)
              </span>
            </div>
          </div>

          <!-- TAB 3: ORDER BY FIELDS -->
          <div v-if="editTab === 'order'" class="space-y-4">
            <div>
              <h4 class="text-xs font-bold text-white">Default Sorting Column & Order</h4>
              <p class="text-[11px] text-slate-400">When searches don't specify a custom sort field, ClickHouse orders results by this column.</p>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 p-4 bg-slate-950/60 border border-slate-800 rounded-xl">
              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">Order By Column:</label>
                <select
                  v-model="editOrderByColumn"
                  class="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-white text-xs font-mono focus:border-indigo-500"
                >
                  <option value="">Auto (None / Primary key)</option>
                  <option
                    v-for="col in availableEditColumns"
                    :key="col.name"
                    :value="col.name"
                  >
                    {{ col.name }} ({{ col.clickhouse_type || col.type }})
                  </option>
                </select>
              </div>

              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">Sort Direction:</label>
                <div class="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    @click="editOrderByDirection = 'asc'"
                    :class="[
                      editOrderByDirection === 'asc' ? 'bg-indigo-600 text-white font-bold' : 'bg-slate-900 text-slate-400 border border-slate-700',
                      'py-2 px-3 rounded-xl text-xs transition-colors'
                    ]"
                  >
                    Ascending (ASC) ↑
                  </button>
                  <button
                    type="button"
                    @click="editOrderByDirection = 'desc'"
                    :class="[
                      editOrderByDirection === 'desc' ? 'bg-indigo-600 text-white font-bold' : 'bg-slate-900 text-slate-400 border border-slate-700',
                      'py-2 px-3 rounded-xl text-xs transition-colors'
                    ]"
                  >
                    Descending (DESC) ↓
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- TAB 4: VISIBLE DISPLAY COLUMNS -->
          <div v-if="editTab === 'display'" class="space-y-4">
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h4 class="text-xs font-bold text-white">Fields Visible in Output (Display Columns)</h4>
                <p class="text-[11px] text-slate-400">Specify which fields are returned in search output. If empty or all selected, all fields are visible.</p>
              </div>
              <div class="flex items-center space-x-2">
                <button
                  type="button"
                  @click="editDisplayColumns = availableEditColumns.map(c => c.name)"
                  class="px-2.5 py-1 bg-indigo-600/20 hover:bg-indigo-600/30 border border-indigo-500/40 text-indigo-300 text-xs rounded-lg transition-colors"
                >
                  All Columns
                </button>
                <button
                  type="button"
                  @click="editDisplayColumns = [...editIndexedColumns]"
                  class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded-lg transition-colors"
                >
                  Match Searchable
                </button>
                <button
                  type="button"
                  @click="editDisplayColumns = []"
                  class="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded-lg transition-colors"
                >
                  Clear (All)
                </button>
              </div>
            </div>

            <!-- Columns Grid List -->
            <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2 max-h-72 overflow-y-auto p-1 bg-slate-950/60 rounded-xl border border-slate-800">
              <div
                v-for="col in availableEditColumns"
                :key="col.name"
                @click="toggleEditDisplayColumn(col.name)"
                :class="[
                  (editDisplayColumns.length === 0 || editDisplayColumns.includes(col.name))
                    ? 'bg-purple-950/30 border-purple-500/50 text-white'
                    : 'bg-slate-900/40 border-slate-800/80 text-slate-400 hover:border-slate-700',
                  'p-3 rounded-xl border cursor-pointer transition-all flex items-center justify-between'
                ]"
              >
                <div class="flex items-center space-x-2.5 min-w-0">
                  <input
                    type="checkbox"
                    :checked="editDisplayColumns.length === 0 || editDisplayColumns.includes(col.name)"
                    @click.stop="toggleEditDisplayColumn(col.name)"
                    class="rounded-md shrink-0 cursor-pointer"
                  />
                  <div class="min-w-0">
                    <span class="text-xs font-mono font-medium truncate block">{{ col.name }}</span>
                    <span class="text-[10px] text-slate-500 font-mono">{{ col.clickhouse_type || col.type }}</span>
                  </div>
                </div>
              </div>
            </div>

            <div class="p-3 bg-slate-950/90 border border-slate-800 rounded-xl flex items-center justify-between text-xs font-mono">
              <span class="text-slate-400">Output Columns Mode:</span>
              <span class="text-purple-300 font-bold">
                {{ editDisplayColumns.length === 0 ? 'All Columns (Default)' : `${editDisplayColumns.length} of ${availableEditColumns.length} columns selected` }}
              </span>
            </div>
          </div>
        </div>

        <!-- Modal Fixed Footer Controls -->
        <div class="shrink-0 p-4 border-t border-slate-800 bg-slate-900 flex flex-col-reverse sm:flex-row items-stretch sm:items-center justify-between gap-3">
          <button
            type="button"
            @click="closeEditModal"
            class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white rounded-xl text-xs font-medium transition-colors"
          >
            Cancel
          </button>

          <div class="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
            <!-- Save and Re-index Button -->
            <button
              type="button"
              @click="handleSaveAndReindex"
              :disabled="datasetStore.isUpdating || datasetStore.isReindexing || editIndexedColumns.length === 0"
              class="px-4 py-2.5 bg-sky-600/30 hover:bg-sky-600/50 text-sky-200 border border-sky-500/40 rounded-xl text-xs font-semibold disabled:opacity-50 transition-all flex items-center justify-center space-x-1.5"
              title="Save changes and rebuild ClickHouse table & indexes"
            >
              <svg class="w-3.5 h-3.5" :class="{ 'animate-spin': datasetStore.isReindexing }" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
              </svg>
              <span>Save & Re-index</span>
            </button>

            <!-- Save Changes Button -->
            <button
              type="button"
              @click="handleSaveEdit"
              :disabled="datasetStore.isUpdating || editIndexedColumns.length === 0"
              class="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-indigo-600/25 disabled:opacity-50 transition-all flex items-center justify-center space-x-1.5"
            >
              <span v-if="datasetStore.isUpdating" class="animate-spin w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full"></span>
              <span>{{ datasetStore.isUpdating ? 'Saving Changes...' : 'Save Changes' }}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  </teleport>

  <!-- ================= AUTO-INDEX DIRECTORY MODAL ================= -->
    <teleport to="body">
      <div
        v-if="showAutoIndexModal"
        class="fixed inset-0 z-[9999] flex items-center justify-center p-3 sm:p-6 bg-black/80 backdrop-blur-xl overflow-hidden"
      >
        <div
          class="bg-slate-900 border border-slate-700/80 rounded-2xl w-full max-w-2xl max-h-[90vh] flex flex-col shadow-2xl overflow-hidden"
        >
        <!-- Modal Fixed Header -->
        <div class="shrink-0 p-5 border-b border-slate-800 flex items-center justify-between bg-slate-900">
          <div class="flex items-center space-x-3">
            <div class="p-2.5 bg-sky-500/10 text-sky-400 rounded-xl">
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
              </svg>
            </div>
            <div>
              <h2 class="text-base font-bold text-white">Auto-Index Parquet Directory</h2>
              <p class="text-xs text-slate-400 mt-0.5">Automatically scan disk directory and stream all .parquet files into ClickHouse</p>
            </div>
          </div>
          <button
            @click="closeAutoIndexModal"
            class="text-slate-400 hover:text-white p-1 rounded-lg transition-colors"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
            </svg>
          </button>
        </div>

        <!-- Scrollable Modal Body -->
        <div class="flex-1 overflow-y-auto p-5 sm:p-6 space-y-4">
          <!-- Mode Options -->
          <div class="space-y-3">
            <label class="block text-xs font-semibold text-slate-300">Choose Auto-Index Mode:</label>

            <!-- Option 1: Skip Already Imported (Default/Recommended) -->
            <label
              @click="autoIndexMode = 'skip'"
              class="p-4 rounded-xl border cursor-pointer transition-all flex items-start space-x-3"
              :class="autoIndexMode === 'skip' ? 'bg-sky-950/30 border-sky-500/60 shadow-lg shadow-sky-500/10' : 'bg-slate-950/60 border-slate-800 hover:border-slate-700'"
            >
              <input
                type="radio"
                name="autoIndexMode"
                value="skip"
                :checked="autoIndexMode === 'skip'"
                class="mt-0.5 cursor-pointer text-sky-600"
              />
              <div class="min-w-0 flex-1">
                <div class="flex items-center space-x-2">
                  <span class="text-xs font-bold text-white">Skip Already Indexed Files (Recommended)</span>
                  <span class="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">Default</span>
                </div>
                <p class="text-[11px] text-slate-400 mt-1 leading-relaxed">
                  Only process new, unindexed .parquet files found in the directory. Files already in ClickHouse will be skipped.
                </p>
              </div>
            </label>

            <!-- Option 2: Re-index All Including Existing (Force) -->
            <label
              @click="autoIndexMode = 'force'"
              class="p-4 rounded-xl border cursor-pointer transition-all flex items-start space-x-3"
              :class="autoIndexMode === 'force' ? 'bg-amber-950/30 border-amber-500/60 shadow-lg shadow-amber-500/10' : 'bg-slate-950/60 border-slate-800 hover:border-slate-700'"
            >
              <input
                type="radio"
                name="autoIndexMode"
                value="force"
                :checked="autoIndexMode === 'force'"
                class="mt-0.5 cursor-pointer text-amber-600"
              />
              <div class="min-w-0 flex-1">
                <div class="flex items-center space-x-2">
                  <span class="text-xs font-bold text-white">Re-index All Files (Force Re-index Existing)</span>
                  <span class="px-2 py-0.5 rounded text-[10px] font-semibold bg-amber-500/15 text-amber-400 border border-amber-500/30">Wipe & Re-stream</span>
                </div>
                <p class="text-[11px] text-slate-400 mt-1 leading-relaxed">
                  Processes all files: indexes new files and completely wipes & re-streams already indexed files from scratch.
                </p>
              </div>
            </label>
          </div>

          <!-- Discovered Files List Preview -->
          <div class="space-y-2 pt-2 border-t border-slate-800">
            <div class="flex items-center justify-between text-xs">
              <span class="font-semibold text-slate-300">Files Detected in Directory ({{ datasetStore.localFiles.length }}):</span>
              <span class="text-[11px] font-mono text-slate-500">{{ unindexedLocalFilesCount }} unindexed • {{ importedLocalFilesCount }} already indexed</span>
            </div>

            <div class="space-y-1.5 max-h-48 overflow-y-auto p-1 bg-slate-950/80 rounded-xl border border-slate-800">
              <div
                v-for="file in datasetStore.localFiles"
                :key="file.path"
                class="px-3 py-2 rounded-lg bg-slate-900/60 border border-slate-800/80 flex items-center justify-between text-xs font-mono"
              >
                <div class="flex items-center space-x-2.5 min-w-0 pr-2">
                  <svg class="w-3.5 h-3.5 shrink-0 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
                  <span class="truncate text-slate-200" :title="file.filename">{{ file.filename }}</span>
                </div>

                <div class="flex items-center space-x-2 shrink-0">
                  <span class="text-[11px] text-slate-500">{{ file.size_formatted }}</span>
                  <span
                    v-if="isFileAlreadyImported(file)"
                    class="px-2 py-0.5 rounded text-[10px] font-sans font-semibold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                  >
                    Indexed
                  </span>
                  <span
                    v-else
                    class="px-2 py-0.5 rounded text-[10px] font-sans font-semibold bg-sky-500/15 text-sky-400 border border-sky-500/30"
                  >
                    New
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- Execution Results Summary (if executed) -->
          <div v-if="autoIndexResult" class="p-4 bg-slate-950 border border-sky-500/40 rounded-xl space-y-3">
            <div class="flex items-center justify-between text-xs">
              <span class="font-bold text-white">Auto-Index Completed:</span>
              <span class="font-mono text-sky-400">{{ autoIndexResult.total_scanned }} files scanned</span>
            </div>
            <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center text-xs">
              <div class="p-2 bg-slate-900 rounded-lg">
                <span class="text-slate-500 text-[10px] block">New Queued</span>
                <span class="font-mono font-bold text-emerald-400">{{ autoIndexResult.new_indexed_count }}</span>
              </div>
              <div class="p-2 bg-slate-900 rounded-lg">
                <span class="text-slate-500 text-[10px] block">Reindexed</span>
                <span class="font-mono font-bold text-amber-400">{{ autoIndexResult.reindexed_count }}</span>
              </div>
              <div class="p-2 bg-slate-900 rounded-lg">
                <span class="text-slate-500 text-[10px] block">Skipped</span>
                <span class="font-mono font-bold text-slate-400">{{ autoIndexResult.skipped_count }}</span>
              </div>
              <div class="p-2 bg-slate-900 rounded-lg">
                <span class="text-slate-500 text-[10px] block">Failed</span>
                <span class="font-mono font-bold text-rose-400">{{ autoIndexResult.failed_count }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Modal Fixed Footer -->
        <div class="shrink-0 p-4 border-t border-slate-800 bg-slate-900 flex items-center justify-between">
          <button
            type="button"
            @click="closeAutoIndexModal"
            class="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-medium transition-colors"
          >
            {{ autoIndexResult ? 'Close' : 'Cancel' }}
          </button>

          <button
            v-if="!autoIndexResult"
            type="button"
            @click="executeAutoIndexAll"
            :disabled="isAutoIndexing || datasetStore.localFiles.length === 0"
            class="px-6 py-2.5 bg-gradient-to-r from-sky-600 to-indigo-600 hover:from-sky-500 hover:to-indigo-500 text-white text-xs font-bold rounded-xl shadow-lg shadow-sky-600/25 disabled:opacity-50 flex items-center space-x-2 transition-all"
          >
            <span v-if="isAutoIndexing" class="animate-spin w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full"></span>
            <span>{{ isAutoIndexing ? 'Auto-Indexing Files...' : 'Start Auto-Indexing' }}</span>
          </button>
        </div>
      </div>
    </div>
  </teleport>
</div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { useDatasetStore } from '../stores/datasets'
import { useToast } from '../composables/useToast'
import { useConfirm } from '../composables/useConfirm'

const route = useRoute()
const datasetStore = useDatasetStore()
const { success, error: toastError } = useToast()
const { ask } = useConfirm()

const activeBasePath = computed(() => {
  return route.params.basePath || localStorage.getItem('xrecon_base_path') || 'dash'
})

const showModal = ref(false)
const wizardStep = ref(1) // 1: Select File, 2: Inspect & Verify, 3: Configure Indexing
const fileSearchQuery = ref('')
const selectedFileItem = ref(null)
const customPathInput = ref('')
const inspectError = ref('')

const newDatasetId = ref('')
const newDisplayName = ref('')
const newDescription = ref('')
const selectedColumns = ref([])
const primaryKeyColumn = ref('')
const newOrderByDirection = ref('asc')
const newDisplayColumns = ref([])

// Card Searchable Fields Expansion State
const expandedFields = ref({})
const toggleExpandFields = (datasetId) => {
  expandedFields.value[datasetId] = !expandedFields.value[datasetId]
}

// Dataset Grid Search & Filter state
const datasetSearch = ref('')
const datasetStatusFilter = ref('all')
const datasetSortBy = ref('created_at')

// View Mode & Pagination
const dsViewMode = ref('compact') // 'compact' | 'detailed'
const dsCurrentPage = ref(1)
const dsPageSize = ref(12)

const filteredDatasets = computed(() => {
  let list = datasetStore.datasets || []
  const q = datasetSearch.value.trim().toLowerCase()
  if (q) {
    list = list.filter((d) =>
      d.display_name.toLowerCase().includes(q) ||
      d.dataset_id.toLowerCase().includes(q) ||
      (d.description && d.description.toLowerCase().includes(q))
    )
  }
  if (datasetStatusFilter.value !== 'all') {
    list = list.filter((d) => d.status === datasetStatusFilter.value)
  }
  if (datasetSortBy.value === 'name') {
    list = [...list].sort((a, b) => a.display_name.localeCompare(b.display_name))
  } else if (datasetSortBy.value === 'rows') {
    list = [...list].sort((a, b) => (b.total_rows || 0) - (a.total_rows || 0))
  } else if (datasetSortBy.value === 'size') {
    list = [...list].sort((a, b) => (b.file_size_bytes || 0) - (a.file_size_bytes || 0))
  }
  return list
})

const dsTotalPages = computed(() => Math.max(1, Math.ceil(filteredDatasets.value.length / dsPageSize.value)))

const paginatedDatasets = computed(() => {
  const start = (dsCurrentPage.value - 1) * dsPageSize.value
  return filteredDatasets.value.slice(start, start + dsPageSize.value)
})

// Reset page when filters change
watch([datasetSearch, datasetStatusFilter, datasetSortBy, dsPageSize, dsViewMode], () => {
  dsCurrentPage.value = 1
})

// Metrics computed for Hero Bar
const readyDatasetsCount = computed(() => {
  return datasetStore.datasets.filter((d) => d.status === 'ready').length
})

const totalRowsCount = computed(() => {
  return datasetStore.datasets.reduce((acc, d) => acc + (Number(d.total_rows) || 0), 0)
})

const totalSizeBytes = computed(() => {
  return datasetStore.datasets.reduce((acc, d) => acc + (Number(d.file_size_bytes) || 0), 0)
})

// Reindexing state map per dataset_id
const reindexingMap = ref({})

// Edit Modal State
const showEditModal = ref(false)
const editingDataset = ref(null)
const editTab = ref('general') // general | searchable | order | display
const editDisplayName = ref('')
const editDescription = ref('')
const editFilePath = ref('')
const editIndexedColumns = ref([])
const editOrderByColumn = ref('')
const editOrderByDirection = ref('asc')
const editDisplayColumns = ref([])
const editError = ref('')
const isCheckingPath = ref(false)
const pathCheckResult = ref(null) // null | 'valid' | 'invalid'
const pathCheckMessage = ref('')

let pollTimer = null

onMounted(async () => {
  await loadData()
  await datasetStore.fetchLocalFiles()
  await datasetStore.fetchDetectedUnindexed()
  // Poll progress for indexing datasets
  pollTimer = setInterval(() => {
    const hasIndexing = datasetStore.datasets.some(
      (d) => d.status === 'indexing' || d.status === 'pending'
    )
    if (hasIndexing) {
      datasetStore.fetchDatasets()
    }
  }, 3000)
})

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})

const loadData = async () => {
  await datasetStore.fetchDatasets()
  await datasetStore.fetchDetectedUnindexed()
}

// Auto-Detect Banner State & Actions
const isAutoDetectDismissed = ref(sessionStorage.getItem('xrecon_dismiss_autodetect') === 'true')
const isQuickIndexingFile = ref(false)

const dismissAutoDetect = () => {
  isAutoDetectDismissed.value = true
  sessionStorage.setItem('xrecon_dismiss_autodetect', 'true')
}

const quickIndexSingleDetected = async (file) => {
  isQuickIndexingFile.value = true
  const res = await datasetStore.quickIndexFile(file.file_path)
  isQuickIndexingFile.value = false
  if (res.success) {
    success(`فایل "${file.filename}" با موفقیت در صف استریم و ایندکس قرار گرفت!`)
    await datasetStore.fetchDetectedUnindexed()
  } else {
    toastError(res.error || 'خطا در ثبت ایندکس فایل')
  }
}

const openWizardWithFile = async (file) => {
  openImportModal()
  customPathInput.value = file.file_path
  selectedFileItem.value = null
  await goToInspectionStep()
}

const quickIndexAllDetected = async () => {
  autoIndexMode.value = 'skip'
  await executeAutoIndexAll()
  await datasetStore.fetchDetectedUnindexed()
}

const filteredLocalFiles = computed(() => {
  const q = fileSearchQuery.value.trim().toLowerCase()
  if (!q) return datasetStore.localFiles
  return datasetStore.localFiles.filter((f) =>
    f.filename.toLowerCase().includes(q) || f.path.toLowerCase().includes(q)
  )
})

const effectiveFilePath = computed(() => {
  if (customPathInput.value.trim()) return customPathInput.value.trim()
  return selectedFileItem.value?.relative_path || selectedFileItem.value?.path || ''
})

const availableEditColumns = computed(() => {
  return editingDataset.value?.schema_info || []
})

const isFileAlreadyImported = (fileItem) => {
  if (!fileItem || !datasetStore.datasets) return false
  return datasetStore.datasets.some(
    (d) => d.file_path === fileItem.path || d.file_path === fileItem.relative_path
  )
}

// Auto-Index Directory Modal state
const showAutoIndexModal = ref(false)
const autoIndexMode = ref('skip') // 'skip' | 'force'
const autoIndexResult = ref(null)
const isAutoIndexing = ref(false)

const openAutoIndexModal = async () => {
  autoIndexResult.value = null
  autoIndexMode.value = 'skip'
  showAutoIndexModal.value = true
  await datasetStore.fetchLocalFiles()
}

const closeAutoIndexModal = () => {
  showAutoIndexModal.value = false
  autoIndexResult.value = null
}

const importedLocalFilesCount = computed(() => {
  return (datasetStore.localFiles || []).filter((f) => isFileAlreadyImported(f)).length
})

const unindexedLocalFilesCount = computed(() => {
  const total = datasetStore.localFiles?.length || 0
  return Math.max(0, total - importedLocalFilesCount.value)
})

const executeAutoIndexAll = async () => {
  isAutoIndexing.value = true
  autoIndexResult.value = null

  const skip = autoIndexMode.value === 'skip'
  const force = autoIndexMode.value === 'force'

  const res = await datasetStore.autoIndexAll({
    skip_already_imported: skip,
    force_reindex_existing: force,
  })

  isAutoIndexing.value = false

  if (res.success) {
    autoIndexResult.value = res.data
    success(
      `Auto-index complete: ${res.data.new_indexed_count} new queued, ${res.data.reindexed_count} re-indexing, ${res.data.skipped_count} skipped.`
    )
  } else {
    toastError(res.error || 'Auto-indexing failed')
  }
}

const openImportModal = () => {
  showModal.value = true
  wizardStep.value = 1
  inspectError.value = ''
  fileSearchQuery.value = ''
  customPathInput.value = ''
  newDescription.value = ''
  newOrderByDirection.value = 'asc'
  newDisplayColumns.value = []
  selectedFileItem.value = datasetStore.localFiles.length > 0 ? datasetStore.localFiles[0] : null
}

const closeImportModal = () => {
  showModal.value = false
  wizardStep.value = 1
  datasetStore.inspectionResult = null
  selectedColumns.value = []
  primaryKeyColumn.value = ''
  newDescription.value = ''
  newOrderByDirection.value = 'asc'
  newDisplayColumns.value = []
}

const selectLocalFile = (f) => {
  selectedFileItem.value = f
  customPathInput.value = ''
}

const onCustomPathInput = () => {
  selectedFileItem.value = null
}

const goToInspectionStep = async () => {
  if (!effectiveFilePath.value) return
  inspectError.value = ''
  wizardStep.value = 2

  const res = await datasetStore.inspectParquet(effectiveFilePath.value)
  if (res.success) {
    newDatasetId.value = res.data.suggested_dataset_id
    newDisplayName.value = res.data.suggested_display_name
    smartSelectColumns()
  } else {
    inspectError.value = res.error
    wizardStep.value = 1
  }
}

const goToIndexingStep = () => {
  if (!newDatasetId.value || !newDisplayName.value) return
  wizardStep.value = 3
}

const smartSelectColumns = () => {
  if (!datasetStore.inspectionResult) return
  const searchKeywords = ['phone', 'mobile', 'tel', 'national', 'code', 'id', 'card', 'account', 'user', 'name', 'mail']
  const matched = []

  for (const c of datasetStore.inspectionResult.columns) {
    const lower = c.name.toLowerCase()
    if (searchKeywords.some((k) => lower.includes(k))) {
      matched.push(c.name)
    }
  }

  // If no columns matched keyword heuristic, select all columns
  selectedColumns.value = matched.length > 0 ? matched : datasetStore.inspectionResult.columns.map((c) => c.name)

  if (selectedColumns.value.length > 0) {
    primaryKeyColumn.value = selectedColumns.value[0]
  }
}

const selectAllColumns = () => {
  if (datasetStore.inspectionResult) {
    selectedColumns.value = datasetStore.inspectionResult.columns.map((c) => c.name)
  }
}

const toggleColumn = (name) => {
  if (selectedColumns.value.includes(name)) {
    selectedColumns.value = selectedColumns.value.filter((c) => c !== name)
    if (primaryKeyColumn.value === name) {
      primaryKeyColumn.value = selectedColumns.value[0] || ''
    }
  } else {
    selectedColumns.value.push(name)
    if (!primaryKeyColumn.value) {
      primaryKeyColumn.value = name
    }
  }
}

const toggleNewDisplayColumn = (colName) => {
  if (newDisplayColumns.value.length === 0) {
    if (datasetStore.inspectionResult?.columns) {
      newDisplayColumns.value = datasetStore.inspectionResult.columns.map((c) => c.name).filter((c) => c !== colName)
    }
  } else if (newDisplayColumns.value.includes(colName)) {
    newDisplayColumns.value = newDisplayColumns.value.filter((c) => c !== colName)
  } else {
    newDisplayColumns.value.push(colName)
  }
}

const handleCreateDataset = async () => {
  if (!newDatasetId.value || !newDisplayName.value || selectedColumns.value.length === 0) {
    return
  }

  // Ensure primary key is first in indexed_columns so ClickHouse sorts by it
  let orderedCols = [...selectedColumns.value]
  if (primaryKeyColumn.value && orderedCols.includes(primaryKeyColumn.value)) {
    orderedCols = [primaryKeyColumn.value, ...orderedCols.filter((c) => c !== primaryKeyColumn.value)]
  }

  const res = await datasetStore.createDataset({
    dataset_id: newDatasetId.value,
    display_name: newDisplayName.value,
    description: newDescription.value.trim() || null,
    file_path: effectiveFilePath.value,
    indexed_columns: orderedCols,
    order_by_columns: primaryKeyColumn.value ? [primaryKeyColumn.value] : [],
    order_by_direction: newOrderByDirection.value,
    display_columns: newDisplayColumns.value,
  })

  if (res.success) {
    closeImportModal()
  } else {
    inspectError.value = res.error
  }
}

// Edit Modal Functions
const openEditModal = (ds) => {
  editingDataset.value = { ...ds }
  editDisplayName.value = ds.display_name || ''
  editDescription.value = ds.description || ''
  editFilePath.value = ds.file_path || ''
  editIndexedColumns.value = [...(ds.indexed_columns || [])]
  editOrderByColumn.value = ds.order_by_columns?.[0] || ''
  editOrderByDirection.value = ds.order_by_direction || 'asc'
  editDisplayColumns.value = [...(ds.display_columns || [])]
  editTab.value = 'general'
  editError.value = ''
  pathCheckResult.value = null
  pathCheckMessage.value = ''
  showEditModal.value = true
}

const closeEditModal = () => {
  showEditModal.value = false
  editingDataset.value = null
  editError.value = ''
}

const openEditModalForId = (datasetId) => {
  const ds = datasetStore.datasets.find((d) => d.dataset_id === datasetId)
  if (ds) {
    openEditModal(ds)
  }
}

const editExistingFromDuplicate = (datasetId) => {
  closeImportModal()
  openEditModalForId(datasetId)
}

const toggleEditIndexedColumn = (name) => {
  if (editIndexedColumns.value.includes(name)) {
    editIndexedColumns.value = editIndexedColumns.value.filter((c) => c !== name)
    if (editOrderByColumn.value === name) {
      editOrderByColumn.value = editIndexedColumns.value[0] || ''
    }
  } else {
    editIndexedColumns.value.push(name)
    if (!editOrderByColumn.value) {
      editOrderByColumn.value = name
    }
  }
}

const smartSelectEditColumns = () => {
  if (!availableEditColumns.value.length) return
  const searchKeywords = ['phone', 'mobile', 'tel', 'national', 'code', 'id', 'card', 'account', 'user', 'name', 'mail']
  const matched = []

  for (const c of availableEditColumns.value) {
    const lower = c.name.toLowerCase()
    if (searchKeywords.some((k) => lower.includes(k))) {
      matched.push(c.name)
    }
  }

  editIndexedColumns.value = matched.length > 0 ? matched : availableEditColumns.value.map((c) => c.name)
  if (editIndexedColumns.value.length > 0 && !editOrderByColumn.value) {
    editOrderByColumn.value = editIndexedColumns.value[0]
  }
}

const toggleEditDisplayColumn = (colName) => {
  if (editDisplayColumns.value.length === 0) {
    editDisplayColumns.value = availableEditColumns.value.map((c) => c.name).filter((c) => c !== colName)
  } else if (editDisplayColumns.value.includes(colName)) {
    editDisplayColumns.value = editDisplayColumns.value.filter((c) => c !== colName)
  } else {
    editDisplayColumns.value.push(colName)
  }
}

const checkEditFilePath = async () => {
  const path = editFilePath.value.trim()
  if (!path) {
    pathCheckResult.value = 'invalid'
    pathCheckMessage.value = 'Please provide a file path to check.'
    return
  }
  isCheckingPath.value = true
  pathCheckResult.value = null
  pathCheckMessage.value = ''

  const res = await datasetStore.inspectParquet(path)
  isCheckingPath.value = false
  if (res.success) {
    pathCheckResult.value = 'valid'
    pathCheckMessage.value = `Verified: ${formatNumber(res.data.total_rows)} rows (${res.data.file_size_formatted})`
    if (editingDataset.value) {
      editingDataset.value.total_rows = res.data.total_rows
      editingDataset.value.file_size_bytes = res.data.file_size_bytes
      editingDataset.value.schema_info = res.data.columns.map((c) => ({
        name: c.name,
        type: c.type,
        clickhouse_type: c.clickhouse_type,
        nullable: c.nullable,
      }))
    }
  } else {
    pathCheckResult.value = 'invalid'
    pathCheckMessage.value = res.error
  }
}

const handleSaveEdit = async () => {
  if (!editDisplayName.value.trim()) {
    editError.value = 'Display name cannot be empty.'
    editTab.value = 'general'
    return
  }
  if (editIndexedColumns.value.length === 0) {
    editError.value = 'Please select at least 1 searchable indexed column.'
    editTab.value = 'searchable'
    return
  }

  editError.value = ''
  const payload = {
    display_name: editDisplayName.value.trim(),
    description: editDescription.value.trim() || null,
    file_path: editFilePath.value.trim() || undefined,
    indexed_columns: editIndexedColumns.value,
    order_by_columns: editOrderByColumn.value ? [editOrderByColumn.value] : [],
    order_by_direction: editOrderByDirection.value,
    display_columns: editDisplayColumns.value,
  }

  const res = await datasetStore.updateDataset(editingDataset.value.dataset_id, payload)
  if (res.success) {
    closeEditModal()
  } else {
    editError.value = res.error
  }
}

const handleSaveAndReindex = async () => {
  if (!editDisplayName.value.trim()) {
    editError.value = 'Display name cannot be empty.'
    editTab.value = 'general'
    return
  }
  if (editIndexedColumns.value.length === 0) {
    editError.value = 'Please select at least 1 searchable indexed column.'
    editTab.value = 'searchable'
    return
  }

  editError.value = ''
  const payload = {
    display_name: editDisplayName.value.trim(),
    description: editDescription.value.trim() || null,
    file_path: editFilePath.value.trim() || undefined,
    indexed_columns: editIndexedColumns.value,
    order_by_columns: editOrderByColumn.value ? [editOrderByColumn.value] : [],
    order_by_direction: editOrderByDirection.value,
    display_columns: editDisplayColumns.value,
  }

  const res = await datasetStore.updateDataset(editingDataset.value.dataset_id, payload)
  if (res.success) {
    const ds = editingDataset.value
    closeEditModal()
    await handleReindex(ds)
  } else {
    editError.value = res.error
  }
}

const handleReindex = async (ds) => {
  const confirmed = await ask({
    title: 'Re-index Dataset',
    message: `Are you sure you want to re-index dataset "${ds.display_name}"? This will re-stream rows from the local Parquet file into ClickHouse with current configuration.`,
    confirmText: 'Start Re-index',
    type: 'warning',
  })
  if (!confirmed) return

  reindexingMap.value[ds.dataset_id] = true
  const res = await datasetStore.reindexDataset(ds.dataset_id)
  reindexingMap.value[ds.dataset_id] = false
  if (!res.success) {
    toastError(`Re-indexing failed: ${res.error}`)
  } else {
    success(`Re-indexing started for "${ds.display_name}"!`)
  }
}

const handleDelete = async (datasetId, displayName) => {
  const confirmed = await ask({
    title: 'Delete Dataset',
    message: `Are you sure you want to delete dataset "${displayName}" and drop its ClickHouse table? This cannot be undone.`,
    confirmText: 'Delete Permanently',
    type: 'danger',
  })
  if (!confirmed) return

  const res = await datasetStore.deleteDataset(datasetId)
  if (res.success) {
    success(`Dataset "${displayName}" deleted!`)
  } else {
    toastError(res.error || 'Failed to delete dataset')
  }
}

const handleRetry = async (datasetId) => {
  await datasetStore.retryDataset(datasetId)
  success('Ingestion retry started!')
}

const copyText = (text, label = 'Text') => {
  if (!text) return
  navigator.clipboard.writeText(text)
  success(`${label} copied to clipboard!`)
}

const formatNumber = (num) => {
  if (num === null || num === undefined) return '0'
  return Number(num).toLocaleString('en-US')
}

const formatBytes = (bytes) => {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  let b = bytes
  let i = 0
  while (b >= 1024 && i < units.length - 1) {
    b /= 1024
    i++
  }
  return `${b.toFixed(1)} ${units[i]}`
}

// Alias used in compact table view
const formatSize = formatBytes
</script>
