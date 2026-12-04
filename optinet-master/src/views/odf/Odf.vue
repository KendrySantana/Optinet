<template>
  <div id="pageOdf">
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
                      <v-icon dark size="32">mdi-lan-connect</v-icon>
                    </v-avatar>
                    <div>
                      <h1 class="headline font-weight-bold primary--text mb-2">
                        Gestión de ODFs
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Administre y consulte todos los ODFs de la infraestructura
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="showOdfForm(null)"
                    class="mb-2"
                    elevation="2"
                    :disabled="isSupervisor()"
                  >
                    <v-icon left>mdi-plus</v-icon>
                    Nuevo ODF
                  </v-btn>
                  <div class="caption grey--text">
                    Total: {{ totalItems }} ODFs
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
                Lista de ODFs
              </v-toolbar-title>
              <v-spacer></v-spacer>

              <!-- Buscador -->
              <v-col cols="12" sm="4" class="pr-4">
                <v-text-field
                  v-model="filter.search"
                  label="Buscar ODF..."
                  prepend-inner-icon="mdi-magnify"
                  hide-details
                  clearable
                  single-line
                  outlined
                  dense
                  background-color="white"
                  @input="debouncedLoadData"
                ></v-text-field>
              </v-col>

              <!-- Menú de filtros -->
              <filter-menu
                title="Filtrar ODFs"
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
                    ></v-select>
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
                :items="ODFS"
                :options.sync="pagination"
                :server-items-length="totalItems"
                :loading="loadingItems"
                :footer-props="footer"
                :key="tableId"
                :search="null"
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
                      <span class="body-1 primary--text">Cargando ODFs...</span>
                    </v-col>
                  </v-row>
                </template>

                <!-- Columnas -->
                <template v-slot:item.codigo_odf="{ item }">
                  <v-chip small color="blue lighten-5" text-color="blue darken-2">
                    <v-icon left small color="blue">mdi-tag</v-icon>
                    {{ item.codigo_odf || 'Sin código' }}
                  </v-chip>
                </template>

                <template v-slot:item.codigo_cuarto="{ item }">
                  <v-chip small color="purple lighten-5" text-color="purple darken-2">
                    <v-icon left small color="purple">mdi-door</v-icon>
                    {{ item.codigo_cuarto || 'Sin cuarto' }}
                  </v-chip>
                </template>

                <template v-slot:item.tipo="{ item }">
                  <v-chip small color="green lighten-5" text-color="green darken-2">
                    <v-icon left small color="green">mdi-cube</v-icon>
                    {{ item.tipo || 'Sin tipo' }}
                  </v-chip>
                </template>

                <template v-slot:item.cant_puertos="{ item }">
                  <v-chip small color="orange lighten-5" text-color="orange darken-2">
                    <v-icon left small color="orange">mdi-ethernet</v-icon>
                    {{ item.cant_puertos || 0 }} puertos
                  </v-chip>
                </template>

                <template v-slot:item.fabricante="{ item }">
                  <v-chip small color="cyan lighten-5" text-color="cyan darken-2">
                    <v-icon left small color="cyan">mdi-factory</v-icon>
                    {{ item.fabricante || 'Sin fabricante' }}
                  </v-chip>
                </template>

                <template v-slot:item.estado="{ item }">
                  <v-chip
                    :color="item.estado ? 'success' : 'error'"
                    dark
                    small
                    :outlined="!item.estado"
                  >
                    <v-icon left small>{{ item.estado ? 'mdi-check-circle' : 'mdi-close-circle' }}</v-icon>
                    {{ item.estado ? 'Habilitado' : 'Deshabilitado' }}
                  </v-chip>
                </template>

                <!-- Botones de acción -->
                <template v-slot:item.action="{ item }">
                  <div v-if="!loadingItems && item.id !== currentOdfId" class="d-inline-flex action-column">
                    <!-- Botones para usuarios no supervisores -->
                    <div v-if="!isSupervisor()">
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="primary"
                            @click="showOdfForm(item)"
                            v-on="on"
                            class="mr-2"
                          >
                            <v-icon size="20">mdi-pencil</v-icon>
                          </v-btn>
                        </template>
                        <span>Editar ODF</span>
                      </v-tooltip>

                      <v-tooltip top v-if="item.estado">
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="error"
                            @click="disableOdf(item)"
                            v-on="on"
                          >
                            <v-icon size="20">mdi-cancel</v-icon>
                          </v-btn>
                        </template>
                        <span>Deshabilitar</span>
                      </v-tooltip>

                      <v-tooltip top v-else>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="success"
                            @click="enableOdf(item)"
                            v-on="on"
                          >
                            <v-icon size="20">mdi-check-circle</v-icon>
                          </v-btn>
                        </template>
                        <span>Habilitar</span>
                      </v-tooltip>

                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="error"
                            @click="deleteOdf(item)"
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
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-lan-connect</v-icon>
                    <h3 class="title grey--text text--darken-2">No se encontraron ODFs</h3>
                    <p class="body-1 grey--text">No hay ODFs que coincidan con los criterios de búsqueda</p>
                    <v-btn
                      color="primary"
                      @click="showOdfForm(null)"
                      class="mt-2"
                      :disabled="isSupervisor()"
                    >
                      <v-icon left>mdi-plus</v-icon>
                      Crear primer ODF
                    </v-btn>
                  </div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Formulario -->
      <odf-form
        v-if="visibleForm"
        :value="CURRENT_ODF"
        :edited-id="editItemId"
        :is-new-record="!editItemId"
        :visible="visibleForm"
        @save="updateDataTable"
        @cancel="cancelForm"
      ></odf-form>
    </v-container>
  </div>
