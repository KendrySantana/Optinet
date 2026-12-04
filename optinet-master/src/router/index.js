import Vue from 'vue'
import Router from 'vue-router'
import store from '../store'
import routes from './paths'

Vue.use(Router)

const router = new Router({
  mode: 'history',
  routes
})

router.beforeEach(async (to, from, next) => {
  // Rutas públicas - permitir acceso sin autenticación
  if (to.matched.some(record => record.meta.public)) {
    return next()
  }

  try {
    // Inicializar autenticación si es necesario
    if (!store.getters.IS_AUTHENTICATED) {
      await store.dispatch('INITIALIZE_AUTH')
    }

    // Verificar autenticación
    if (!store.getters.IS_AUTHENTICATED) {
      return next('/login')
    }

    // Verificar roles
    if (to.meta.roles && !store.getters.HAS_ROLE(to.meta.roles)) {
      return next('/403')
    }

    next()
  } catch (error) {
    console.error('Error en router guard:', error)
    // En caso de error, redirigir a login
    store.dispatch('LOGOUT')
    next('/login')
  }
})

export default router
