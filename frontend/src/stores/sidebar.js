import { defineStore } from 'pinia'

export const useSidebarStore = defineStore('sidebar', {
  state: () => ({
    isCollapsed: localStorage.getItem('xrecon_sidebar_collapsed') === 'true',
    isMobileOpen: false,
  }),

  actions: {
    toggleCollapse() {
      this.isCollapsed = !this.isCollapsed
      localStorage.setItem('xrecon_sidebar_collapsed', String(this.isCollapsed))
    },
    setCollapsed(val) {
      this.isCollapsed = Boolean(val)
      localStorage.setItem('xrecon_sidebar_collapsed', String(this.isCollapsed))
    },
    toggleMobile() {
      this.isMobileOpen = !this.isMobileOpen
    },
    closeMobile() {
      this.isMobileOpen = false
    },
  },
})
