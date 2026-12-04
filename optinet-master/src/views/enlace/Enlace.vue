<template>
  <div id="pageEnlace">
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
                      <v-icon dark size="32">mdi-link-plus</v-icon>
                    </v-avatar>
                    <div>
                      <h1 class="headline font-weight-bold primary--text mb-2">
                        Gestión de Enlaces
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Administre y consulte todos los enlaces de la infraestructura
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="showEnlaceForm(null)"
                    class="mb-2"
                    elevation="2"
                    :disabled="isSupervisor()"
                  >
                    <v-icon left>mdi-plus</v-icon>
                    Nuevo Enlace
                  </v-btn>
                  <!-- Botón para ver enlaces eliminados -->
                  <v-btn
                    color="grey"
                    dark
                    large
                    @click="goToDeletedEnlaces"
                    class="mb-2 ml-2"
                    elevation="2"
                  >
                    <v-icon left>mdi-delete-restore</v-icon>
                    Eliminados
                  </v-btn>
                  <div class="caption grey--text">
                    <!-- Cambiado: usar TOTAL_ITEMS del store -->
                    Total: {{ TOTAL_ITEMS }} enlaces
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
                Lista de Enlaces
              </v-toolbar-title>
              <v-spacer></v-spacer>

              <!-- Buscador -->
              <v-col cols="12" sm="4" class="pr-4">
                <v-text-field
                  v-model="filter.search"
                  label="Buscar enlace..."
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

              <!-- Menú de filtros -->
              <filter-menu
                title="Filtrar Enlaces"
                :current-filter="currentFilter"
                @canceled="rollbackFilter()"
                @filtered="commitFilter()"
              >
                <v-row>
                  <v-col cols="12" md="6">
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
                  <v-col cols="12" md="6">
                    <v-select
                      v-model="filter.completitud"
                      :items="opcionesCompletitud"
                      item-text="name"
                      item-value="value"
                      label="Completitud"
                      outlined
                      clearable
                      hide-details
                      prepend-icon="mdi-clipboard-check-outline"
                    ></v-select>
                  </v-col>
                </v-row>
              </filter-menu>

              <!-- Botón refrescar -->
              <v-tooltip top>
                <template v-slot:activator="{ on }">
                  <v-btn
                    icon
                    @click="refreshData"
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
                :items="ENLACES"
                :options.sync="options"
                :server-items-length="TOTAL_ITEMS"
                :loading="loadingItems"
                :footer-props="footerProps"
                multi-sort
                class="elevation-1"
                @update:options="onOptionsUpdate"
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
                      <span class="body-1 primary--text">Cargando enlaces...</span>
                    </v-col>
                  </v-row>
                </template>

                <!-- Columnas -->
                <template v-slot:item.codigo_enlace="{ item }">
                  <v-chip small color="blue lighten-5" text-color="blue darken-2">
                    <v-icon left small color="blue">mdi-tag</v-icon>
                    {{ item.codigo_enlace || 'Sin código' }}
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

                <template v-slot:item.completitud="{ item }">
                  <v-tooltip top :disabled="!item.enlace_incompleto">
                    <template v-slot:activator="{ on }">
                      <v-chip
                        small
                        :color="item.enlace_incompleto ? 'amber darken-2' : 'green lighten-5'"
                        :text-color="item.enlace_incompleto ? 'white' : 'green darken-3'"
                        v-on="on"
                      >
                        <v-icon left small>
                          {{ item.enlace_incompleto ? 'mdi-alert-circle' : 'mdi-check-circle' }}
                        </v-icon>
                        {{ item.enlace_incompleto ? 'Incompleto' : 'Completo' }}
                      </v-chip>
                    </template>
                    <span>{{ item.motivo_incompleto }}</span>
                  </v-tooltip>
                </template>

                <!-- Botones de acción -->
                <template v-slot:item.action="{ item }">
                  <div v-if="!loadingItems && item.servicio !== currentEnlace" class="d-inline-flex action-column">
                    <!-- Modo Supervisor: Solo botón de ver -->
                    <div v-if="isSupervisor()">
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="teal"
                            @click="showTopology(item)"
                            v-on="on"
                            class="mr-2"
                          >
                            <v-icon size="20">mdi-graph-outline</v-icon>
                          </v-btn>
                        </template>
                        <span>Ver topologia del enlace</span>
                      </v-tooltip>

                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="info"
                            @click="viewEnlace(item)"
                            v-on="on"
                          >
                            <v-icon size="20">mdi-eye</v-icon>
                          </v-btn>
                        </template>
                        <span>Ver detalles del enlace</span>
                      </v-tooltip>
                    </div>

                    <!-- Modo normal: Botones de editar y cambiar estado -->
                    <div v-else>
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="teal"
                            @click="showTopology(item)"
                            v-on="on"
                            class="mr-2"
                          >
                            <v-icon size="20">mdi-graph-outline</v-icon>
                          </v-btn>
                        </template>
                        <span>Ver topologia del enlace</span>
                      </v-tooltip>

                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="primary"
                            @click="showEnlaceForm(item)"
                            v-on="on"
                            class="mr-2"
                          >
                            <v-icon size="20">mdi-pencil</v-icon>
                          </v-btn>
                        </template>
                        <span>Editar enlace</span>
                      </v-tooltip>

                      <!-- Botón eliminar (NUEVO) -->
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="red"
                            @click="deleteEnlace(item)"
                            v-on="on"
                            class="mr-2"
                          >
                            <v-icon size="20">mdi-delete</v-icon>
                          </v-btn>
                        </template>
                        <span>Eliminar enlace</span>
                      </v-tooltip>

                      <v-tooltip top v-if="item.estado">
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="error"
                            @click="disableEnlace(item)"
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
                            @click="enableEnlace(item)"
                            v-on="on"
                          >
                            <v-icon size="20">mdi-check-circle</v-icon>
                          </v-btn>
                        </template>
                        <span>Habilitar</span>
                      </v-tooltip>
                    </div>
                  </div>
                </template>

                <!-- Mensaje cuando no hay datos -->
                <template v-slot:no-data>
                  <div class="text-center py-8">
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-link-plus</v-icon>
                    <h3 class="title grey--text text--darken-2">No se encontraron enlaces</h3>
                    <p class="body-1 grey--text">No hay enlaces que coincidan con los criterios de búsqueda</p>
                    <v-btn
                      color="primary"
                      @click="showEnlaceForm(null)"
                      class="mt-2"
                      :disabled="isSupervisor()"
                    >
                      <v-icon left>mdi-plus</v-icon>
                      Crear primer enlace
                    </v-btn>
                  </div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Formulario de Edición/Creación -->
      <enlace-form
        v-if="visibleForm"
        :value="editItem"
        :edited-id="editItem ? editItem.id : null"
        :is-new-record="!editItem"
        :visible="visibleForm"
        :read-only="false"
        @input="editItem = $event"
        @save="updateDataTable"
        @cancel="visibleForm=false"
      ></enlace-form>

      <!-- Formulario de Solo Visualización (para Supervisores) -->
      <enlace-form
        v-if="visibleViewForm"
        :value="viewItem"
        :edited-id="viewItem ? viewItem.id : null"
        :is-new-record="false"
        :visible="visibleViewForm"
        :read-only="true"
        @input="viewItem = $event"
        @cancel="visibleViewForm=false"
      ></enlace-form>

      <enlace-topology-dialog
        :visible="visibleTopologyDialog"
        :enlace="topologyEnlace"
        @close="closeTopology"
      ></enlace-topology-dialog>
    </v-container>
  </div>
