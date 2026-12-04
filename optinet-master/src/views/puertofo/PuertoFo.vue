<template>
  <div id="pagePuertoFo">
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
                        Gestión de Puertos FO
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Administre y consulte todos los puertos de fibra óptica de los activos
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="showPuertoForm(null)"
                    class="mb-2"
                    elevation="2"
                    :disabled="isSupervisor()"
                  >
                    <v-icon left>mdi-plus</v-icon>
                    Nuevo Puerto FO
                  </v-btn>
                  <div class="caption grey--text">
                    Total: {{ totalItems }} puertos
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
                Lista de Puertos de FO de Activos
              </v-toolbar-title>
              <v-spacer></v-spacer>

              <!-- Buscador -->
              <v-col cols="12" sm="4" class="pr-4">
                <v-text-field
                  v-model="filter.search"
                  label="Buscar puerto..."
                  prepend-inner-icon="mdi-magnify"
                  hide-details
                  clearable
                  single-line
                  outlined
                  dense
                  background-color="white"
                ></v-text-field>
              </v-col>

              <!-- Menú de filtros -->
              <filter-menu
                title="Filtrar Puertos FO"
                :current-filter="currentFilter"
                @canceled="rollbackFilter()"
                @filtered="commitFilter()"
              >
                <v-row>
                  <v-col cols="12">
                    <v-select
                      v-model="filter.estado"
                      :items="estados"
                      item-text="name"
                      item-value="value"
                      label="Estado"
                      outlined
                      clearable
                      hide-details
                      prepend-icon="mdi-filter"
                      @change="onEstadoChange"
                    >
                      <template v-slot:append-item>
                        <v-divider class="mt-2"></v-divider>
                        <v-list-item @click="filter.estado = 'all'">
                          <v-list-item-content>
                            <v-list-item-title class="text-center primary--text">
                              Mostrar todos
                            </v-list-item-title>
                          </v-list-item-content>
                        </v-list-item>
                      </template>
                    </v-select>
                  </v-col>
                </v-row>
              </filter-menu>

              <!-- Botón refrescar -->
              <v-tooltip top>
                <template v-slot:activator="{ on }">
                  <v-btn
                    icon
                    @click="loadData"
                    v-on="on"
                    class="ml-2"
                    color="primary"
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
                :items="PUERTOFO_LIST"
                :options.sync="pagination"
                :server-items-length="totalItems"
                :loading="loadingItems"
                :footer-props="footer"
                :key="tableId"
                multi-sort
                class="elevation-1"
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
                      <span class="body-1 primary--text">Cargando puertos FO...</span>
                    </v-col>
                  </v-row>
                </template>

                <!-- Columnas -->
                <template v-slot:item.num_puerto="{ item }">
                  <v-chip small color="blue lighten-5" text-color="blue darken-2">
                    <v-icon left small color="blue">mdi-numeric</v-icon>
                    {{ item.num_puerto || 'Sin número' }}
                  </v-chip>
                </template>

                <template v-slot:item.activo_descripcion="{ item }">
                  <span class="caption grey--text">{{ item.activo_descripcion || '-' }}</span>
                </template>

                <template v-slot:item.activo_codigo="{ item }">
                  <v-chip small color="blue lighten-5" text-color="blue darken-2">
                    <v-icon left small color="blue">mdi-tag</v-icon>
                    {{ item.activo_codigo || 'Sin código' }}
                  </v-chip>
                </template>

                <template v-slot:item.tipo_activo="{ item }">
                  <v-chip small color="orange lighten-5" text-color="orange darken-2">
                    <v-icon left small color="orange">mdi-server</v-icon>
                    {{ item.tipo_activo || 'Sin tipo' }}
                  </v-chip>
                </template>

                <template v-slot:item.cuarto_codigo="{ item }">
                  <v-chip x-small color="blue-grey lighten-5" text-color="blue-grey darken-2">
                    {{ item.cuarto_codigo || 'Sin cuarto' }}
                  </v-chip>
                </template>

                <template v-slot:item.estado="{ item }">
                  <v-chip
                    :color="estadoPuertoColor(item.estado)"
                    dark
                    small
                    :outlined="item.estado === 0"
                  >
                    <v-icon left small>{{ estadoPuertoIcon(item.estado) }}</v-icon>
                    {{ estadoPuertoTexto(item.estado) }}
                  </v-chip>
                </template>

                <!-- Botones de acción -->
                <template v-slot:item.action="{ item }">
                  <div class="d-inline-flex action-column">
                    <!-- Botones para usuarios no supervisores -->
                    <div v-if="!isSupervisor()">
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="primary"
                            @click="showPuertoForm(item)"
                            v-on="on"
                            class="mr-2"
                          >
                            <v-icon size="20">mdi-pencil</v-icon>
                          </v-btn>
                        </template>
                        <span>Editar puerto</span>
                      </v-tooltip>

                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            :color="item.estado === 1 ? 'error' : 'success'"
                            @click="toggleEstado(item)"
                            v-on="on"
                            :disabled="item.estado === 2"
                          >
                            <v-icon size="20">
                              {{ item.estado === 1 ? 'mdi-cancel' : 'mdi-check-circle' }}
                            </v-icon>
                          </v-btn>
                        </template>
                        <span>{{ item.estado === 2 ? 'Puerto ocupado por un enlace' : (item.estado === 1 ? 'Deshabilitar' : 'Habilitar') }}</span>
                      </v-tooltip>

                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="error"
                            @click="deletePuerto(item)"
                            v-on="on"
                            class="ml-1"
                          >
                            <v-icon size="20">mdi-delete</v-icon>
                          </v-btn>
                        </template>
                        <span>Eliminar físicamente</span>
                      </v-tooltip>
                    </div>

                    <!-- Indicador de solo lectura para supervisores -->
                    <div v-else class="d-inline-flex action-column">
                      <v-chip small color="grey" text-color="white">
                        <v-icon left small>mdi-eye</v-icon>
                        Solo lectura
                      </v-chip>
                    </div>
                  </div>
                </template>

                <!-- Mensaje cuando no hay datos -->
                <template v-slot:no-data>
                  <div class="text-center py-8">
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-fiber-optics</v-icon>
                    <h3 class="title grey--text text--darken-2">No se encontraron puertos FO</h3>
                    <p class="body-1 grey--text">No hay puertos de fibra óptica que coincidan con los criterios de búsqueda</p>
                    <v-btn
                      color="primary"
                      @click="showPuertoForm(null)"
                      class="mt-2"
                      :disabled="isSupervisor()"
                    >
                      <v-icon left>mdi-plus</v-icon>
                      Crear primer puerto
                    </v-btn>
                  </div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Formulario -->
      <PuertoFoForm
        v-if="visibleForm"
        :value="editItem"
        :edited-id="editItem ? editItem.id : null"
        :is-new-record="!editItem"
        :visible="visibleForm"
        @input="editItem = $event"
        @save="updateDataTable"
        @cancel="visibleForm = false"
        ref="puertoForm"
      />
    </v-container>
  </div>
