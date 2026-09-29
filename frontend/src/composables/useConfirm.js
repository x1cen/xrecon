import { reactive } from 'vue'

const state = reactive({
  isOpen: false,
  title: 'Are you sure?',
  message: '',
  confirmText: 'Confirm',
  cancelText: 'Cancel',
  type: 'danger', // 'danger' | 'warning' | 'info'
  resolve: null,
})

export function useConfirm() {
  const ask = ({
    title = 'Are you sure?',
    message = '',
    confirmText = 'Confirm',
    cancelText = 'Cancel',
    type = 'danger',
  } = {}) => {
    return new Promise((resolve) => {
      state.title = title
      state.message = message
      state.confirmText = confirmText
      state.cancelText = cancelText
      state.type = type
      state.resolve = resolve
      state.isOpen = true
    })
  }

  const handleConfirm = () => {
    state.isOpen = false
    if (state.resolve) {
      state.resolve(true)
      state.resolve = null
    }
  }

  const handleCancel = () => {
    state.isOpen = false
    if (state.resolve) {
      state.resolve(false)
      state.resolve = null
    }
  }

  return {
    confirmState: state,
    ask,
    handleConfirm,
    handleCancel,
  }
}
