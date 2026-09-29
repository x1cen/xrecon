import { reactive } from 'vue'

const state = reactive({
  toasts: [],
})

let nextId = 1

export function useToast() {
  const addToast = (type, message, title = '') => {
    const id = nextId++
    const toast = {
      id,
      type, // 'success' | 'error' | 'info' | 'warning'
      message,
      title,
    }

    state.toasts.push(toast)

    setTimeout(() => {
      removeToast(id)
    }, 3500)

    return id
  }

  const removeToast = (id) => {
    const index = state.toasts.findIndex((t) => t.id === id)
    if (index !== -1) {
      state.toasts.splice(index, 1)
    }
  }

  const success = (message, title = '') => addToast('success', message, title)
  const error = (message, title = '') => addToast('error', message, title)
  const info = (message, title = '') => addToast('info', message, title)
  const warning = (message, title = '') => addToast('warning', message, title)

  return {
    toasts: state.toasts,
    removeToast,
    success,
    error,
    info,
    warning,
  }
}
