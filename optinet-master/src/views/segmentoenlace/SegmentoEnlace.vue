<template>
  <div id="pageSegmentoEnlace">
    <v-container fluid class="pa-6">
      <v-row class="mb-6">
        <v-col cols="12">
          <v-card class="header-card" elevation="4">
            <v-card-text class="pa-6">
              <v-row align="center">
                <v-col cols="12" md="8">
                  <div class="d-flex align-center">
                    <v-avatar color="primary" size="60" class="mr-4">
                      <v-icon dark size="32">mdi-sitemap</v-icon>
                    </v-avatar>
                    <div>
                      <h1 class="headline font-weight-bold primary--text mb-2">
                        Gestión de Segmentos de Enlace
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Administre y consulte todos los segmentos de enlace de la red
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="showSegmentoForm(null)"
                    class="mb-2"
                    elevation="2"
                    :disabled="isSupervisor()"
                  >
                    <v-icon left>mdi-plus</v-icon>
                    Nuevo Segmento
                  </v-btn>
                  <div class="caption grey--text">
                    Total: {{ totalItems }} segmentos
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
                Lista de Segmentos
              </v-toolbar-title>
              <v-spacer></v-spacer>

              <!-- Buscador -->
              <v-col cols="12" sm="4" class="pr-4">
                <v-text-field
                  v-model="filter.search"
                  label="Buscar segmento..."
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
                title="Filtrar Segmentos"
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
                  <v-col cols="12">
                    <v-checkbox
                      v-model="filter.requiere_revision"
                      :true-value="true"
                      :false-value="null"
                      label="Solo segmentos que requieren revisión"
                      hide-details
                      color="warning"
                    ></v-checkbox>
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
                :items="SEGMENTOENLACES"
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
                      <v-progress-circular indeterminate color="primary"></v-progress-circular>
                    </v-col>
                    <v-col cols="auto">
                      <span class="body-1 primary--text">Cargando segmentos...</span>
                    </v-col>
                  </v-row>
                </template>

                <!-- COLUMNAS -->
                <template v-slot:item.cc_a="{ item }">
                  <v-chip small color="blue-grey lighten-5" text-color="blue-grey darken-2">
                    <v-icon left small color="blue-grey">mdi-door</v-icon>
                    {{ item.cc_a || 'N/A' }}
                  </v-chip>
                </template>

                <template v-slot:item.odf_a_formatted="{ item }">
                  <v-chip small color="blue lighten-5" text-color="blue darken-2">
                    <v-icon left small color="blue">mdi-sitemap</v-icon>
                    {{ item.odf_a_formatted || 'N/A' }}
                  </v-chip>
                </template>

                <template v-slot:item.cc_b="{ item }">
                  <v-chip small color="blue-grey lighten-5" text-color="blue-grey darken-2">
                    <v-icon left small color="blue-grey">mdi-door</v-icon>
                    {{ item.cc_b || 'N/A' }}
                  </v-chip>
                </template>

                <template v-slot:item.odf_b_formatted="{ item }">
                  <v-chip small color="orange lighten-5" text-color="orange darken-2">
                    <v-icon left small color="orange">mdi-sitemap</v-icon>
                    {{ item.odf_b_formatted || 'N/A' }}
                  </v-chip>
                </template>

                <template v-slot:item.puerto_1_odf_a="{ item }">
                  <v-chip small color="blue lighten-5" text-color="blue darken-2">
                    <v-icon left small color="blue">mdi-ethernet</v-icon>
                    {{ item.puerto_1_odf_a || 'Sin puerto 1' }}
                  </v-chip>
                </template>

                <template v-slot:item.puerto_2_odf_a="{ item }">
                  <v-chip
                    v-if="item.puerto_2_odf_a"
                    small
                    color="green lighten-5"
                    text-color="green darken-2"
                  >
                    <v-icon left small color="green">mdi-ethernet</v-icon>
                    {{ item.puerto_2_odf_a }}
                  </v-chip>
                  <span v-else class="grey--text">No aplica</span>
                </template>

                <template v-slot:item.enlace="{ item }">
                  <v-chip small color="purple lighten-5" text-color="purple darken-2">
                    <v-icon left small color="purple">mdi-connection</v-icon>
                    {{ item.enlace || 'Sin enlace' }}
                  </v-chip>
                </template>

                <!-- Campo ODF B -->
                <template v-slot:item.odf_b="{ item }">
                  <v-chip small color="orange lighten-5" text-color="orange darken-2">
                    <v-icon left small color="orange">mdi-cable-data</v-icon>
                    {{ item.odf_b || 'Sin ODF B' }}
                  </v-chip>
                </template>

                <template v-slot:item.fecha_modificacion="{ item }">
                  <div class="d-flex flex-column">
                    <span class="body-2">{{ item.fecha_modificacion | formatDate }}</span>
                    <span class="caption grey--text">{{ item.fecha_modificacion | formatTime }}</span>
                  </div>
                </template>

                <template v-slot:item.estado="{ item }">
                  <div class="d-flex flex-column align-start">
                    <v-chip
                      :color="item.estado === 1 ? 'success' : 'error'"
                      dark
                      small
                      :outlined="item.estado !== 1"
                    >
                      <v-icon left small>{{ item.estado === 1 ? 'mdi-check-circle' : 'mdi-close-circle' }}</v-icon>
                      {{ item.estado === 1 ? 'Habilitado' : 'Deshabilitado' }}
                    </v-chip>
                    <v-chip
                      v-if="item.requiere_revision"
                      x-small
                      color="warning"
                      text-color="black"
                      class="mt-1"
                    >
                      <v-icon left x-small>mdi-alert</v-icon>
                      Requiere revisión
                    </v-chip>
                    <div
                      v-if="item.requiere_revision && item.motivo_revision"
                      class="caption warning--text text--darken-3 mt-1"
                    >
                      {{ item.motivo_revision }}
                    </div>
                  </div>
                </template>

                <!-- Botones de acción -->
                <template v-slot:item.action="{ item }">
                  <div v-if="!isSupervisor()" class="d-inline-flex action-column">
                    <v-tooltip top>
                      <template v-slot:activator="{ on }">
                        <v-btn
                          depressed
                          icon
                          color="teal"
                          @click="showTopology(item)"
                          v-on="on"
                          class="mr-2"
                          :disabled="!item.enlace_id"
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
                          @click="showSegmentoForm(item)"
                          v-on="on"
                          class="mr-2"
                        >
                          <v-icon size="20">mdi-pencil</v-icon>
                        </v-btn>
                      </template>
                      <span>Editar segmento</span>
                    </v-tooltip>

                    <v-tooltip top>
                      <template v-slot:activator="{ on }">
                        <v-btn
                          depressed
                          icon
                          :color="item.estado === 1 ? 'error' : 'success'"
                          @click="toggleEstado(item)"
                          v-on="on"
                          :disabled="item.requiere_revision && item.estado !== 1"
                        >
                          <v-icon size="20">
                            {{ item.estado === 1 ? 'mdi-cancel' : 'mdi-check-circle' }}
                          </v-icon>
                        </v-btn>
                      </template>
                      <span>{{ item.estado === 1 ? 'Deshabilitar' : 'Habilitar' }}</span>
                    </v-tooltip>
                  </div>
                  <div v-else class="d-inline-flex action-column">
                    <v-tooltip top>
                      <template v-slot:activator="{ on }">
                        <v-btn
                          depressed
                          icon
                          color="teal"
                          @click="showTopology(item)"
                          v-on="on"
                          :disabled="!item.enlace_id"
                        >
                          <v-icon size="20">mdi-graph-outline</v-icon>
                        </v-btn>
                      </template>
                      <span>Ver topologia del enlace</span>
                    </v-tooltip>
                  </div>
                </template>

                <!-- Mensaje cuando no hay datos -->
                <template v-slot:no-data>
                  <div class="text-center py-8">
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-sitemap</v-icon>
                    <h3 class="title grey--text text--darken-2">No se encontraron segmentos</h3>
                    <p class="body-1 grey--text">No hay segmentos de enlace que coincidan con los criterios de búsqueda</p>
                    <v-btn
                      color="primary"
                      @click="showSegmentoForm(null)"
                      class="mt-2"
                      :disabled="isSupervisor()"
                    >
                      <v-icon left>mdi-plus</v-icon>
                      Crear primer segmento
                    </v-btn>
                  </div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Formulario -->
      <segmento-enlace-form
        v-if="visibleForm"
        :value="editItem"
        :edited-id="editItem ? editItem.id : null"
        :is-new-record="!editItem"
        :visible="visibleForm"
        @input="editItem = $event"
        @save="updateDataTable"
        @cancel="visibleForm = false"
        ref="segmentoForm"
      ></segmento-enlace-form>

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
const STATUS_ENABLED_OCUPED = 2

