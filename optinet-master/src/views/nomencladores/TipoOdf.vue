<template>
  <div id="pageTipoOdf">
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
                        Gestión de Tipos de ODF
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Administre y consulte todos los tipos de ODF de la infraestructura
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="showTipoOdfForm(null)"
                    class="mb-2"
                    elevation="2"
                    :disabled="isSupervisor()"
                  >
                    <v-icon left>mdi-plus</v-icon>
                    Nuevo Tipo de ODF
                  </v-btn>
                  <div class="caption grey--text">
                    Total: {{ totalItems }} tipos de ODF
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
                Lista de Tipos de ODF
              </v-toolbar-title>
              <v-spacer></v-spacer>

              <!-- Buscador -->
              <v-col cols="12" sm="4" class="pr-4">
                <v-text-field
                  v-model="filter.search"
                  label="Buscar tipo de ODF..."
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
                title="Filtrar Tipos de ODF"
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
                :items="TIPOODFS"
                :options.sync="pagination"
                :server-items-length="totalItems"
                :loading="loadingItems"
                :footer-props="footer"
                :items-per-page="pagination.itemsPerPage"
                :page.sync="pagination.page"
                @update:options="handleOptionsUpdate"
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
                      <span class="body-1 primary--text">Cargando tipos de ODF...</span>
                    </v-col>
                  </v-row>
                </template>

                <!-- Columnas -->
                <template v-slot:item.descripcion="{ item }">
                  <div class="d-flex align-center">
                    <v-avatar size="36" color="blue lighten-5" class="mr-3">
                      <v-icon small color="blue darken-2">mdi-connection</v-icon>
                    </v-avatar>
                    <div>
                      <div class="body-2 font-weight-medium">{{ item.descripcion || 'Sin descripción' }}</div>
                      <div class="caption grey--text">ID: {{ item.id }}</div>
                    </div>
                  </div>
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
                  <div v-if="!loadingItems && item.descripcion !== currentTipoOdf" class="d-inline-flex action-column">
                    <!-- Botones para usuarios no supervisores -->
                    <div v-if="!isSupervisor()">
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="primary"
                            @click="showTipoOdfForm(item)"
                            v-on="on"
                            class="mr-2"
                          >
                            <v-icon size="20">mdi-pencil</v-icon>
                          </v-btn>
                        </template>
                        <span>Editar tipo de ODF</span>
                      </v-tooltip>

                      <v-tooltip top v-if="item.estado">
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="error"
                            @click="disableTipoOdf(item)"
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
                            @click="enableTipoOdf(item)"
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
                            @click="deleteTipoOdf(item)"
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
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-connection</v-icon>
                    <h3 class="title grey--text text--darken-2">No se encontraron tipos de ODF</h3>
                    <p class="body-1 grey--text">No hay tipos de ODF que coincidan con los criterios de búsqueda</p>
                    <v-btn
                      color="primary"
                      @click="showTipoOdfForm(null)"
                      class="mt-2"
                      :disabled="isSupervisor()"
                    >
                      <v-icon left>mdi-plus</v-icon>
                      Crear primer tipo de ODF
                    </v-btn>
                  </div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Formulario -->
      <tipo-odf-form
        v-if="visibleForm"
        :value="editItem"
        :edited-id="editItem ? editItem.id : null"
        :is-new-record="!editItem"
        :visible="visibleForm"
        @input="editItem = $event"
        @save="updateDataTable"
        @cancel="cancelForm"
      ></tipo-odf-form>
    </v-container>
  </div>
</template>

<script>
import _ from 'lodash'
import { mapGetters } from 'vuex'
import FilterMenu from '@/components/FilterMenu'
import PermissionsMixin from '@/mixins/permissions'

const STATUS_DISABLED = 0
const STATUS_ENABLED = 1