</template>

<script>
import _ from 'lodash'
import { mapGetters } from 'vuex'
import FilterMenu from '@/components/FilterMenu'
import PuertoFoForm from './PuertoFoForm'
import PermissionsMixin from '@/mixins/permissions' // Importar el mixin de permisos

const STATUS_DISABLED = 0
const STATUS_ENABLED = 1
const STATUS_OCCUPIED = 2

export default {
  name: 'PuertoFo',
  mixins: [PermissionsMixin], // Usar el mixin de permisos
  components: { FilterMenu, PuertoFoForm },

  mounted () {
    this.loadData()
  },

  data: () => ({
    STATUS_ENABLED,
    STATUS_DISABLED,
    STATUS_OCCUPIED,
    loadingItems: false,
    totalItems: 0,
    tableId: 0,

    // Headers actualizados con mismo diseño
    headers: [
      { text: 'Número de Puerto', value: 'num_puerto', sortable: true, width: '15%' },
      { text: 'Código Activo', value: 'activo_codigo', sortable: true, width: '15%' }, // Movido a segunda posición
      { text: 'Tipo de Activo', value: 'tipo_activo', sortable: true, width: '25%' }, // Cambiado nombre y posición
      { text: 'Descripción Activo', value: 'activo_descripcion', sortable: true, width: '20%' }, // Agregada
      { text: 'Cuarto', value: 'cuarto_codigo', sortable: true, width: '15%' },
      { text: 'Estado', value: 'estado', sortable: true, width: '10%' },
      { text: 'Acciones', value: 'action', sortable: false, align: 'center', width: '16%' }
    ],

    footer: {
      itemsPerPageOptions: [10, 20, 30, 40, 50],
      showFirstLastPage: true,
      showCurrentPage: true
    },

    filter: {
      search: null,
      estado: null
    },
    currentFilter: {
      search: null,
      estado: null
    },

    estados: [
      { name: 'Todos', value: 'all' },
      { name: 'Habilitado', value: STATUS_ENABLED },
      { name: 'Ocupado', value: STATUS_OCCUPIED },
      { name: 'Deshabilitado', value: STATUS_DISABLED }
    ],

    visibleForm: false,
    editItem: null
  }),

  computed: {
    ...mapGetters(['PUERTOFO_LIST', 'CURRENT_PUERTOFO']),
    pagination: {
      get () { return this.$store.getters.PUERTOFO_PAG },
      set (value) { this.$store.commit('SET_PUERTOFO_PAG', value) }
    },
    searchTerm () { return this.filter.search }
  },

  filters: {
    formatDateTime (value) {
      if (!value) return '-'
      return new Date(value).toLocaleString()
    },
    formatDate (value) {
      if (!value) return '-'
      return new Date(value).toLocaleDateString()
    },
    formatTime (value) {
      if (!value) return '-'
      return new Date(value).toLocaleTimeString()
    }
  },

  watch: {
    pagination: {
      handler () { this.loadData() },
      deep: true
    },
    searchTerm () { this.debouncedLoadData() }
  },

  methods: {
    estadoPuertoTexto (estado) {
      if (estado === STATUS_OCCUPIED) return 'Ocupado'
      if (estado === STATUS_ENABLED) return 'Habilitado'
      return 'Deshabilitado'
    },

    estadoPuertoColor (estado) {
      if (estado === STATUS_OCCUPIED) return 'warning'
      if (estado === STATUS_ENABLED) return 'success'
      return 'error'
    },

    estadoPuertoIcon (estado) {
      if (estado === STATUS_OCCUPIED) return 'mdi-link-variant'
      if (estado === STATUS_ENABLED) return 'mdi-check-circle'
      return 'mdi-close-circle'
    },

    loadData () {
      this.loadingItems = true
      this.$store.dispatch('LOAD_PUERTOFO', this.filter).then(result => {
        this.loadingItems = false
        this.totalItems = result
      }).catch(() => {
        this.loadingItems = false
      })
    },

    debouncedLoadData: _.debounce(function () { this.loadData() }, 1000),

    updateDataTable ({ insert }) {
      this.visibleForm = false
      this.loadData()
      if (insert) this.totalItems++
      this.refreshDataTable()
    },

    refreshDataTable () { this.tableId++ },

    commitFilter () {
      for (let key in this.currentFilter) {
        this.currentFilter[key] = this.filter[key]
      }
      this.loadData()
    },

    onEstadoChange (value) {
      // Si se limpia el campo (clearable), establecer a 'all'
      if (value === undefined || value === null) {
        this.filter.estado = 'all'
      }
    },

    rollbackFilter () {
      for (let key in this.currentFilter) {
        this.filter[key] = this.currentFilter[key]
      }
    },

    async showPuertoForm (item) {
      // Verificar permisos antes de abrir el formulario
      if (!this.checkPermission('edit')) {
        return
      }

      try {
        if (item && item.id) {
          this.loadingItems = true
          await this.$store.dispatch('LOAD_PUERTOFO_ITEM', item.id)
          this.editItem = { ...this.CURRENT_PUERTOFO }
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

    async toggleEstado (item) {
      // Verificar permisos antes de cambiar estado
      if (!this.checkPermission('disable')) {
        return
      }

      const accion = item.estado === 1 ? 'deshabilitar' : 'habilitar'

      this.$confirm(`¿Está seguro que desea ${accion} el puerto FO?`).then(async result => {
        if (result) {
          this.loadingItems = true
          try {
            if (item.estado === 1) {
              await this.$store.dispatch('DISABLE_PUERTOFO', item.id)
            } else {
              await this.$store.dispatch('ENABLE_PUERTOFO', item.id)
            }
            this.refreshDataTable()
          } catch (error) {
            console.error('Error al cambiar estado del puerto FO:', error)
            this.$toast && this.$toast.error('No se pudo cambiar el estado del puerto FO')
          } finally {
            this.loadingItems = false
          }
        }
      })
    },

    deletePuerto (item) {
      if (!this.checkPermission('delete')) {
        return
      }

      const message = `¿Está seguro que desea eliminar físicamente el puerto FO #${item.num_puerto}?\n\nEsta acción no se puede deshacer.`
      this.$confirm(message).then(async result => {
        if (!result) return
        this.loadingItems = true
        try {
          const response = await this.$store.dispatch('DELETE_PUERTOFO', item)
          if (!response?.error) {
            this.loadData()
          }
        } finally {
          this.loadingItems = false
        }
      })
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
  min-width: 140px;
  flex-wrap: nowrap;
  white-space: nowrap;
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

::v-deep .v-data-table tbody tr:hover {
  background-color: #f8f9fa !important;
}

::v-deep .v-chip {
  font-weight: 500;
}
</style>