export default {
  name: 'SegmentoEnlace',
  components: {
    FilterMenu,
    SegmentoEnlaceForm: () => import('./SegmentoEnlaceForm'),
    EnlaceTopologyDialog: () => import('@/components/EnlaceTopologyDialog')
  },

  mounted () {
    this.loadData()
  },

  data: () => ({
    STATUS_ENABLED,
    STATUS_DISABLED,
    STATUS_ENABLED_OCUPED,
    loadingItems: false,
    totalItems: 0,
    tableId: 0,

    headers: [
      { text: 'CC A', value: 'cc_a', sortable: true, width: '10%' },
      { text: 'ODF A', value: 'odf_a_formatted', sortable: true, width: '15%' },
      { text: 'CC B', value: 'cc_b', sortable: true, width: '10%' },
      { text: 'ODF B', value: 'odf_b_formatted', sortable: true, width: '15%' },
      { text: 'Enlace', value: 'enlace', sortable: false, width: '15%' },
      { text: 'Fecha Modificación', value: 'fecha_modificacion', sortable: true, width: '15%' },
      { text: 'Estado', value: 'estado', sortable: true, width: '10%' },
      { text: 'Acciones', value: 'action', sortable: false, align: 'center', width: '10%' }
    ],

    footer: {
      itemsPerPageOptions: [10, 20, 30, 40, 50, 100, 200],
      showFirstLastPage: true,
      showCurrentPage: true
    },

    filter: {
      search: null,
      puerto_1_odf_a: null,
      puerto_2_odf_a: null,
      odf_b_id: null,
      enlace: null,
      estado: null,
      requiere_revision: null
    },
    currentFilter: {
      search: null,
      puerto_1_odf_a: null,
      puerto_2_odf_a: null,
      odf_b_id: null,
      enlace: null,
      estado: null,
      requiere_revision: null
    },

    estados: [
      { name: 'Habilitado', value: STATUS_ENABLED },
      { name: 'Deshabilitado', value: STATUS_DISABLED },
      { name: 'Habilitado-ocupado', value: STATUS_ENABLED_OCUPED }
    ],

    visibleForm: false,
    editItem: null,
    visibleTopologyDialog: false,
    topologyEnlace: null
  }),

  computed: {
    ...mapGetters(['SEGMENTOENLACES', 'CURRENT_SEGMENTOENLACE']),
    pagination: {
      get () { return this.$store.getters.SEGMENTOENLACES_PAG },
      set (value) { this.$store.commit('SET_SEGMENTOENLACES_PAG', value) }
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
    loadData () {
      this.loadingItems = true
      this.$store.dispatch('LOAD_SEGMENTOENLACES', this.filter).then(result => {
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
    rollbackFilter () {
      for (let key in this.currentFilter) {
        this.filter[key] = this.currentFilter[key]
      }
    },

    async showSegmentoForm (item) {
      // Verificar permisos antes de abrir el formulario
      if (!this.checkPermission('edit')) {
        return
      }

      try {
        if (item && item.id) {
          this.loadingItems = true
          await this.$store.dispatch('LOAD_SEGMENTOENLACE', item.id)
          this.editItem = { ...this.CURRENT_SEGMENTOENLACE }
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

    showTopology (item) {
      if (!item || !item.enlace_id) return

      this.topologyEnlace = {
        id: item.enlace_id,
        codigo_enlace: item.enlace || `Enlace ${item.enlace_id}`
      }
      this.visibleTopologyDialog = true
    },

    closeTopology () {
      this.visibleTopologyDialog = false
    },

    async toggleEstado (item) {
      // Verificar permisos antes de cambiar estado
      if (!this.checkPermission('disable')) {
        return
      }

      const accion = item.estado === 1 ? 'deshabilitar' : 'habilitar'

      if (item.requiere_revision && item.estado !== 1) {
        this.$toast && this.$toast.warning(item.motivo_revision || 'Este segmento requiere revisión. Debe editarlo o eliminarlo.')
        return
      }

      this.$confirm(`¿Está seguro que desea ${accion} el segmento de enlace?`).then(async result => {
        if (result) {
          this.loadingItems = true
          try {
            if (item.estado === 1) {
              await this.$store.dispatch('DISABLE_SEGMENTOENLACE', item.id)
            } else {
              await this.$store.dispatch('ENABLE_SEGMENTOENLACE', item.id)
            }
            this.refreshDataTable()
          } catch (error) {
            console.error('Error al cambiar estado del segmento:', error)
            this.$toast && this.$toast.error('No se pudo cambiar el estado del segmento')
          } finally {
            this.loadingItems = false
          }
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
