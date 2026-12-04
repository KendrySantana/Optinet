<template>
  <div id="pageEnlacesEliminados">
    <v-container fluid class="pa-6">
      <!-- Encabezado -->
      <v-row class="mb-6">
        <v-col cols="12">
          <v-card class="header-card" elevation="4" color="grey lighten-3">
            <v-card-text class="pa-6">
              <v-row align="center">
                <v-col cols="12" md="8">
                  <div class="d-flex align-center">
                    <v-avatar color="grey darken-2" size="60" class="mr-4">
                      <v-icon dark size="32">mdi-delete-restore</v-icon>
                    </v-avatar>
                    <div>
                      <h1 class="headline font-weight-bold grey--text text--darken-3 mb-2">
                        Enlaces Eliminados
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Enlaces y segmentos eliminados del sistema
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="$router.push({ name: 'Enlace' })"
                    class="mb-2"
                    elevation="2"
                  >
                    <v-icon left>mdi-arrow-left</v-icon>
                    Volver a Enlaces
                  </v-btn>
                  <div class="caption grey--text text--darken-2">
                    Total: {{ totalItems }} enlaces eliminados
                  </div>
                </v-col>
              </v-row>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Modal para mostrar segmentos eliminados -->
      <v-dialog v-model="dialogSegmentos" max-width="1000px" scrollable>
        <v-card>
          <v-card-title class="headline grey lighten-2">
            <v-icon left>mdi-sitemap</v-icon>
            Segmentos Eliminados del Enlace: {{ currentEnlaceCodigo }}
          </v-card-title>

          <v-card-text class="pt-4">
            <v-alert v-if="!segmentosEnlace.length" type="info" outlined>
              Este enlace no tenía segmentos asociados.
            </v-alert>

            <v-data-table
              v-if="segmentosEnlace.length"
              :headers="headersSegmentos"
              :items="segmentosEnlace"
              :items-per-page="5"
              class="elevation-1"
              hide-default-footer
            >
              <template v-slot:item.id="{ item }">
                <v-chip small color="grey" dark>
                  {{ item.id }}
                </v-chip>
              </template>

              <template v-slot:item.odf_a_formatted="{ item }">
                <div>
                  <v-icon small color="blue" class="mr-1">mdi-server</v-icon>
                  {{ item.odf_a_formatted || 'N/A' }}
                </div>
              </template>

              <template v-slot:item.odf_b_formatted="{ item }">
                <div>
                  <v-icon small color="green" class="mr-1">mdi-server</v-icon>
                  {{ item.odf_b_formatted || 'N/A' }}
                </div>
              </template>

              <template v-slot:item.cc_a="{ item }">
                <v-chip x-small color="blue lighten-5" text-color="blue darken-2">
                  <v-icon x-small left color="blue">mdi-home</v-icon>
                  {{ item.cc_a || 'N/A' }}
                </v-chip>
              </template>

              <template v-slot:item.cc_b="{ item }">
                <v-chip x-small color="green lighten-5" text-color="green darken-2">
                  <v-icon x-small left color="green">mdi-home</v-icon>
                  {{ item.cc_b || 'N/A' }}
                </v-chip>
              </template>

              <template v-slot:item.fecha_eliminacion="{ item }">
                <div class="d-flex flex-column">
                  <span class="caption grey--text">Eliminado:</span>
                  <span class="body-2">{{ formatDateTime(item.fecha_eliminacion) }}</span>
                </div>
              </template>

              <!-- Usuario que eliminó -->
              <template v-slot:item.usuario_eliminacion="{ item }">
                <div v-if="item.usuario_eliminacion_info">
                  <v-chip small color="grey lighten-3">
                    <v-avatar left small>
                      <v-icon small>mdi-account</v-icon>
                    </v-avatar>
                    {{ item.usuario_eliminacion_info.nombre_completo || item.usuario_eliminacion_info.username }}
                  </v-chip>
                </div>
                <span v-else class="grey--text caption">Sistema</span>
              </template>

              <template v-slot:item.estado="{ item }">
                <v-chip small :color="item.estado === 0 ? 'error' : 'grey'" dark>
                  {{ item.estado === 0 ? 'Deshabilitado' : 'Eliminado' }}
                </v-chip>
              </template>
            </v-data-table>

            <!-- Información resumen -->
            <v-alert v-if="segmentosEnlace.length" type="info" outlined class="mt-4">
              <div class="d-flex justify-space-between align-center">
                <span>
                  <strong>Total de segmentos eliminados:</strong> {{ segmentosEnlace.length }}
                </span>
                <span class="caption">
                  <v-icon small>mdi-information</v-icon>
                  Todos los puertos (FO, ODF A y ODF B) han sido liberados
                </span>
              </div>
            </v-alert>
          </v-card-text>

          <v-card-actions>
            <v-spacer></v-spacer>
            <v-btn color="primary" text @click="dialogSegmentos = false">
              Cerrar
            </v-btn>
          </v-card-actions>
        </v-card>
      </v-dialog>

      <!-- Tabla de eliminados -->
      <v-row>
        <v-col cols="12">
          <v-card class="table-card" elevation="2">
            <v-toolbar color="white" flat class="px-4">
              <v-toolbar-title class="font-weight-medium">
                <v-icon color="grey" class="mr-2">mdi-delete</v-icon>
                Lista de Enlaces Eliminados
              </v-toolbar-title>
              <v-spacer></v-spacer>

              <!-- Buscador -->
              <v-col cols="12" sm="4" class="pr-4">
                <v-text-field
                  v-model="search"
                  label="Buscar en enlaces eliminados..."
                  prepend-inner-icon="mdi-magnify"
                  hide-details
                  clearable
                  single-line
                  outlined
                  dense
                  background-color="white"
                  @input="onSearchChange"
                ></v-text-field>
              </v-col>
            </v-toolbar>

            <v-divider></v-divider>

            <v-card-text class="pa-0">
              <v-data-table
                :headers="headers"
                :items="enlaces"
                :options.sync="options"
                :server-items-length="totalItems"
                :loading="loading"
                :footer-props="footerProps"
                multi-sort
                class="elevation-1"
                @update:options="onOptionsUpdate"
              >
                <!-- Columnas con información de eliminación -->
                <template v-slot:item.codigo_enlace="{ item }">
                  <v-chip small color="grey" dark class="text-decoration-line-through">
                    <v-icon left small>mdi-tag</v-icon>
                    {{ item.codigo_enlace }}
                  </v-chip>
                </template>

                <template v-slot:item.servicio="{ item }">
                  <v-chip small color="purple lighten-5" text-color="purple darken-2">
                    <v-icon left small color="purple">mdi-wan</v-icon>
                    {{ item.servicio || 'Sin servicio' }}
                  </v-chip>
                </template>

                <template v-slot:item.puerto_fo_extremo_a="{ item }">
                  <v-chip small color="green lighten-5" text-color="green darken-2">
                    <v-icon left small color="green">mdi-arrow-right</v-icon>
                    {{ item.puerto_fo_extremo_a || 'Sin puerto A' }}
                  </v-chip>
                </template>

                <template v-slot:item.puerto_fo_extremo_b="{ item }">
                  <v-chip small color="orange lighten-5" text-color="orange darken-2">
                    <v-icon left small color="orange">mdi-arrow-left</v-icon>
                    {{ item.puerto_fo_extremo_b || 'Sin puerto B' }}
                  </v-chip>
                </template>

                <!-- Columna: Fecha Eliminación -->
                <template v-slot:item.fecha_eliminacion="{ item }">
                  <div class="d-flex flex-column">
                    <span class="body-2">{{ formatDateTime(item.fecha_eliminacion) }}</span>
                    <span v-if="item.fecha_eliminacion" class="caption grey--text">
                      {{ formatTimeAgo(item.fecha_eliminacion) }}
                    </span>
                  </div>
                </template>

                <!-- Columna: Eliminado por -->
                <template v-slot:item.usuario_eliminacion="{ item }">
                  <div v-if="item.usuario_eliminacion_info">
                    <v-chip small color="grey lighten-3">
                      <v-avatar left small>
                        <v-icon small>mdi-account</v-icon>
                      </v-avatar>
                      {{ item.usuario_eliminacion_info.nombre_completo || item.usuario_eliminacion_info.username }}
                    </v-chip>
                    <div class="caption grey--text mt-1">
                      @{{ item.usuario_eliminacion_info.username }}
                    </div>
                  </div>
                  <span v-else class="grey--text">Sistema</span>
                </template>

                <template v-slot:item.action="{ item }">
                  <div class="d-inline-flex">
                    <!-- Botón para ver segmentos -->
                    <v-tooltip top>
                      <template v-slot:activator="{ on }">
                        <v-btn
                          depressed
                          icon
                          color="info"
                          @click="verSegmentos(item)"
                          v-on="on"
                          class="mr-2"
                          :loading="loading && dialogSegmentos"
                        >
                          <v-icon size="20">mdi-sitemap</v-icon>
                        </v-btn>
                      </template>
                      <span>Ver segmentos eliminados</span>
                    </v-tooltip>

                    <!-- Botón eliminar permanentemente -->
                    <v-tooltip top>
                      <template v-slot:activator="{ on }">
                        <v-btn
                          depressed
                          icon
                          color="error"
                          @click="confirmDeletePermanent(item)"
                          v-on="on"
                      >
                          <v-icon size="20">mdi-delete-forever</v-icon>
                      </v-btn>
                      </template>
                      <span>Eliminar permanentemente</span>
                    </v-tooltip>
                  </div>
                </template>

                <template v-slot:no-data>
                  <div class="text-center py-8">
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-delete-empty</v-icon>
                    <h3 class="title grey--text text--darken-2">No hay enlaces eliminados</h3>
                    <p class="body-1 grey--text">Todos los enlaces están activos en el sistema</p>
                  </div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>
      <v-dialog v-model="dialogConfirm" max-width="500">
        <v-card>
            <v-card-title class="headline error white--text">
                <v-icon left>mdi-alert</v-icon>
                Eliminación Permanente
            </v-card-title>
            <v-card-text class="pt-4">
                <p class="body-1">{{ deleteMessage }}</p>
                <p class="body-2 error--text font-weight-bold">
                    ⚠️ ADVERTENCIA: Esta acción no se puede deshacer y borrará los datos de la base de datos.
                </p>
            </v-card-text>
            <v-card-actions>
                <v-spacer></v-spacer>
                <v-btn color="grey" text @click="dialogConfirm = false">Cancelar</v-btn>
                <v-btn color="error" @click="deletePermanent">Eliminar Permanentemente</v-btn>
            </v-card-actions>
        </v-card>
    </v-dialog>
    </v-container>
  </div>
