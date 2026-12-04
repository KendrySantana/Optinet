<template>
  <v-app>
    <app-toolbar />

    <v-main class="supervisor-main">
      <v-container fluid class="supervisor-dashboard pa-0">
        <!-- Banner de Supervisor -->
        <v-row class="ma-0">
          <v-col cols="12" class="pa-0">
            <v-alert type="info" border="left" colored-border class="ma-0 rounded-0">
              <div class="d-flex align-center">
                <v-avatar size="40" color="info" class="mr-3">
                  <v-icon dark>mdi-eye</v-icon>
                </v-avatar>
                <div>
                  <h3 class="headline mb-1">Modo Supervisor</h3>
                  <p class="mb-0">Vista de solo lectura - Consulta y monitoreo</p>
                </div>
              </div>
            </v-alert>
          </v-col>
        </v-row>

        <!-- Contenido principal -->
        <v-container fluid class="pa-3">
          <!-- Estadisticas de Usuarios -->
          <v-row class="ma-0 mt-2">
            <v-col cols="12" class="pa-0">
              <user-stats />
            </v-col>
          </v-row>

          <!-- Resumen General (Solo Lectura) -->
          <v-row class="ma-0 mt-2">
            <v-col cols="12" md="6" class="pa-2">
              <v-card class="readonly-card" elevation="2">
                <v-card-text class="text-center pa-4">
                  <v-icon size="48" color="grey" class="mb-2">mdi-chart-bar</v-icon>
                  <h3 class="title grey--text mb-2">Resumen del Sistema</h3>
                  <p class="body-2 grey--text mb-0">Vista de consulta - Sin permisos para editar</p>
                </v-card-text>
              </v-card>
            </v-col>

            <v-col cols="12" md="6" class="pa-2">
              <v-card class="readonly-card" elevation="2">
                <v-card-text class="text-center pa-4">
                  <v-icon size="48" color="grey" class="mb-2">mdi-shield-account</v-icon>
                  <h3 class="title grey--text mb-2">Acceso de Solo Lectura</h3>
                  <p class="body-2 grey--text mb-0">Puedes consultar pero no modificar datos</p>
                </v-card-text>
              </v-card>
            </v-col>
          </v-row>

          <!-- Aqui se inyectan las vistas de solo lectura -->
          <router-view />
        </v-container>
      </v-container>
    </v-main>
  </v-app>
</template>

<script>
import AppToolbar from '@/theme/components/AppToolbar.vue'
import UserStats from '@/views/dashboard/components/UserStats.vue'

export default {
  name: 'SupervisorLayout',
  components: {
    AppToolbar,
    UserStats
  }
}
</script>

<style scoped>
.supervisor-main {
  padding-top: 0 !important;
}

.supervisor-dashboard {
  background-color: #f8f9fa;
  padding: 0 !important;
  margin: 0 !important;
}

.readonly-card {
  border-left: 4px solid #ff9800;
  background: linear-gradient(135deg, #fff3e0 0%, #ffecb3 100%);
  min-height: 180px;
  display: flex;
  align-items: center;
}

.readonly-card:hover {
  transform: translateY(-2px);
  transition: transform 0.3s ease;
}

/* Eliminar margenes por defecto de Vuetify */
::v-deep .v-main {
  padding-top: 0 !important;
}

::v-deep .v-container {
  padding: 0 !important;
}

::v-deep .v-row {
  margin: 0 !important;
}

::v-deep .v-col {
  padding: 0 !important;
}

/* Ajustar el banner para que quede pegado arriba */
::v-deep .v-alert {
  margin: 0 !important;
  border-radius: 0 !important;
}
</style>
