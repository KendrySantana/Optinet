<template>
  <v-app>
    <app-toolbar />          <!-- Barra superior -->
    <app-navigation />       <!-- Menú lateral -->

    <v-main>
      <v-container fluid>
        <v-row>
          <v-col>
          </v-col>
        </v-row>

        <!-- Aquí se inyectan las vistas como Cuartos, Dashboard, etc -->
        <router-view />
      </v-container>
    </v-main>
  </v-app>
</template>

<script>
import AppToolbar from '@/theme/components/AppToolbar.vue'
// import AppNavigation from '@/theme/components/AppNavigation.vue'

export default {
  name: 'SpecialistLayout',
  components: {
    AppToolbar
    // AppNavigation
  },
  data () {
    return {
      showStats: false // Puedes cambiar a true si quieres mostrar el componente de estadísticas
    }
  }
}
</script>