</template>

<script>
import _ from 'lodash'
import { mapGetters } from 'vuex'
import FilterMenu from '../../components/FilterMenu'

const STATUS_DISABLED = 0
const STATUS_ENABLED = 1

export default {
  components: {
    FilterMenu,
    EnlaceForm: () => import(/* webpackPrefetch: true */ './EnlaceForm'),
    EnlaceTopologyDialog: () => import(/* webpackPrefetch: true */ '@/components/EnlaceTopologyDialog')
  },
  mounted () {
    this.loadData()
  },

  data: () => ({
    STATUS_ENABLED,
    STATUS_DISABLED,

    loadingItems: false,
    options: {
      page: 1,
      itemsPerPage: 10,
      sortBy: ['codigo_enlace'],
      sortDesc: [false]
    },

    // Headers actualizados con mismo diseño
    headers: [
      { text: 'Código de Enlace', value: 'codigo_enlace', sortable: true, width: '15%' },
      { text: 'Servicio', value: 'servicio', sortable: true, width: '20%' },
      { text: 'Puerto FO Extremo A', value: 'puerto_fo_extremo_a', sortable: true, width: '20%' },
      { text: 'Puerto FO Extremo B', value: 'puerto_fo_extremo_b', sortable: true, width: '20%' },
      { text: 'Estado', value: 'estado', sortable: true, width: '10%' },
      { text: 'Completitud', value: 'completitud', sortable: false, width: '10%' },
      { text: 'Acciones', value: 'action', sortable: false, align: 'center', width: '20%' } // Aumentado para botón extra
    ],

    footerProps: {
      itemsPerPageOptions: [10, 20, 30, 40, 50, 100, 200],
      showFirstLastPage: true,
      showCurrentPage: true
    },

    filter: {
      search: null,
      estado: null,
      completitud: null
    },
    currentFilter: {
      servicio: null,
      puerto_fo_extremo_a_id: null,
      puerto_fo_extremo_b_id: null,
      estado: null,
      completitud: null
    },

    estados: [
      { name: 'Habilitado', value: STATUS_ENABLED },
      { name: 'Deshabilitado', value: STATUS_DISABLED }
    ],
    opcionesCompletitud: [
      { name: 'Completos', value: 'completo' },
      { name: 'Incompletos', value: 'incompleto' }
    ],

    // Formularios
    visibleForm: false,
    visibleViewForm: false,
    editItem: null,
    viewItem: null,
    visibleTopologyDialog: false,
    topologyEnlace: null
  }),

  methods: {
    loadData () {
      this.loadingItems = true

      const filters = {
        ...this.filter,
        page: this.options.page,
        itemsPerPage: this.options.itemsPerPage,
        sortBy: this.options.sortBy,
        sortDesc: this.options.sortDesc
      }

      this.$store.dispatch('LOAD_ENLACES', filters).finally(() => {
        this.loadingItems = false
      })
    },

    refreshData () {
      this.loadData()
    },

    onSearchChange: _.debounce(function () {
      this.loadData()
    }, 500),

    onOptionsUpdate (options) {
      this.options = options
      this.loadData()
    },

    updateDataTable ({ insert }) {
      this.visibleForm = false
      this.loadData()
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

    showEnlaceForm (item) {
      // Verificar permisos antes de abrir el formulario
      if (!this.checkPermission('edit')) {
        return
      }
      this.editItem = item
      this.visibleForm = true
    },

    // Nuevo método: Ver enlace (solo para Supervisores)
    viewEnlace (item) {
      this.viewItem = item
      this.visibleViewForm = true
    },

    showTopology (item) {
      if (!item || !item.id) return

      this.topologyEnlace = {
        id: item.id,
        codigo_enlace: item.codigo_enlace,
        servicio: item.servicio,
        estado: item.estado
      }
      this.visibleTopologyDialog = true
    },

    closeTopology () {
      this.visibleTopologyDialog = false
    },

    // NUEVO MÉTODO: Eliminar enlace
    deleteEnlace (item) {
      // Verificar permisos antes de eliminar
      if (!this.checkPermission('delete')) {
        return
      }

      // Usar confirm nativo para evitar errores con $confirm
      const message = `¿Está seguro que desea eliminar el enlace "${item.codigo_enlace}"?\n\nADVERTENCIA: Esta acción también eliminará todos los segmentos de enlace asociados y liberará los recursos ocupados (puertos FO y ODF).\nLa información se mantendrá en la sección de "Enlaces Eliminados".`
      if (window.confirm(message)) {
        this.loadingItems = true
        this.$store.dispatch('DELETE_ENLACE', item).then(result => {
          if (!result.error) {
            this.loadData() // Recargar la lista
          } else {
            console.error('Error al eliminar:', result.message)
          }
          this.loadingItems = false
        }).catch(error => {
          console.error('Error en eliminación:', error)
          this.loadingItems = false
        })
      }
    },

    enableEnlace (item) {
      // Verificar permisos antes de habilitar
      if (!this.checkPermission('disable')) {
        return
      }

      this.$confirm('¿Está seguro que desea habilitar el enlace?').then(result => {
        if (result) {
          this.loadingItems = true
          this.$store.dispatch('ENABLE_ENLACE', item).then(() => {
            this.loadData()
          })
        }
      })
    },

    disableEnlace (item) {
      // Verificar permisos antes de deshabilitar
      if (!this.checkPermission('disable')) {
        return
      }

      this.$confirm('¿Está seguro que desea deshabilitar el enlace?').then(result => {
        if (result) {
          this.loadingItems = true
          this.$store.dispatch('DISABLE_ENLACE', item).then(() => {
            this.loadData()
          })
        }
      })
    },

    // NUEVO MÉTODO: Ir a la vista de enlaces eliminados
    goToDeletedEnlaces () {
      this.$router.push('/enlaces-eliminados')
    }
  },

  computed: {
    ...mapGetters(['ENLACES', 'CURRENT_ENLACE', 'TOTAL_ITEMS']),
    currentEnlace () {
      return this.CURRENT_ENLACE ? this.CURRENT_ENLACE.id : null
    }
  },

  watch: {
    'filter.estado': function () {
      this.loadData()
    },
    'filter.completitud': function () {
      this.loadData()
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
  min-width: 210px;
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
