import Vue from 'vue'
import axios from 'axios'
import './theme/assets/styles.css'
import App from './App.vue'
import './registerServiceWorker'
import router from './router'
import store from './store'
import vuetify from './plugins/vuetify'
import toaster from './plugins/toaster'
import VueObserveVisibility from 'vue-observe-visibility'
import { HasRoleDirective, HasPermissionDirective } from './directives'
import './filters'
import 'roboto-fontface/css/roboto/roboto-fontface.css'
import '@mdi/font/css/materialdesignicons.css'
import setupIdleLogout from './idleLogout'

// Importar el mixin de permisos
import permissionsMixin from '@/mixins/permissions'

Vue.config.productionTip = false
Vue.prototype.$axios = axios
// Registrar mixin globalmente
Vue.mixin(permissionsMixin)

Vue.use(toaster, store)
Vue.use(VueObserveVisibility)
Vue.directive('has-role', HasRoleDirective)
Vue.directive('has-permission', HasPermissionDirective)

new Vue({
  router,
  store,
  vuetify,
  render: h => h(App),
  async beforeCreate () {
    // Inicializar autenticación ANTES de que la app se cree
    await this.$store.dispatch('INITIALIZE_AUTH')
  },
  mounted () {
    // Configura logout automático por inactividad con aviso previo
    setupIdleLogout(store, router)
  }
}).$mount('#app')
