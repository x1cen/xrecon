<template>
  <div class="space-y-6">
    <!-- Page Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight text-white flex items-center gap-3">
          <svg class="w-7 h-7 text-indigo-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 18h.01M8 21h8a2 2 0 002-2V5a2 2 0 00-2-2H8a2 2 0 00-2 2v14a2 2 0 002 2z"/>
          </svg>
          Telegram Bot Integration
        </h1>
        <p class="text-sm text-slate-400 mt-1">
          Manage bot configuration, bot users, activity audit logs, gift promo codes, forced-join channels, and protected search delivery.
        </p>
      </div>

      <!-- Action Buttons -->
      <div class="flex items-center gap-2 flex-wrap sm:flex-nowrap">
        <!-- Live Status Pill -->
        <div
          class="flex items-center gap-2 px-3 py-1 rounded-xl border text-xs font-semibold whitespace-nowrap flex-shrink-0"
          :class="botStore.settings.is_running
            ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
            : 'bg-rose-500/10 border-rose-500/30 text-rose-400'"
        >
          <span
            class="w-2 h-2 rounded-full"
            :class="botStore.settings.is_running ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'"
          ></span>
          <span>{{ botStore.settings.is_running ? 'Bot Running' : 'Bot Stopped' }}</span>
        </div>

        <button
          v-if="activeTab === 'settings'"
          @click="botStore.restartBot"
          :disabled="botStore.isLoading || botStore.isSaving"
          class="px-3 py-1 text-xs font-medium text-slate-300 hover:text-white bg-slate-900 border border-slate-700/80 rounded-xl hover:bg-slate-800 transition-colors flex items-center gap-1.5 whitespace-nowrap flex-shrink-0 disabled:opacity-50"
        >
          <svg class="w-3.5 h-3.5 text-slate-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          <span>Restart Bot</span>
        </button>

        <button
          v-if="activeTab === 'settings' || activeTab === 'datasets' || activeTab === 'forced_join'"
          @click="saveSettings"
          :disabled="botStore.isSaving || !isFormDirty"
          class="px-3.5 py-1 text-xs font-semibold rounded-xl transition-all flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
          :class="isFormDirty && !botStore.isSaving
            ? 'bg-gradient-to-r from-indigo-600 to-indigo-500 hover:from-indigo-500 hover:to-indigo-400 text-white shadow-md shadow-indigo-500/20 cursor-pointer'
            : 'bg-slate-800/80 text-slate-500 border border-slate-700/50 cursor-not-allowed opacity-50 shadow-none'"
        >
          <svg v-if="botStore.isSaving" class="animate-spin w-3.5 h-3.5" viewBox="0 0 24 24" fill="none">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
          </svg>
          <svg v-else class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
          </svg>
          <span>Save Configuration</span>
        </button>
      </div>
    </div>

    <!-- Navigation Tabs -->
    <div class="flex items-center gap-1.5 border-b border-slate-800 pb-2.5 overflow-x-auto">
      <button
        @click="activeTab = 'settings'"
        class="px-3 py-1.5 rounded-xl text-xs font-semibold transition-all flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
        :class="activeTab === 'settings'
          ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/25'
          : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'"
      >
        <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
          <path stroke-linecap="round" stroke-linejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
        </svg>
        <span>Settings &amp; Economy</span>
      </button>

      <button
        @click="switchTab('datasets')"
        class="px-3 py-1.5 rounded-xl text-xs font-semibold transition-all flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
        :class="activeTab === 'datasets'
          ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/25'
          : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'"
      >
        <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M4 7v10c0 2 1.5 3 3.5 3h9c2 0 3.5-1 3.5-3V7c0-2-1.5-3-3.5-3h-9C5.5 4 4 5 4 7z"/>
          <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6-4h6m-6 8h4"/>
        </svg>
        <span>Datasets</span>
        <span
          class="px-1.5 py-0.5 rounded-full text-[10px] font-bold"
          :class="activeTab === 'datasets' ? 'bg-white/20 text-white' : 'bg-slate-800 text-slate-300'"
        >
          {{ (form.allowed_datasets || []).length }}
        </span>
      </button>

      <!-- Dedicated Forced Join Tab (Conditionally active/unlocked when enabled) -->
      <button
        @click="form.forced_join_enabled ? switchTab('forced_join') : info('Forced Join is currently disabled. Toggle it ON in Bot Settings first to activate this tab.')"
        :disabled="!form.forced_join_enabled"
        class="px-3 py-1.5 rounded-xl text-xs font-semibold transition-all flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
        :class="activeTab === 'forced_join'
          ? 'bg-blue-600 text-white shadow-md shadow-blue-600/25'
          : form.forced_join_enabled
            ? 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60 cursor-pointer'
            : 'text-slate-600 opacity-40 cursor-not-allowed bg-slate-900/40 border border-slate-800/40'"
        :title="form.forced_join_enabled ? 'Manage Forced Join Channels, Dedicated Links & Conversion Logs' : 'Forced Join is disabled. Turn it on in Bot Settings first.'"
      >
        <svg v-if="!form.forced_join_enabled" class="w-3.5 h-3.5 text-slate-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
        </svg>
        <svg v-else class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"/>
        </svg>
        <span>Forced Join</span>
        <span
          v-if="form.forced_join_enabled"
          class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"
        ></span>
        <span
          v-else
          class="px-1.5 py-0.5 rounded text-[9px] font-bold bg-slate-800 text-slate-500"
        >
          Off
        </span>
      </button>

      <button
        @click="switchTab('users')"
        class="px-3 py-1.5 rounded-xl text-xs font-semibold transition-all flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
        :class="activeTab === 'users'
          ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/25'
          : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'"
      >
        <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z" />
        </svg>
        <span>Users</span>
        <span
          v-if="botStore.totalUsers > 0"
          class="px-1.5 py-0.5 rounded-full text-[10px] font-bold"
          :class="activeTab === 'users' ? 'bg-white/20 text-white' : 'bg-slate-800 text-slate-300'"
        >
          {{ botStore.totalUsers }}
        </span>
      </button>

      <button
        @click="switchTab('gift_codes')"
        class="px-3 py-1.5 rounded-xl text-xs font-semibold transition-all flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
        :class="activeTab === 'gift_codes'
          ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/25'
          : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'"
      >
        <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M15 5v2m0 4v2m0 4v2M5 5a2 2 0 00-2 2v3a2 2 0 110 4v3a2 2 0 002 2h14a2 2 0 002-2v-3a2 2 0 110-4V7a2 2 0 00-2-2H5z" />
        </svg>
        <span>Gift Codes</span>
        <span
          v-if="botStore.totalGiftCodes > 0"
          class="px-1.5 py-0.5 rounded-full text-[10px] font-bold"
          :class="activeTab === 'gift_codes' ? 'bg-white/20 text-white' : 'bg-slate-800 text-slate-300'"
        >
          {{ botStore.totalGiftCodes }}
        </span>
      </button>
    </div>

    <!-- ================= TAB 1: SETTINGS & ECONOMY (BALANCED 2 COLUMNS) ================= -->
    <div v-show="activeTab === 'settings'" class="grid grid-cols-1 xl:grid-cols-2 gap-6 items-start">
      <!-- LEFT COLUMN -->
      <div class="space-y-6">
        <!-- 1. Telegram Bot Credentials Card -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div class="flex items-center justify-between pb-4 border-b border-slate-800 mb-5">
            <div class="flex items-center gap-3">
              <div class="w-9 h-9 rounded-xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z"/>
                </svg>
              </div>
              <div>
                <h3 class="text-sm font-bold text-white">Bot Credentials</h3>
                <p class="text-xs text-slate-400">Telegram Bot Token and API Credentials</p>
              </div>
            </div>

            <!-- Enable Toggle -->
            <label class="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" v-model="form.is_enabled" class="sr-only peer" aria-label="Enable main bot">
              <div class="w-11 h-6 bg-slate-800 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-indigo-600"></div>
            </label>
          </div>

          <div class="space-y-4">
            <!-- Bot Token (write-only: stored value never echoed back) -->
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                Bot Token
                <span v-if="botStore.settings.bot_token_masked" class="ml-1.5 text-[10px] font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-1.5 py-0.5 rounded-md font-mono">Stored {{ botStore.settings.bot_token_masked }}</span>
                <span v-else class="text-rose-400">*</span>
              </label>
              <input
                type="password"
                v-model="form.bot_token"
                autocomplete="new-password"
                :placeholder="botStore.settings.bot_token_masked ? '••••••••  (type a new token to replace the stored one)' : '123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ'"
                class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 font-mono"
              />
            </div>

            <!-- API ID & API Hash -->
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  Telegram API ID
                  <span class="text-[10px] text-slate-500 font-normal">(optional)</span>
                </label>
                <input
                  type="number"
                  v-model="form.api_id"
                  placeholder="2040"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 font-mono"
                />
              </div>

              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  Telegram API Hash
                  <span class="text-[10px] text-slate-500 font-normal">(optional)</span>
                </label>
                <input
                  type="password"
                  v-model="form.api_hash"
                  autocomplete="new-password"
                  :placeholder="botStore.settings.api_hash_masked ? `Stored ${botStore.settings.api_hash_masked} — type to replace` : 'b18441a1ff607e10...'"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 font-mono"
                />
              </div>
            </div>

            <!-- Test Connection Button -->
            <div class="pt-2 flex items-center justify-between">
              <button
                type="button"
                @click="runTestConnection"
                :disabled="botStore.isTesting"
                class="px-4 py-2 text-xs font-semibold text-slate-200 bg-slate-800 hover:bg-slate-700/80 rounded-xl transition-colors flex items-center gap-2 border border-slate-700/60 disabled:opacity-50"
              >
                <svg v-if="botStore.isTesting" class="animate-spin w-3.5 h-3.5 text-indigo-400" viewBox="0 0 24 24" fill="none">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                <svg v-else class="w-3.5 h-3.5 text-indigo-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                </svg>
                Test Main Bot
              </button>

              <div v-if="botStore.settings.bot_info?.username" class="text-xs text-slate-400">
                Logged in as <span class="font-mono text-indigo-400">@{{ botStore.settings.bot_info.username }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 2. Wallet & Economy Card -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div class="flex items-center gap-3 pb-4 border-b border-slate-800 mb-5">
            <div class="w-9 h-9 rounded-xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-400">
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <div>
              <h3 class="text-sm font-bold text-white">Wallet &amp; Coin Economy</h3>
              <p class="text-xs text-slate-400">Initial user balance, referral rewards, and search pricing</p>
            </div>
          </div>

          <div class="space-y-4">
            <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  Initial Coins (Start)
                </label>
                <input
                  type="number"
                  min="0"
                  v-model.number="form.initial_user_coins"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-amber-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
                />
              </div>

              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  Referral Reward
                </label>
                <input
                  type="number"
                  min="0"
                  v-model.number="form.referral_reward_coins"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-amber-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
                />
              </div>

              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  Default Visible Field Cost
                </label>
                <input
                  type="number"
                  min="0"
                  v-model.number="form.default_field_cost"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-amber-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
                />
              </div>
            </div>

            <!-- Search Cache & Batch Limits -->
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1 border-t border-slate-800/60">
              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5 flex items-center justify-between">
                  <span>Search Cache Batch Limit</span>
                  <span class="text-[10px] text-amber-400 font-mono">Max Records</span>
                </label>
                <input
                  type="number"
                  min="1"
                  max="100"
                  v-model.number="form.search_cache_max_records"
                  placeholder="15"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-amber-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
                />
                <p class="text-[10px] text-slate-500 mt-1">Max records pre-fetched into 10-minute cache per search query (based on user balance, default: 15)</p>
              </div>

              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5 flex items-center justify-between">
                  <span>Cache Retention</span>
                  <span class="text-[10px] text-amber-400 font-mono">Minutes</span>
                </label>
                <input
                  type="number"
                  min="1"
                  max="1440"
                  v-model.number="form.search_cache_ttl_minutes"
                  placeholder="10"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-amber-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
                />
                <p class="text-[10px] text-slate-500 mt-1">Duration temporary search result records stay valid in Redis cache (default: 10 minutes)</p>
              </div>
            </div>

            <!-- Economy explanation note -->
            <div class="p-3 bg-amber-500/5 border border-amber-500/20 rounded-xl flex items-start gap-2.5 text-xs text-amber-300/90">
              <svg class="w-4 h-4 text-amber-400 shrink-0 mt-0.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <div>
                <span class="font-semibold text-amber-200">Coin Deduction Policy:</span>
                Coins are calculated per page based on the sum of costs of all <strong>Visible Fields</strong> configured for the dataset. Coins are deducted <strong>ONLY</strong> when results are found (<code class="text-amber-200">total &gt; 0</code>). If no results match, 0 coins are charged.
              </div>
            </div>
          </div>
        </div>

        <!-- 3. Anti-Bot Captcha Ladder Card -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div class="flex items-center gap-3 pb-4 border-b border-slate-800 mb-4">
            <div class="w-9 h-9 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400">
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
              </svg>
            </div>
            <div>
              <h3 class="text-sm font-bold text-white">Visual Anti-Bot Verification</h3>
              <p class="text-xs text-slate-400">Pillow-rendered multi-target visual challenge</p>
            </div>
          </div>

          <div class="space-y-3">
            <p class="text-xs text-slate-400 leading-relaxed">
              Users must identify 6 target items from a visual image challenge before executing queries. Progressive timeout penalty applies upon 3 consecutive failures:
            </p>
            <div class="grid grid-cols-3 gap-2 text-center text-xs">
              <div class="p-2.5 rounded-xl bg-slate-950 border border-slate-800">
                <div class="text-purple-400 font-bold">1st Strike</div>
                <div class="text-slate-400 text-[11px] mt-0.5">5 Minutes Lock</div>
              </div>
              <div class="p-2.5 rounded-xl bg-slate-950 border border-slate-800">
                <div class="text-purple-400 font-bold">2nd Strike</div>
                <div class="text-slate-400 text-[11px] mt-0.5">15 Minutes Lock</div>
              </div>
              <div class="p-2.5 rounded-xl bg-slate-950 border border-slate-800">
                <div class="text-rose-400 font-bold">3rd Strike</div>
                <div class="text-slate-400 text-[11px] mt-0.5">60 Minutes Lock</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- RIGHT COLUMN -->
      <div class="space-y-6">
        <!-- 0. Bot Runtime Health & Admin Controls -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div class="flex items-center justify-between pb-4 border-b border-slate-800 mb-5">
            <div class="flex items-center gap-3">
              <div class="w-9 h-9 rounded-xl bg-fuchsia-500/10 border border-fuchsia-500/20 flex items-center justify-center text-fuchsia-400">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                </svg>
              </div>
              <div>
                <h3 class="text-sm font-bold text-white">Bot Runtime &amp; Admin Controls</h3>
                <p class="text-xs text-slate-400">Live 24h telemetry and mass messaging</p>
              </div>
            </div>

            <button
              type="button"
              @click="openBroadcastModal"
              class="px-3.5 py-1.5 text-xs font-semibold text-white bg-fuchsia-600 hover:bg-fuchsia-500 rounded-xl transition-all shadow-md shadow-fuchsia-600/20 flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
            >
              <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M11 5.882V19.24a1.76 1.76 0 01-3.417.592l-2.147-6.15M18 13a3 3 0 100-6M5.436 13.683A4.001 4.001 0 017 6h1.832c4.1 0 7.625-1.234 9.168-3v14c-1.543-1.766-5.067-3-9.168-3H7a3.988 3.988 0 01-1.564-.317z" />
              </svg>
              <span>Broadcast</span>
            </button>
          </div>

          <!-- Runtime event counters -->
          <div class="grid grid-cols-3 sm:grid-cols-5 gap-2 mb-4">
            <div class="p-2.5 bg-slate-950 border border-slate-800 rounded-xl text-center">
              <div class="text-base font-bold text-white">{{ botRuntime.events.messages_received ?? 0 }}</div>
              <div class="text-[9px] text-slate-400 uppercase tracking-wide font-semibold">Messages</div>
            </div>
            <div class="p-2.5 bg-slate-950 border border-slate-800 rounded-xl text-center">
              <div class="text-base font-bold text-emerald-400">{{ botRuntime.events.searches_served ?? 0 }}</div>
              <div class="text-[9px] text-slate-400 uppercase tracking-wide font-semibold">Searches</div>
            </div>
            <div class="p-2.5 bg-slate-950 border border-slate-800 rounded-xl text-center">
              <div class="text-base font-bold text-amber-400">{{ botRuntime.events.coins_spent ?? 0 }}</div>
              <div class="text-[9px] text-slate-400 uppercase tracking-wide font-semibold">Coins Spent</div>
            </div>
            <div class="p-2.5 bg-slate-950 border border-slate-800 rounded-xl text-center">
              <div class="text-base font-bold text-purple-400">{{ botRuntime.events.captcha_challenges ?? 0 }}</div>
              <div class="text-[9px] text-slate-400 uppercase tracking-wide font-semibold">Captchas</div>
            </div>
            <div class="p-2.5 bg-slate-950 border border-slate-800 rounded-xl text-center">
              <div class="text-base font-bold text-rose-400">{{ (botRuntime.events.search_errors ?? 0) + (botRuntime.events.bot_errors ?? 0) }}</div>
              <div class="text-[9px] text-slate-400 uppercase tracking-wide font-semibold">Errors</div>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-500">
            <span>Main bot:
              <span :class="botRuntime.is_running ? 'text-emerald-400 font-semibold' : 'text-rose-400 font-semibold'">
                {{ botRuntime.is_running ? 'running' : 'stopped' }}
              </span>
            </span>
            <span>Result bot:
              <span :class="botRuntime.result_bot_running ? 'text-emerald-400 font-semibold' : 'text-rose-400 font-semibold'">
                {{ botRuntime.result_bot_running ? 'running' : 'stopped' }}
              </span>
            </span>
            <button type="button" @click="fetchRuntimeStats" class="text-indigo-400 hover:text-indigo-300 font-medium ml-auto">Refresh stats</button>
          </div>
        </div>

        <!-- 1. Datasets & Field Pricing Quick Card -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div class="flex items-center justify-between pb-4 border-b border-slate-800 mb-5">
            <div class="flex items-center gap-3">
              <div class="w-9 h-9 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M4 7v10c0 2 1.5 3 3.5 3h9c2 0 3.5-1 3.5-3V7c0-2-1.5-3-3.5-3h-9C5.5 4 4 5 4 7z"/>
                  <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6-4h6m-6 8h4"/>
                </svg>
              </div>
              <div>
                <h3 class="text-sm font-bold text-white">Datasets &amp; Field Pricing</h3>
                <p class="text-xs text-slate-400">Active datasets, searchable fields, and visible field coin costs</p>
              </div>
            </div>

            <button
              type="button"
              @click="switchTab('datasets')"
              class="px-3.5 py-1.5 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-500 rounded-xl transition-all shadow-md shadow-indigo-600/20 flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
            >
              <span>Manage Datasets</span>
              <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7" />
              </svg>
            </button>
          </div>

          <!-- Quick Stats Grid -->
          <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mb-4">
            <div class="p-3 bg-slate-950 border border-slate-800 rounded-xl text-center">
              <div class="text-lg font-bold text-white">{{ readyDatasets.length }}</div>
              <div class="text-[10px] text-slate-400 uppercase tracking-wider font-semibold">Total Ready</div>
            </div>
            <div class="p-3 bg-slate-950 border border-slate-800 rounded-xl text-center">
              <div class="text-lg font-bold text-emerald-400">{{ (form.allowed_datasets || []).length }}</div>
              <div class="text-[10px] text-slate-400 uppercase tracking-wider font-semibold">Bot Active</div>
            </div>
            <div class="p-3 bg-slate-950 border border-slate-800 rounded-xl text-center">
              <div class="text-lg font-bold text-indigo-400">{{ totalSearchableFieldsCount }}</div>
              <div class="text-[10px] text-slate-400 uppercase tracking-wider font-semibold">Searchable</div>
            </div>
            <div class="p-3 bg-slate-950 border border-slate-800 rounded-xl text-center">
              <div class="text-lg font-bold text-amber-400">{{ totalDisplayFieldsCount }}</div>
              <div class="text-[10px] text-slate-400 uppercase tracking-wider font-semibold">Visible Fields</div>
            </div>
          </div>

          <!-- Active Datasets List Preview -->
          <div class="space-y-1.5">
            <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
              Enabled Datasets ({{ (form.allowed_datasets || []).length }} of {{ readyDatasets.length }}):
            </div>
            <div class="flex flex-wrap gap-1.5 max-h-36 overflow-y-auto pr-1">
              <span
                v-for="dsId in (form.allowed_datasets || [])"
                :key="dsId"
                class="px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 text-[11px] text-slate-300 font-mono flex items-center gap-1.5"
              >
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                <span>{{ dsId }}</span>
                <span class="text-amber-400 font-bold font-sans">({{ datasetTotalCost(dsId) }}c/p)</span>
              </span>
              <span v-if="(form.allowed_datasets || []).length === 0" class="text-xs text-slate-500 italic">
                No datasets selected. Click Configure Pricing to enable datasets.
              </span>
            </div>
          </div>
        </div>

        <!-- 2. Result Display Bot (Kurigram) Card -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div class="flex items-center justify-between pb-4 border-b border-slate-800 mb-5">
            <div class="flex items-center gap-3">
              <div class="w-9 h-9 rounded-xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
                </svg>
              </div>
              <div>
                <h3 class="text-sm font-bold text-white">Protected Result Display Bot</h3>
                <p class="text-xs text-slate-400">Separate Kurigram bot with obfuscated link &amp; pagination</p>
              </div>
            </div>

            <!-- Toggle -->
            <label class="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" v-model="form.result_bot_enabled" class="sr-only peer" aria-label="Enable result bot">
              <div class="w-11 h-6 bg-slate-800 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-cyan-600"></div>
            </label>
          </div>

          <div class="space-y-4">
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                Result Bot Token
                <span v-if="botStore.settings.result_bot_token_masked" class="ml-1.5 text-[10px] font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-1.5 py-0.5 rounded-md font-mono">Stored {{ botStore.settings.result_bot_token_masked }}</span>
              </label>
              <input
                type="password"
                v-model="form.result_bot_token"
                autocomplete="new-password"
                :placeholder="botStore.settings.result_bot_token_masked ? '••••••••  (type a new token to replace the stored one)' : '987654321:XYZ-result-bot-token'"
                class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-cyan-500 font-mono"
              />
            </div>

            <div class="p-3 bg-cyan-500/5 border border-cyan-500/20 rounded-xl flex items-start gap-2.5 text-xs text-cyan-300/90">
              <svg class="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <div>
                <span class="font-semibold text-cyan-200">Obfuscated Delivery &amp; Protection:</span>
                Results are delivered with <strong class="text-cyan-200">protect_content=True</strong> (no copy, no forward) via deep link.
              </div>
            </div>

            <!-- Buttons -->
            <div class="flex items-center justify-between pt-1">
              <div class="flex items-center gap-2">
                <button
                  type="button"
                  @click="testResultBot"
                  :disabled="botStore.isTestingResultBot"
                  class="px-3.5 py-2 text-xs font-semibold text-slate-200 bg-slate-800 hover:bg-slate-700/80 rounded-xl transition-colors flex items-center gap-1.5 border border-slate-700/60 disabled:opacity-50"
                >
                  <svg v-if="botStore.isTestingResultBot" class="animate-spin w-3.5 h-3.5 text-cyan-400" viewBox="0 0 24 24" fill="none">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  <svg v-else class="w-3.5 h-3.5 text-cyan-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                  </svg>
                  Test Result Bot
                </button>

                <button
                  type="button"
                  @click="restartResultBot"
                  :disabled="isRestartingResultBot"
                  class="px-3 py-2 text-xs font-medium text-slate-300 hover:text-white bg-slate-950 border border-slate-800 rounded-xl hover:bg-slate-800 transition-colors disabled:opacity-50 whitespace-nowrap"
                >
                  <span v-if="isRestartingResultBot" class="inline-block animate-spin w-3 h-3 border-2 border-slate-500 border-t-transparent rounded-full align-middle mr-1"></span>
                  Restart Instance
                </button>
              </div>

              <div v-if="botStore.settings.result_bot_username" class="text-xs text-slate-400">
                Verified: <span class="font-mono text-cyan-400">@{{ botStore.settings.result_bot_username }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 3. Forced-Join Feature Activation Card -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div class="flex items-center justify-between pb-4 border-b border-slate-800 mb-5">
            <div class="flex items-center gap-3">
              <div class="w-9 h-9 rounded-xl bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
                <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"/>
                </svg>
              </div>
              <div>
                <h3 class="text-sm font-bold text-white">Forced-Join Membership</h3>
                <p class="text-xs text-slate-400">Mandatory channel &amp; group verification</p>
              </div>
            </div>

            <!-- Master Toggle -->
            <label class="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" v-model="form.forced_join_enabled" @change="onForcedJoinToggle" class="sr-only peer" aria-label="Enable forced join">
              <div class="w-11 h-6 bg-slate-800 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
            </label>
          </div>

          <div class="space-y-4">
            <div v-if="form.forced_join_enabled" class="p-3.5 bg-blue-500/10 border border-blue-500/20 rounded-xl space-y-3">
              <div class="flex items-center justify-between text-xs">
                <span class="font-bold text-blue-300 flex items-center gap-1.5">
                  <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                  Forced-Join Tab Unlocked
                </span>
                <span class="font-mono text-slate-400">
                  {{ (form.forced_join_channels || []).length }} Channels Configured
                </span>
              </div>
              <p class="text-xs text-slate-300 leading-relaxed">
                Dedicated bot tokens, automated invite link generation, conversion counters, and verification logs are managed in the <strong>Forced Join</strong> tab.
              </p>
              <button
                type="button"
                @click="switchTab('forced_join')"
                class="w-full py-2 px-3 text-xs font-semibold rounded-xl bg-blue-600 hover:bg-blue-500 text-white shadow-md shadow-blue-600/20 transition-all flex items-center justify-center gap-2"
              >
                <span>Open Forced Join Workspace</span>
                <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M14 5l7 7m0 0l-7 7m7-7H3" />
                </svg>
              </button>
            </div>

            <div v-else class="p-3.5 bg-slate-950 border border-slate-800 rounded-xl space-y-2 text-xs">
              <div class="font-semibold text-slate-400 flex items-center gap-1.5">
                <svg class="w-4 h-4 text-slate-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                </svg>
                Forced Join is Disabled
              </div>
              <p class="text-slate-500 leading-relaxed">
                Toggle this switch ON to activate the <strong>Forced Join</strong> tab and require users to join specific channels before searching.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ================= TAB: DATASETS & PRICING ================= -->
    <div v-show="activeTab === 'datasets'" class="space-y-6">
      <!-- 1. Datasets Summary Metrics Grid -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div class="p-4 bg-slate-900 border border-slate-800 rounded-2xl shadow-sm">
          <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Total Datasets</div>
          <div class="text-xl font-bold text-white mt-1">{{ readyDatasets.length }}</div>
        </div>
        <div class="p-4 bg-slate-900 border border-slate-800 rounded-2xl shadow-sm">
          <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Bot Active</div>
          <div class="text-xl font-bold text-emerald-400 mt-1">{{ (form.allowed_datasets || []).length }}</div>
        </div>
        <div class="p-4 bg-slate-900 border border-slate-800 rounded-2xl shadow-sm">
          <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Searchable Fields</div>
          <div class="text-xl font-bold text-indigo-400 mt-1">{{ totalSearchableFieldsCount }}</div>
        </div>
        <div class="p-4 bg-slate-900 border border-slate-800 rounded-2xl shadow-sm">
          <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Visible Fields</div>
          <div class="text-xl font-bold text-amber-400 mt-1">{{ totalDisplayFieldsCount }}</div>
        </div>
      </div>

      <!-- 2. Toolbar & Bulk Actions Bar -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div class="relative flex-1 min-w-[240px]">
          <input
            type="text"
            v-model="datasetFilterText"
            placeholder="Filter datasets by name or ID..."
            class="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3.5 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
          />
          <svg class="w-4 h-4 text-slate-500 absolute left-3 top-2.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>

        <div class="flex items-center gap-2">
          <button
            type="button"
            @click="selectAllDatasets"
            class="px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white bg-slate-950 border border-slate-800 rounded-xl hover:bg-slate-800 transition-colors whitespace-nowrap"
          >
            Allow All
          </button>
          <button
            type="button"
            @click="deselectAllDatasets"
            class="px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white bg-slate-950 border border-slate-800 rounded-xl hover:bg-slate-800 transition-colors whitespace-nowrap"
          >
            Clear All
          </button>
          <button
            type="button"
            @click="resetToSmartDefaults"
            class="px-3 py-1.5 text-xs font-semibold text-indigo-300 hover:text-indigo-200 bg-indigo-500/10 border border-indigo-500/20 rounded-xl hover:bg-indigo-500/20 transition-colors whitespace-nowrap"
          >
            Smart Defaults
          </button>
        </div>
      </div>

      <!-- 3. Datasets Cards List (Paginated) -->
      <div class="space-y-4">
        <div
          v-for="ds in paginatedReadyDatasets"
          :key="ds.dataset_id"
          class="border rounded-2xl p-5 transition-all shadow-sm"
          :class="isDatasetEnabled(ds.dataset_id)
            ? 'bg-slate-900 border-indigo-500/30'
            : 'bg-slate-900/40 border-slate-800/60 opacity-60'"
        >
          <!-- Dataset Top Header -->
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-800">
            <div class="flex items-center gap-3">
              <input
                type="checkbox"
                :checked="isDatasetEnabled(ds.dataset_id)"
                @change="toggleDataset(ds.dataset_id)"
                class="rounded border-slate-700 bg-slate-800 text-indigo-600 focus:ring-0 cursor-pointer w-4 h-4"
                :aria-label="'Enable dataset ' + ds.dataset_id"
              />
              <div>
                <div class="text-sm font-bold text-white flex items-center gap-2">
                  {{ ds.display_name }}
                  <span class="text-xs font-mono text-slate-400">({{ ds.dataset_id }})</span>
                </div>
                <div class="text-xs text-slate-400 mt-0.5">
                  {{ (ds.total_rows || 0).toLocaleString() }} records • {{ formatBytes(ds.file_size_bytes) }}
                </div>
              </div>
            </div>

            <div class="flex items-center gap-2">
              <span class="px-3 py-1.5 rounded-xl bg-amber-500/10 border border-amber-500/20 text-xs font-bold text-amber-400 font-mono whitespace-nowrap">
                Total Cost: {{ datasetTotalCost(ds.dataset_id) }} coins / page
              </span>
            </div>
          </div>

          <!-- Two Sections: Left = Searchable Fields, Right = Visible Fields + Pricing -->
          <div v-if="isDatasetEnabled(ds.dataset_id)" class="grid grid-cols-1 lg:grid-cols-2 gap-6 pt-4">
            <!-- Section A: Searchable Fields -->
            <div class="space-y-2.5">
              <div class="flex items-center justify-between text-xs">
                <span class="font-bold text-slate-200">
                  Searchable Fields ({{ getSearchableCount(ds) }})
                </span>
                <div class="flex gap-2 text-xs">
                  <button type="button" @click="selectAllFields(ds)" class="text-slate-400 hover:text-white font-medium">All</button>
                  <span class="text-slate-600">•</span>
                  <button type="button" @click="selectSmartFields(ds)" class="text-indigo-400 hover:text-indigo-300 font-medium">Unique IDs</button>
                </div>
              </div>
              <div class="flex flex-wrap gap-1.5 max-h-48 overflow-y-auto p-3 bg-slate-950 rounded-xl border border-slate-800">
                <button
                  v-for="col in (ds.indexed_columns || [])"
                  :key="col"
                  type="button"
                  @click="toggleField(ds.dataset_id, col)"
                  class="px-2.5 py-1 rounded-lg text-xs font-mono transition-all border"
                  :class="isFieldSelected(ds.dataset_id, col)
                    ? 'bg-indigo-600 text-white border-indigo-500'
                    : 'bg-slate-900 text-slate-400 border-slate-800 hover:bg-slate-850'"
                >
                  {{ col }}
                </button>
              </div>
            </div>

            <!-- Section B: Visible Fields + Cost -->
            <div class="space-y-2.5 border-t lg:border-t-0 lg:border-l border-slate-800 pt-4 lg:pt-0 lg:pl-6">
              <div class="flex items-center justify-between text-xs">
                <span class="font-bold text-slate-200">
                  Visible Fields &amp; Pricing ({{ getDisplayCount(ds) }})
                </span>
                <div class="flex gap-2 text-xs">
                  <button type="button" @click="selectAllDisplayFields(ds)" class="text-slate-400 hover:text-white font-medium">All</button>
                  <span class="text-slate-600">•</span>
                  <button type="button" @click="clearDisplayFields(ds)" class="text-slate-400 hover:text-white font-medium">Clear</button>
                </div>
              </div>
              <div class="space-y-1.5 max-h-48 overflow-y-auto p-2 bg-slate-950 rounded-xl border border-slate-800">
                <div
                  v-for="col in allColumnsOf(ds)"
                  :key="col"
                  class="flex items-center justify-between gap-3 p-1.5 rounded-lg hover:bg-slate-900 text-xs"
                >
                  <label class="flex items-center gap-2.5 cursor-pointer flex-1 min-w-0">
                    <input
                      type="checkbox"
                      :checked="isDisplayFieldSelected(ds.dataset_id, col)"
                      @change="toggleDisplayField(ds.dataset_id, col)"
                      class="rounded border-slate-700 bg-slate-800 text-amber-500 focus:ring-0 cursor-pointer w-4 h-4"
                    />
                    <span class="font-mono text-slate-200 truncate" :class="{ 'line-through text-slate-600': !isDisplayFieldSelected(ds.dataset_id, col) }">
                      {{ col }}
                    </span>
                  </label>
                  <div class="flex items-center gap-1.5">
                    <!-- Display alias shown to bot users (default: Title Case of column) -->
                    <input
                      type="text"
                      maxlength="64"
                      :disabled="!isDisplayFieldSelected(ds.dataset_id, col)"
                      :value="getFieldAlias(ds.dataset_id, col)"
                      @input="setFieldAlias(ds.dataset_id, col, $event.target.value)"
                      :placeholder="defaultFieldAlias(col)"
                      title="Alias shown to bot users in results (default: Title Case of column name)"
                      class="w-28 bg-slate-900 border border-slate-800 rounded-lg px-2 py-1 text-[11px] text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 disabled:opacity-30"
                    />
                    <input
                      type="number"
                      min="0"
                      :disabled="!isDisplayFieldSelected(ds.dataset_id, col)"
                      :value="getFieldCost(ds.dataset_id, col)"
                      @input="setFieldCost(ds.dataset_id, col, $event.target.value)"
                      class="w-16 bg-slate-900 border border-slate-800 rounded-lg px-2.5 py-1 text-xs text-white text-center font-mono focus:outline-none focus:border-amber-500 disabled:opacity-30 [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
                    />
                    <span class="text-[10px] text-slate-500">coins</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div v-if="filteredReadyDatasets.length === 0" class="py-12 text-center text-slate-500 text-xs bg-slate-900 border border-slate-800 rounded-2xl">
          No ready datasets found matching your filter.
        </div>

        <!-- Datasets Pagination -->
        <div
          v-if="filteredReadyDatasets.length > datasetPageSize"
          class="bg-slate-900 border border-slate-800 rounded-2xl p-3 px-4 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-400 shadow-sm"
        >
          <div>
            Showing <span class="font-semibold text-white">{{ currentDatasetPage * datasetPageSize + 1 }}</span> to
            <span class="font-semibold text-white">{{ Math.min((currentDatasetPage + 1) * datasetPageSize, filteredReadyDatasets.length) }}</span>
            of <span class="font-semibold text-white">{{ filteredReadyDatasets.length }}</span> datasets
          </div>

          <div class="flex items-center gap-2">
            <button
              @click="changeDatasetPage(-1)"
              :disabled="currentDatasetPage === 0"
              class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-40 whitespace-nowrap"
            >
              Previous
            </button>
            <span class="font-mono">
              Page {{ currentDatasetPage + 1 }} of {{ totalDatasetPages }}
            </span>
            <button
              @click="changeDatasetPage(1)"
              :disabled="currentDatasetPage + 1 >= totalDatasetPages"
              class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-40 whitespace-nowrap"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ================= TAB 2: BOT USERS MANAGEMENT ================= -->
    <div v-show="activeTab === 'users'" class="space-y-4">
      <!-- Toolbar -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-sm flex flex-col md:flex-row items-center justify-between gap-3">
        <div class="flex flex-1 items-center gap-3 w-full md:w-auto">
          <!-- Search input -->
          <div class="relative flex-1 max-w-md">
            <input
              type="text"
              v-model="userSearchQuery"
              @keydown.enter="loadUsers"
              placeholder="Search by User ID, username, or name..."
              class="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3.5 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
            />
            <svg class="w-4 h-4 text-slate-500 absolute left-3 top-2.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>

          <!-- Status Filter -->
          <select
            v-model="userStatusFilter"
            @change="loadUsers"
            class="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-indigo-500"
          >
            <option value="all">All Statuses</option>
            <option value="active">Active Only</option>
            <option value="banned">Banned Only</option>
            <option value="exempt">Exempt from F-Join</option>
          </select>
        </div>

        <div class="flex items-center gap-2 w-full md:w-auto justify-end">
          <button
            @click="loadUsers"
            :disabled="botStore.isLoadingUsers"
            class="p-2 text-slate-400 hover:text-white bg-slate-950 border border-slate-800 rounded-xl hover:bg-slate-800 transition-colors disabled:opacity-50"
            title="Refresh Users"
            aria-label="Refresh Users"
          >
            <svg :class="{ 'animate-spin': botStore.isLoadingUsers }" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
          </button>
        </div>
      </div>

      <!-- Bulk Actions Bar -->
      <div
        v-if="selectedUserIds.length > 0"
        class="bg-indigo-950/40 border border-indigo-500/30 rounded-2xl p-3 px-5 flex flex-wrap items-center justify-between gap-3 shadow-lg"
      >
        <div class="flex items-center gap-2 text-xs font-semibold text-indigo-300">
          <span class="w-2 h-2 rounded-full bg-indigo-400 animate-pulse"></span>
          <span>{{ selectedUserIds.length }} user(s) selected</span>
        </div>

        <div class="flex items-center gap-2 flex-wrap">
          <button
            @click="openBulkCoinsModal"
            class="px-3 py-1.5 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-500 rounded-xl transition-all shadow-md flex items-center gap-1.5 whitespace-nowrap"
          >
            <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
            </svg>
            Adjust Coins
          </button>

          <button
            @click="executeBulkExempt(true)"
            class="px-3 py-1.5 text-xs font-semibold text-emerald-300 bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/30 rounded-xl transition-all flex items-center gap-1.5 whitespace-nowrap"
          >
            Exempt F-Join
          </button>

          <button
            @click="executeBulkExempt(false)"
            class="px-3 py-1.5 text-xs font-semibold text-slate-300 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-xl transition-all flex items-center gap-1.5 whitespace-nowrap"
          >
            Cancel Exemption
          </button>

          <button
            @click="executeBulkBan(true)"
            class="px-3 py-1.5 text-xs font-semibold text-rose-300 bg-rose-500/20 hover:bg-rose-500/30 border border-rose-500/30 rounded-xl transition-all flex items-center gap-1.5 whitespace-nowrap"
          >
            Ban Selected
          </button>

          <button
            @click="executeBulkBan(false)"
            class="px-3 py-1.5 text-xs font-semibold text-emerald-300 bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/30 rounded-xl transition-all flex items-center gap-1.5 whitespace-nowrap"
          >
            Unban Selected
          </button>

          <button
            @click="selectedUserIds = []"
            class="px-2.5 py-1.5 text-xs text-slate-400 hover:text-white hover:bg-slate-800 rounded-xl transition-colors"
          >
            Clear
          </button>
        </div>
      </div>

      <!-- Users Table -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-sm">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-950/70 border-b border-slate-800 text-slate-400 uppercase text-[10px] tracking-wider">
              <tr>
                <th class="py-2.5 px-3 w-10">
                  <input
                    type="checkbox"
                    :checked="isAllUsersSelected"
                    @change="toggleSelectAllUsers"
                    class="rounded border-slate-700 bg-slate-800 text-indigo-600 focus:ring-0 cursor-pointer"
                    aria-label="Select all users"
                  />
                </th>
                <th class="py-2.5 px-3 font-semibold">User ID</th>
                <th class="py-2.5 px-3 font-semibold">Name / Username</th>
                <th class="py-2.5 px-3 font-semibold">Coins Balance</th>
                <th class="py-2.5 px-3 font-semibold">Total Spent</th>
                <th class="py-2.5 px-3 font-semibold">Referrals</th>
                <th class="py-2.5 px-3 font-semibold">F-Join</th>
                <th class="py-2.5 px-3 font-semibold">Datasets</th>
                <th class="py-2.5 px-3 font-semibold">Status</th>
                <th class="py-2.5 px-3 font-semibold">Last Active</th>
                <th class="py-2.5 px-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-800/60">
              <tr
                v-for="u in botStore.users"
                :key="u.user_id"
                class="hover:bg-slate-800/30 transition-colors"
                :class="{ 'bg-rose-500/5': u.is_banned || (u.banned_until && !isExpired(u.banned_until)) }"
              >
                <!-- Checkbox -->
                <td class="py-2.5 px-3">
                  <input
                    type="checkbox"
                    :value="u.user_id"
                    v-model="selectedUserIds"
                    class="rounded border-slate-700 bg-slate-800 text-indigo-600 focus:ring-0 cursor-pointer"
                    :aria-label="'Select user ' + u.user_id"
                  />
                </td>

                <!-- User ID -->
                <td class="py-2.5 px-3 font-mono text-slate-300 whitespace-nowrap">
                  <button
                    type="button"
                    @click="copyText(u.user_id)"
                    class="group inline-flex items-center gap-1.5 px-2 py-1 -mx-2 rounded-lg hover:bg-slate-800 text-indigo-400 hover:text-indigo-300 transition-colors font-mono cursor-pointer"
                    title="Click to copy User ID"
                  >
                    <span>{{ u.user_id }}</span>
                    <svg class="w-3.5 h-3.5 opacity-40 group-hover:opacity-100 transition-opacity" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h8a2 2 0 002-2v-2m-6-12h8a2 2 0 012 2v8m-10-6h6a2 2 0 012 2v6a2 2 0 01-2 2h-6a2 2 0 01-2-2v-6a2 2 0 012-2z" />
                    </svg>
                  </button>
                </td>

                <!-- Name & Username -->
                <td class="py-2.5 px-3">
                  <div class="font-medium text-white">{{ u.first_name || '—' }}</div>
                  <div class="text-[11px] text-slate-500 font-mono">
                    {{ u.username ? '@' + u.username : 'No username' }}
                  </div>
                </td>

                <!-- Coins -->
                <td class="py-2.5 px-3 whitespace-nowrap">
                  <span class="inline-flex items-center gap-1 font-bold text-amber-400">
                    <span class="w-1.5 h-1.5 rounded-full bg-amber-400"></span>
                    {{ u.coins.toLocaleString() }}
                  </span>
                </td>

                <!-- Total Spent -->
                <td class="py-2.5 px-3 text-slate-400 font-mono whitespace-nowrap">
                  {{ u.total_spent_coins.toLocaleString() }}
                </td>

                <!-- Referrals -->
                <td class="py-2.5 px-3">
                  <span class="px-2 py-0.5 rounded-md bg-slate-800 text-slate-300 text-[11px] font-mono">
                    {{ u.referral_count }}
                  </span>
                </td>

                <!-- Forced Join Exemption -->
                <td class="py-2.5 px-3">
                  <span
                    v-if="u.is_exempt_from_forced_join"
                    class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-bold bg-emerald-500/10 border border-emerald-500/20 text-emerald-400"
                  >
                    Exempt
                  </span>
                  <span v-else class="text-slate-500 text-[11px]">Normal</span>
                </td>

                <!-- Allowed Datasets -->
                <td class="py-2.5 px-3">
                  <span
                    v-if="u.allowed_datasets && u.allowed_datasets.length > 0"
                    class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-bold bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 font-mono"
                  >
                    {{ u.allowed_datasets.length }} Datasets
                  </span>
                  <span v-else class="text-slate-400 text-[11px]">All</span>
                </td>

                <!-- Status -->
                <td class="py-2.5 px-3">
                  <span
                    v-if="u.is_banned"
                    class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-bold bg-rose-500/10 border border-rose-500/20 text-rose-400"
                  >
                    Banned
                  </span>
                  <span
                    v-else-if="u.banned_until && !isExpired(u.banned_until)"
                    class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/10 border border-amber-500/20 text-amber-400"
                    :title="'Banned until ' + formatDate(u.banned_until)"
                  >
                    Timed Ban
                  </span>
                  <span
                    v-else
                    class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-bold bg-emerald-500/10 border border-emerald-500/20 text-emerald-400"
                  >
                    Active
                  </span>
                </td>

                <!-- Last Active -->
                <td class="py-2.5 px-3 text-[11px] text-slate-400 whitespace-nowrap">
                  {{ formatDate(u.last_active_at) }}
                </td>

                <!-- Row Actions -->
                <td class="py-2.5 px-3 text-right">
                  <div class="flex items-center justify-end gap-1.5">
                    <!-- Ban / Unban button (depends on user status) -->
                    <button
                      v-if="!u.is_banned"
                      @click="toggleUserBan(u)"
                      class="px-2.5 py-1 text-[11px] font-medium text-rose-300 bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/20 rounded-lg transition-colors whitespace-nowrap"
                      title="Ban this user from the bot"
                    >
                      Ban
                    </button>
                    <button
                      v-else
                      @click="toggleUserBan(u)"
                      class="px-2.5 py-1 text-[11px] font-medium text-emerald-300 bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-500/20 rounded-lg transition-colors whitespace-nowrap"
                      title="Unban this user"
                    >
                      Unban
                    </button>

                    <!-- Logs Button -->
                    <button
                      @click="openUserLogs(u)"
                      class="px-2.5 py-1 text-[11px] font-medium text-cyan-300 bg-cyan-500/10 hover:bg-cyan-500/20 border border-cyan-500/20 rounded-lg transition-colors flex items-center gap-1 whitespace-nowrap"
                      title="View Search & Transaction Logs"
                    >
                      <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                      </svg>
                      Logs
                    </button>

                    <!-- Edit Permissions Button -->
                    <button
                      @click="openEditUser(u)"
                      class="px-2.5 py-1 text-[11px] font-medium text-purple-300 bg-purple-500/10 hover:bg-purple-500/20 border border-purple-500/20 rounded-lg transition-colors flex items-center gap-1 whitespace-nowrap"
                      title="Edit Exemption, Timed Ban & Dataset Restrictions"
                    >
                      <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4" />
                      </svg>
                      Edit
                    </button>

                    <!-- Coins Button -->
                    <button
                      @click="openEditUserCoins(u)"
                      class="px-2.5 py-1 text-[11px] font-medium text-indigo-300 bg-indigo-500/10 hover:bg-indigo-500/20 border border-indigo-500/20 rounded-lg transition-colors whitespace-nowrap"
                      title="Edit Coins"
                    >
                      Coins
                    </button>
                  </div>
                </td>
              </tr>

              <tr v-if="botStore.users.length === 0">
                <td colspan="11" class="py-8 text-center text-slate-500">
                  No bot users found matching your filters.
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Table Pagination -->
        <div class="bg-slate-950/60 border-t border-slate-800 p-3 px-4 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-400">
          <div>
            Showing <span class="font-semibold text-white">{{ userOffset + 1 }}</span> to
            <span class="font-semibold text-white">{{ Math.min(userOffset + userLimit, botStore.totalUsers) }}</span>
            of <span class="font-semibold text-white">{{ botStore.totalUsers }}</span> users
          </div>

          <div class="flex items-center gap-2">
            <button
              @click="changeUserPage(-1)"
              :disabled="userOffset === 0"
              class="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-40 whitespace-nowrap"
            >
              Previous
            </button>
            <span class="text-slate-400 text-xs font-mono">
              Page {{ Math.floor(userOffset / userLimit) + 1 }} of {{ Math.max(1, Math.ceil(botStore.totalUsers / userLimit)) }}
            </span>
            <button
              @click="changeUserPage(1)"
              :disabled="userOffset + userLimit >= botStore.totalUsers"
              class="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-40 whitespace-nowrap"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ================= TAB 3: GIFT CODES MANAGEMENT ================= -->
    <div v-show="activeTab === 'gift_codes'" class="space-y-4">
      <!-- Toolbar -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-sm flex flex-col md:flex-row items-center justify-between gap-3">
        <div class="flex flex-1 items-center gap-3 w-full md:w-auto">
          <div class="relative flex-1 max-w-md">
            <input
              type="text"
              v-model="giftCodeSearchQuery"
              @keydown.enter="giftCodeOffset = 0; loadGiftCodes"
              placeholder="Search gift codes or notes..."
              class="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3.5 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 font-mono"
            />
            <svg class="w-4 h-4 text-slate-500 absolute left-3 top-2.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
        </div>

        <div class="flex items-center gap-2 w-full md:w-auto justify-end">
          <button
            @click="loadGiftCodes"
            :disabled="botStore.isLoadingGiftCodes"
            class="p-2 text-slate-400 hover:text-white bg-slate-950 border border-slate-800 rounded-xl hover:bg-slate-800 transition-colors disabled:opacity-50"
            title="Refresh Codes"
            aria-label="Refresh Codes"
          >
            <svg :class="{ 'animate-spin': botStore.isLoadingGiftCodes }" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
          </button>

          <button
            @click="openCreateGiftCodeModal"
            class="px-4 py-2 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-500 rounded-xl transition-all shadow-md shadow-indigo-600/20 flex items-center gap-1.5 whitespace-nowrap"
          >
            <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            Create Gift Code
          </button>
        </div>
      </div>

      <!-- Gift Codes Table -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-sm">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-950/70 border-b border-slate-800 text-slate-400 uppercase text-[10px] tracking-wider">
              <tr>
                <th class="py-2.5 px-3 font-semibold">Code</th>
                <th class="py-2.5 px-3 font-semibold">Coins Reward</th>
                <th class="py-2.5 px-3 font-semibold">Usage Progress</th>
                <th class="py-2.5 px-3 font-semibold">Expiration</th>
                <th class="py-2.5 px-3 font-semibold">Eligibility</th>
                <th class="py-2.5 px-3 font-semibold">Status</th>
                <th class="py-2.5 px-3 font-semibold">Note</th>
                <th class="py-2.5 px-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-800/60">
              <tr
                v-for="code in botStore.giftCodes"
                :key="code.id"
                class="hover:bg-slate-800/30 transition-colors"
              >
                <!-- Code -->
                <td class="py-2.5 px-3">
                  <div class="flex items-center gap-2">
                    <span class="font-mono font-bold text-white text-xs bg-slate-950 px-2.5 py-1 rounded-lg border border-slate-800">
                      {{ code.code }}
                    </span>
                    <button
                      @click="copyText(code.code)"
                      class="text-slate-500 hover:text-indigo-400 transition-colors"
                      title="Copy Code"
                      aria-label="Copy Code"
                    >
                      <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                      </svg>
                    </button>
                  </div>
                </td>

                <!-- Coins Reward -->
                <td class="py-2.5 px-3">
                  <span class="px-2 py-0.5 rounded-md font-bold text-amber-400 bg-amber-500/10 border border-amber-500/20 font-mono">
                    +{{ code.coins }} coins
                  </span>
                </td>

                <!-- Usage Progress -->
                <td class="py-2.5 px-3">
                  <div class="flex items-center gap-2">
                    <span class="font-mono text-slate-300">
                      {{ code.used_count }} / {{ code.max_uses ?? 'Unlimited' }}
                    </span>
                    <div v-if="code.max_uses" class="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden">
                      <div
                        class="h-full bg-indigo-500 rounded-full"
                        :style="{ width: Math.min(100, (code.used_count / code.max_uses) * 100) + '%' }"
                      ></div>
                    </div>
                  </div>
                </td>

                <!-- Expiration -->
                <td class="py-2.5 px-3 text-slate-300 text-[11px] whitespace-nowrap">
                  <span v-if="!code.expires_at" class="text-slate-500">No expiration</span>
                  <span v-else :class="isExpired(code.expires_at) ? 'text-rose-400 font-bold' : 'text-slate-300'">
                    {{ formatDate(code.expires_at) }}
                  </span>
                </td>

                <!-- Target Eligibility -->
                <td class="py-2.5 px-3 text-slate-400 text-[11px]">
                  <span v-if="!code.allowed_user_ids || code.allowed_user_ids.length === 0" class="text-slate-500">
                    All users
                  </span>
                  <span v-else class="text-indigo-400 font-semibold font-mono">
                    {{ code.allowed_user_ids.length }} specific users
                  </span>
                </td>

                <!-- Status -->
                <td class="py-2.5 px-3">
                  <span
                    v-if="!code.is_active"
                    class="px-2 py-0.5 rounded-md text-[10px] font-bold bg-slate-800 text-slate-400"
                  >
                    Inactive
                  </span>
                  <span
                    v-else-if="code.expires_at && isExpired(code.expires_at)"
                    class="px-2 py-0.5 rounded-md text-[10px] font-bold bg-rose-500/10 border border-rose-500/20 text-rose-400"
                  >
                    Expired
                  </span>
                  <span
                    v-else-if="code.max_uses && code.used_count >= code.max_uses"
                    class="px-2 py-0.5 rounded-md text-[10px] font-bold bg-amber-500/10 border border-amber-500/20 text-amber-400"
                  >
                    Exhausted
                  </span>
                  <span
                    v-else
                    class="px-2 py-0.5 rounded-md text-[10px] font-bold bg-emerald-500/10 border border-emerald-500/20 text-emerald-400"
                  >
                    Active
                  </span>
                </td>

                <!-- Note -->
                <td class="py-2.5 px-3 text-slate-400 text-[11px] max-w-xs truncate">
                  {{ code.note || '—' }}
                </td>

                <!-- Actions -->
                <td class="py-2.5 px-3 text-right">
                  <div class="flex items-center justify-end gap-1.5">
                    <button
                      @click="openRedemptionsModal(code)"
                      class="px-2.5 py-1 text-[11px] font-medium text-slate-300 bg-slate-800 hover:bg-slate-700/80 rounded-lg transition-colors whitespace-nowrap"
                      title="View Redemptions"
                    >
                      Redemptions
                    </button>

                    <button
                      @click="openEditGiftCodeModal(code)"
                      class="px-2.5 py-1 text-[11px] font-medium text-indigo-300 bg-indigo-500/10 hover:bg-indigo-500/20 border border-indigo-500/20 rounded-lg transition-colors whitespace-nowrap"
                      title="Edit Code"
                    >
                      Edit
                    </button>

                    <button
                      @click="confirmDeleteGiftCode(code)"
                      class="px-2.5 py-1 text-[11px] font-medium text-rose-300 bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/20 rounded-lg transition-colors whitespace-nowrap"
                      title="Delete Code"
                    >
                      Delete
                    </button>
                  </div>
                </td>
              </tr>

              <tr v-if="botStore.giftCodes.length === 0">
                <td colspan="8" class="py-8 text-center text-slate-500">
                  No gift codes created yet. Click "Create Gift Code" to add your first promo code.
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Gift Codes Pagination -->
        <div
          v-if="botStore.totalGiftCodes > 0"
          class="bg-slate-950/60 border-t border-slate-800 p-3 px-4 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-400"
        >
          <div>
            Showing <span class="font-semibold text-white">{{ giftCodeOffset + 1 }}</span> to
            <span class="font-semibold text-white">{{ Math.min(giftCodeOffset + giftCodeLimit, botStore.totalGiftCodes) }}</span>
            of <span class="font-semibold text-white">{{ botStore.totalGiftCodes }}</span> codes
          </div>

          <div class="flex items-center gap-2">
            <button
              @click="changeGiftCodePage(-1)"
              :disabled="giftCodeOffset === 0"
              class="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-40 whitespace-nowrap"
            >
              Previous
            </button>
            <span class="font-mono">
              Page {{ Math.floor(giftCodeOffset / giftCodeLimit) + 1 }} of {{ Math.max(1, Math.ceil(botStore.totalGiftCodes / giftCodeLimit)) }}
            </span>
            <button
              @click="changeGiftCodePage(1)"
              :disabled="giftCodeOffset + giftCodeLimit >= botStore.totalGiftCodes"
              class="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-40 whitespace-nowrap"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ================= TAB 4: DEDICATED FORCED JOIN TAB ================= -->
    <div v-show="activeTab === 'forced_join'" class="space-y-6">
      <!-- Master Status & Analytics Summary Grid -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <!-- Card 1: Status -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 flex items-center justify-between shadow-sm">
          <div>
            <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Forced Join Status</div>
            <div class="text-lg font-bold mt-1" :class="form.forced_join_enabled ? 'text-emerald-400' : 'text-slate-500'">
              {{ form.forced_join_enabled ? 'Active & Enforced' : 'Disabled' }}
            </div>
          </div>
          <div class="w-10 h-10 rounded-xl flex items-center justify-center" :class="form.forced_join_enabled ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-slate-800 text-slate-500'">
            <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
        </div>

        <!-- Card 2: Channels Count -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 flex items-center justify-between shadow-sm">
          <div>
            <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Required Channels</div>
            <div class="text-lg font-bold text-white mt-1">
              {{ (form.forced_join_channels || []).length }}
            </div>
          </div>
          <div class="w-10 h-10 rounded-xl bg-blue-500/10 text-blue-400 border border-blue-500/20 flex items-center justify-center">
            <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
            </svg>
          </div>
        </div>

        <!-- Card 3: Total Verifications -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 flex items-center justify-between shadow-sm">
          <div>
            <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Total Verified Joins</div>
            <div class="text-lg font-bold text-indigo-400 mt-1">
              {{ botStore.forcedJoinStats?.total_verifications ?? 0 }}
            </div>
          </div>
          <div class="w-10 h-10 rounded-xl bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 flex items-center justify-center">
            <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
            </svg>
          </div>
        </div>

        <!-- Card 4: Unique Verified Users -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 flex items-center justify-between shadow-sm">
          <div>
            <div class="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Unique Members Joined</div>
            <div class="text-lg font-bold text-cyan-400 mt-1">
              {{ botStore.forcedJoinStats?.unique_verified_users ?? 0 }}
            </div>
          </div>
          <div class="w-10 h-10 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 flex items-center justify-center">
            <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z" />
            </svg>
          </div>
        </div>
      </div>

      <!-- Main Forced Join Grid: Bot Config & Channel Management -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 items-start">
        <!-- Box 1: Bot Credentials & Settings -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm space-y-4">
          <div class="flex items-center justify-between pb-3 border-b border-slate-800">
            <div class="flex items-center gap-2.5">
              <div class="w-8 h-8 rounded-lg bg-blue-500/10 text-blue-400 border border-blue-500/20 flex items-center justify-center">
                <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z"/>
                </svg>
              </div>
              <h3 class="text-sm font-bold text-white">Forced-Join Bot Credentials</h3>
            </div>
            <!-- Enable toggle -->
            <label class="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" v-model="form.forced_join_enabled" class="sr-only peer" aria-label="Enable forced join">
              <div class="w-11 h-6 bg-slate-800 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
            </label>
          </div>

          <div class="space-y-3">
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1">
                Forced Join Bot Token
                <span v-if="botStore.settings.forced_join_bot_token_masked" class="ml-1.5 text-[10px] font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-1.5 py-0.5 rounded-md font-mono">Stored {{ botStore.settings.forced_join_bot_token_masked }}</span>
                <span v-else class="text-[10px] text-slate-500 font-normal">(Dedicated bot token via BotFather)</span>
              </label>
              <input
                type="password"
                v-model="form.forced_join_bot_token"
                autocomplete="new-password"
                :placeholder="botStore.settings.forced_join_bot_token_masked ? '••••••••  (type a new token to replace the stored one)' : '123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ'"
                class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-blue-500 font-mono"
              />
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 items-end">
              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1">
                  Telegram Bot API Endpoint
                </label>
                <input
                  type="text"
                  v-model="form.forced_join_api_endpoint"
                  placeholder="https://api.telegram.org"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-blue-500 font-mono"
                />
              </div>

              <div>
                <button
                  type="button"
                  @click="testForcedJoinBot"
                  :disabled="botStore.isTestingFJoin"
                  class="w-full px-3.5 py-2 text-xs font-semibold text-slate-200 bg-slate-800 hover:bg-slate-700/80 rounded-xl transition-colors flex items-center justify-center gap-1.5 border border-slate-700/60 disabled:opacity-50"
                >
                  <svg v-if="botStore.isTestingFJoin" class="animate-spin w-3.5 h-3.5 text-blue-400" viewBox="0 0 24 24" fill="none">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  <svg v-else class="w-3.5 h-3.5 text-blue-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z"/>
                  </svg>
                  Test Bot Token
                </button>
              </div>
            </div>

            <div class="p-3 bg-blue-500/5 border border-blue-500/20 rounded-xl text-xs text-blue-300/90 leading-relaxed">
              <span class="font-semibold text-blue-200">How Invite Link Creation Works:</span>
              The bot checks your channel/group via the official Telegram Bot API HTTP endpoint. The bot <strong>must be an admin with "Invite Users via Link"</strong> (<code>can_invite_users</code>) permission. The bot then creates its own dedicated, unique invite link to track joins.
            </div>
          </div>
        </div>

        <!-- Box 2: Add Channel / Group & Invite Link Generation -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm space-y-4">
          <div class="flex items-center gap-2.5 pb-3 border-b border-slate-800">
            <div class="w-8 h-8 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 flex items-center justify-center">
              <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4" />
              </svg>
            </div>
            <div>
              <h3 class="text-sm font-bold text-white">Add Channel or Group</h3>
              <p class="text-[11px] text-slate-400">Bot creates and assigns its dedicated invite link automatically</p>
            </div>
          </div>

          <div class="space-y-3">
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1">
                Channel / Group (@username, invite link, or chat_id)
              </label>
              <div class="flex gap-2">
                <input
                  type="text"
                  v-model="newChannelInput"
                  @keydown.enter.prevent="submitAddChannel"
                  placeholder="@MyChannel or -1001234567890"
                  class="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-blue-500 font-mono"
                />
                <button
                  type="button"
                  @click="submitAddChannel"
                  :disabled="botStore.isAddingChannel || !newChannelInput.trim()"
                  class="px-4 py-2 text-xs font-semibold text-white bg-blue-600 hover:bg-blue-500 rounded-xl transition-colors disabled:opacity-50 flex items-center gap-1.5 shadow-md shadow-blue-600/20 whitespace-nowrap"
                >
                  <svg v-if="botStore.isAddingChannel" class="animate-spin w-3.5 h-3.5" viewBox="0 0 24 24" fill="none">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  <svg v-else class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
                  </svg>
                  Generate Link &amp; Add
                </button>
              </div>
            </div>

            <div class="text-[11px] text-slate-500">
              Tip: For private channels, use the numeric chat ID (e.g. <code>-1002345678901</code>) and ensure the bot is added as Administrator first.
            </div>
          </div>
        </div>
      </div>

      <!-- Configured Channels & Bot Invite Links List -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm space-y-4">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 class="text-sm font-bold text-white">Active Channels &amp; Bot-Created Invite Links</h3>
            <p class="text-xs text-slate-400 mt-0.5">
              Each channel has its dedicated invite link generated by the bot and tracks member join conversions.
            </p>
          </div>
          <div class="text-xs font-mono font-bold text-blue-400 bg-blue-500/10 px-3 py-1 rounded-lg border border-blue-500/20">
            {{ (form.forced_join_channels || []).length }} Channels Configured
          </div>
        </div>

        <div v-if="(form.forced_join_channels || []).length === 0" class="py-8 text-center text-slate-500 text-xs">
          No forced-join channels configured yet. Add a channel above to enforce membership.
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div
            v-for="ch in (form.forced_join_channels || [])"
            :key="ch.chat_id"
            class="p-4 bg-slate-950 border border-slate-800 rounded-2xl space-y-3 relative hover:border-slate-700 transition-all shadow-sm"
          >
            <!-- Channel Header -->
            <div class="flex items-start justify-between gap-2">
              <div>
                <div class="text-sm font-bold text-white flex items-center gap-2">
                  {{ ch.title }}
                  <span class="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-slate-800 text-slate-300">
                    {{ ch.chat_type || 'channel' }}
                  </span>
                </div>
                <div class="text-[11px] text-slate-400 font-mono mt-0.5">
                  {{ ch.username ? '@' + ch.username : ch.chat_id }}
                </div>
              </div>

              <!-- Delete Channel Button -->
              <button
                type="button"
                @click="deleteChannel(ch.chat_id)"
                class="p-1.5 text-slate-500 hover:text-rose-400 rounded-lg hover:bg-rose-500/10 transition-colors"
                title="Remove Channel"
                aria-label="Remove Channel"
              >
                <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            </div>

            <!-- Bot Generated Invite Link -->
            <div class="p-2.5 bg-slate-900 rounded-xl border border-slate-800 space-y-1.5">
              <div class="text-[10px] font-semibold text-slate-400 uppercase tracking-wider flex items-center justify-between">
                <span>Bot-Generated Invite Link</span>
                <span class="text-emerald-400 font-bold">Dedicated</span>
              </div>
              <div class="flex items-center gap-2">
                <input
                  type="text"
                  readonly
                  :value="ch.invite_link"
                  class="flex-1 bg-slate-950 border border-slate-800/80 rounded-lg px-2.5 py-1 text-xs text-blue-300 font-mono truncate focus:outline-none"
                />
                <button
                  type="button"
                  @click="copyText(ch.invite_link)"
                  class="p-1.5 text-slate-400 hover:text-white bg-slate-950 border border-slate-800 rounded-lg hover:bg-slate-800 transition-colors"
                  title="Copy Invite Link"
                  aria-label="Copy Invite Link"
                >
                  <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                  </svg>
                </button>
                <a
                  :href="ch.invite_link"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="p-1.5 text-slate-400 hover:text-white bg-slate-950 border border-slate-800 rounded-lg hover:bg-slate-800 transition-colors"
                  title="Open Link"
                  aria-label="Open Link"
                >
                  <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                  </svg>
                </a>
              </div>
            </div>

            <!-- Join Stats for this channel -->
            <div class="flex items-center justify-between text-xs pt-1">
              <span class="text-slate-400">Tracked Member Joins:</span>
              <span class="font-mono font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                {{ ch.joined_users_count ?? 0 }} joins
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Forced Join Verification Audit Logs Table -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-sm space-y-3 p-5">
        <div class="flex items-center justify-between pb-3 border-b border-slate-800">
          <div>
            <h3 class="text-sm font-bold text-white flex items-center gap-2">
              Forced Join Verification History Logs
            </h3>
            <p class="text-xs text-slate-400 mt-0.5">
              Live audit logs of bot users successfully verifying membership
            </p>
          </div>
          <button
            @click="loadForcedJoinLogs"
            :disabled="botStore.isLoadingFJoinLogs"
            class="p-2 text-slate-400 hover:text-white bg-slate-950 border border-slate-800 rounded-xl hover:bg-slate-800 transition-colors disabled:opacity-50"
            title="Refresh Logs"
            aria-label="Refresh Logs"
          >
            <svg :class="{ 'animate-spin': botStore.isLoadingFJoinLogs }" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
          </button>
        </div>

        <div class="overflow-x-auto rounded-xl border border-slate-800">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-950/80 border-b border-slate-800 text-slate-400 uppercase text-[10px] tracking-wider">
              <tr>
                <th class="py-2.5 px-3">User ID</th>
                <th class="py-2.5 px-3">Name / Username</th>
                <th class="py-2.5 px-3">Channel / Group</th>
                <th class="py-2.5 px-3">Invite Link Used</th>
                <th class="py-2.5 px-3 text-right">Verified At</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-800/60">
              <tr v-for="log in botStore.forcedJoinLogs" :key="log.id" class="hover:bg-slate-800/30">
                <td class="py-2.5 px-3 font-mono text-slate-300">
                  <button
                    type="button"
                    @click="copyText(log.user_id)"
                    class="group inline-flex items-center gap-1.5 px-1.5 py-0.5 -mx-1.5 rounded hover:bg-slate-800 text-indigo-400 hover:text-indigo-300 transition-colors font-mono cursor-pointer"
                    title="Click to copy User ID"
                  >
                    <span>{{ log.user_id }}</span>
                    <svg class="w-3 h-3 opacity-40 group-hover:opacity-100 transition-opacity" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h8a2 2 0 002-2v-2m-6-12h8a2 2 0 012 2v8m-10-6h6a2 2 0 012 2v6a2 2 0 01-2 2h-6a2 2 0 01-2-2v-6a2 2 0 012-2z" />
                    </svg>
                  </button>
                </td>
                <td class="py-2.5 px-3">
                  <div class="font-medium text-white">{{ log.first_name || '—' }}</div>
                  <div class="text-[11px] text-slate-500 font-mono">{{ log.username ? '@' + log.username : '' }}</div>
                </td>
                <td class="py-2.5 px-3 font-semibold text-blue-300">{{ log.channel_title }}</td>
                <td class="py-2.5 px-3 font-mono text-slate-400 max-w-xs truncate">
                  <a v-if="log.invite_link" :href="log.invite_link" target="_blank" rel="noopener noreferrer" class="hover:underline text-blue-400">
                    {{ log.invite_link }}
                  </a>
                  <span v-else class="text-slate-600">—</span>
                </td>
                <td class="py-2.5 px-3 text-right text-[11px] text-slate-400 whitespace-nowrap">
                  {{ formatDate(log.verified_at) }}
                </td>
              </tr>
              <tr v-if="botStore.forcedJoinLogs.length === 0">
                <td colspan="5" class="py-6 text-center text-slate-500">
                  No membership verification logs recorded yet.
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Forced Join Logs Pagination -->
        <div
          v-if="botStore.totalFJoinLogs > 0"
          class="flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-400 pt-2 border-t border-slate-800"
        >
          <div>
            Showing <span class="font-semibold text-white">{{ fjoinLogsOffset + 1 }}</span> to
            <span class="font-semibold text-white">{{ Math.min(fjoinLogsOffset + fjoinLogsLimit, botStore.totalFJoinLogs) }}</span>
            of <span class="font-semibold text-white">{{ botStore.totalFJoinLogs }}</span> verification events
          </div>

          <div class="flex items-center gap-2">
            <button
              @click="changeFJoinLogsPage(-1)"
              :disabled="fjoinLogsOffset === 0"
              class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-40 whitespace-nowrap"
            >
              Previous
            </button>
            <span class="font-mono">
              Page {{ Math.floor(fjoinLogsOffset / fjoinLogsLimit) + 1 }} of {{ Math.max(1, Math.ceil(botStore.totalFJoinLogs / fjoinLogsLimit)) }}
            </span>
            <button
              @click="changeFJoinLogsPage(1)"
              :disabled="fjoinLogsOffset + fjoinLogsLimit >= botStore.totalFJoinLogs"
              class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-40 whitespace-nowrap"
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ================= EDIT USER PERMISSIONS & ACCESS MODAL ================= -->
    <teleport to="body">
      <div
        v-if="showEditUserModal"
        class="fixed inset-0 z-[9999] bg-black/80 backdrop-blur-xl flex items-center justify-center p-4 overflow-y-auto"
      >
        <div class="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-xl shadow-2xl p-6 space-y-5 max-h-[92vh] overflow-y-auto">
          <!-- Modal Header -->
          <div class="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 class="text-base font-bold text-white flex items-center gap-2">
                User Access &amp; Permissions
              </h3>
              <p class="text-xs text-slate-400 mt-0.5">
                User ID: <span class="font-mono text-indigo-400 font-bold">{{ userForm.user_id }}</span>
                <span v-if="editingUser?.username"> (@{{ editingUser.username }})</span>
                <span v-if="editingUser?.first_name"> • {{ editingUser.first_name }}</span>
              </p>
            </div>
            <button @click="showEditUserModal = false" class="text-slate-500 hover:text-white" aria-label="Close">
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <div class="space-y-4">
            <!-- Section 1: Forced Join Exemption -->
            <div class="p-4 bg-slate-950 rounded-2xl border border-slate-800 flex items-center justify-between">
              <div>
                <div class="text-xs font-bold text-white">Forced-Join Exemption</div>
                <div class="text-[11px] text-slate-400 mt-0.5">
                  Exempt this user from mandatory channel &amp; group membership
                </div>
              </div>
              <label class="relative inline-flex items-center cursor-pointer">
                <input type="checkbox" v-model="userForm.is_exempt_from_forced_join" class="sr-only peer" aria-label="Forced join exemption">
                <div class="w-11 h-6 bg-slate-800 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-emerald-600"></div>
              </label>
            </div>

            <!-- Section 2: Account Ban & Restriction -->
            <div class="p-4 bg-slate-950 rounded-2xl border border-slate-800 space-y-3">
              <div class="text-xs font-bold text-white">Account Status &amp; Suspension</div>
              <div class="grid grid-cols-3 gap-2 text-xs">
                <button
                  type="button"
                  @click="userForm.ban_type = 'none'"
                  class="py-2 px-3 rounded-xl font-semibold border transition-all text-center"
                  :class="userForm.ban_type === 'none'
                    ? 'bg-emerald-600 text-white border-emerald-500 shadow-md'
                    : 'bg-slate-900 text-slate-400 border-slate-800 hover:bg-slate-850'"
                >
                  Active
                </button>
                <button
                  type="button"
                  @click="userForm.ban_type = 'timed'; applyTimedPreset('24h')"
                  class="py-2 px-3 rounded-xl font-semibold border transition-all text-center"
                  :class="userForm.ban_type === 'timed'
                    ? 'bg-amber-600 text-white border-amber-500 shadow-md'
                    : 'bg-slate-900 text-slate-400 border-slate-800 hover:bg-slate-850'"
                >
                  Timed Ban
                </button>
                <button
                  type="button"
                  @click="userForm.ban_type = 'permanent'"
                  class="py-2 px-3 rounded-xl font-semibold border transition-all text-center"
                  :class="userForm.ban_type === 'permanent'
                    ? 'bg-rose-600 text-white border-rose-500 shadow-md'
                    : 'bg-slate-900 text-slate-400 border-slate-800 hover:bg-slate-850'"
                >
                  Permanent Ban
                </button>
              </div>

              <!-- Timed Ban Presets & Datetime picker -->
              <div v-if="userForm.ban_type === 'timed'" class="space-y-2 pt-2 border-t border-slate-800">
                <div class="text-[11px] font-semibold text-slate-400">Duration Presets:</div>
                <div class="flex flex-wrap gap-1.5 text-xs">
                  <button
                    v-for="p in ['1h', '24h', '3d', '7d', '30d']"
                    :key="p"
                    type="button"
                    @click="applyTimedPreset(p)"
                    class="px-2.5 py-1 rounded-lg border font-mono transition-all text-[11px]"
                    :class="userForm.timed_duration_preset === p
                      ? 'bg-amber-500/20 border-amber-500/50 text-amber-300 font-bold'
                      : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-white'"
                  >
                    {{ p }}
                  </button>
                </div>
                <div>
                  <label class="block text-[11px] font-semibold text-slate-400 mb-1">
                    Banned Until (Exact Date &amp; Time):
                  </label>
                  <input
                    type="datetime-local"
                    v-model="userForm.banned_until"
                    class="w-full bg-slate-900 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-amber-500 font-mono"
                  />
                </div>
              </div>
            </div>

            <!-- Section 3: Allowed Datasets Restriction -->
            <div class="p-4 bg-slate-950 rounded-2xl border border-slate-800 space-y-3">
              <div class="flex items-center justify-between">
                <div>
                  <div class="text-xs font-bold text-white">Dataset Search Access</div>
                  <div class="text-[11px] text-slate-400 mt-0.5">
                    Limit this user to specific datasets only
                  </div>
                </div>
                <div class="flex items-center gap-1.5 text-xs">
                  <button
                    type="button"
                    @click="userForm.allowed_datasets_mode = 'all'"
                    class="px-2.5 py-1 rounded-lg border text-xs font-semibold transition-all"
                    :class="userForm.allowed_datasets_mode === 'all'
                      ? 'bg-indigo-600 text-white border-indigo-500'
                      : 'bg-slate-900 text-slate-400 border-slate-800'"
                  >
                    All Datasets
                  </button>
                  <button
                    type="button"
                    @click="userForm.allowed_datasets_mode = 'specific'"
                    class="px-2.5 py-1 rounded-lg border text-xs font-semibold transition-all"
                    :class="userForm.allowed_datasets_mode === 'specific'
                      ? 'bg-indigo-600 text-white border-indigo-500'
                      : 'bg-slate-900 text-slate-400 border-slate-800'"
                  >
                    Restrict
                  </button>
                </div>
              </div>

              <!-- Datasets Multiselect Chips -->
              <div v-if="userForm.allowed_datasets_mode === 'specific'" class="space-y-2 pt-2 border-t border-slate-800">
                <div class="text-[11px] text-slate-400">
                  Select datasets this user is allowed to search ({{ userForm.allowed_datasets.length }} selected):
                </div>
                <div class="flex flex-wrap gap-1.5 max-h-40 overflow-y-auto p-2 bg-slate-900 rounded-xl border border-slate-800">
                  <button
                    v-for="ds in readyDatasets"
                    :key="ds.dataset_id"
                    type="button"
                    @click="toggleUserAllowedDataset(ds.dataset_id)"
                    class="px-2.5 py-1 rounded-lg text-xs font-mono transition-all border flex items-center gap-1.5"
                    :class="userForm.allowed_datasets.includes(ds.dataset_id)
                      ? 'bg-indigo-600 text-white border-indigo-500'
                      : 'bg-slate-950 text-slate-400 border-slate-800 hover:text-white'"
                  >
                    <span
                      class="w-1.5 h-1.5 rounded-full"
                      :class="userForm.allowed_datasets.includes(ds.dataset_id) ? 'bg-white' : 'bg-slate-600'"
                    ></span>
                    {{ ds.display_name }} ({{ ds.dataset_id }})
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- Footer -->
          <div class="flex items-center justify-end gap-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              @click="showEditUserModal = false"
              class="px-4 py-2 text-xs font-medium text-slate-400 hover:text-white hover:bg-slate-800 rounded-xl transition-colors"
            >
              Cancel
            </button>
            <button
              type="button"
              @click="submitEditUserPermissions"
              :disabled="isSavingPermissions"
              class="px-4 py-2 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-500 rounded-xl shadow-lg shadow-indigo-600/25 transition-all disabled:opacity-50"
            >
              <span v-if="isSavingPermissions" class="inline-block animate-spin w-3 h-3 border-2 border-white/40 border-t-transparent rounded-full align-middle mr-1"></span>
              Save Permissions
            </button>
          </div>
        </div>
      </div>
    </teleport>

    <!-- ================= VIEW USER ACTIVITY & SEARCH LOGS MODAL ================= -->
    <teleport to="body">
      <div
        v-if="showUserLogsModal"
        class="fixed inset-0 z-[9999] bg-black/80 backdrop-blur-xl flex items-center justify-center p-4 overflow-y-auto"
      >
        <div class="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-4xl shadow-2xl p-6 space-y-4 max-h-[92vh] flex flex-col overflow-hidden">
          <!-- Header -->
          <div class="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 class="text-base font-bold text-white flex items-center gap-2">
                User Activity &amp; Search Audit Logs
              </h3>
              <p class="text-xs text-slate-400 mt-0.5">
                User ID: <span class="font-mono text-cyan-400 font-bold">{{ activeLogUser?.user_id }}</span>
                <span v-if="activeLogUser?.username"> (@{{ activeLogUser.username }})</span>
                <span v-if="activeLogUser?.first_name"> • {{ activeLogUser.first_name }}</span>
                • Total logged events: <span class="font-bold text-white">{{ userLogsTotal }}</span>
              </p>
            </div>
            <button @click="showUserLogsModal = false" class="text-slate-500 hover:text-white" aria-label="Close">
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <!-- Filter Bar -->
          <div class="flex items-center justify-between gap-3 p-3 bg-slate-950 rounded-2xl border border-slate-800">
            <div class="flex items-center gap-2">
              <label class="text-xs text-slate-400">Activity Type:</label>
              <select
                v-model="userLogsFilterType"
                @change="userLogsOffset = 0; fetchActiveUserLogs()"
                class="bg-slate-900 border border-slate-800 rounded-xl px-3 py-1.5 text-xs text-white focus:outline-none focus:border-cyan-500"
              >
                <option value="">All Activities</option>
                <option value="search">Searches</option>
                <option value="coin_deduct">Coin Deductions</option>
                <option value="gift_code">Gift Codes</option>
                <option value="referral_reward">Referral Rewards</option>
                <option value="admin_adjustment">Admin Adjustments</option>
                <option value="admin_ban">Bans &amp; Status</option>
              </select>
            </div>

            <button
              @click="fetchActiveUserLogs"
              :disabled="isLoadingUserLogs"
              class="p-1.5 text-slate-400 hover:text-white bg-slate-900 border border-slate-800 rounded-lg hover:bg-slate-800 transition-colors disabled:opacity-50"
              title="Refresh Logs"
              aria-label="Refresh Logs"
            >
              <svg :class="{ 'animate-spin': isLoadingUserLogs }" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
            </button>
          </div>

          <!-- Logs Table -->
          <div class="flex-1 overflow-y-auto border border-slate-800 rounded-2xl bg-slate-950/60">
            <table class="w-full text-left text-xs">
              <thead class="bg-slate-950 border-b border-slate-800 text-slate-400 uppercase text-[10px] tracking-wider sticky top-0 z-10">
                <tr>
                  <th class="py-2.5 px-3">Type</th>
                  <th class="py-2.5 px-3">Details &amp; Parameters</th>
                  <th class="py-2.5 px-3">Balance After</th>
                  <th class="py-2.5 px-3 text-right">Timestamp</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-800/60">
                <tr v-for="log in userLogsList" :key="log.id" class="hover:bg-slate-900/50">
                  <!-- Type Badge -->
                  <td class="py-2.5 px-3 whitespace-nowrap">
                    <span
                      v-if="log.activity_type === 'search'"
                      class="px-2 py-0.5 rounded text-[10px] font-bold bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 font-mono"
                    >
                      SEARCH
                    </span>
                    <span
                      v-else-if="log.activity_type === 'coin_deduct'"
                      class="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/10 border border-amber-500/20 text-amber-400 font-mono"
                    >
                      DEDUCT
                    </span>
                    <span
                      v-else-if="log.activity_type === 'gift_code'"
                      class="px-2 py-0.5 rounded text-[10px] font-bold bg-purple-500/10 border border-purple-500/20 text-purple-400 font-mono"
                    >
                      GIFT CODE
                    </span>
                    <span
                      v-else-if="log.activity_type === 'referral_reward'"
                      class="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 font-mono"
                    >
                      REFERRAL
                    </span>
                    <span
                      v-else-if="log.activity_type === 'admin_adjustment'"
                      class="px-2 py-0.5 rounded text-[10px] font-bold bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 font-mono"
                    >
                      ADMIN ADJUST
                    </span>
                    <span
                      v-else
                      class="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-800 text-slate-300 font-mono"
                    >
                      {{ log.activity_type.toUpperCase() }}
                    </span>
                  </td>

                  <!-- Details Preview -->
                  <td class="py-2.5 px-3">
                    <div v-if="log.activity_type === 'search'" class="space-y-0.5">
                      <div class="flex items-center gap-2 flex-wrap">
                        <span class="font-bold text-white">Query:</span>
                        <code class="bg-slate-900 px-1.5 py-0.5 rounded border border-slate-800 text-cyan-300 font-mono text-[11px]">{{ log.details?.query }}</code>
                        <span class="text-slate-500">•</span>
                        <span class="text-slate-400">Field: <code class="text-slate-300">{{ log.details?.field }}</code></span>
                      </div>
                      <div class="text-[11px] text-slate-400 flex items-center gap-2 flex-wrap">
                        <span>Dataset: <span class="text-white">{{ log.details?.dataset_title || log.details?.dataset_id }}</span></span>
                        <span>• Found: <span class="font-bold text-emerald-400">{{ log.details?.total_count }}</span> rows</span>
                        <span>• Latency: {{ log.details?.took_ms }} ms</span>
                        <span>• Cost: <span class="text-amber-400 font-bold">{{ log.details?.cost }}</span> coins</span>
                      </div>
                    </div>

                    <div v-else-if="log.activity_type === 'coin_deduct'" class="text-xs">
                      <span class="font-bold text-rose-400">-{{ log.details?.amount }} coins</span>
                      <span class="text-slate-400 ml-2">({{ log.details?.reason }})</span>
                    </div>

                    <div v-else-if="log.activity_type === 'gift_code'" class="text-xs flex items-center gap-2">
                      <span class="font-bold text-emerald-400">+{{ log.details?.coins }} coins</span>
                      <span class="text-slate-400">via code <code class="bg-slate-900 px-1 rounded text-purple-300 font-mono">{{ log.details?.code }}</code></span>
                    </div>

                    <div v-else-if="log.activity_type === 'referral_reward'" class="text-xs">
                      <span class="font-bold text-emerald-400">+{{ log.details?.reward_coins }} coins</span>
                      <span class="text-slate-400 ml-2">(Invited user: {{ log.details?.invited_user_id }})</span>
                    </div>

                    <div v-else class="text-xs text-slate-400 font-mono break-all">
                      {{ JSON.stringify(log.details) }}
                    </div>
                  </td>

                  <!-- Balance After -->
                  <td class="py-2.5 px-3 font-mono font-bold text-amber-400">
                    <span v-if="log.details?.balance_after !== undefined">
                      {{ log.details.balance_after }} coins
                    </span>
                    <span v-else class="text-slate-600">—</span>
                  </td>

                  <!-- Timestamp -->
                  <td class="py-2.5 px-3 text-right text-[11px] text-slate-400 whitespace-nowrap">
                    {{ formatDate(log.created_at) }}
                  </td>
                </tr>

                <tr v-if="userLogsList.length === 0">
                  <td colspan="4" class="py-8 text-center text-slate-500">
                    No activity logs found for this user.
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Pagination Footer -->
          <div class="flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-400 pt-2 border-t border-slate-800">
            <div>
              Showing <span class="font-semibold text-white">{{ userLogsOffset + 1 }}</span> to
              <span class="font-semibold text-white">{{ Math.min(userLogsOffset + userLogsLimit, userLogsTotal) }}</span>
              of <span class="font-semibold text-white">{{ userLogsTotal }}</span> log events
            </div>

            <div class="flex items-center gap-2">
              <button
                @click="changeUserLogsPage(-1)"
                :disabled="userLogsOffset === 0"
                class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 hover:text-white transition-colors disabled:opacity-40 whitespace-nowrap"
              >
                Previous
              </button>
              <span class="font-mono">
                Page {{ Math.floor(userLogsOffset / userLogsLimit) + 1 }} of {{ Math.max(1, Math.ceil(userLogsTotal / userLogsLimit)) }}
              </span>
              <button
                @click="changeUserLogsPage(1)"
                :disabled="userLogsOffset + userLogsLimit >= userLogsTotal"
                class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 hover:text-white transition-colors disabled:opacity-40 whitespace-nowrap"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      </div>
    </teleport>

    <!-- ================= EDIT USER COINS MODAL ================= -->
    <teleport to="body">
      <div
        v-if="showEditCoinsModal"
        class="fixed inset-0 z-[9999] bg-black/80 backdrop-blur-xl flex items-center justify-center p-4 overflow-y-auto"
      >
        <div class="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-md shadow-2xl p-6 space-y-5">
          <div class="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 class="text-base font-bold text-white">Adjust User Coins</h3>
              <p class="text-xs text-slate-400 mt-0.5">
                User: <span class="font-mono text-indigo-400">{{ editingUser?.user_id }}</span>
                <span v-if="editingUser?.username"> (@{{ editingUser.username }})</span>
              </p>
            </div>
            <button @click="showEditCoinsModal = false" class="text-slate-500 hover:text-white" aria-label="Close">
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <!-- Current Balance -->
          <div class="p-3 bg-slate-950 rounded-xl border border-slate-800 flex items-center justify-between text-xs">
            <span class="text-slate-400">Current Balance:</span>
            <span class="font-mono font-bold text-amber-400 text-sm">{{ editingUser?.coins.toLocaleString() }} coins</span>
          </div>

          <!-- Mode Toggle -->
          <div class="grid grid-cols-2 gap-2 text-xs">
            <button
              type="button"
              @click="coinEditMode = 'set'"
              class="py-2 rounded-xl font-semibold border transition-all text-center"
              :class="coinEditMode === 'set'
                ? 'bg-indigo-600 text-white border-indigo-500 shadow-md'
                : 'bg-slate-950 text-slate-400 border-slate-800 hover:bg-slate-800'"
            >
              Set Exact Balance
            </button>
            <button
              type="button"
              @click="coinEditMode = 'adjust'"
              class="py-2 rounded-xl font-semibold border transition-all text-center"
              :class="coinEditMode === 'adjust'
                ? 'bg-indigo-600 text-white border-indigo-500 shadow-md'
                : 'bg-slate-950 text-slate-400 border-slate-800 hover:bg-slate-800'"
            >
              Add / Deduct Coins
            </button>
          </div>

          <!-- Value Input -->
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">
              {{ coinEditMode === 'set' ? 'New Exact Balance' : 'Adjustment Amount (+ to add, - to deduct)' }}
            </label>
            <input
              type="number"
              v-model.number="coinEditAmount"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-indigo-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
            />
          </div>

          <!-- Modal Actions -->
          <div class="flex items-center justify-end gap-3 pt-2">
            <button
              type="button"
              @click="showEditCoinsModal = false"
              class="px-4 py-2 text-xs font-medium text-slate-400 hover:text-white hover:bg-slate-800 rounded-xl transition-colors"
            >
              Cancel
            </button>
            <button
              type="button"
              @click="submitEditUserCoins"
              :disabled="isSavingCoins"
              class="px-4 py-2 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-500 rounded-xl shadow-lg shadow-indigo-600/25 transition-all disabled:opacity-50"
            >
              <span v-if="isSavingCoins" class="inline-block animate-spin w-3 h-3 border-2 border-white/40 border-t-transparent rounded-full align-middle mr-1"></span>
              Save Changes
            </button>
          </div>
        </div>
      </div>
    </teleport>

    <!-- ================= BULK COINS MODAL ================= -->
    <teleport to="body">
      <div
        v-if="showBulkCoinsModal"
        class="fixed inset-0 z-[9999] bg-black/80 backdrop-blur-xl flex items-center justify-center p-4 overflow-y-auto"
      >
        <div class="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-md shadow-2xl p-6 space-y-5">
          <div class="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 class="text-base font-bold text-white">Bulk Coin Adjustment</h3>
              <p class="text-xs text-slate-400 mt-0.5">
                Applying to <span class="font-bold text-indigo-400">{{ selectedUserIds.length }}</span> selected user(s)
              </p>
            </div>
            <button @click="showBulkCoinsModal = false" class="text-slate-500 hover:text-white" aria-label="Close">
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <!-- Action Type -->
          <div class="grid grid-cols-3 gap-2 text-xs">
            <button
              type="button"
              @click="bulkCoinAction = 'add_coins'"
              class="py-2 rounded-xl font-semibold border transition-all text-center"
              :class="bulkCoinAction === 'add_coins'
                ? 'bg-emerald-600 text-white border-emerald-500 shadow-md'
                : 'bg-slate-950 text-slate-400 border-slate-800 hover:bg-slate-850'"
            >
              Add Coins
            </button>
            <button
              type="button"
              @click="bulkCoinAction = 'deduct_coins'"
              class="py-2 rounded-xl font-semibold border transition-all text-center"
              :class="bulkCoinAction === 'deduct_coins'
                ? 'bg-amber-600 text-white border-amber-500 shadow-md'
                : 'bg-slate-950 text-slate-400 border-slate-800 hover:bg-slate-850'"
            >
              Deduct Coins
            </button>
            <button
              type="button"
              @click="bulkCoinAction = 'set_coins'"
              class="py-2 rounded-xl font-semibold border transition-all text-center"
              :class="bulkCoinAction === 'set_coins'
                ? 'bg-indigo-600 text-white border-indigo-500 shadow-md'
                : 'bg-slate-950 text-slate-400 border-slate-800 hover:bg-slate-850'"
            >
              Set Exact
            </button>
          </div>

          <!-- Amount -->
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">
              Coin Amount
            </label>
            <input
              type="number"
              min="0"
              v-model.number="bulkCoinAmount"
              class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-indigo-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
            />
          </div>

          <div class="flex items-center justify-end gap-3 pt-2">
            <button
              type="button"
              @click="showBulkCoinsModal = false"
              class="px-4 py-2 text-xs font-medium text-slate-400 hover:text-white hover:bg-slate-800 rounded-xl transition-colors"
            >
              Cancel
            </button>
            <button
              type="button"
              @click="executeBulkCoins"
              :disabled="isSavingBulkCoins"
              class="px-4 py-2 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-500 rounded-xl shadow-lg shadow-indigo-600/25 transition-all disabled:opacity-50"
            >
              <span v-if="isSavingBulkCoins" class="inline-block animate-spin w-3 h-3 border-2 border-white/40 border-t-transparent rounded-full align-middle mr-1"></span>
              Apply to Selected
            </button>
          </div>
        </div>
      </div>
    </teleport>

    <!-- ================= CREATE / EDIT GIFT CODE MODAL ================= -->
    <teleport to="body">
      <div
        v-if="showGiftCodeModal"
        class="fixed inset-0 z-[9999] bg-black/80 backdrop-blur-xl flex items-center justify-center p-4 overflow-y-auto"
      >
        <div class="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-lg shadow-2xl p-6 space-y-4">
          <div class="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 class="text-base font-bold text-white">
                {{ isEditingCode ? 'Edit Gift Promo Code' : 'Create New Gift Promo Code' }}
              </h3>
              <p class="text-xs text-slate-400 mt-0.5">
                Configure promo parameters, expiration, usage limits, and targeted users.
              </p>
            </div>
            <button @click="showGiftCodeModal = false" class="text-slate-500 hover:text-white" aria-label="Close">
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <div class="space-y-3.5">
            <!-- Code String -->
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                Promo Code <span class="text-rose-400">*</span>
              </label>
              <div class="flex gap-2">
                <input
                  type="text"
                  v-model="codeForm.code"
                  maxlength="100"
                  placeholder="e.g. VIP-BONUS50"
                  class="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 font-mono uppercase"
                />
                <button
                  type="button"
                  @click="generateRandomPromoCode"
                  class="px-3 py-2 text-xs font-semibold text-slate-300 bg-slate-800 hover:bg-slate-700/80 rounded-xl transition-colors border border-slate-700/60 whitespace-nowrap"
                >
                  Auto Generate
                </button>
              </div>
            </div>

            <!-- Coins & Max Uses -->
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  Coins Awarded <span class="text-rose-400">*</span>
                </label>
                <input
                  type="number"
                  min="1"
                  v-model.number="codeForm.coins"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-indigo-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
                />
              </div>

              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  Max Usages
                  <span class="text-[10px] text-slate-500 font-normal">(empty = unlimited)</span>
                </label>
                <input
                  type="number"
                  min="1"
                  v-model.number="codeForm.max_uses"
                  placeholder="Unlimited"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none"
                />
              </div>
            </div>

            <!-- Expiration Date -->
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                Expiration Date &amp; Time
                <span class="text-[10px] text-slate-500 font-normal">(optional)</span>
              </label>
              <input
                type="datetime-local"
                v-model="codeForm.expires_at"
                class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-indigo-500"
              />
            </div>

            <!-- Target User IDs -->
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                Allowed Telegram User IDs
                <span class="text-[10px] text-slate-500 font-normal">(comma or newline separated; empty = all users)</span>
              </label>
              <textarea
                v-model="codeForm.allowed_user_ids_text"
                rows="2"
                placeholder="12345678, 87654321"
                class="w-full bg-slate-950 border border-slate-800 rounded-xl p-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500 font-mono"
              ></textarea>
            </div>

            <!-- Note & Active Toggle -->
            <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
              <div class="sm:col-span-2">
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  Internal Note / Description
                </label>
                <input
                  type="text"
                  v-model="codeForm.note"
                  maxlength="500"
                  placeholder="e.g. Channel launch bonus"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label class="flex items-center gap-2 cursor-pointer pb-2">
                  <input type="checkbox" v-model="codeForm.is_active" class="rounded border-slate-700 bg-slate-800 text-indigo-600 focus:ring-0" />
                  <span class="text-xs text-slate-300 font-medium">Code is Active</span>
                </label>
              </div>
            </div>
          </div>

          <div class="flex items-center justify-end gap-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              @click="showGiftCodeModal = false"
              class="px-4 py-2 text-xs font-medium text-slate-400 hover:text-white hover:bg-slate-800 rounded-xl transition-colors"
            >
              Cancel
            </button>
            <button
              type="button"
              @click="submitGiftCode"
              :disabled="isSavingGiftCode"
              class="px-4 py-2 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-500 rounded-xl shadow-lg shadow-indigo-600/25 transition-all disabled:opacity-50"
            >
              <span v-if="isSavingGiftCode" class="inline-block animate-spin w-3 h-3 border-2 border-white/40 border-t-transparent rounded-full align-middle mr-1"></span>
              {{ isEditingCode ? 'Save Changes' : 'Create Code' }}
            </button>
          </div>
        </div>
      </div>
    </teleport>

    <!-- ================= VIEW REDEMPTIONS MODAL ================= -->
    <teleport to="body">
      <div
        v-if="showRedemptionsModal"
        class="fixed inset-0 z-[9999] bg-black/80 backdrop-blur-xl flex items-center justify-center p-4 overflow-y-auto"
      >
        <div class="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-2xl shadow-2xl p-6 space-y-4">
          <div class="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 class="text-base font-bold text-white flex items-center gap-2">
                Redemptions History
                <span class="font-mono text-xs bg-slate-950 px-2 py-0.5 rounded border border-slate-800 text-indigo-400">
                  {{ activeCodeForRedemptions?.code }}
                </span>
              </h3>
              <p class="text-xs text-slate-400 mt-0.5">
                Total redemptions: {{ redemptionsTotal }}
              </p>
            </div>
            <button @click="showRedemptionsModal = false" class="text-slate-500 hover:text-white" aria-label="Close">
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <div class="max-h-96 overflow-y-auto">
            <table class="w-full text-left text-xs">
              <thead class="bg-slate-950 border-b border-slate-800 text-slate-400 uppercase text-[10px] tracking-wider">
                <tr>
                  <th class="py-2.5 px-3">User ID</th>
                  <th class="py-2.5 px-3">Name</th>
                  <th class="py-2.5 px-3">Username</th>
                  <th class="py-2.5 px-3">Coins Awarded</th>
                  <th class="py-2.5 px-3">Redeemed At</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-800/60">
                <tr v-for="r in redemptionsList" :key="r.id" class="hover:bg-slate-800/30">
                  <td class="py-2.5 px-3 font-mono text-slate-300">{{ r.user_id }}</td>
                  <td class="py-2.5 px-3 text-white">{{ r.first_name || '—' }}</td>
                  <td class="py-2.5 px-3 font-mono text-slate-400">{{ r.username ? '@' + r.username : '—' }}</td>
                  <td class="py-2.5 px-3 font-bold text-amber-400 font-mono">+{{ r.coins_awarded }}</td>
                  <td class="py-2.5 px-3 text-slate-400 text-[11px] whitespace-nowrap">{{ formatDate(r.redeemed_at) }}</td>
                </tr>
                <tr v-if="redemptionsList.length === 0">
                  <td colspan="5" class="py-6 text-center text-slate-500">
                    No users have redeemed this code yet.
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Redemptions Pagination -->
          <div
            v-if="redemptionsTotal > 0"
            class="flex items-center justify-between text-xs text-slate-400 pt-2 border-t border-slate-800"
          >
            <div>
              Showing <span class="font-semibold text-white">{{ redemptionsOffset + 1 }}</span> to
              <span class="font-semibold text-white">{{ Math.min(redemptionsOffset + redemptionsLimit, redemptionsTotal) }}</span>
              of <span class="font-semibold text-white">{{ redemptionsTotal }}</span> redemptions
            </div>

            <div class="flex items-center gap-2">
              <button
                @click="changeRedemptionsPage(-1)"
                :disabled="redemptionsOffset === 0"
                class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 hover:text-white transition-colors disabled:opacity-40"
              >
                Previous
              </button>
              <span class="font-mono">
                Page {{ Math.floor(redemptionsOffset / redemptionsLimit) + 1 }} of {{ Math.max(1, Math.ceil(redemptionsTotal / redemptionsLimit)) }}
              </span>
              <button
                @click="changeRedemptionsPage(1)"
                :disabled="redemptionsOffset + redemptionsLimit >= redemptionsTotal"
                class="px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-slate-300 hover:text-white transition-colors disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>

          <div class="flex justify-end pt-2 border-t border-slate-800">
            <button
              @click="showRedemptionsModal = false"
              class="px-4 py-2 text-xs font-medium text-slate-300 bg-slate-800 hover:bg-slate-700/80 rounded-xl transition-colors"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </teleport>

    <!-- ================= BROADCAST MESSAGE MODAL ================= -->
    <teleport to="body">
      <div
        v-if="showBroadcastModal"
        class="fixed inset-0 z-[9999] bg-black/80 backdrop-blur-xl flex items-center justify-center p-4 overflow-y-auto"
      >
        <div class="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-lg shadow-2xl p-6 space-y-4">
          <div class="flex items-center justify-between pb-3 border-b border-slate-800">
            <div>
              <h3 class="text-base font-bold text-white">Broadcast Message to Bot Users</h3>
              <p class="text-xs text-slate-400 mt-0.5">
                Sends your announcement from the main bot (~14 msg/s, FloodWait-safe).
              </p>
            </div>
            <button @click="showBroadcastModal = false" class="text-slate-500 hover:text-white" aria-label="Close">
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">
              Message Text <span class="text-rose-400">*</span>
            </label>
            <textarea
              v-model="broadcastMessage"
              rows="5"
              maxlength="4000"
              placeholder="Important announcement for all bot users..."
              class="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-fuchsia-500"
            ></textarea>
            <div class="text-[10px] text-slate-500 mt-1 text-right">{{ broadcastMessage.length }} / 4000</div>
          </div>

          <label class="flex items-center gap-2 text-xs text-slate-300">
            <input type="checkbox" v-model="broadcastOnlyActive" class="rounded border-slate-700 bg-slate-800 text-fuchsia-600 focus:ring-0" />
            Send only to users active in the last 30 days (recommended for large audiences)
          </label>

          <div class="flex items-center justify-end gap-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              @click="showBroadcastModal = false"
              class="px-4 py-2 text-xs font-medium text-slate-400 hover:text-white hover:bg-slate-800 rounded-xl transition-colors"
            >
              Cancel
            </button>
            <button
              type="button"
              @click="submitBroadcast"
              :disabled="isSendingBroadcast || !broadcastMessage.trim()"
              class="px-4 py-2 text-xs font-semibold text-white bg-fuchsia-600 hover:bg-fuchsia-500 rounded-xl shadow-lg shadow-fuchsia-600/25 transition-all disabled:opacity-50"
            >
              <span v-if="isSendingBroadcast" class="inline-block animate-spin w-3 h-3 border-2 border-white/40 border-t-transparent rounded-full align-middle mr-1"></span>
              Send Broadcast
            </button>
          </div>
        </div>
      </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useBotStore } from '../stores/bot'
import { useDatasetStore } from '../stores/datasets'
import { useToast } from '../composables/useToast'
import { useConfirm } from '../composables/useConfirm'

const botStore = useBotStore()
const datasetStore = useDatasetStore()
const { success, error: toastError, info } = useToast()
const { ask } = useConfirm()

// Tabs
const activeTab = ref('settings') // 'settings' | 'users' | 'gift_codes' | 'forced_join'
const showConfigModal = ref(false)
const datasetFilterText = ref('')
const newChannelInput = ref('')

// Form state — token/hash fields are WRITE-ONLY: the backend never echoes
// stored secrets, so these stay empty unless the admin types a replacement.
const form = ref({
  is_enabled: false,
  bot_token: '',
  api_id: null,
  api_hash: '',
  allowed_datasets: [],
  dataset_fields: {},
  dataset_display_fields: {},
  dataset_field_aliases: {},
  initial_user_coins: 100,
  referral_reward_coins: 10,
  default_field_cost: 5,
  dataset_field_costs: {},
  forced_join_enabled: false,
  forced_join_bot_token: '',
  forced_join_api_endpoint: 'https://api.telegram.org',
  forced_join_channels: [],
  result_bot_enabled: false,
  result_bot_token: '',
  result_bot_api_endpoint: 'https://api.telegram.org',
  search_cache_max_records: 15,
  search_cache_ttl_minutes: 10,
})

const initialFormSnapshot = ref('')

const isFormDirty = computed(() => {
  if (!initialFormSnapshot.value) return false
  return JSON.stringify(form.value) !== initialFormSnapshot.value
})

// ================= BOT RUNTIME (admin controls) =================
const botRuntime = ref({ is_running: false, result_bot_running: false, events: {} })
let runtimeStatsTimer = null
const fetchRuntimeStats = async () => {
  try {
    const res = await botStore.fetchRuntimeStats()
    if (res.success) botRuntime.value = res.data
  } catch {
    /* non-critical */
  }
}

// ================= BOT USERS STATE =================
const userSearchQuery = ref('')
const userStatusFilter = ref('all') // 'all' | 'active' | 'banned' | 'exempt'
const userLimit = ref(20)
const userOffset = ref(0)
const selectedUserIds = ref([])

// Edit Coins Modal
const showEditCoinsModal = ref(false)
const editingUser = ref(null)
const coinEditMode = ref('set') // 'set' | 'adjust'
const coinEditAmount = ref(0)
const isSavingCoins = ref(false)

// Bulk Coins Modal
const showBulkCoinsModal = ref(false)
const bulkCoinAction = ref('add_coins') // 'add_coins' | 'deduct_coins' | 'set_coins'
const bulkCoinAmount = ref(10)
const isSavingBulkCoins = ref(false)

// Edit User Permissions Modal (Exemption, Timed Ban, Allowed Datasets)
const showEditUserModal = ref(false)
const isSavingPermissions = ref(false)
const userForm = ref({
  user_id: null,
  is_exempt_from_forced_join: false,
  ban_type: 'none', // 'none' | 'permanent' | 'timed'
  banned_until: '',
  timed_duration_preset: '24h',
  allowed_datasets_mode: 'all', // 'all' | 'specific'
  allowed_datasets: [],
})

// User Activity Logs Modal
const showUserLogsModal = ref(false)
const activeLogUser = ref(null)
const userLogsList = ref([])
const userLogsTotal = ref(0)
const userLogsOffset = ref(0)
const userLogsLimit = ref(20)
const userLogsFilterType = ref('')
const isLoadingUserLogs = ref(false)

// ================= GIFT CODES STATE =================
const giftCodeSearchQuery = ref('')
const giftCodeLimit = ref(20)
const giftCodeOffset = ref(0)
const showGiftCodeModal = ref(false)
const isSavingGiftCode = ref(false)
const isEditingCode = ref(false)
const editingCodeId = ref(null)

const codeForm = ref({
  code: '',
  coins: 10,
  max_uses: null,
  expires_at: '',
  allowed_user_ids_text: '',
  note: '',
  is_active: true,
})

const showRedemptionsModal = ref(false)
const activeCodeForRedemptions = ref(null)
const redemptionsList = ref([])
const redemptionsLimit = ref(20)
const redemptionsOffset = ref(0)
const redemptionsTotal = ref(0)

// ================= BROADCAST STATE =================
const showBroadcastModal = ref(false)
const broadcastMessage = ref('')
const broadcastOnlyActive = ref(true)
const isSendingBroadcast = ref(false)
const isRestartingResultBot = ref(false)

// ================= FORCED JOIN AUDIT LOGS STATE =================
const fjoinLogsLimit = ref(20)
const fjoinLogsOffset = ref(0)

// ================= COMPUTED =================
const readyDatasets = computed(() => {
  return (datasetStore.datasets || []).filter((d) => d.status === 'ready')
})

const filteredReadyDatasets = computed(() => {
  const q = datasetFilterText.value.trim().toLowerCase()
  if (!q) return readyDatasets.value
  return readyDatasets.value.filter(
    (d) =>
      d.display_name.toLowerCase().includes(q) ||
      d.dataset_id.toLowerCase().includes(q)
  )
})

// Datasets tab pagination (client-side over the filtered list)
const datasetPageSize = ref(5)
const datasetPage = ref(0)
const totalDatasetPages = computed(() =>
  Math.max(1, Math.ceil(filteredReadyDatasets.value.length / datasetPageSize.value))
)
const currentDatasetPage = computed(() => Math.min(datasetPage.value, totalDatasetPages.value - 1))
const paginatedReadyDatasets = computed(() => {
  const start = currentDatasetPage.value * datasetPageSize.value
  return filteredReadyDatasets.value.slice(start, start + datasetPageSize.value)
})
const changeDatasetPage = (delta) => {
  const next = currentDatasetPage.value + delta
  if (next >= 0 && next < totalDatasetPages.value) {
    datasetPage.value = next
  }
}
watch(datasetFilterText, () => {
  datasetPage.value = 0
})

const isAllUsersSelected = computed(() => {
  if (!botStore.users || botStore.users.length === 0) return false
  return botStore.users.every((u) => selectedUserIds.value.includes(u.user_id))
})

const UNIQUE_KEYWORDS = [
  'phone', 'mobile', 'tel', 'national', 'code', 'id', 'card',
  'account', 'user', 'username', 'email', 'mail', 'identity',
  'serial', 'passport', 'melli'
]

const isUniqueIdentifierField = (col) => {
  const lower = String(col || '').toLowerCase()
  return UNIQUE_KEYWORDS.some((k) => lower.includes(k))
}

const getSmartFields = (ds) => {
  const allCols = ds.indexed_columns || []
  const matched = allCols.filter((col) => isUniqueIdentifierField(col))
  return matched.length > 0 ? matched : allCols
}

// Format utilities
const formatBytes = (bytes) => {
  if (!bytes || bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i]
}

const formatDate = (isoStr) => {
  if (!isoStr) return '—'
  try {
    const d = new Date(isoStr)
    return d.toLocaleString([], {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return isoStr
  }
}

const isExpired = (isoStr) => {
  if (!isoStr) return false
  return new Date(isoStr).getTime() < Date.now()
}

const copyText = async (txt) => {
  try {
    await navigator.clipboard.writeText(txt)
    success(`Copied: ${txt}`)
  } catch {
    // Fallback for non-HTTPS / older contexts
    const ta = document.createElement('textarea')
    ta.value = txt
    ta.style.position = 'fixed'
    ta.style.opacity = '0'
    document.body.appendChild(ta)
    ta.select()
    try {
      document.execCommand('copy')
      success(`Copied: ${txt}`)
    } catch {
      toastError('Copy failed — please copy manually.')
    }
    document.body.removeChild(ta)
  }
}

// ================= FIELD ALIASES =================
// Default display alias: raw column name minus underscores, Title Case.
const defaultFieldAlias = (col) =>
  String(col || '').replace(/[_-]+/g, ' ').trim().replace(/\b\w/g, (ch) => ch.toUpperCase())

const getFieldAlias = (datasetId, col) => {
  const cfg = form.value.dataset_field_aliases?.[datasetId]
  return (cfg && cfg[col]) || ''
}

const setFieldAlias = (datasetId, col, value) => {
  if (!form.value.dataset_field_aliases) form.value.dataset_field_aliases = {}
  if (!form.value.dataset_field_aliases[datasetId]) form.value.dataset_field_aliases[datasetId] = {}
  const clean = String(value || '').trim()
  if (clean) {
    form.value.dataset_field_aliases[datasetId][col] = clean
  } else {
    delete form.value.dataset_field_aliases[datasetId][col]
  }
}

// ================= TAB SWITCHING =================
const switchTab = async (tab) => {
  activeTab.value = tab
  if (tab === 'users') {
    await loadUsers()
  } else if (tab === 'gift_codes') {
    await loadGiftCodes()
  } else if (tab === 'forced_join') {
    await botStore.fetchForcedJoinStats()
    await loadForcedJoinLogs()
  } else if (tab === 'settings') {
    await fetchRuntimeStats()
  }
}

const onForcedJoinToggle = async () => {
  if (form.value.forced_join_enabled) {
    await switchTab('forced_join')
    success('Forced Join enabled! You can now configure channels and invite links.')
  } else {
    if (activeTab.value === 'forced_join') {
      activeTab.value = 'settings'
    }
  }
}

// ================= MOUNTED & LOAD =================
onMounted(async () => {
  await loadData()
  await fetchRuntimeStats()
  runtimeStatsTimer = setInterval(fetchRuntimeStats, 30000)
  window.addEventListener('keydown', onGlobalKeydown)
})

onBeforeUnmount(() => {
  if (runtimeStatsTimer) clearInterval(runtimeStatsTimer)
  window.removeEventListener('keydown', onGlobalKeydown)
})

// Esc closes the top-most open modal
const onGlobalKeydown = (e) => {
  if (e.key !== 'Escape') return
  if (showBroadcastModal.value) return (showBroadcastModal.value = false)
  if (showRedemptionsModal.value) return (showRedemptionsModal.value = false)
  if (showGiftCodeModal.value) return (showGiftCodeModal.value = false)
  if (showBulkCoinsModal.value) return (showBulkCoinsModal.value = false)
  if (showEditCoinsModal.value) return (showEditCoinsModal.value = false)
  if (showUserLogsModal.value) return (showUserLogsModal.value = false)
  if (showEditUserModal.value) return (showEditUserModal.value = false)
}

const loadData = async () => {
  await datasetStore.fetchDatasets()
  const res = await botStore.fetchSettings()
  if (res.success) {
    const serverAllowed = Array.isArray(res.data.allowed_datasets) ? [...res.data.allowed_datasets] : []
    const serverFields = res.data.dataset_fields ? { ...res.data.dataset_fields } : {}
    const serverDisplay = res.data.dataset_display_fields ? { ...res.data.dataset_display_fields } : {}
    const serverCosts = res.data.dataset_field_costs ? { ...res.data.dataset_field_costs } : {}

    readyDatasets.value.forEach((ds) => {
      if (!serverFields[ds.dataset_id] || serverFields[ds.dataset_id].length === 0) {
        serverFields[ds.dataset_id] = getSmartFields(ds)
      }
      if (!serverDisplay[ds.dataset_id] || serverDisplay[ds.dataset_id].length === 0) {
        const allCols = ds.schema_info?.length
          ? ds.schema_info.map((c) => c.name)
          : (ds.indexed_columns || [])
        serverDisplay[ds.dataset_id] = [...allCols]
      }
    })

    form.value = {
      is_enabled: Boolean(res.data.is_enabled),
      bot_token: '', // write-only: stored token never returned by API
      api_id: res.data.api_id,
      api_hash: '',
      allowed_datasets: serverAllowed,
      dataset_fields: serverFields,
      dataset_display_fields: serverDisplay,
      dataset_field_aliases: res.data.dataset_field_aliases
        ? JSON.parse(JSON.stringify(res.data.dataset_field_aliases))
        : {},
      initial_user_coins: res.data.initial_user_coins ?? 100,
      referral_reward_coins: res.data.referral_reward_coins ?? 10,
      default_field_cost: res.data.default_field_cost ?? 5,
      dataset_field_costs: serverCosts,
      forced_join_enabled: Boolean(res.data.forced_join_enabled),
      forced_join_bot_token: '',
      forced_join_api_endpoint: res.data.forced_join_api_endpoint || 'https://api.telegram.org',
      forced_join_channels: Array.isArray(res.data.forced_join_channels) ? [...res.data.forced_join_channels] : [],
      result_bot_enabled: Boolean(res.data.result_bot_enabled),
      result_bot_token: '',
      result_bot_api_endpoint: res.data.result_bot_api_endpoint || 'https://api.telegram.org',
      search_cache_max_records: res.data.search_cache_max_records ?? 15,
      search_cache_ttl_minutes: res.data.search_cache_ttl_minutes ?? 10,
    }

    initialFormSnapshot.value = JSON.stringify(form.value)

    if (form.value.forced_join_enabled) {
      await botStore.fetchForcedJoinStats()
    }
  }
}

// ================= DATASETS & PRICING =================
const openConfigModal = () => {
  datasetFilterText.value = ''
  showConfigModal.value = true
}

const closeConfigModal = () => {
  showConfigModal.value = false
}

const allColumnsOf = (ds) => {
  if (ds.schema_info?.length) return ds.schema_info.map((c) => c.name)
  return ds.indexed_columns || []
}

const isDisplayFieldSelected = (datasetId, col) => {
  const cfg = form.value.dataset_display_fields?.[datasetId]
  if (!cfg || cfg.length === 0) return true
  return cfg.includes(col)
}

const toggleDisplayField = (datasetId, col) => {
  if (!form.value.dataset_display_fields) form.value.dataset_display_fields = {}
  const ds = readyDatasets.value.find((d) => d.dataset_id === datasetId)
  const allCols = ds ? allColumnsOf(ds) : []
  let current = form.value.dataset_display_fields[datasetId]
    ? [...form.value.dataset_display_fields[datasetId]]
    : [...allCols]

  if (current.includes(col)) {
    current = current.filter((c) => c !== col)
  } else {
    current.push(col)
  }
  form.value.dataset_display_fields[datasetId] = current
}

const selectAllDisplayFields = (ds) => {
  if (!form.value.dataset_display_fields) form.value.dataset_display_fields = {}
  form.value.dataset_display_fields[ds.dataset_id] = allColumnsOf(ds)
}

const clearDisplayFields = (ds) => {
  if (!form.value.dataset_display_fields) form.value.dataset_display_fields = {}
  form.value.dataset_display_fields[ds.dataset_id] = []
}

const getDisplayCount = (ds) => {
  const cfg = form.value.dataset_display_fields?.[ds.dataset_id]
  if (!cfg || cfg.length === 0) return allColumnsOf(ds).length
  return cfg.length
}

const getSearchableCount = (ds) => {
  const cfg = form.value.dataset_fields?.[ds.dataset_id]
  if (!cfg || cfg.length === 0) return (ds.indexed_columns || []).length
  return cfg.length
}

const datasetTotalCost = (datasetId) => {
  const ds = readyDatasets.value.find((d) => d.dataset_id === datasetId)
  if (!ds) return 0
  const cfg = form.value.dataset_display_fields?.[datasetId]
  const visibleCols = (!cfg || cfg.length === 0) ? allColumnsOf(ds) : cfg
  let total = 0
  for (const c of visibleCols) {
    total += getFieldCost(datasetId, c)
  }
  return total
}

const totalSearchableFieldsCount = computed(() => {
  let total = 0
  readyDatasets.value.forEach((ds) => {
    if (form.value.allowed_datasets.includes(ds.dataset_id)) {
      total += getSearchableCount(ds)
    }
  })
  return total
})

const totalDisplayFieldsCount = computed(() => {
  let total = 0
  readyDatasets.value.forEach((ds) => {
    if (form.value.allowed_datasets.includes(ds.dataset_id)) {
      total += getDisplayCount(ds)
    }
  })
  return total
})

const isDatasetEnabled = (datasetId) => {
  return (form.value.allowed_datasets || []).includes(datasetId)
}

const toggleDataset = (datasetId) => {
  let list = Array.isArray(form.value.allowed_datasets) ? [...form.value.allowed_datasets] : []
  if (list.includes(datasetId)) {
    list = list.filter((id) => id !== datasetId)
  } else {
    list.push(datasetId)
    const ds = readyDatasets.value.find((d) => d.dataset_id === datasetId)
    if (ds && (!form.value.dataset_fields[datasetId] || form.value.dataset_fields[datasetId].length === 0)) {
      form.value.dataset_fields[datasetId] = getSmartFields(ds)
    }
  }
  form.value.allowed_datasets = list
}

const selectAllDatasets = () => {
  form.value.allowed_datasets = readyDatasets.value.map((d) => d.dataset_id)
}

const deselectAllDatasets = () => {
  form.value.allowed_datasets = []
}

const resetToSmartDefaults = () => {
  readyDatasets.value.forEach((ds) => {
    form.value.dataset_fields[ds.dataset_id] = getSmartFields(ds)
  })
  success('Smart unique fields applied across all datasets!')
}

const isFieldSelected = (datasetId, col) => {
  const fields = form.value.dataset_fields?.[datasetId]
  if (!fields || fields.length === 0) return true
  return fields.includes(col)
}

const toggleField = (datasetId, col) => {
  if (!form.value.dataset_fields) form.value.dataset_fields = {}
  const ds = readyDatasets.value.find((d) => d.dataset_id === datasetId)
  const allCols = ds ? (ds.indexed_columns || []) : []
  let current = form.value.dataset_fields[datasetId]
    ? [...form.value.dataset_fields[datasetId]]
    : [...allCols]

  if (current.includes(col)) {
    current = current.filter((c) => c !== col)
  } else {
    current.push(col)
  }
  form.value.dataset_fields[datasetId] = current
}

const selectAllFields = (ds) => {
  if (!form.value.dataset_fields) form.value.dataset_fields = {}
  form.value.dataset_fields[ds.dataset_id] = [...(ds.indexed_columns || [])]
}

const selectSmartFields = (ds) => {
  if (!form.value.dataset_fields) form.value.dataset_fields = {}
  form.value.dataset_fields[ds.dataset_id] = getSmartFields(ds)
}

const getFieldCost = (datasetId, col) => {
  const costs = form.value.dataset_field_costs?.[datasetId]
  if (costs && costs[col] !== undefined) {
    return Number(costs[col])
  }
  return form.value.default_field_cost || 5
}

const setFieldCost = (datasetId, col, val) => {
  if (!form.value.dataset_field_costs) form.value.dataset_field_costs = {}
  if (!form.value.dataset_field_costs[datasetId]) form.value.dataset_field_costs[datasetId] = {}
  const parsed = parseInt(val, 10)
  form.value.dataset_field_costs[datasetId][col] = isNaN(parsed) ? 0 : Math.max(0, parsed)
}

// ================= BOT USERS LOGIC =================
const loadUsers = async () => {
  let is_banned = null
  if (userStatusFilter.value === 'active') is_banned = false
  if (userStatusFilter.value === 'banned') is_banned = true

  await botStore.fetchUsers({
    search: userSearchQuery.value.trim(),
    is_banned,
    limit: userLimit.value,
    offset: userOffset.value,
  })
}

const changeUserPage = async (delta) => {
  const newOffset = userOffset.value + delta * userLimit.value
  if (newOffset >= 0 && newOffset < botStore.totalUsers) {
    userOffset.value = newOffset
    await loadUsers()
  }
}

const toggleSelectAllUsers = () => {
  if (isAllUsersSelected.value) {
    selectedUserIds.value = []
  } else {
    selectedUserIds.value = botStore.users.map((u) => u.user_id)
  }
}

const toggleUserBan = async (user) => {
  const nextStatus = !user.is_banned
  const actionName = nextStatus ? 'Ban' : 'Unban'
  const ok = await ask({
    title: `${actionName} User ${user.user_id}?`,
    message: `Are you sure you want to ${actionName.toLowerCase()} this user? They will ${nextStatus ? 'lose' : 'regain'} access to the bot.`,
    confirmText: actionName,
    type: nextStatus ? 'danger' : 'info',
  })
  if (!ok) return

  const res = await botStore.updateBotUser(user.user_id, { is_banned: nextStatus })
  if (res.success) {
    success(`User ${user.user_id} has been ${actionName.toLowerCase()}ned.`)
    await loadUsers()
  } else {
    toastError(res.error || 'Failed to update user')
  }
}

const openEditUserCoins = (user) => {
  editingUser.value = user
  coinEditMode.value = 'set'
  coinEditAmount.value = user.coins
  showEditCoinsModal.value = true
}

const submitEditUserCoins = async () => {
  if (!editingUser.value) return
  isSavingCoins.value = true
  try {
    const payload = {}
    if (coinEditMode.value === 'set') {
      payload.coins = Math.max(0, parseInt(coinEditAmount.value, 10) || 0)
    } else {
      payload.coin_adjustment = parseInt(coinEditAmount.value, 10) || 0
    }

    const res = await botStore.updateBotUser(editingUser.value.user_id, payload)
    if (res.success) {
      success(`Coins updated for user ${editingUser.value.user_id}!`)
      showEditCoinsModal.value = false
      await loadUsers()
    } else {
      toastError(res.error || 'Failed to update coins')
    }
  } finally {
    isSavingCoins.value = false
  }
}

// User Permissions & Settings (Exemption, Timed Ban, Allowed Datasets)
const openEditUser = (user) => {
  editingUser.value = user
  let banType = 'none'
  let bannedUntil = ''
  if (user.is_banned) {
    banType = 'permanent'
  } else if (user.banned_until && !isExpired(user.banned_until)) {
    banType = 'timed'
    bannedUntil = user.banned_until.slice(0, 16)
  }

  const hasSpecificDatasets = Array.isArray(user.allowed_datasets) && user.allowed_datasets.length > 0

  userForm.value = {
    user_id: user.user_id,
    is_exempt_from_forced_join: Boolean(user.is_exempt_from_forced_join),
    ban_type: banType,
    banned_until: bannedUntil,
    timed_duration_preset: '24h',
    allowed_datasets_mode: hasSpecificDatasets ? 'specific' : 'all',
    allowed_datasets: hasSpecificDatasets ? [...user.allowed_datasets] : [],
  }
  showEditUserModal.value = true
}

const applyTimedPreset = (preset) => {
  userForm.value.timed_duration_preset = preset
  const now = new Date()
  if (preset === '1h') now.setHours(now.getHours() + 1)
  else if (preset === '24h') now.setDate(now.getDate() + 1)
  else if (preset === '3d') now.setDate(now.getDate() + 3)
  else if (preset === '7d') now.setDate(now.getDate() + 7)
  else if (preset === '30d') now.setDate(now.getDate() + 30)

  const pad = (n) => String(n).padStart(2, '0')
  userForm.value.banned_until = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`
}

const toggleUserAllowedDataset = (dsId) => {
  const current = [...userForm.value.allowed_datasets]
  const idx = current.indexOf(dsId)
  if (idx !== -1) {
    current.splice(idx, 1)
  } else {
    current.push(dsId)
  }
  userForm.value.allowed_datasets = current
}

const submitEditUserPermissions = async () => {
  if (!editingUser.value) return
  isSavingPermissions.value = true
  try {
    const payload = {
      is_exempt_from_forced_join: Boolean(userForm.value.is_exempt_from_forced_join),
    }

    if (userForm.value.ban_type === 'permanent') {
      payload.is_banned = true
      payload.banned_until = null
    } else if (userForm.value.ban_type === 'timed') {
      if (!userForm.value.banned_until) {
        toastError('Please select a ban expiration date & time')
        return
      }
      payload.is_banned = false
      payload.banned_until = new Date(userForm.value.banned_until).toISOString()
    } else {
      payload.is_banned = false
      payload.banned_until = null
    }

    if (userForm.value.allowed_datasets_mode === 'specific') {
      payload.allowed_datasets = userForm.value.allowed_datasets
    } else {
      payload.allowed_datasets = []
    }

    const res = await botStore.updateBotUser(editingUser.value.user_id, payload)
    if (res.success) {
      success(`User ${editingUser.value.user_id} permissions saved successfully!`)
      showEditUserModal.value = false
      await loadUsers()
    } else {
      toastError(res.error || 'Failed to update user permissions')
    }
  } finally {
    isSavingPermissions.value = false
  }
}

// User Activity Logs Modal
const openUserLogs = async (user) => {
  activeLogUser.value = user
  userLogsList.value = []
  userLogsOffset.value = 0
  userLogsFilterType.value = ''
  showUserLogsModal.value = true
  await fetchActiveUserLogs()
}

const fetchActiveUserLogs = async () => {
  if (!activeLogUser.value) return
  isLoadingUserLogs.value = true
  try {
    const res = await botStore.fetchUserLogs(activeLogUser.value.user_id, {
      activity_type: userLogsFilterType.value,
      limit: userLogsLimit.value,
      offset: userLogsOffset.value,
    })
    if (res.success) {
      userLogsList.value = res.data
      userLogsTotal.value = res.total
    } else {
      toastError(res.error || 'Failed to load user logs')
    }
  } finally {
    isLoadingUserLogs.value = false
  }
}

const changeUserLogsPage = async (delta) => {
  const newOffset = userLogsOffset.value + delta * userLogsLimit.value
  if (newOffset >= 0 && newOffset < userLogsTotal.value) {
    userLogsOffset.value = newOffset
    await fetchActiveUserLogs()
  }
}

const executeBulkBan = async (ban) => {
  const action = ban ? 'ban' : 'unban'
  const actionTitle = ban ? 'Ban' : 'Unban'
  const ok = await ask({
    title: `${actionTitle} ${selectedUserIds.value.length} Users?`,
    message: `Are you sure you want to bulk ${action} all ${selectedUserIds.value.length} selected users?`,
    confirmText: `${actionTitle} All`,
    type: ban ? 'danger' : 'info',
  })
  if (!ok) return

  const res = await botStore.bulkBotUserAction({
    user_ids: selectedUserIds.value,
    action,
  })
  if (res.success) {
    success(`Successfully ${action}ned ${res.data.affected} users.`)
    selectedUserIds.value = []
    await loadUsers()
  } else {
    toastError(res.error || 'Bulk action failed')
  }
}

const executeBulkExempt = async (exempt) => {
  const action = exempt ? 'exempt_fjoin' : 'unexempt_fjoin'
  const actionTitle = exempt ? 'Exempt from Forced Join' : 'Cancel Forced-Join Exemption'
  const ok = await ask({
    title: `${actionTitle}?`,
    message: `Are you sure you want to apply this to all ${selectedUserIds.value.length} selected users?`,
    confirmText: 'Apply',
    type: 'info',
  })
  if (!ok) return

  const res = await botStore.bulkBotUserAction({
    user_ids: selectedUserIds.value,
    action,
  })
  if (res.success) {
    success(`Updated forced-join exemption for ${res.data.affected} users.`)
    selectedUserIds.value = []
    await loadUsers()
  } else {
    toastError(res.error || 'Bulk action failed')
  }
}

const openBulkCoinsModal = () => {
  bulkCoinAction.value = 'add_coins'
  bulkCoinAmount.value = 10
  showBulkCoinsModal.value = true
}

const executeBulkCoins = async () => {
  isSavingBulkCoins.value = true
  try {
    const res = await botStore.bulkBotUserAction({
      user_ids: selectedUserIds.value,
      action: bulkCoinAction.value,
      amount: Math.max(0, parseInt(bulkCoinAmount.value, 10) || 0),
    })
    if (res.success) {
      success(`Successfully updated coins for ${res.data.affected} users.`)
      showBulkCoinsModal.value = false
      selectedUserIds.value = []
      await loadUsers()
    } else {
      toastError(res.error || 'Failed to adjust coins')
    }
  } finally {
    isSavingBulkCoins.value = false
  }
}

// ================= GIFT CODES LOGIC =================
const loadGiftCodes = async () => {
  await botStore.fetchGiftCodes({
    search: giftCodeSearchQuery.value.trim(),
    limit: giftCodeLimit.value,
    offset: giftCodeOffset.value,
  })
}

const changeGiftCodePage = async (delta) => {
  const newOffset = giftCodeOffset.value + delta * giftCodeLimit.value
  if (newOffset >= 0 && newOffset < botStore.totalGiftCodes) {
    giftCodeOffset.value = newOffset
    await loadGiftCodes()
  }
}

const generateRandomPromoCode = () => {
  const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
  let part = ''
  for (let i = 0; i < 8; i++) {
    part += chars.charAt(Math.floor(Math.random() * chars.length))
  }
  codeForm.value.code = `XRC-${part}`
}

const openCreateGiftCodeModal = () => {
  isEditingCode.value = false
  editingCodeId.value = null
  generateRandomPromoCode()
  codeForm.value.coins = 25
  codeForm.value.max_uses = null
  codeForm.value.expires_at = ''
  codeForm.value.allowed_user_ids_text = ''
  codeForm.value.note = ''
  codeForm.value.is_active = true
  showGiftCodeModal.value = true
}

const openEditGiftCodeModal = (code) => {
  isEditingCode.value = true
  editingCodeId.value = code.id
  codeForm.value.code = code.code
  codeForm.value.coins = code.coins
  codeForm.value.max_uses = code.max_uses
  codeForm.value.expires_at = code.expires_at ? code.expires_at.slice(0, 16) : ''
  codeForm.value.allowed_user_ids_text = (code.allowed_user_ids || []).join(', ')
  codeForm.value.note = code.note || ''
  codeForm.value.is_active = Boolean(code.is_active)
  showGiftCodeModal.value = true
}

const submitGiftCode = async () => {
  const rawCode = codeForm.value.code.trim().toUpperCase()
  if (!rawCode) {
    toastError('Please enter a promo code')
    return
  }

  let allowedList = null
  if (codeForm.value.allowed_user_ids_text.trim()) {
    const rawParts = codeForm.value.allowed_user_ids_text.split(/[\s,]+/).filter(Boolean)
    const parsedNums = rawParts.map((p) => parseInt(p, 10)).filter((n) => !isNaN(n))
    if (parsedNums.length > 0) allowedList = parsedNums
    const dropped = rawParts.length - parsedNums.length
    if (dropped > 0) {
      info(`${dropped} non-numeric entr${dropped === 1 ? 'y was' : 'ies were'} ignored in Allowed User IDs.`)
    }
  }

  isSavingGiftCode.value = true
  try {
    const payload = {
      code: rawCode,
      coins: Math.max(1, parseInt(codeForm.value.coins, 10) || 10),
      max_uses: codeForm.value.max_uses ? Math.max(1, parseInt(codeForm.value.max_uses, 10)) : null,
      expires_at: codeForm.value.expires_at ? new Date(codeForm.value.expires_at).toISOString() : null,
      allowed_user_ids: allowedList,
      note: codeForm.value.note.trim() || null,
      is_active: Boolean(codeForm.value.is_active),
    }

    if (isEditingCode.value && editingCodeId.value) {
      const res = await botStore.updateGiftCode(editingCodeId.value, payload)
      if (res.success) {
        success('Gift code updated successfully!')
        showGiftCodeModal.value = false
      } else {
        toastError(res.error || 'Failed to update gift code')
      }
    } else {
      const res = await botStore.createGiftCode(payload)
      if (res.success) {
        success('Gift code created successfully!')
        showGiftCodeModal.value = false
        giftCodeOffset.value = 0
        await loadGiftCodes()
      } else {
        toastError(res.error || 'Failed to create gift code')
      }
    }
  } finally {
    isSavingGiftCode.value = false
  }
}

const confirmDeleteGiftCode = async (code) => {
  const ok = await ask({
    title: `Delete Gift Code ${code.code}?`,
    message: 'Are you sure you want to permanently delete this gift code and its redemption logs?',
    confirmText: 'Delete Code',
    type: 'danger',
  })
  if (!ok) return

  const res = await botStore.deleteGiftCode(code.id)
  if (res.success) {
    success('Gift code deleted.')
    if (giftCodeOffset.value >= botStore.totalGiftCodes && giftCodeOffset.value > 0) {
      giftCodeOffset.value = Math.max(0, giftCodeOffset.value - giftCodeLimit.value)
    }
    await loadGiftCodes()
  } else {
    toastError(res.error || 'Failed to delete gift code')
  }
}

const openRedemptionsModal = async (code) => {
  activeCodeForRedemptions.value = code
  redemptionsList.value = []
  redemptionsOffset.value = 0
  redemptionsTotal.value = 0
  showRedemptionsModal.value = true
  await fetchRedemptions()
}

const fetchRedemptions = async () => {
  if (!activeCodeForRedemptions.value) return
  const res = await botStore.fetchGiftCodeRedemptions(activeCodeForRedemptions.value.id, {
    limit: redemptionsLimit.value,
    offset: redemptionsOffset.value,
  })
  if (res.success) {
    redemptionsList.value = res.data
    redemptionsTotal.value = res.total
  } else {
    toastError(res.error || 'Failed to load redemptions')
  }
}

const changeRedemptionsPage = async (delta) => {
  const newOffset = redemptionsOffset.value + delta * redemptionsLimit.value
  if (newOffset >= 0 && newOffset < redemptionsTotal.value) {
    redemptionsOffset.value = newOffset
    await fetchRedemptions()
  }
}

// ================= BROADCAST & RUNTIME CONTROLS =================
const openBroadcastModal = () => {
  broadcastMessage.value = ''
  broadcastOnlyActive.value = true
  showBroadcastModal.value = true
}

const submitBroadcast = async () => {
  const text = broadcastMessage.value.trim()
  if (!text) return
  const ok = await ask({
    title: 'Send broadcast message?',
    message: `This will be delivered to all${broadcastOnlyActive.value ? ' active (30d)' : ''} bot users. Continue?`,
    confirmText: 'Send',
    type: 'warning',
  })
  if (!ok) return

  isSendingBroadcast.value = true
  try {
    const res = await botStore.broadcastToUsers({ message: text, only_active: broadcastOnlyActive.value })
    if (res.success) {
      success(`Broadcast queued for ${res.queued} user(s) — sent ${res.sent}, failed ${res.failed}.`)
      showBroadcastModal.value = false
    } else {
      toastError(res.error || 'Broadcast failed')
    }
  } finally {
    isSendingBroadcast.value = false
  }
}

// ================= FORCED JOIN MANAGEMENT =================
const loadForcedJoinLogs = async () => {
  await botStore.fetchForcedJoinLogs({
    limit: fjoinLogsLimit.value,
    offset: fjoinLogsOffset.value,
  })
}

const changeFJoinLogsPage = async (delta) => {
  const newOffset = fjoinLogsOffset.value + delta * fjoinLogsLimit.value
  if (newOffset >= 0 && newOffset < botStore.totalFJoinLogs) {
    fjoinLogsOffset.value = newOffset
    await loadForcedJoinLogs()
  }
}

const submitAddChannel = async () => {
  const input = newChannelInput.value.trim()
  if (!input) return

  const res = await botStore.addChannel(input)
  if (res.success) {
    newChannelInput.value = ''
    form.value.forced_join_channels = [...(botStore.settings.forced_join_channels || [])]
    initialFormSnapshot.value = JSON.stringify(form.value)
    await botStore.fetchForcedJoinStats()
    await loadForcedJoinLogs()
    success(`Channel "${res.channel.title}" verified with dedicated bot invite link!`)
  } else {
    toastError(res.error || 'Failed to add channel')
  }
}

const deleteChannel = async (chatId) => {
  const ok = await ask({
    title: 'Remove Channel?',
    message: 'Are you sure you want to remove this channel from the forced join requirement?',
    confirmText: 'Remove',
    type: 'danger',
  })
  if (!ok) return

  const res = await botStore.removeChannel(chatId)
  if (res.success) {
    form.value.forced_join_channels = form.value.forced_join_channels.filter(
      (c) => String(c.chat_id) !== String(chatId)
    )
    initialFormSnapshot.value = JSON.stringify(form.value)
    await botStore.fetchForcedJoinStats()
    success('Channel removed.')
  } else {
    toastError(res.error || 'Failed to remove channel')
  }
}

// ================= TEST & SAVE ACTIONS =================
const runTestConnection = async () => {
  // Allow testing with the stored token (field is write-only, may be empty)
  if (!form.value.bot_token && !botStore.settings.bot_token_masked) {
    toastError('Please enter a bot token to test')
    return
  }
  const res = await botStore.testConnection({
    bot_token: form.value.bot_token,
    api_id: form.value.api_id,
    api_hash: form.value.api_hash,
    use_stored: !form.value.bot_token,
  })
  if (res.success) {
    success(`Telegram verified: @${res.bot_info?.username}`)
  } else {
    toastError(res.error || 'Connection test failed')
  }
}

const testResultBot = async () => {
  if (!form.value.result_bot_token && !botStore.settings.result_bot_token_masked) {
    toastError('Please enter the result bot token to test')
    return
  }
  const res = await botStore.testResultBot({
    bot_token: form.value.result_bot_token,
    use_stored: !form.value.result_bot_token,
  })
  if (res.success) {
    success(`Result bot verified: @${res.bot_info?.username} (protected delivery ready)`)
  } else {
    toastError(res.error || 'Result bot connection failed')
  }
}

const testForcedJoinBot = async () => {
  if (!form.value.forced_join_bot_token && !botStore.settings.forced_join_bot_token_masked) {
    toastError('Please enter a forced join bot token to test')
    return
  }
  const res = await botStore.testForcedJoinToken({
    bot_token: form.value.forced_join_bot_token,
    use_stored: !form.value.forced_join_bot_token,
  })
  if (res.success) {
    success(`Forced join bot verified: @${res.bot_info?.username}`)
  } else {
    toastError(res.error || 'Forced join bot connection failed')
  }
}

const restartResultBot = async () => {
  isRestartingResultBot.value = true
  try {
    const res = await botStore.restartResultBot()
    if (res.success) {
      success(`Result bot restarted as @${res.bot_info?.username || 'bot'}`)
    } else {
      toastError(res.error || 'Failed to restart result bot')
    }
  } finally {
    isRestartingResultBot.value = false
  }
}

const saveSettings = async () => {
  const rawApiId = form.value.api_id
  const parsedApiId = (rawApiId !== null && rawApiId !== '' && !isNaN(Number(rawApiId)))
    ? parseInt(rawApiId, 10)
    : null

  const clampNonNegative = (v) => Math.max(0, parseInt(v, 10) || 0)

  const res = await botStore.updateSettings({
    is_enabled: Boolean(form.value.is_enabled),
    // Write-only secrets: empty string = keep the stored value (backend rule)
    bot_token: String(form.value.bot_token || '').trim(),
    api_id: parsedApiId,
    api_hash: String(form.value.api_hash || '').trim(),
    allowed_datasets: Array.isArray(form.value.allowed_datasets) ? [...form.value.allowed_datasets] : [],
    dataset_fields: form.value.dataset_fields ? { ...form.value.dataset_fields } : {},
    dataset_display_fields: form.value.dataset_display_fields ? { ...form.value.dataset_display_fields } : {},
    dataset_field_aliases: form.value.dataset_field_aliases ? { ...form.value.dataset_field_aliases } : {},
    initial_user_coins: clampNonNegative(form.value.initial_user_coins),
    referral_reward_coins: clampNonNegative(form.value.referral_reward_coins),
    default_field_cost: clampNonNegative(form.value.default_field_cost),
    dataset_field_costs: form.value.dataset_field_costs,
    forced_join_enabled: Boolean(form.value.forced_join_enabled),
    forced_join_bot_token: String(form.value.forced_join_bot_token || '').trim(),
    forced_join_api_endpoint: String(form.value.forced_join_api_endpoint || '').trim() || 'https://api.telegram.org',
    forced_join_channels: form.value.forced_join_channels,
    result_bot_enabled: Boolean(form.value.result_bot_enabled),
    result_bot_token: String(form.value.result_bot_token || '').trim(),
    result_bot_api_endpoint: String(form.value.result_bot_api_endpoint || '').trim() || 'https://api.telegram.org',
    search_cache_max_records: Math.max(1, clampNonNegative(form.value.search_cache_max_records, 15)),
    search_cache_ttl_minutes: Math.max(1, clampNonNegative(form.value.search_cache_ttl_minutes, 10)),
  })
  if (res.success) {
    initialFormSnapshot.value = JSON.stringify(form.value)
    success('Bot configuration saved successfully!')
  } else {
    toastError(res.error || 'Failed to save bot settings')
  }
}
</script>