export default {
  name: 'TipoOdf',
  mixins: [PermissionsMixin],
  components: {
    FilterMenu,
    TipoOdfForm: () => import(/* webpackPrefetch: true */ './TipoOdfForm')
  },
  mounted () {
    this.loadData()
  },

  data: () => ({
    STATUS_ENABLED,
    STATUS_DISABLED,

    loadingItems: false,
    totalItems: 0,
    tableId: 0,

    headers: [
      { text: 'Descripción del Tipo de ODF', value: 'descripcion', sortable: true, width: '70%' },
      { text: 'Estado', value: 'estado', sortable: true, width: '15%' },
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
      descripcion: null,
      estado: null
    },

    estados: [
      { name: 'Habilitado', value: STATUS_ENABLED },
      { name: 'Deshabilitado', value: STATUS_DISABLED }
    ],

    visibleForm: false,
    editItem: null
  }),

  methods: {
    loadData () {
      this.loadingItems = true
      this.$store.dispatch('LOAD_TIPOODFS', {
        search: this.filter.search,
        estado: this.filter.estado
      }).then(result => {
        this.loadingItems = false
        this.totalItems = result
      }).catch(error => {
        this.loadingItems = false
        console.error('Error al cargar tipos de ODF:', error)
      })
    },
    handleOptionsUpdate (options) {
      this.pagination = options
      this.loadData()
    },

    debouncedLoadData: _.debounce(function () {
      this.loadData()
    }, 1000),

    updateDataTable ({ insert }) {
      this.visibleForm = false
      // CORRECCIÓN: Resetear el current tipo ODF después de guardar
      this.$store.commit('SET_CURRENT_TIPOODF', null)
      this.loadData()
      if (insert) {
        this.totalItems++
      }
      this.refreshDataTable()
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
      // CORRECCIÓN: Resetear el current tipo ODF al cancelar
      this.$store.commit('SET_CURRENT_TIPOODF', null)
    },

    async showTipoOdfForm (item) {
      if (!this.checkPermission('edit')) {
        return
      }

      if (item && item.id) {
        try {
          this.loadingItems = true
          await this.$store.dispatch('LOAD_TIPOODF', item.id)
          this.editItem = { ...this.CURRENT_TIPOODF }
        } catch (error) {
          console.error('Error al cargar tipo de ODF:', error)
          this.editItem = { ...item }
        } finally {
          this.loadingItems = false
        }
      } else {
        this.editItem = null
      }
      this.visibleForm = true
    },

    enableTipoOdf (item) {
      if (!this.checkPermission('disable')) {
        return
      }

      this.$confirm('¿Está seguro que desea habilitar el tipo de ODF?').then(result => {
        if (result) {
          this.loadingItems = true
          this.$store.dispatch('ENABLE_TIPOODF', item).finally(() => {
            this.loadingItems = false
          })
        }
      })
    },

    disableTipoOdf (item) {
      if (!this.checkPermission('disable')) {
        return
      }

      this.$confirm('¿Está seguro que desea deshabilitar el tipo de ODF?').then(result => {
        if (result) {
          this.loadingItems = true
          this.$store.dispatch('DISABLE_TIPOODF', item).finally(() => {
            this.loadingItems = false
          })
        }
      })
    },

    deleteTipoOdf (item) {
      if (!this.checkPermission('delete')) {
        return
      }

      const message = `¿Está seguro que desea eliminar físicamente el tipo de ODF "${item.descripcion}"?\n\nEsta acción no se puede deshacer.`
      this.$confirm(message).then(async result => {
        if (!result) return
        this.loadingItems = true
        try {
          const response = await this.$store.dispatch('DELETE_TIPOODF', item)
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
    ...mapGetters(['TIPOODFS', 'CURRENT_TIPOODF']),
    currentTipoOdf () {
      return this.CURRENT_TIPOODF ? this.CURRENT_TIPOODF.descripcion : null
    },

    pagination: {
      get () {
        return this.$store.getters.TIPOODFS_PAG
      },
      set (value) {
        this.$store.commit('SET_TIPOODFS_PAG', value)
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

/* Estilo para la descripción del tipo de ODF */
::v-deep .v-data-table tbody tr td:first-child {
  padding-left: 16px;
}
</style>
