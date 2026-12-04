<template>
  <div id="pageConexionCableOdf">
    <v-container fluid class="pa-6">
      <!-- Encabezado mejorado -->
      <v-row class="mb-6">
        <v-col cols="12">
          <v-card class="header-card" elevation="4">
            <v-card-text class="pa-6">
              <v-row align="center">
                <v-col cols="12" md="8">
                  <div class="d-flex align-center">
                    <v-avatar color="primary" size="60" class="mr-4">
                      <v-icon dark size="32">mdi-connection</v-icon>
                    </v-avatar>
                    <div>
                      <h1 class="headline font-weight-bold primary--text mb-2">
                        Gestión de Conexiones Cable-ODF
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Administre y consulte todas las conexiones entre cables y ODFs
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="showConexionForm(null)"
                    class="mb-2"
                    elevation="2"
                    :disabled="isSupervisor()"
                  >
                    <v-icon left>mdi-plus</v-icon>
                    Nueva Conexión
                  </v-btn>
                  <div class="caption grey--text">
                    Total: {{ totalItems }} conexiones
                  </div>
                </v-col>
              </v-row>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Tarjeta de la tabla -->
      <v-row>
        <v-col cols="12">
          <v-card class="table-card" elevation="2">
            <!-- Barra de herramientas -->
            <v-toolbar color="white" flat class="px-4">
              <v-toolbar-title class="font-weight-medium">
                <v-icon color="primary" class="mr-2">mdi-format-list-bulleted</v-icon>
                Lista de Conexiones Cable-ODF
              </v-toolbar-title>
              <v-spacer></v-spacer>

              <!-- Buscador -->
              <v-col cols="12" sm="4" class="pr-4">
                <v-text-field
                  v-model="filter.search"
                  label="Buscar conexión..."
                  prepend-inner-icon="mdi-magnify"
                  hide-details
                  clearable
                  single-line
                  outlined
                  dense
                  background-color="white"
                  @input="onSearchInput"
                ></v-text-field>
              </v-col>

              <!-- Botón refrescar -->
              <v-tooltip top>
                <template v-slot:activator="{ on }">
                  <v-btn
                    icon
                    @click="loadData"
                    v-on="on"
                    class="ml-2"
                    color="primary"
                    :disabled="loadingItems"
                  >
                    <v-icon>mdi-refresh</v-icon>
                  </v-btn>
                </template>
                <span>Actualizar lista</span>
              </v-tooltip>
            </v-toolbar>

            <v-divider></v-divider>

            <!-- Tabla -->
            <v-card-text class="pa-0">
              <v-data-table
                :headers="headers"
                :items="CONEXIONCABLEODFS"
                :options.sync="paginationOptions"
                :server-items-length="totalItems"
                :loading="loadingItems"
                :footer-props="footer"
                :page.sync="paginationOptions.page"
                :items-per-page.sync="paginationOptions.itemsPerPage"
                :sort-by.sync="paginationOptions.sortBy"
                :sort-desc.sync="paginationOptions.sortDesc"
                multi-sort
                class="elevation-1"
                @update:options="onOptionsChange"
              >
                <!-- Estado de carga -->
                <template v-slot:loading>
                  <v-row justify="center" align="center" class="py-4">
                    <v-col cols="auto">
                      <v-progress-circular
                        indeterminate
                        color="primary"
                      ></v-progress-circular>
                    </v-col>
                    <v-col cols="auto">
                      <span class="body-1 primary--text">Cargando conexiones...</span>
                    </v-col>
                  </v-row>
                </template>

                <!-- Columnas -->
                <template v-slot:item.cable="{ item }">
                  <v-chip small color="blue lighten-5" text-color="blue darken-2">
                    <v-icon left small color="blue">mdi-cable-data</v-icon>
                    {{ extractCodigo(item.cable) || 'Sin cable' }}
                  </v-chip>
                </template>

                <template v-slot:item.cant_hilos="{ item }">
                  <v-chip small color="orange lighten-5" text-color="orange darken-2">
                    <v-icon left small color="orange">mdi-counter</v-icon>
                    {{ item.cant_hilos || 0 }} hilos
                  </v-chip>
                </template>

                <template v-slot:item.num_hilo_inicio="{ item }">
                  <v-chip small color="purple lighten-5" text-color="purple darken-2">
                    <v-icon left small color="purple">mdi-numeric</v-icon>
                    {{ item.num_hilo_inicio || 'Inicio' }}
                  </v-chip>
                </template>

                <template v-slot:item.odf_a="{ item }">
                  <v-chip small color="green lighten-5" text-color="green darken-2">
                    <v-icon left small color="green">mdi-arrow-right</v-icon>
                    {{ item.odf_a_codigo_completo || item.odf_a_codigo || extractCodigo(item.odf_a) || 'Sin ODF A' }}
                  </v-chip>
                </template>

                <template v-slot:item.num_pto_inicio_a="{ item }">
                  <v-chip small color="cyan lighten-5" text-color="cyan darken-2">
                    <v-icon left small color="cyan">mdi-ethernet</v-icon>
                    {{ item.rango_puertos_a || item.num_pto_inicio_a || 'Inicio A' }}
                  </v-chip>
                </template>

                <template v-slot:item.odf_b="{ item }">
                  <v-chip small color="red lighten-5" text-color="red darken-2">
                    <v-icon left small color="red">mdi-arrow-left</v-icon>
                    {{ item.odf_b_codigo_completo || item.odf_b_codigo || extractCodigo(item.odf_b) || 'Sin ODF B' }}
                  </v-chip>
                </template>

                <template v-slot:item.num_pto_inicio_b="{ item }">
                  <v-chip small color="teal lighten-5" text-color="teal darken-2">
                    <v-icon left small color="teal">mdi-ethernet</v-icon>
                    {{ item.rango_puertos_b || item.num_pto_inicio_b || 'Inicio B' }}
                  </v-chip>
                </template>

                <!-- Botones de acción -->
                <template v-slot:item.action="{ item }">
                  <div v-if="!loadingItems && item" class="d-inline-flex action-column">
                    <!-- Modo Supervisor: Solo botón de ver -->
                    <div v-if="isSupervisor()">
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="info"
                            @click="viewConexion(item)"
                            v-on="on"
                          >
                            <v-icon size="20">mdi-eye</v-icon>
                          </v-btn>
                        </template>
                        <span>Ver detalles de la conexión</span>
                      </v-tooltip>
                    </div>

                    <!-- Modo normal: Botón de editar -->
                    <div v-else>
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="primary"
                            @click="showConexionForm(item)"
                            v-on="on"
                          >
                            <v-icon size="20">mdi-pencil</v-icon>
                          </v-btn>
                        </template>
                        <span>Editar conexión</span>
                      </v-tooltip>
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="error"
                            @click="deleteConexion(item)"
                            v-on="on"
                          >
                            <v-icon size="20">mdi-delete</v-icon>
                          </v-btn>
                        </template>
                        <span>Eliminar conexión</span>
                      </v-tooltip>
                    </div>
                  </div>
                </template>

                <!-- Mensaje cuando no hay datos -->
                <template v-slot:no-data>
                  <div class="text-center py-8">
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-connection</v-icon>
                    <h3 class="title grey--text text--darken-2">No se encontraron conexiones</h3>
                    <p class="body-1 grey--text">No hay conexiones cable-ODF que coincidan con los criterios de búsqueda</p>
                    <v-btn
                      color="primary"
                      @click="showConexionForm(null)"
                      class="mt-2"
                      :disabled="isSupervisor()"
                    >
                      <v-icon left>mdi-plus</v-icon>
                      Crear primera conexión
                    </v-btn>
                  </div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Formulario de Edición/Creación -->
      <conexion-cable-odf-form
        v-if="visibleForm"
        :value="editItem"
        :edited-id="editItem ? editItem.id : null"
        :is-new-record="!editItem"
        :visible="visibleForm"
        :read-only="false"
        @input="editItem = $event"
        @save="updateDataTable"
        @cancel="visibleForm = false"
        ref="conexionForm"
      ></conexion-cable-odf-form>

      <!-- Formulario de Solo Visualización (para Supervisores) -->
      <conexion-cable-odf-form
        v-if="visibleViewForm"
        :value="viewItem"
        :edited-id="viewItem ? viewItem.id : null"
        :is-new-record="false"
        :visible="visibleViewForm"
        :read-only="true"
        @input="viewItem = $event"
        @cancel="visibleViewForm = false"
      ></conexion-cable-odf-form>
    </v-container>
  </div>
