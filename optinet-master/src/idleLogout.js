// src/idleLogout.js
export default function setupIdleLogout (store, router, timeout = 60 * 60 * 1000, warningTime = 60 * 1000) {
  let timer
  let warningTimer

  const logout = () => {
    store.dispatch('LOGOUT')
    if (router.currentRoute.path !== '/login') {
      router.push({ name: 'Login' })
    }
  }

  const showWarning = () => {
    if (window.confirm('Tu sesión expirará en 1 minuto por inactividad. ¿Deseas continuar conectado?')) {
      resetTimer() // el usuario interactuó, reiniciamos todo
    } else {
      logout() // usuario no respondió, cerramos sesión
    }
  }

  const resetTimer = () => {
    clearTimeout(timer)
    clearTimeout(warningTimer)

    // Configuramos la advertencia 1 minuto antes del logout
    warningTimer = setTimeout(showWarning, timeout - warningTime)

    // Configuramos el logout final
    timer = setTimeout(logout, timeout)
  }

  // Resetea el timer al detectar actividad
  const events = ['mousemove', 'mousedown', 'keydown', 'scroll', 'touchstart']
  events.forEach(event => document.addEventListener(event, resetTimer))

  resetTimer() // inicia el timer al cargar la app
}
