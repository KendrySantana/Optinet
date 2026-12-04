const ToastrPlugin = {
  install (Vue, store) {
    Vue.prototype.$toast = {
      success: function (message) {
        store.commit('SHOW_MESSAGE', { message: message, type: 'success' })
      },
      info: function (message) {
        store.commit('SHOW_MESSAGE', { message: message, type: 'info' })
      },
      error: function (message) {
        store.commit('SHOW_MESSAGE', { message: message, type: 'error' })
      }
    }
  }
}

export default ToastrPlugin