</template>

<script>
import _ from 'lodash'
import { mapGetters, mapState } from 'vuex'

export default {
  name: 'ConexionCableOdf',
  components: {
    ConexionCableOdfForm: () => import(/* webpackPrefetch: true */ './ConexionCableOdfForm')
  },
  mounted () {
    this.loadData()
  },

  data: () => ({
    loadingItems: false,
    totalItems: 0,
    tableId: 0,

    // Headers actualizados
    headers: [
      { text: 'Cable', value: 'cable', sortable: true, width: '15%' },
      { text: 'Cant. Hilos', value: 'cant_hilos', sortable: true, width: '10%' },
      { text: 'Hilo Inicio', value: 'num_hilo_inicio', sortable: true, width: '10%' },
      { text: 'ODF A', value: 'odf_a', sortable: true, width: '15%' },
      { text: 'Puerto Inicio A', value: 'num_pto_inicio_a', sortable: true, width: '10%' },
      { text: 'ODF B', value: 'odf_b', sortable: true, width: '15%' },
      { text: 'Puerto Inicio B', value: 'num_pto_inicio_b', sortable: true, width: '10%' },
      { text: 'Acciones', value: 'action', sortable: false, align: 'center', width: '15%' }
    ],

    footer: {
      itemsPerPageOptions: [10, 20, 30, 40, 50],
      showFirstLastPage: true,
      showCurrentPage: true
    },

    filter: {
      search: ''
    },

    // Formularios
    visibleForm: false,
    visibleViewForm: false,
    editItem: null,
    viewItem: null,

    // Controlar si ya se está cargando
    isDataLoading: false
  }),

  computed: {
    ...mapGetters('conexionCableOdf', ['CONEXIONCABLEODFS', 'CURRENT_CONEXIONCABLEODF']),
    ...mapState('conexionCableOdf', {
      storePagination: state => state.pagination,
      storeTotalItems: state => state.totalItems
    }),

    // Computed para sincronizar con el store
    paginationOptions: {
      get () {
        return this.storePagination
      },
      set (value) {
        // Actualizar store cuando cambia localmente
        this.$store.commit('conexionCableOdf/SET_CONEXIONCABLEODFS_PAG', value)
      }
    }
  },

  watch: {
    // Watcher para cambios en el store
    storePagination: {
      handler (newVal) {
        // Cuando cambia la paginación en el store, actualizar localmente
        if (newVal && !this.isDataLoading) {
          this.debouncedLoadData()
        }
      },
      deep: true
    },

    // Watcher para búsqueda
    'filter.search': function (newVal, oldVal) {
      if (newVal !== oldVal && !this.isDataLoading) {
        this.paginationOptions.page = 1 // Resetear a primera página al buscar
        this.debouncedLoadData()
      }
    }
  },

  methods: {
    async loadData () {
      if (this.isDataLoading) {
        return
      }

      this.isDataLoading = true
      this.loadingItems = true

      try {
        // Construir parámetros para la API
        const params = {
          page: this.paginationOptions.page,
          itemsPerPage: this.paginationOptions.itemsPerPage,
          search: this.filter.search
        }

        // Agregar ordenamiento si existe
        if (this.paginationOptions.sortBy && this.paginationOptions.sortBy.length > 0) {
          const sortStr = this.normalizeSort(this.paginationOptions.sortBy, this.paginationOptions.sortDesc)
          if (sortStr) {
            params.sortBy = sortStr
          }
        }

        // Llamar al store con los parámetros
        const totalItems = await this.$store.dispatch('conexionCableOdf/LOAD_CONEXIONCABLEODFS', params)

        this.totalItems = totalItems
      } catch (error) {
        console.error('❌ loadData - Error:', error)
        this.$notify({
          type: 'error',
          title: 'Error',
          text: 'No se pudieron cargar las conexiones'
        })
      } finally {
        this.loadingItems = false
        this.isDataLoading = false
      }
    },

    // Método para normalizar el sort
    normalizeSort (sortBy, sortDesc) {
      if (!sortBy || !sortDesc || sortBy.length === 0) return ''

      const sortArray = []
      for (let i = 0; i < sortBy.length; i++) {
        const field = sortBy[i]
        const isDesc = sortDesc[i]
        sortArray.push(isDesc ? `-${field}` : field)
      }

      return sortArray.join(',')
    },

    debouncedLoadData: _.debounce(function () {
      this.loadData()
    }, 500),

    updateDataTable ({ insert }) {
      this.visibleForm = false
      this.loadData()
      if (insert) {
        this.totalItems++
      }
      this.refreshDataTable()
    },

    refreshDataTable () {
      this.tableId++
    },

    async showConexionForm (item) {
      // Verificar permisos antes de abrir el formulario
      if (!this.checkPermission('edit')) {
        return
      }

      try {
        if (item && item.id) {
          this.loadingItems = true
          await this.$store.dispatch('conexionCableOdf/LOAD_CONEXIONCABLEODF', item.id)
          this.editItem = { ...this.CURRENT_CONEXIONCABLEODF }
        } else {
          this.editItem = null
        }
      } catch (error) {
        console.error('Error:', error)
        this.editItem = item ? { ...item } : null
      } finally {
        this.loadingItems = false
      }

      this.visibleForm = true
    },

    // Nuevo método: Ver conexión (solo para Supervisores)
    viewConexion (item) {
      this.viewItem = item
      this.visibleViewForm = true
    },

    // Extraer solo el código del texto completo
    extractCodigo (texto) {
      if (!texto) return ''
      if (typeof texto !== 'string') {
        // Si es un objeto, buscar propiedades de código
        if (texto && typeof texto === 'object') {
          return texto.codigo_odf || texto.codigo || texto.codigo_completo || ''
        }
        return texto.toString()
      }
      // Para cables: "Cable XX-XXX - Tipo"
      if (texto.includes('Cable')) {
        const match = texto.match(/Cable\s+([^-\s]+(?:-[^-\s]+)*)/)
        return match ? match[1].trim() : texto
      } else if (texto.includes('ODF')) {
        // Extraer todo después de "ODF" hasta el siguiente guion después del código
        const match = texto.match(/ODF\s+([^ -]+(?:-[^ -]+)*)/)
        return match ? match[1].trim() : texto
      }
      return texto
    },

    // Manejar cambios en las opciones de la tabla
    onOptionsChange (options) {
      if (!options || this.isDataLoading) return

      let changed = false

      if (options.page !== undefined && options.page !== this.paginationOptions.page) {
        this.paginationOptions = { ...this.paginationOptions, page: options.page }
        changed = true
      }

      if (options.itemsPerPage !== undefined && options.itemsPerPage !== this.paginationOptions.itemsPerPage) {
        this.paginationOptions = {
          ...this.paginationOptions,
          itemsPerPage: options.itemsPerPage,
          page: 1 // Resetear a página 1 al cambiar itemsPerPage
        }
        changed = true
      }

      // Manejar ordenamiento - Prevenir múltiples columnas
      if (options.sortBy && options.sortBy.length > 0) {
        // Solo permitir una columna a la vez para evitar el problema del "2"
        const lastSortBy = options.sortBy[options.sortBy.length - 1]
        const lastSortDesc = options.sortDesc[options.sortDesc.length - 1]

        if (JSON.stringify(this.paginationOptions.sortBy) !== JSON.stringify([lastSortBy]) ||
            JSON.stringify(this.paginationOptions.sortDesc) !== JSON.stringify([lastSortDesc])) {
          this.paginationOptions = {
            ...this.paginationOptions,
            sortBy: [lastSortBy],
            sortDesc: [lastSortDesc]
          }
          changed = true
        }
      }

      if (changed) {
        this.debouncedLoadData()
      }
    },

    // Manejar búsqueda con debounce
    deleteConexion (item) {
      if (!this.checkPermission('delete')) {
        return
      }

      const message = '¿Está seguro que desea eliminar físicamente esta conexión cable-ODF?\n\nEsta acción no elimina el cable, solo la conexión seleccionada, y no se puede deshacer.'
      this.$confirm(message).then(async result => {
        if (result) {
          this.loadingItems = true
          try {
            const response = await this.$store.dispatch('conexionCableOdf/DELETE_CONEXIONCABLEODF', item)
            if (!response?.error) {
              this.loadData()
            }
          } finally {
            this.loadingItems = false
          }
        }
      })
    },

    onSearchInput () {
      this.debouncedLoadData()
    }
  }
}
</script>

<style scoped>
.header-card {
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  border-left: 4px solid #2196F3;
}

.table-card {
  border-radius: 8px;
  overflow: hidden;
}

.action-column {
  min-width: 90px;
  justify-content: center;
  gap: 4px;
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

::v-deep .v-data-table tbody tr:hover {
  background-color: #f8f9fa !important;
}

::v-deep .v-chip {
  font-weight: 500;
}
</style>
