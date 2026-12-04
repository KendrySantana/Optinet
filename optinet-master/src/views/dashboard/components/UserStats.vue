<template>
  <div id="pageUserStats" class="centered-view">
    <v-container class="main-container">
      <!-- Encabezado mejorado -->
      <v-row class="justify-center ma-0">
        <v-col cols="12" lg="12" xl="10" class="pa-0">
          <v-card class="header-card" elevation="4">
            <v-card-text class="pa-6">
              <v-row align="center">
                <v-col cols="12" md="8">
                  <div class="d-flex align-center">
                    <v-avatar color="primary" size="60" class="mr-4">
                      <v-icon dark size="32">mdi-chart-box-outline</v-icon>
                    </v-avatar>
                    <div>
                      <h1 class="headline font-weight-bold primary--text mb-2">
                        Estadísticas de Usuarios
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Resumen general del estado de los usuarios en el sistema
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="loadData"
                    class="mb-2"
                    elevation="2"
                    :loading="loading"
                    :disabled="hasError"
                  >
                    <v-icon left>mdi-refresh</v-icon>
                    Actualizar
                  </v-btn>
                  <div class="caption grey--text">
                    Última actualización: {{ lastUpdate }}
                  </div>
                </v-col>
              </v-row>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Mensaje de error -->
      <v-row class="justify-center ma-0 mt-1" v-if="hasError">
        <v-col cols="12" lg="12" xl="10" class="pa-0">
          <v-card color="error lighten-4" elevation="2">
            <v-card-text class="text-center pa-6">
              <v-icon color="error" large class="mb-2">mdi-alert-circle-outline</v-icon>
              <h3 class="title error--text mb-2">No se pueden cargar las estadísticas</h3>
              <p class="body-1 mb-4">{{ errorMessage }}</p>
              <v-btn color="error" outlined @click="loadData">
                <v-icon left>mdi-refresh</v-icon>
                Reintentar
              </v-btn>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Tarjetas estadísticas -->
      <v-row class="justify-center ma-0 mt-1" v-else>
        <v-col cols="12" lg="12" xl="10" class="pa-0">
          <v-row class="justify-center ma-0">

            <!-- Total de Usuarios -->
            <v-col cols="12" sm="6" md="4" class="d-flex pa-2">
              <v-card class="stats-card primary-card flex-grow-1" elevation="2" :loading="loading">
                <v-card-text class="pa-6">
                  <div class="d-flex align-center justify-space-between">
                    <div>
                      <div class="text-overline primary--text font-weight-medium">
                        TOTAL DE USUARIOS
                      </div>
                      <div class="text-h4 font-weight-bold primary--text mt-2">
                        {{ userStatsTotal }}
                      </div>
                      <div class="text-caption grey--text mt-1">
                        Usuarios registrados en el sistema
                      </div>
                    </div>
                    <v-avatar size="80" color="primary lighten-5" class="ml-4">
                      <v-icon size="40" color="primary">mdi-account-multiple-outline</v-icon>
                    </v-avatar>
                  </div>
                </v-card-text>
              </v-card>
            </v-col>

            <!-- Usuarios Habilitados -->
            <v-col cols="12" sm="6" md="4" class="d-flex pa-2">
              <v-card class="stats-card success-card flex-grow-1" elevation="2" :loading="loading">
                <v-card-text class="pa-6">
                  <div class="d-flex align-center justify-space-between">
                    <div>
                      <div class="text-overline success--text font-weight-medium">
                        USUARIOS HABILITADOS
                      </div>
                      <div class="text-h4 font-weight-bold success--text mt-2">
                        {{ userStatsEnabled }}
                      </div>
                      <div class="text-caption grey--text mt-1">
                        {{ enabledPercentage }}% del total
                      </div>
                    </div>
                    <v-avatar size="80" color="success lighten-5" class="ml-4">
                      <v-icon size="40" color="success">mdi-account-check-outline</v-icon>
                    </v-avatar>
                  </div>
                </v-card-text>
              </v-card>
            </v-col>

            <!-- Usuarios Deshabilitados -->
            <v-col cols="12" sm="6" md="4" class="d-flex pa-2">
              <v-card class="stats-card error-card flex-grow-1" elevation="2" :loading="loading">
                <v-card-text class="pa-6">
                  <div class="d-flex align-center justify-space-between">
                    <div>
                      <div class="text-overline error--text font-weight-medium">
                        USUARIOS DESHABILITADOS
                      </div>
                      <div class="text-h4 font-weight-bold error--text mt-2">
                        {{ userStatsDisabled }}
                      </div>
                      <div class="text-caption grey--text mt-1">
                        {{ disabledPercentage }}% del total
                      </div>
                    </div>
                    <v-avatar size="80" color="error lighten-5" class="ml-4">
                      <v-icon size="40" color="error">mdi-account-off-outline</v-icon>
                    </v-avatar>
                  </div>
                </v-card-text>
              </v-card>
            </v-col>

          </v-row>
        </v-col>
      </v-row>

      <!-- Información adicional -->
      <v-row class="justify-center ma-0 mt-1" v-if="!hasError && statsData">
        <v-col cols="12" lg="12" xl="10" class="pa-0">
          <v-card class="info-card" elevation="2">
            <v-card-text class="pa-6">
              <v-row align="center">
                <v-col cols="12" md="8">
                  <h3 class="title font-weight-medium primary--text mb-2">
                    Resumen de Estado
                  </h3>
                  <p class="body-1 grey--text text--darken-2 mb-0">
                    Distribución actual de usuarios en el sistema según su estado de activación
                  </p>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-chip
                    color="primary"
                    dark
                    large
                    class="mr-2"
                  >
                    <v-icon left>mdi-account</v-icon>
                    Total: {{ userStatsTotal }}
                  </v-chip>
                </v-col>
              </v-row>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

    </v-container>
  </div>
