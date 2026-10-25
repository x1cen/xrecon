<template>
  <div class="space-y-6">
    <!-- Page Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight text-white flex items-center gap-3">
          <svg class="w-7 h-7 text-emerald-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="2" y="5" width="20" height="14" rx="2"/>
            <path stroke-linecap="round" d="M2 10h20M6 15h4"/>
          </svg>
          Payment Gateway
        </h1>
        <p class="text-sm text-slate-400 mt-1">
          OxaPay coin packages, transaction ledger, and revenue analytics for the Telegram bot economy.
        </p>
      </div>

      <div class="flex items-center gap-2 flex-wrap sm:flex-nowrap">
        <!-- Gateway Status Pill -->
        <div
          class="flex items-center gap-2 px-3 py-1 rounded-xl border text-xs font-semibold whitespace-nowrap flex-shrink-0"
          :class="settingsForm.is_enabled
            ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
            : 'bg-rose-500/10 border-rose-500/30 text-rose-400'"
        >
          <span class="w-2 h-2 rounded-full" :class="settingsForm.is_enabled ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'"></span>
          <span>{{ settingsForm.is_enabled ? 'Gateway Enabled' : 'Gateway Disabled' }}</span>
        </div>
        <div
          v-if="settingsForm.sandbox"
          class="px-3 py-1 rounded-xl border text-xs font-semibold whitespace-nowrap flex-shrink-0 bg-amber-500/10 border-amber-500/30 text-amber-400"
        >
          Sandbox / Test Mode
        </div>
      </div>
    </div>

    <!-- Navigation Tabs -->
    <div class="flex items-center gap-1.5 border-b border-slate-800 pb-2.5 overflow-x-auto">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        @click="switchTab(tab.id)"
        class="px-3 py-1.5 rounded-xl text-xs font-semibold transition-all flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
        :class="activeTab === tab.id
          ? 'bg-emerald-600 text-white shadow-md shadow-emerald-600/25'
          : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'"
      >
        <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" :d="tab.icon" />
        </svg>
        <span>{{ tab.label }}</span>
        <span
          v-if="tab.badge !== null"
          class="px-1.5 py-0.5 rounded-full text-[10px] font-bold"
          :class="activeTab === tab.id ? 'bg-white/20 text-white' : 'bg-slate-800 text-slate-300'"
        >
          {{ tab.badge }}
        </span>
      </button>
    </div>

    <!-- ================= TAB 1: OVERVIEW ================= -->
    <div v-show="activeTab === 'overview'" class="space-y-6">
      <!-- Gateway Settings (collapsible) -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl shadow-sm">
        <button
          @click="showSettingsCard = !showSettingsCard"
          class="w-full flex items-center justify-between p-6 pb-4 text-left"
        >
          <div class="flex items-center gap-3">
            <div class="w-9 h-9 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
              <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                <path stroke-linecap="round" stroke-linejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </div>
            <div>
              <h3 class="text-sm font-bold text-white">OxaPay Gateway Settings</h3>
              <p class="text-xs text-slate-400">Merchant API key, sandbox mode, callback &amp; return URLs</p>
            </div>
          </div>
          <svg class="w-4 h-4 text-slate-500 transition-transform" :class="showSettingsCard ? 'rotate-180' : ''" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7" />
          </svg>
        </button>

        <div v-show="showSettingsCard" class="px-6 pb-6 space-y-4">
          <div class="grid grid-cols-1 xl:grid-cols-2 gap-4">
            <!-- Left: key + toggles -->
            <div class="space-y-4">
              <div class="flex items-center justify-between p-3 bg-slate-950 border border-slate-800 rounded-xl">
                <div>
                  <div class="text-xs font-semibold text-slate-200">Enable Coin Purchases</div>
                  <div class="text-[11px] text-slate-500 mt-0.5">Shows the Buy Coins section inside the Telegram bot</div>
                </div>
                <label class="relative inline-flex items-center cursor-pointer shrink-0">
                  <input type="checkbox" v-model="settingsForm.is_enabled" class="sr-only peer" aria-label="Enable payments">
                  <div class="w-11 h-6 bg-slate-800 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-emerald-600"></div>
                </label>
              </div>

              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  Merchant API Key
                  <span v-if="paymentStore.settings.merchant_api_key_masked" class="ml-1.5 text-[10px] font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-1.5 py-0.5 rounded-md font-mono">Stored {{ paymentStore.settings.merchant_api_key_masked }}</span>
                  <span v-else class="text-rose-400">*</span>
                </label>
                <input
                  type="password"
                  v-model="settingsForm.merchant_api_key"
                  autocomplete="new-password"
                  :placeholder="paymentStore.settings.merchant_api_key_masked ? '••••••••  (type a new key to replace the stored one)' : 'Paste your OxaPay merchant API key'"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 font-mono"
                />
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div class="flex items-center justify-between p-3 bg-slate-950 border border-slate-800 rounded-xl">
                  <div>
                    <div class="text-xs font-semibold text-slate-200">Sandbox Mode</div>
                    <div class="text-[11px] text-slate-500 mt-0.5">Test invoices, no real funds</div>
                  </div>
                  <label class="relative inline-flex items-center cursor-pointer shrink-0">
                    <input type="checkbox" v-model="settingsForm.sandbox" class="sr-only peer" aria-label="Sandbox mode">
                    <div class="w-11 h-6 bg-slate-800 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-amber-500"></div>
                  </label>
                </div>

                <div>
                  <label class="block text-xs font-semibold text-slate-300 mb-1.5">Default Currency</label>
                  <input
                    type="text"
                    v-model="settingsForm.currency"
                    placeholder="USD"
                    class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 font-mono uppercase"
                  />
                </div>
              </div>
            </div>

            <!-- Right: URLs -->
            <div class="space-y-4">
              <div>
                <div class="flex items-center justify-between mb-1.5">
                  <label class="block text-xs font-semibold text-slate-300">
                    Callback Base URL
                    <span class="text-[10px] text-slate-500 font-normal">(public HTTPS address of this server)</span>
                  </label>
                  <button
                    type="button"
                    @click="fillCallbackFromCurrentUrl"
                    class="text-[11px] text-emerald-400 hover:text-emerald-300 bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-500/20 px-2 py-0.5 rounded-lg transition-colors flex items-center gap-1 font-medium"
                    title="Fill with current browser address"
                  >
                    <svg class="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"/>
                    </svg>
                    Use Current URL
                  </button>
                </div>
                <input
                  type="text"
                  v-model="settingsForm.callback_base_url"
                  placeholder="https://api.yourdomain.com"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 font-mono"
                />
              </div>

              <!-- Computed webhook URL (read-only) -->
              <div>
                <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                  OxaPay Webhook (auto-computed)
                  <span class="text-[10px] text-slate-500 font-normal">set this as the gateway callback target</span>
                </label>
                <div class="flex items-center gap-2">
                  <code class="flex-1 block bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-[11px] text-slate-300 font-mono truncate" :class="!webhookUrl ? 'text-rose-400' : ''">
                    {{ webhookUrl || '⚠ Configure Callback Base URL first' }}
                  </code>
                  <button
                    v-if="webhookUrl"
                    @click="copyText(webhookUrl)"
                    class="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700/60 transition-colors shrink-0"
                    title="Copy webhook URL"
                  >
                    <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h8a2 2 0 002-2v-2m-6-12h8a2 2 0 012 2v8m-10-6h6a2 2 0 012 2v6a2 2 0 01-2 2h-6a2 2 0 01-2-2v-6a2 2 0 012-2z" />
                    </svg>
                  </button>
                </div>
                <p class="text-[11px] text-slate-500 mt-1.5 leading-relaxed">
                  OxaPay signs every webhook with HMAC-SHA512 of the raw body using your merchant key — the backend rejects unsigned or forged calls, and coins are credited exactly once.
                </p>
              </div>

              <div>
                <div class="flex items-center justify-between mb-1.5">
                  <label class="block text-xs font-semibold text-slate-300">
                    Return URL
                    <span class="text-[10px] text-slate-500 font-normal">(where users land after paying; empty = back to the bot)</span>
                  </label>
                  <button
                    type="button"
                    @click="fillReturnUrlFromBot"
                    :disabled="isLoadingBotUsername"
                    class="text-[11px] text-indigo-400 hover:text-indigo-300 bg-indigo-500/10 hover:bg-indigo-500/20 border border-indigo-500/20 px-2 py-0.5 rounded-lg transition-colors flex items-center gap-1 font-medium disabled:opacity-50"
                    title="Fill from main Telegram bot username"
                  >
                    <svg v-if="isLoadingBotUsername" class="animate-spin w-3 h-3 text-indigo-400" viewBox="0 0 24 24" fill="none">
                      <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                      <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
                    </svg>
                    <svg v-else class="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"/>
                    </svg>
                    Use Main Bot
                  </button>
                </div>
                <input
                  type="text"
                  v-model="settingsForm.return_url"
                  placeholder="https://t.me/your_bot"
                  class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 font-mono"
                />
              </div>
            </div>
          </div>

          <!-- Actions -->
          <div class="flex items-center justify-between pt-2 border-t border-slate-800">
            <button
              @click="runTestKey"
              :disabled="paymentStore.isTestingKey"
              class="px-4 py-2 text-xs font-semibold text-slate-200 bg-slate-800 hover:bg-slate-700/80 rounded-xl transition-colors flex items-center gap-2 border border-slate-700/60 disabled:opacity-50"
            >
              <svg v-if="paymentStore.isTestingKey" class="animate-spin w-3.5 h-3.5 text-emerald-400" viewBox="0 0 24 24" fill="none">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              <svg v-else class="w-3.5 h-3.5 text-emerald-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z"/>
              </svg>
              Test API Key
            </button>

            <div v-if="paymentStore.testResult" class="text-xs flex-1 px-3 truncate" :class="paymentStore.testResult.success ? 'text-emerald-400' : 'text-rose-400'">
              {{ paymentStore.testResult.success ? '✓' : '✕' }} {{ paymentStore.testResult.message }}
              <span v-if="paymentStore.testResult.success && paymentStore.testResult.payments_total !== null" class="text-slate-500">({{ paymentStore.testResult.payments_total }} gateway payments)</span>
            </div>

            <button
              @click="saveSettings"
              :disabled="paymentStore.isSavingSettings || !isSettingsDirty"
              class="px-3.5 py-1 text-xs font-semibold rounded-xl transition-all flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
              :class="isSettingsDirty && !paymentStore.isSavingSettings
                ? 'bg-gradient-to-r from-emerald-600 to-emerald-500 hover:from-emerald-500 hover:to-emerald-400 text-white shadow-md shadow-emerald-500/20 cursor-pointer'
                : 'bg-slate-800/80 text-slate-500 border border-slate-700/50 cursor-not-allowed opacity-50 shadow-none'"
            >
              <svg v-if="paymentStore.isSavingSettings" class="animate-spin w-3.5 h-3.5" viewBox="0 0 24 24" fill="none">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              <svg v-else class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
              </svg>
              <span>Save Settings</span>
            </button>
          </div>
        </div>
      </div>

      <!-- Stat Cards -->
      <div v-if="stats" class="grid grid-cols-2 xl:grid-cols-4 gap-4">
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <div class="flex items-center justify-between">
            <div class="text-xs font-semibold text-slate-400">Total Revenue (Paid)</div>
            <div class="w-8 h-8 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
              <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
            </div>
          </div>
          <div class="mt-2 text-2xl font-bold text-white font-mono">{{ formatMoney(stats.revenue) }}</div>
          <div class="text-[11px] text-slate-500 mt-1">avg order {{ formatMoney(stats.avg_order) }} · {{ stats.paid_count }} completed</div>
        </div>

        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <div class="flex items-center justify-between">
            <div class="text-xs font-semibold text-slate-400">Coins Sold</div>
            <div class="w-8 h-8 rounded-lg bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-400">
              <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path stroke-linecap="round" d="M12 7v10M9 9.5c0-1 1.3-1.8 3-1.8s3 .8 3 1.8-1.3 1.7-3 1.9-3 .9-3 1.9 1.3 1.8 3 1.8 3-.8 3-1.8"/></svg>
            </div>
          </div>
          <div class="mt-2 text-2xl font-bold text-white font-mono">{{ formatNumber(stats.coins_sold) }}</div>
          <div class="text-[11px] text-slate-500 mt-1">{{ stats.unique_buyers }} unique buyers</div>
        </div>

        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <div class="flex items-center justify-between">
            <div class="text-xs font-semibold text-slate-400">Open / Awaiting Payment</div>
            <div class="w-8 h-8 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
              <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path stroke-linecap="round" d="M12 7v5l3 2"/></svg>
            </div>
          </div>
          <div class="mt-2 text-2xl font-bold text-white font-mono">{{ formatNumber(stats.open_count) }}</div>
          <div class="text-[11px] text-slate-500 mt-1">{{ stats.expired_count }} expired · {{ stats.canceled_count }} canceled</div>
        </div>

        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <div class="flex items-center justify-between">
            <div class="text-xs font-semibold text-slate-400">Total Transactions</div>
            <div class="w-8 h-8 rounded-lg bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400">
              <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M4 7v10c0 2 1.5 3 3.5 3h9c2 0 3.5-1 3.5-3V7c0-2-1.5-3-3.5-3h-9C5.5 4 4 5 4 7z"/></svg>
            </div>
          </div>
          <div class="mt-2 text-2xl font-bold text-white font-mono">{{ formatNumber(stats.total_count) }}</div>
          <div class="text-[11px] text-slate-500 mt-1">last {{ statDays }} days shown below</div>
        </div>
      </div>

      <!-- Charts row -->
      <div v-if="stats" class="grid grid-cols-1 xl:grid-cols-3 gap-6 items-start">
        <!-- Daily revenue chart -->
        <div class="xl:col-span-2 bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div class="flex items-center justify-between pb-4 border-b border-slate-800 mb-5">
            <div>
              <h3 class="text-sm font-bold text-white">Revenue &amp; Orders ({{ statDays }} days)</h3>
              <p class="text-xs text-slate-400 mt-0.5">Revenue is recognized on the day the payment completed</p>
            </div>
            <select v-model.number="statDays" @change="reloadStats" class="bg-slate-950 border border-slate-800 rounded-xl px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-emerald-500">
              <option :value="7">7d</option>
              <option :value="14">14d</option>
              <option :value="30">30d</option>
              <option :value="90">90d</option>
            </select>
          </div>

          <!-- SVG bar chart -->
          <div class="relative">
            <svg :viewBox="`0 0 ${chartWidth} ${chartHeight}`" class="w-full" preserveAspectRatio="none" style="height: 220px;">
              <!-- horizontal grid lines -->
              <line v-for="i in 4" :key="'g' + i"
                :x1="0" :x2="chartWidth"
                :y1="chartPadding + (i - 1) * ((chartHeight - chartPadding * 2) / 3)"
                :y2="chartPadding + (i - 1) * ((chartHeight - chartPadding * 2) / 3)"
                stroke="#1e293b" stroke-width="1" />
              <!-- bars -->
              <g v-for="(d, i) in stats.daily" :key="'b' + i">
                <!-- created count bar (slate) -->
                <rect
                  v-if="d.created > 0"
                  :x="i * chartStep + chartStep * 0.18"
                  :y="createdY(d.created)"
                  :width="Math.max(2, chartStep * 0.22)"
                  :height="Math.max(1, chartBaseline - createdY(d.created))"
                  fill="#475569"
                  rx="1"
                >
                  <title>{{ d.date }} — {{ d.created }} created</title>
                </rect>
                <!-- revenue bar (emerald) -->
                <rect
                  v-if="d.revenue > 0"
                  :x="i * chartStep + chartStep * 0.46"
                  :y="revenueY(d.revenue)"
                  :width="Math.max(2, chartStep * 0.38)"
                  :height="Math.max(1, chartBaseline - revenueY(d.revenue))"
                  fill="#10b981"
                  rx="1"
                >
                  <title>{{ d.date }} — {{ formatMoney(d.revenue) }} ({{ d.paid }} paid)</title>
                </rect>
              </g>
              <!-- baseline -->
              <line :x1="0" :x2="chartWidth" :y1="chartBaseline" :y2="chartBaseline" stroke="#334155" stroke-width="1" />
            </svg>
            <div class="flex items-center gap-4 mt-2 text-[11px] text-slate-500">
              <span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm bg-emerald-500 inline-block"></span> Revenue</span>
              <span class="flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm bg-slate-500 inline-block"></span> Invoices created</span>
              <span class="ml-auto font-mono">peak: {{ formatMoney(maxRevenue) }}</span>
            </div>
          </div>
        </div>

        <!-- Status distribution -->
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
          <div class="pb-4 border-b border-slate-800 mb-5">
            <h3 class="text-sm font-bold text-white">Status Distribution</h3>
            <p class="text-xs text-slate-400 mt-0.5">All-time transaction states</p>
          </div>
          <div v-if="statusRows.length" class="space-y-3">
            <div v-for="row in statusRows" :key="row.status">
              <div class="flex items-center justify-between text-xs mb-1">
                <span class="font-semibold" :class="row.textClass">{{ row.label }}</span>
                <span class="text-slate-400 font-mono">{{ formatNumber(row.count) }}</span>
              </div>
              <div class="h-2 bg-slate-950 rounded-full overflow-hidden border border-slate-800">
                <div class="h-full rounded-full transition-all" :class="row.barClass" :style="{ width: row.pct + '%' }"></div>
              </div>
            </div>
          </div>
          <div v-else class="text-xs text-slate-500">No transactions yet.</div>
        </div>
      </div>

      <!-- Top packages -->
      <div v-if="stats" class="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
        <div class="pb-4 border-b border-slate-800 mb-5">
          <h3 class="text-sm font-bold text-white">Package Performance</h3>
          <p class="text-xs text-slate-400 mt-0.5">Completed purchases per package, ranked by revenue</p>
        </div>
        <div v-if="stats.top_packages.length" class="overflow-x-auto">
          <table class="w-full text-xs">
            <thead>
              <tr class="text-slate-500 text-left border-b border-slate-800">
                <th class="pb-2 pr-4 font-semibold">Package</th>
                <th class="pb-2 pr-4 font-semibold text-right">Purchases</th>
                <th class="pb-2 pr-4 font-semibold text-right">Coins Sold</th>
                <th class="pb-2 font-semibold text-right">Revenue</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="p in stats.top_packages" :key="p.package_id ?? p.name" class="border-b border-slate-800/50 last:border-0">
                <td class="py-2.5 pr-4 font-semibold text-slate-200">{{ p.name }}</td>
                <td class="py-2.5 pr-4 text-right font-mono text-slate-300">{{ formatNumber(p.paid_count) }}</td>
                <td class="py-2.5 pr-4 text-right font-mono text-amber-300">{{ formatNumber(p.coins_sold) }}</td>
                <td class="py-2.5 text-right font-mono text-emerald-400 font-semibold">{{ formatMoney(p.revenue) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-else class="text-xs text-slate-500">No completed purchases yet.</div>
      </div>
    </div>

    <!-- ================= TAB 2: TRANSACTIONS ================= -->
    <div v-show="activeTab === 'transactions'" class="space-y-4">
      <!-- Filters -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 flex flex-col lg:flex-row gap-3 lg:items-center">
        <select v-model="txStatusFilter" @change="txOffset = 0; loadTransactions()" class="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-emerald-500">
          <option value="all">All statuses</option>
          <option value="open">Open (pending…)</option>
          <option value="completed">Completed (paid)</option>
          <option v-for="s in filterableStatuses" :key="s" :value="s">{{ statusLabel(s) }}</option>
        </select>
        <input
          v-model="txUserFilter"
          @keyup.enter="txOffset = 0; loadTransactions()"
          type="text"
          placeholder="Filter by user ID…"
          class="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 font-mono w-full lg:w-48"
        />
        <input
          v-model="txSearch"
          @keyup.enter="txOffset = 0; loadTransactions()"
          type="text"
          placeholder="Search order / track ID / package…"
          class="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 font-mono w-full lg:flex-1"
        />
        <div class="flex items-center gap-2 lg:ml-auto">
          <span class="text-[11px] text-slate-500 whitespace-nowrap font-mono">{{ formatNumber(paymentStore.totalTransactions) }} total</span>
          <button @click="txOffset = 0; loadTransactions()" class="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700/60 transition-colors" title="Reload">
            <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>
          </button>
        </div>
      </div>

      <!-- Table -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl shadow-sm overflow-hidden">
        <div class="overflow-x-auto">
          <table class="w-full text-xs">
            <thead>
              <tr class="text-slate-500 text-left bg-slate-950/60 border-b border-slate-800">
                <th class="px-4 py-3 font-semibold">ID / Date</th>
                <th class="px-4 py-3 font-semibold">User</th>
                <th class="px-4 py-3 font-semibold">Package</th>
                <th class="px-4 py-3 font-semibold text-right">Amount</th>
                <th class="px-4 py-3 font-semibold">Status</th>
                <th class="px-4 py-3 font-semibold">Track ID</th>
                <th class="px-4 py-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="paymentStore.isLoadingTransactions">
                <td colspan="7" class="px-4 py-10 text-center text-slate-500">Loading transactions…</td>
              </tr>
              <tr v-else-if="!paymentStore.transactions.length">
                <td colspan="7" class="px-4 py-10 text-center text-slate-500">No transactions found.</td>
              </tr>
              <tr v-for="tx in paymentStore.transactions" :key="tx.id" class="border-b border-slate-800/50 last:border-0 hover:bg-slate-800/30 transition-colors">
                <td class="px-4 py-3">
                  <div class="font-mono text-slate-300 font-semibold">#{{ tx.id }}</div>
                  <div class="text-[11px] text-slate-500 mt-0.5">{{ formatDate(tx.created_at) }}</div>
                  <div v-if="tx.paid_at" class="text-[11px] text-emerald-500/80 mt-0.5">paid {{ formatDate(tx.paid_at) }}</div>
                </td>
                <td class="px-4 py-3">
                  <div class="font-mono text-slate-200">{{ tx.user_id }}</div>
                  <div class="text-[11px] text-slate-500 mt-0.5 truncate max-w-[140px]">
                    {{ tx.user_first_name }}<span v-if="tx.user_username" class="text-indigo-400/80"> @{{ tx.user_username }}</span>
                  </div>
                </td>
                <td class="px-4 py-3">
                  <div class="font-semibold text-slate-200">{{ tx.package_name }}</div>
                  <div class="text-[11px] text-amber-300/90 mt-0.5 font-mono">+{{ formatNumber(tx.coins) }} coins</div>
                </td>
                <td class="px-4 py-3 text-right">
                  <div class="font-mono text-slate-200 font-semibold">{{ formatMoney(tx.amount) }} <span class="text-slate-500">{{ tx.currency }}</span></div>
                  <div v-if="tx.paid_amount !== null && tx.paid_amount !== tx.amount" class="text-[11px] text-slate-500 mt-0.5 font-mono">paid: {{ formatMoney(tx.paid_amount) }}</div>
                </td>
                <td class="px-4 py-3">
                  <span class="px-2 py-1 rounded-lg text-[10px] font-bold border" :class="statusMeta(tx.status).badgeClass">{{ statusLabel(tx.status) }}</span>
                </td>
                <td class="px-4 py-3">
                  <button
                    v-if="tx.track_id"
                    @click="copyText(tx.track_id)"
                    class="font-mono text-[11px] text-slate-400 hover:text-indigo-400 transition-colors truncate max-w-[120px] block"
                    :title="'Copy ' + tx.track_id"
                  >{{ tx.track_id }}</button>
                  <span v-else class="text-slate-600">—</span>
                </td>
                <td class="px-4 py-3">
                  <div class="flex items-center justify-end gap-1.5">
                    <button
                      v-if="isOpenStatus(tx.status)"
                      @click="openPayLink(tx)"
                      class="p-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 hover:bg-emerald-500/20 transition-colors"
                      title="Open payment link"
                    >
                      <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"/></svg>
                    </button>
                    <button
                      @click="refreshTx(tx)"
                      :disabled="txRefreshingId === tx.id"
                      class="p-1.5 rounded-lg bg-blue-500/10 border border-blue-500/20 text-blue-400 hover:bg-blue-500/20 transition-colors disabled:opacity-50"
                      title="Re-sync status from OxaPay"
                    >
                      <svg class="w-3.5 h-3.5" :class="txRefreshingId === tx.id ? 'animate-spin' : ''" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>
                    </button>
                    <button
                      v-if="isOpenStatus(tx.status)"
                      @click="cancelTx(tx)"
                      class="p-1.5 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-400 hover:bg-rose-500/20 transition-colors"
                      title="Cancel transaction"
                    >
                      <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12"/></svg>
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Pagination -->
        <div class="flex items-center justify-between px-4 py-3 border-t border-slate-800 bg-slate-950/40">
          <span class="text-[11px] text-slate-500 font-mono">rows {{ txOffset + 1 }}–{{ txOffset + paymentStore.transactions.length }} of {{ formatNumber(paymentStore.totalTransactions) }}</span>
          <div class="flex items-center gap-2">
            <button @click="txPagePrev" :disabled="txOffset === 0" class="px-3 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-300 disabled:opacity-40 disabled:cursor-not-allowed transition-colors">&lt; Prev</button>
            <button @click="txPageNext" :disabled="txOffset + txLimit >= paymentStore.totalTransactions" class="px-3 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-300 disabled:opacity-40 disabled:cursor-not-allowed transition-colors">Next &gt;</button>
          </div>
        </div>
      </div>
    </div>

    <!-- ================= TAB 3: PACKAGES ================= -->
    <div v-show="activeTab === 'packages'" class="space-y-4">
      <div class="flex items-center justify-between">
        <p class="text-xs text-slate-400">Users see active packages in the bot's <span class="text-slate-200 font-semibold">Buy Coins</span> section. Package name, coins and price are snapshotted into each transaction, so edits never rewrite history.</p>
        <button
          @click="openPackageModal()"
          class="px-3.5 py-1.5 text-xs font-semibold text-white bg-emerald-600 hover:bg-emerald-500 rounded-xl transition-all shadow-md shadow-emerald-600/20 flex items-center gap-1.5 whitespace-nowrap flex-shrink-0"
        >
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4"/></svg>
          <span>Add Package</span>
        </button>
      </div>

      <div class="bg-slate-900 border border-slate-800 rounded-2xl shadow-sm overflow-hidden">
        <div class="overflow-x-auto">
          <table class="w-full text-xs">
            <thead>
              <tr class="text-slate-500 text-left bg-slate-950/60 border-b border-slate-800">
                <th class="px-4 py-3 font-semibold">Package</th>
                <th class="px-4 py-3 font-semibold text-right">Coins</th>
                <th class="px-4 py-3 font-semibold text-right">Price</th>
                <th class="px-4 py-3 font-semibold text-center">Order</th>
                <th class="px-4 py-3 font-semibold text-center">Status</th>
                <th class="px-4 py-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="paymentStore.isLoadingPackages">
                <td colspan="6" class="px-4 py-10 text-center text-slate-500">Loading packages…</td>
              </tr>
              <tr v-else-if="!paymentStore.packages.length">
                <td colspan="6" class="px-4 py-10 text-center text-slate-500">No packages yet — add the first one.</td>
              </tr>
              <tr v-for="p in paymentStore.packages" :key="p.id" class="border-b border-slate-800/50 last:border-0 hover:bg-slate-800/30 transition-colors">
                <td class="px-4 py-3">
                  <div class="font-semibold text-slate-200">{{ p.name }}</div>
                  <div v-if="p.description" class="text-[11px] text-slate-500 mt-0.5 truncate max-w-[260px]">{{ p.description }}</div>
                </td>
                <td class="px-4 py-3 text-right font-mono text-amber-300 font-semibold">{{ formatNumber(p.coins) }}</td>
                <td class="px-4 py-3 text-right font-mono text-slate-200 font-semibold">
                  {{ formatMoney(p.price) }}
                  <span class="text-slate-500">{{ p.currency || settingsForm.currency }}</span>
                </td>
                <td class="px-4 py-3 text-center font-mono text-slate-400">{{ p.sort_order }}</td>
                <td class="px-4 py-3 text-center">
                  <span class="px-2 py-1 rounded-lg text-[10px] font-bold border" :class="p.is_active ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400' : 'bg-slate-500/10 border-slate-500/20 text-slate-400'">
                    {{ p.is_active ? 'Active' : 'Inactive' }}
                  </span>
                </td>
                <td class="px-4 py-3">
                  <div class="flex items-center justify-end gap-1.5">
                    <button @click="openPackageModal(p)" class="p-1.5 rounded-lg bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 hover:bg-indigo-500/20 transition-colors" title="Edit package">
                      <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
                    </button>
                    <button @click="deletePackage(p)" class="p-1.5 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-400 hover:bg-rose-500/20 transition-colors" title="Delete package">
                      <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- ================= PACKAGE MODAL ================= -->
    <div v-if="showPackageModal" class="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div class="absolute inset-0 bg-slate-950/80 backdrop-blur-sm" @click="showPackageModal = false"></div>
      <div class="relative bg-slate-900 border border-slate-700/80 rounded-2xl shadow-2xl w-full max-w-md max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between p-5 border-b border-slate-800">
          <h3 class="text-sm font-bold text-white">{{ editingPackageId ? 'Edit Package' : 'Add Package' }}</h3>
          <button @click="showPackageModal = false" class="text-slate-500 hover:text-white transition-colors">
            <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12"/></svg>
          </button>
        </div>

        <div class="p-5 space-y-4">
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Package Name <span class="text-rose-400">*</span></label>
            <input v-model="packageForm.name" type="text" placeholder="e.g. 500 Coins Pack" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500" />
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1.5">Coins <span class="text-rose-400">*</span></label>
              <input v-model.number="packageForm.coins" type="number" min="1" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1.5">Price <span class="text-rose-400">*</span></label>
              <input v-model.number="packageForm.price" type="number" min="0" step="0.01" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none" />
            </div>
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1.5">
                Currency
                <span class="text-[10px] text-slate-500 font-normal">(empty = default {{ settingsForm.currency }})</span>
              </label>
              <input v-model="packageForm.currency" type="text" placeholder="USD" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500 font-mono uppercase" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-300 mb-1.5">Sort Order</label>
              <input v-model.number="packageForm.sort_order" type="number" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white focus:outline-none focus:border-emerald-500 font-mono [appearance:textfield] [&::-webkit-outer-spin-button]:appearance-none [&::-webkit-inner-spin-button]:appearance-none" />
            </div>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Description (optional)</label>
            <input v-model="packageForm.description" type="text" placeholder="Shown below the package name" class="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500" />
          </div>

          <div class="flex items-center justify-between p-3 bg-slate-950 border border-slate-800 rounded-xl">
            <div class="text-xs font-semibold text-slate-200">Active (visible in bot)</div>
            <label class="relative inline-flex items-center cursor-pointer">
              <input type="checkbox" v-model="packageForm.is_active" class="sr-only peer" aria-label="Package active">
              <div class="w-11 h-6 bg-slate-800 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-emerald-600"></div>
            </label>
          </div>
        </div>

        <div class="flex items-center justify-end gap-2 p-5 border-t border-slate-800">
          <button @click="showPackageModal = false" class="px-4 py-2 text-xs font-semibold text-slate-300 bg-slate-800 hover:bg-slate-700 rounded-xl transition-colors">Cancel</button>
          <button
            @click="savePackage"
            :disabled="isSavingPackage || !packageForm.name || !packageForm.coins || !packageForm.price"
            class="px-4 py-2 text-xs font-semibold text-white bg-emerald-600 hover:bg-emerald-500 rounded-xl transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            <svg v-if="isSavingPackage" class="animate-spin w-3.5 h-3.5" viewBox="0 0 24 24" fill="none">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            {{ editingPackageId ? 'Save Changes' : 'Create Package' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { usePaymentStore } from '../stores/payment'
import { useBotStore } from '../stores/bot'
import { useToast } from '../composables/useToast'
import { useConfirm } from '../composables/useConfirm'

const paymentStore = usePaymentStore()
const botStore = useBotStore()
const { success, error: toastError, info } = useToast()
const { ask } = useConfirm()

const isLoadingBotUsername = ref(false)

// ================= TABS =================
const activeTab = ref('overview') // 'overview' | 'transactions' | 'packages'

const tabs = computed(() => [
  {
    id: 'overview',
    label: 'Overview & Reports',
    icon: 'M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z',
    badge: null,
  },
  {
    id: 'transactions',
    label: 'Transactions',
    icon: 'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4',
    badge: paymentStore.totalTransactions > 0 ? paymentStore.totalTransactions : null,
  },
  {
    id: 'packages',
    label: 'Packages',
    icon: 'M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4',
    badge: paymentStore.packages.length > 0 ? paymentStore.packages.length : null,
  },
])

const switchTab = async (tab) => {
  activeTab.value = tab
  if (tab === 'overview') await reloadStats()
  else if (tab === 'transactions') await loadTransactions()
  else if (tab === 'packages') await paymentStore.fetchPackages()
}

// ================= SETTINGS =================
const showSettingsCard = ref(true)

const settingsForm = ref({
  is_enabled: false,
  merchant_api_key: '',
  sandbox: false,
  currency: 'USD',
  callback_base_url: '',
  return_url: '',
})

const settingsSnapshot = ref('')
const isSettingsDirty = computed(() => {
  if (!settingsSnapshot.value) return false
  return JSON.stringify(settingsForm.value) !== settingsSnapshot.value
})

const webhookUrl = computed(() => {
  const base = (settingsForm.value.callback_base_url || paymentStore.settings.callback_base_url || '').trim().replace(/\/+$/, '')
  if (!base) return ''
  return `${base}/api/v1/payments/webhook`
})

const fillCallbackFromCurrentUrl = () => {
  const currentOrigin = window.location.origin.replace(/\/+$/, '')
  settingsForm.value.callback_base_url = currentOrigin
  success(`Callback Base URL set to: ${currentOrigin}`)
}

const fillReturnUrlFromBot = async () => {
  isLoadingBotUsername.value = true
  try {
    let username = botStore.settings?.bot_info?.username || botStore.settings?.result_bot_username
    if (!username) {
      const res = await botStore.fetchSettings()
      if (res.success && res.data) {
        username = res.data.bot_info?.username || res.data.result_bot_username
      }
    }

    if (username) {
      const cleanUser = username.replace(/^@/, '')
      settingsForm.value.return_url = `https://t.me/${cleanUser}`
      success(`Return URL set to: https://t.me/${cleanUser}`)
    } else {
      toastError('Could not find Telegram bot username. Please ensure your bot token is set in Bot Settings.')
    }
  } catch (err) {
    toastError('Failed to fetch bot settings.')
  } finally {
    isLoadingBotUsername.value = false
  }
}

const loadSettings = async () => {
  const res = await paymentStore.fetchSettings()
  if (res.success) applySettings(res.data)
}

const applySettings = (data) => {
  settingsForm.value = {
    is_enabled: Boolean(data.is_enabled),
    merchant_api_key: '', // write-only: stored key never echoed back
    sandbox: Boolean(data.sandbox),
    currency: data.currency || 'USD',
    callback_base_url: data.callback_base_url || '',
    return_url: data.return_url || '',
  }
  settingsSnapshot.value = JSON.stringify(settingsForm.value)
}

const saveSettings = async () => {
  const res = await paymentStore.updateSettings({
    is_enabled: settingsForm.value.is_enabled,
    merchant_api_key: settingsForm.value.merchant_api_key || null,
    sandbox: settingsForm.value.sandbox,
    currency: settingsForm.value.currency,
    callback_base_url: settingsForm.value.callback_base_url,
    return_url: settingsForm.value.return_url,
  })
  if (res.success) {
    applySettings(res.data)
    success('Payment settings saved.')
    if (paymentStore.testResult) paymentStore.testResult = null
  } else {
    toastError(res.error)
  }
}

const runTestKey = async () => {
  const res = await paymentStore.testKey(settingsForm.value.merchant_api_key, !settingsForm.value.merchant_api_key)
  if (res.success) success(res.message || 'OxaPay API key is valid.')
  else toastError(res.message || 'API key test failed.')
}

// ================= OVERVIEW / STATS =================
const stats = computed(() => paymentStore.stats)
const statDays = ref(30)

const chartWidth = 720
const chartHeight = 220
const chartPadding = 12
const chartBaseline = chartHeight - chartPadding
const chartStep = computed(() => chartWidth / Math.max(1, statDays.value))

const maxRevenue = computed(() => {
  const daily = stats.value?.daily || []
  return Math.max(...daily.map((d) => d.revenue), 0)
})
const maxCreated = computed(() => {
  const daily = stats.value?.daily || []
  return Math.max(...daily.map((d) => d.created), 0)
})

const revenueY = (val) => {
  if (!maxRevenue.value) return chartBaseline
  return chartBaseline - (val / maxRevenue.value) * (chartBaseline - chartPadding * 2)
}
const createdY = (val) => {
  if (!maxCreated.value) return chartBaseline
  return chartBaseline - (val / maxCreated.value) * (chartBaseline - chartPadding * 2)
}

const reloadStats = async () => {
  const res = await paymentStore.fetchStats(statDays.value)
  if (!res.success) toastError(res.error)
}

const statusRows = computed(() => {
  const counts = stats.value?.status_counts || []
  const total = counts.reduce((acc, c) => acc + c.count, 0)
  return counts
    .map((c) => {
      const meta = statusMeta(c.status)
      return {
        ...c,
        label: meta.label,
        barClass: meta.barClass,
        textClass: meta.textClass,
        pct: total ? Math.max(2, (c.count / total) * 100) : 0,
      }
    })
    .sort((a, b) => b.count - a.count)
})

// ================= STATUS META =================
const STATUS_META = {
  pending: { label: 'Pending', badgeClass: 'bg-amber-500/10 border-amber-500/20 text-amber-400', barClass: 'bg-amber-500', textClass: 'text-amber-400' },
  new: { label: 'New', badgeClass: 'bg-amber-500/10 border-amber-500/20 text-amber-400', barClass: 'bg-amber-500', textClass: 'text-amber-400' },
  waiting: { label: 'Waiting', badgeClass: 'bg-amber-500/10 border-amber-500/20 text-amber-400', barClass: 'bg-amber-500', textClass: 'text-amber-400' },
  paying: { label: 'Paying', badgeClass: 'bg-blue-500/10 border-blue-500/20 text-blue-400', barClass: 'bg-blue-500', textClass: 'text-blue-400' },
  paid: { label: 'Paid', badgeClass: 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400', barClass: 'bg-emerald-500', textClass: 'text-emerald-400' },
  manual_accept: { label: 'Accepted', badgeClass: 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400', barClass: 'bg-emerald-500', textClass: 'text-emerald-400' },
  underpaid: { label: 'Underpaid', badgeClass: 'bg-orange-500/10 border-orange-500/20 text-orange-400', barClass: 'bg-orange-500', textClass: 'text-orange-400' },
  refunding: { label: 'Refunding', badgeClass: 'bg-purple-500/10 border-purple-500/20 text-purple-400', barClass: 'bg-purple-500', textClass: 'text-purple-400' },
  refunded: { label: 'Refunded', badgeClass: 'bg-purple-500/10 border-purple-500/20 text-purple-400', barClass: 'bg-purple-500', textClass: 'text-purple-400' },
  expired: { label: 'Expired', badgeClass: 'bg-slate-500/10 border-slate-500/20 text-slate-400', barClass: 'bg-slate-500', textClass: 'text-slate-400' },
  canceled: { label: 'Canceled', badgeClass: 'bg-rose-500/10 border-rose-500/20 text-rose-400', barClass: 'bg-rose-500', textClass: 'text-rose-400' },
  failed: { label: 'Failed', badgeClass: 'bg-rose-500/10 border-rose-500/20 text-rose-400', barClass: 'bg-rose-500', textClass: 'text-rose-400' },
}

const OPEN_STATUSES = ['pending', 'new', 'waiting', 'paying']
const isOpenStatus = (s) => OPEN_STATUSES.includes(String(s || '').toLowerCase())
const filterableStatuses = ['pending', 'paying', 'paid', 'manual_accept', 'underpaid', 'refunded', 'expired', 'canceled']

const statusMeta = (s) => STATUS_META[String(s || '').toLowerCase()] || STATUS_META.pending
const statusLabel = (s) => statusMeta(s).label

// ================= TRANSACTIONS =================
const txStatusFilter = ref('all')
const txUserFilter = ref('')
const txSearch = ref('')
const txLimit = ref(25)
const txOffset = ref(0)
const txRefreshingId = ref(null)

const loadTransactions = async () => {
  const userId = parseInt(txUserFilter.value, 10)
  const res = await paymentStore.fetchTransactions({
    status: txStatusFilter.value,
    user_id: isNaN(userId) ? null : userId,
    search: txSearch.value.trim(),
    limit: txLimit.value,
    offset: txOffset.value,
  })
  if (!res.success) toastError(res.error)
}

const txPagePrev = () => {
  txOffset.value = Math.max(0, txOffset.value - txLimit.value)
  loadTransactions()
}
const txPageNext = () => {
  if (txOffset.value + txLimit.value < paymentStore.totalTransactions) {
    txOffset.value += txLimit.value
    loadTransactions()
  }
}

const openPayLink = (tx) => {
  if (tx.payment_url) window.open(tx.payment_url, '_blank', 'noopener')
  else info('No payment link stored for this transaction.')
}

const refreshTx = async (tx) => {
  txRefreshingId.value = tx.id
  const res = await paymentStore.refreshTransaction(tx.id)
  txRefreshingId.value = null
  if (res.success) {
    if (res.granted) success(`${res.message || 'Coins granted.'} (${tx.package_name}, +${tx.coins} coins)`)
    else success(res.message || 'Status synchronized.')
    await loadTransactions()
  } else {
    toastError(res.message || res.error)
  }
}

const cancelTx = async (tx) => {
  const confirmed = await ask({
    title: 'Cancel transaction?',
    message: `Transaction #${tx.id} (${tx.package_name}, ${formatMoney(tx.amount)} ${tx.currency}) will be marked as canceled. Only open transactions can be canceled — paid ones can't.`,
    confirmText: 'Cancel Transaction',
    type: 'danger',
  })
  if (!confirmed) return

  const res = await paymentStore.cancelTransaction(tx.id)
  if (res.success) {
    success('Transaction canceled.')
    await loadTransactions()
  } else {
    toastError(res.message || res.error)
  }
}

// ================= PACKAGES =================
const showPackageModal = ref(false)
const isSavingPackage = ref(false)
const editingPackageId = ref(null)

const packageForm = ref({
  name: '',
  coins: null,
  price: null,
  currency: '',
  description: '',
  sort_order: 0,
  is_active: true,
})

const openPackageModal = (pkg = null) => {
  editingPackageId.value = pkg ? pkg.id : null
  packageForm.value = pkg
    ? {
        name: pkg.name,
        coins: pkg.coins,
        price: pkg.price,
        currency: pkg.currency || '',
        description: pkg.description || '',
        sort_order: pkg.sort_order || 0,
        is_active: Boolean(pkg.is_active),
      }
    : {
        name: '',
        coins: null,
        price: null,
        currency: '',
        description: '',
        sort_order: 0,
        is_active: true,
      }
  showPackageModal.value = true
}

const savePackage = async () => {
  isSavingPackage.value = true
  const payload = {
    name: packageForm.value.name.trim(),
    coins: packageForm.value.coins,
    price: packageForm.value.price,
    currency: (packageForm.value.currency || '').trim().toUpperCase() || null,
    description: packageForm.value.description || null,
    sort_order: packageForm.value.sort_order || 0,
    is_active: packageForm.value.is_active,
  }
  const res = editingPackageId.value
    ? await paymentStore.updatePackage(editingPackageId.value, payload)
    : await paymentStore.createPackage(payload)
  isSavingPackage.value = false

  if (res.success) {
    success(editingPackageId.value ? 'Package updated.' : 'Package created.')
    showPackageModal.value = false
  } else {
    toastError(res.error)
  }
}

const deletePackage = async (pkg) => {
  const confirmed = await ask({
    title: 'Delete package?',
    message: `Package "${pkg.name}" (${formatNumber(pkg.coins)} coins — ${formatMoney(pkg.price)}) will be deleted. Past transactions keep their snapshot and remain intact.`,
    confirmText: 'Delete',
    type: 'danger',
  })
  if (!confirmed) return

  const res = await paymentStore.deletePackage(pkg.id)
  if (res.success) success('Package deleted.')
  else toastError(res.error)
}

// ================= UTILS =================
const formatMoney = (n) => {
  const num = Number(n || 0)
  return num.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 2 })
}
const formatNumber = (n) => Number(n || 0).toLocaleString('en-US')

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

const copyText = async (txt) => {
  try {
    await navigator.clipboard.writeText(txt)
    success(`Copied: ${txt}`)
  } catch {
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

const onGlobalKeydown = (e) => {
  if (e.key !== 'Escape') return
  if (showPackageModal.value) showPackageModal.value = false
}
window.addEventListener('keydown', onGlobalKeydown)
onBeforeUnmount(() => window.removeEventListener('keydown', onGlobalKeydown))

onMounted(async () => {
  await loadSettings()
  await reloadStats()
})
</script>