</template>

<script>
import _ from 'lodash'
import EnlaceService from '@/services/EnlaceService'

export default {
  name: 'EnlacesEliminados',

  data: () => ({
    loading: false,
    search: '',
    options: {
      page: 1,
      itemsPerPage: 10,
      sortBy: ['fecha_eliminacion'],
      sortDesc: [true]
    },
    enlaces: [],
    totalItems: 0,

    currentEnlaceCodigo: '',

    dialogConfirm: false,
    itemToDelete: null,
    deleteMessage: '',

    // Modal de segmentos
    dialogSegmentos: false,
    segmentosEnlace: [],
    headersSegmentos: [
      { text: 'ID', value: 'id', sortable: true, width: '10%' },
      { text: 'Cuarto A', value: 'cc_a', sortable: true, width: '15%' },
      { text: 'ODF A', value: 'odf_a_formatted', sortable: true, width: '20%' },
      { text: 'Cuarto B', value: 'cc_b', sortable: true, width: '15%' },
      { text: 'ODF B', value: 'odf_b_formatted', sortable: true, width: '20%' },
      { text: 'Fecha Eliminación', value: 'fecha_eliminacion', sortable: true, width: '20%' },
      { text: 'Eliminado por', value: 'usuario_eliminacion', sortable: true, width: '17%' }
    ],

    headers: [
      { text: 'Código', value: 'codigo_enlace', sortable: true, width: '15%' },
      { text: 'Servicio', value: 'servicio', sortable: true, width: '15%' },
      { text: 'Puerto FO A', value: 'puerto_fo_extremo_a', sortable: false, width: '15%' },
      { text: 'Puerto FO B', value: 'puerto_fo_extremo_b', sortable: false, width: '15%' },
      { text: 'Eliminado por', value: 'usuario_eliminacion', sortable: false, width: '15%' },
      { text: 'Fecha Eliminación', value: 'fecha_eliminacion', sortable: true, width: '15%' },
      { text: 'Acciones', value: 'action', sortable: false, align: 'center', width: '15%' }
    ],

    footerProps: {
      itemsPerPageOptions: [10, 20, 30, 40, 50],
      showFirstLastPage: true,
      showCurrentPage: true
    }
  }),

  mounted () {
    this.loadData()
  },

  methods: {
    async loadData () {
      this.loading = true
      try {
        // Usar directamente el servicio para obtener eliminados
        const response = await EnlaceService.getDeleted({
          page: this.options.page,
          itemsPerPage: this.options.itemsPerPage,
          search: this.search
        })

        console.log('Respuesta de enlaces eliminados:', response.data)

        // Manejar diferentes formatos de respuesta
        if (response.data && response.data.results) {
          // Formato con paginación DRF estándar
          this.enlaces = response.data.results
          this.totalItems = response.data.count || 0
        } else if (Array.isArray(response.data)) {
          // Formato de array simple
          this.enlaces = response.data
          this.totalItems = response.data.length
        } else if (response.data && response.data.items) {
          // Formato con meta datos personalizados
          this.enlaces = response.data.items
          this.totalItems = response.data._meta?.totalCount || response.data.totalItems || 0
        } else {
          // Respuesta vacía o no reconocida
          this.enlaces = []
          this.totalItems = 0
        }
      } catch (error) {
        console.error('Error al cargar enlaces eliminados:', error)
        this.$toast.error('Error al cargar enlaces eliminados')
        this.enlaces = []
        this.totalItems = 0
      } finally {
        this.loading = false
      }
    },

    onSearchChange: _.debounce(function () {
      this.loadData()
    }, 500),

    onOptionsUpdate (options) {
      this.options = options
      this.loadData()
    },

    formatDateTime (value) {
      if (!value) return 'No registrada'
      const date = new Date(value)
      return date.toLocaleString('es-ES', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      })
    },

    formatTimeAgo (value) {
      if (!value) return ''
      const date = new Date(value)
      const now = new Date()
      const diffMs = now - date
      const diffMins = Math.floor(diffMs / 60000)
      const diffHours = Math.floor(diffMs / 3600000)
      const diffDays = Math.floor(diffMs / 86400000)
      if (diffMins < 60) {
        return `hace ${diffMins} minuto${diffMins !== 1 ? 's' : ''}`
      } else if (diffHours < 24) {
        return `hace ${diffHours} hora${diffHours !== 1 ? 's' : ''}`
      } else {
        return `hace ${diffDays} día${diffDays !== 1 ? 's' : ''}`
      }
    },

    // Ver segmentos eliminados
    async verSegmentos (item) {
      try {
        this.loading = true
        this.currentEnlaceCodigo = item.codigo_enlace
        const response = await EnlaceService.getSegmentosEliminados(item.id)
        if (response.data && response.data.segmentos) {
          this.segmentosEnlace = response.data.segmentos
          console.log('Segmentos eliminados recibidos:', this.segmentosEnlace)
        } else {
          // Si no hay segmentos, mostrar mensaje
          this.segmentosEnlace = []
        }
        this.dialogSegmentos = true
      } catch (error) {
        console.error('Error al obtener segmentos:', error)
        // Manejar error específico
        if (error.response && error.response.status === 404) {
          this.$toast.info('Este enlace no tiene segmentos eliminados')
          this.segmentosEnlace = []
          this.dialogSegmentos = true
        } else {
          this.$toast.error('No se pudieron cargar los segmentos')
        }
      } finally {
        this.loading = false
      }
    },

    confirmDeletePermanent (item) {
      this.itemToDelete = item
      this.deleteMessage = `¿Está seguro que desea eliminar permanentemente el enlace "${item.codigo_enlace}"? Esta acción no se puede deshacer.`
      this.dialogConfirm = true
    },

    // Modificar deletePermanent
    async deletePermanent () {
      if (!this.itemToDelete) return
      this.dialogConfirm = false
      this.loading = true
      try {
        const response = await EnlaceService.deletePermanent(this.itemToDelete.id)
        if (response.status === 200) {
          // Eliminar de la lista local
          this.enlaces = this.enlaces.filter(e => e.id !== this.itemToDelete.id)
          this.totalItems = Math.max(this.totalItems - 1, 0)
          this.$toast.success('Enlace eliminado permanentemente')
        }
      } catch (error) {
        console.error('Error al eliminar permanentemente:', error)
        const errorMessage = error.response?.data?.detail || error.response?.data?.message || 'Error al eliminar permanentemente'
        this.$toast.error(errorMessage)
      } finally {
        this.loading = false
        this.itemToDelete = null
      }
    },
    watch: {
      options: {
        handler () {
          this.loadData()
        },
        deep: true
      }
    }
  }
}
</script>

<style scoped>
/* Estilos con tema de eliminados */
.header-card {
  background: linear-gradient(135deg, #f5f5f5 0%, #e0e0e0 100%);
  border-left: 4px solid #757575;
}

.table-card {
  border-radius: 8px;
  overflow: hidden;
}

::v-deep .v-data-table tbody tr {
  background-color: #fafafa;
}

::v-deep .v-data-table tbody tr:hover {
  background-color: #f5f5f5 !important;
}

.action-column {
  min-width: 120px;
  justify-content: center;
}

/* Mejoras visuales para la tabla */
::v-deep .v-data-table {
  border-radius: 0 0 8px 8px;
}

::v-deep .v-data-table-header {
  background-color: #f8f9fa;
}

::v-deep .v-data-table-header th {
  font-weight: 600;
  color: #2c3e50 !important;
  font-size: 0.875rem;
}

::v-deep .v-chip {
  font-weight: 500;
}
</style>