</template>

<script>
export default {
  name: 'UserStats',

  data: () => ({
    loading: false,
    hasError: false,
    errorMessage: '',
    lastUpdate: 'Nunca',
    statsData: null // Variable local para estadísticas
  }),

  computed: {
    userStatsTotal () {
      return (this.statsData && this.statsData.total) ? this.statsData.total : 0
    },

    userStatsEnabled () {
      return (this.statsData && this.statsData.enabled) ? this.statsData.enabled : 0
    },

    userStatsDisabled () {
      return (this.statsData && this.statsData.disabled) ? this.statsData.disabled : 0
    },

    enabledPercentage () {
      if (!this.statsData || !this.statsData.total || this.statsData.total === 0) return 0
      return Math.round((this.statsData.enabled / this.statsData.total) * 100)
    },

    disabledPercentage () {
      if (!this.statsData || !this.statsData.total || this.statsData.total === 0) return 0
      return Math.round((this.statsData.disabled / this.statsData.total) * 100)
    }
  },

  methods: {
    async loadData () {
      this.loading = true
      this.hasError = false
      this.errorMessage = ''

      try {
        const result = await this.$store.dispatch('user/GET_USER_STATS')

        if (result && result.success) {
          this.lastUpdate = new Date().toLocaleTimeString()
          this.statsData = result.stats || result.data || null
        } else {
          this.hasError = true
          this.errorMessage = result?.error || 'Error al cargar las estadísticas'
        }
      } catch (error) {
        console.error('❌ Error al cargar estadísticas:', error)
        this.hasError = true
        this.errorMessage = 'Error al cargar las estadísticas'
      } finally {
        this.loading = false
      }
    }
  },

  async created () {
    await this.loadData()
  }
}
</script>

<style scoped>
.main-container {
  max-width: 1450px;
  margin: 0 auto;
  padding-inline: 8px;
}

/* Quitado min-height enorme y espacio innecesario */
.centered-view {
  width: 100%;
  margin: 0 auto;
  display: flex;
  justify-content: flex-start;
}

/* Quitado: ::v-deep container/row/col overrides */
.header-card {
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  border-left: 4px solid #2196F3;
  margin-bottom: 12px !important;
}

.stats-card {
  border-radius: 12px;
  transition: transform 0.2s ease-in-out;
  height: 100%;
  min-height: 180px;
}

.stats-card:hover {
  transform: translateY(-4px);
}

.primary-card {
  border-left: 4px solid #2196F3;
}

.success-card {
  border-left: 4px solid #4CAF50;
}

.error-card {
  border-left: 4px solid #F44336;
}

.info-card {
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  border-left: 4px solid #607D8B;
}

@media (max-width: 960px) {
  .stats-card {
    margin-bottom: 16px;
    min-height: 160px;
  }
}

@media (max-width: 600px) {
  .stats-card {
    min-height: 150px;
  }
}
</style>
