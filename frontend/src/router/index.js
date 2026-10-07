import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import api from '../api/client'

import DashboardLayout from '../layouts/DashboardLayout.vue'
import LoginView from '../views/LoginView.vue'
import DatasetsView from '../views/DatasetsView.vue'
import TokensView from '../views/TokensView.vue'
import SearchView from '../views/SearchView.vue'
import SystemView from '../views/SystemView.vue'
import AccessRestrictedView from '../views/AccessRestrictedView.vue'
import TokenDetailView from '../views/TokenDetailView.vue'
import TokenUsageView from '../views/TokenUsageView.vue'
import BotView from '../views/BotView.vue'
import PaymentView from '../views/PaymentView.vue'

let cachedAuthorizedPath = null

async function getAuthorizedBasePath() {
  if (cachedAuthorizedPath) return cachedAuthorizedPath
  try {
    const res = await api.get('/system/dashboard-path')
    cachedAuthorizedPath = (res.data.dashboard_base_path || '').replace(/^\/+/, '')
    return cachedAuthorizedPath
  } catch (e) {
    return 'dash_xrecon'
  }
}

const routes = [
  {
    path: '/access-restricted',
    name: 'AccessRestricted',
    component: AccessRestrictedView,
    meta: { public: true },
  },
  // Public token detail page — no auth required, accessible by token holders
  {
    path: '/:basePath/token/:token_uuid/detail',
    name: 'TokenDetail',
    component: TokenDetailView,
    meta: { public: true },
  },
  {
    path: '/token/:token_uuid/detail',
    name: 'TokenDetailDirect',
    component: TokenDetailView,
    meta: { public: true },
  },
  // Public token usage & integration documentation — no auth required
  {
    path: '/:basePath/token/:token_uuid/usage',
    name: 'TokenUsage',
    component: TokenUsageView,
    meta: { public: true },
  },
  {
    path: '/token/:token_uuid/usage',
    name: 'TokenUsageDirect',
    component: TokenUsageView,
    meta: { public: true },
  },
  {
    path: '/:basePath/login',
    name: 'Login',
    component: LoginView,
    meta: { guestOnly: true },
  },
  {
    path: '/:basePath',
    component: DashboardLayout,
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        redirect: (to) => ({ path: `/${to.params.basePath}/datasets` }),
      },
      {
        path: 'datasets',
        name: 'Datasets',
        component: DatasetsView,
      },
      {
        path: 'tokens',
        name: 'Tokens',
        component: TokensView,
      },
      {
        path: 'search',
        name: 'Search',
        component: SearchView,
      },
      {
        path: 'system',
        name: 'System',
        component: SystemView,
      },
      {
        path: 'bot',
        name: 'Bot',
        component: BotView,
      },
      {
        path: 'payments',
        name: 'Payments',
        component: PaymentView,
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'Fallback',
    component: AccessRestrictedView,
  },
]

const router = createRouter({
  // Using HTML5 History mode to remove '#' hash from all URLs
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to, from, next) => {
  const authStore = useAuthStore()
  const validPath = await getAuthorizedBasePath()

  // Always allow public routes (no auth + no base path check)
  if (to.meta?.public) {
    next()
    return
  }

  const requestedBasePath = to.params.basePath

  // Strict check: block access if base path doesn't match authorized path
  if (!requestedBasePath || requestedBasePath !== validPath) {
    next({ name: 'AccessRestricted' })
    return
  }

  localStorage.setItem('xrecon_base_path', validPath)

  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    next({
      name: 'Login',
      params: { basePath: validPath },
    })
  } else if (to.meta.guestOnly && authStore.isAuthenticated) {
    next({
      name: 'Datasets',
      params: { basePath: validPath },
    })
  } else {
    next()
  }
})

export default router