</template>

<script>
import _ from 'lodash'
import { mapGetters } from 'vuex'
import FilterMenu from '../../components/FilterMenu'
import PermissionsMixin from '@/mixins/permissions'

const STATUS_DISABLED = 0
const STATUS_ENABLED = 1

export default {
  name: 'Odf',
  mixins: [PermissionsMixin],
  components: {
    FilterMenu,
    OdfForm: () => import('./OdfForm')
  },
  mounted () {
    this.loadData()
    if (this.$route.query?.new === '1' && !this.isSupervisor()) {
      this.$nextTick(() => this.showOdfForm(null))
    }
  },
  data: () => ({
    STATUS_ENABLED,
    STATUS_DISABLED,
    loadingItems: false,
    totalItems: 0,
    tableId: 0,

    headers: [
      { text: 'Código ODF', value: 'codigo_odf', sortable: true, width: '15%' },
      { text: 'Código Cuarto', value: 'codigo_cuarto', sortable: true, width: '15%' },
      { text: 'Tipo', value: 'tipo', sortable: true, width: '15%' },
      { text: 'Cant. Puertos', value: 'cant_puertos', sortable: false, width: '15%' },
      { text: 'Fabricante', value: 'fabricante', sortable: false, width: '15%' },
      { text: 'Estado', value: 'estado', sortable: true, width: '10%' },
      { text: 'Acciones', value: 'action', sortable: false, align: 'center', width: '15%' }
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
      estado: null
    },

    estados: [
      { name: 'Habilitado', value: STATUS_ENABLED },
      { name: 'Deshabilitado', value: STATUS_DISABLED }
    ],

    visibleForm: false,
    editItemId: null
  }),

  methods: {
    async loadData () {
      this.loadingItems = true
      try {
        const result = await this.$store.dispatch('LOAD_ODFS', {
          search: this.filter.search,
          estado: this.filter.estado
        })
        this.totalItems = result
      } catch (error) {
        console.error('Error al cargar ODFs:', error)
        this.totalItems = 0
        if (this.$toast && this.$toast.error) {
          this.$toast.error('Error al cargar ODFs')
        }
      } finally {
        this.loadingItems = false
      }
    },

    debouncedLoadData: _.debounce(function () {
      this.loadData()
    }, 500),

    updateDataTable ({ insert }) {
      this.visibleForm = false
      this.editItemId = null
      this.$store.commit('SET_CURRENT_ODF', null)
      this.loadData()
      if (insert) {
        this.totalItems++
      }
    },

    refreshDataTable () {
      this.tableId++
    },

    commitFilter () {
      for (let key in this.currentFilter) {
        this.currentFilter[key] = this.filter[key]
      }
      this.loadData()
    },

    rollbackFilter () {
      for (let key in this.currentFilter) {
        this.filter[key] = this.currentFilter[key]
      }
    },

    cancelForm () {
      this.visibleForm = false
      this.editItemId = null
      this.$store.commit('SET_CURRENT_ODF', null)
    },

    async showOdfForm (item) {
      if (!this.checkPermission('edit')) {
        return
      }

      if (item && item.id) {
        this.editItemId = item.id
        // Cargar el ODF en el store ANTES de abrir el formulario
        try {
          await this.$store.dispatch('LOAD_ODF', item.id)
        } catch (error) {
          console.error('Error al cargar ODF para edición:', error)
        }
      } else {
        this.editItemId = null
      }
      this.visibleForm = true
    },

    enableOdf (item) {
      if (!this.checkPermission('disable')) {
        return
      }

      this.$confirm('¿Está seguro que desea habilitar el ODF?').then(result => {
        if (result) {
          this.$store.dispatch('ENABLE_ODF', item)
        }
      })
    },

    disableOdf (item) {
      if (!this.checkPermission('disable')) {
        return
      }

      this.$confirm('¿Está seguro que desea deshabilitar el ODF?').then(result => {
        if (result) {
          this.$store.dispatch('DISABLE_ODF', item)
        }
      })
    },

    deleteOdf (item) {
      if (!this.checkPermission('delete')) {
        return
      }

      const message = `¿Está seguro que desea eliminar físicamente el ODF "${item.codigo_odf}"?\n\nEsta acción no se puede deshacer.`
      this.$confirm(message).then(async result => {
        if (!result) return
        this.loadingItems = true
        try {
          const response = await this.$store.dispatch('DELETE_ODF', item)
          if (!response?.error) {
            this.loadData()
          }
        } finally {
          this.loadingItems = false
        }
      })
    }
  },

  computed: {
    ...mapGetters(['ODFS', 'CURRENT_ODF']),
    currentOdfId () {
      return this.CURRENT_ODF ? this.CURRENT_ODF.id : null
    },

    pagination: {
      get () {
        return this.$store.getters.ODFS_PAG
      },
      set (value) {
        this.$store.commit('SET_ODFS_PAG', value)
      }
    },

    searchTerm () {
      return this.filter.search
    }
  },

  watch: {
    pagination: {
      handler () {
        this.loadData()
      },
      deep: true
    },

    searchTerm () {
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

::v-deep .v-data-table tbody tr:hover {
  background-color: #f8f9fa !important;
}

::v-deep .v-chip {
  font-weight: 500;
}
</style>
