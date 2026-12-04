<template>
  <div id="appRoot">
    <template v-if="isLoginPage">
      <router-view :key="$route.fullpath"></router-view>
    </template>
    <template v-else-if="shouldShowLayout">
      <v-app class="app">
        <app-drawer></app-drawer>
        <app-toolbar></app-toolbar>
        <v-main>
          <app-page-header v-if="$route.meta.breadcrumb"></app-page-header>
          <div v-else style="min-height: 56px;"></div>

          <div class="page-wrapper" style="min-height: calc(100% - 120px);">
            <router-view></router-view>
          </div>

          <v-footer height="auto" class="pa-3">
            <span class="text-caption">Refinería Cienfuegos S.A. &copy; {{ new Date().getFullYear() }}</span>
          </v-footer>
        </v-main>
        <app-fab></app-fab>
        <toaster></toaster>
      </v-app>
    </template>
    <template v-else>
      <div class="loading-screen">
        <v-progress-circular indeterminate size="64"></v-progress-circular>
      </div>
    </template>
  </div>
</template>

<script>
import AppDrawer from './theme/components/AppDrawer'
import AppToolbar from './theme/components/AppToolbar'
import AppPageHeader from './theme/components/AppPageHeader'
import AppFab from './theme/components/AppFab'
import Toaster from './components/Toaster'

export default {
  name: 'App',
  components: {
    AppDrawer,
    AppToolbar,
    AppPageHeader,
    AppFab,
    Toaster
  },
  data: () => ({
    firmando: false,
    authInitialized: false
  }),
  computed: {
    isLoginPage () {
      return this.$route.name === 'Login'
    },
    shouldShowLayout () {
      return !this.isLoginPage && this.authInitialized
    }
  },
  async created () {
    window.app = this
    // Inicializar autenticación desde localStorage
    await this.$store.dispatch('INITIALIZE_AUTH')
    this.authInitialized = true
  }
}
</script>

<style>
.loading-screen {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  width: 100vw;
}
</style>
