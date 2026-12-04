<template>
  <div id="pageCable">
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
                      <v-icon dark size="32">mdi-transit-connection-variant</v-icon>
                    </v-avatar>
                    <div>
                      <h1 class="headline font-weight-bold primary--text mb-2">
                        Gestión de Cables
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Administre y consulte todos los cables de la infraestructura
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="showCableForm(null)"
                    class="mb-2"
                    elevation="2"
                    :disabled="isSupervisor()"
                  >
                    <v-icon left>mdi-plus</v-icon>
                    Nuevo Cable
                  </v-btn>
                  <div class="caption grey--text">
                    Total: {{ totalItems || 0 }} cables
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
                Lista de Cables
              </v-toolbar-title>
              <v-spacer></v-spacer>

              <!-- Buscador -->
              <v-col cols="12" sm="4" class="pr-4">
                <v-text-field
                  v-model="filter.search"
                  label="Buscar cable..."
                  prepend-inner-icon="mdi-magnify"
                  hide-details
                  clearable
                  single-line
                  outlined
                  dense
                  background-color="white"
                  @keyup.enter="commitFilter"
                ></v-text-field>
              </v-col>

              <!-- Menú de filtros -->
              <filter-menu
                title="Filtrar Cables"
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
                    @click="reloadData"
                    v-on="on"
                    class="ml-2"
                    color="primary"
                    :loading="loadingItems"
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
                :items="tableCables"
                :options.sync="paginationOptions"
                :server-items-length="totalItems"
                :loading="loadingItems"
                :footer-props="footer"
                :key="tableId"
                multi-sort
                class="elevation-1"
                @update:options="onPaginationUpdate"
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
                      <span class="body-1 primary--text">Cargando cables...</span>
                    </v-col>
                  </v-row>
                </template>

                <!-- Columnas -->
                <template v-slot:item.codigo="{ item }">
                  <v-chip small color="blue lighten-5" text-color="blue darken-2">
                    <v-icon left small color="blue">mdi-tag</v-icon>
                    {{ item.codigo || 'Sin código' }}
                  </v-chip>
                </template>

                <template v-slot:item.tipo="{ item }">
                  <v-chip small color="purple lighten-5" text-color="purple darken-2">
                    <v-icon left small color="purple">mdi-cable-data</v-icon>
                    {{ item.tipo || 'Sin tipo' }}
                  </v-chip>
                </template>

                <template v-slot:item.cant_hilos="{ item }">
                  <v-chip small color="orange lighten-5" text-color="orange darken-2">
                    <v-icon left small color="orange">mdi-counter</v-icon>
                    {{ item.cant_hilos || 0 }} hilos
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
                  <div v-if="!loadingItems" class="d-inline-flex action-column">
                    <!-- Botón VER (ojito) - SIEMPRE DISPONIBLE PARA TODOS -->
                    <v-tooltip top>
                      <template v-slot:activator="{ on }">
                        <v-btn
                          depressed
                          icon
                          color="info"
                          @click="viewCable(item)"
                          v-on="on"
                          class="mr-1"
                        >
                          <v-icon size="20">mdi-eye</v-icon>
                        </v-btn>
                      </template>
                      <span>Ver información detallada</span>
                    </v-tooltip>

                    <!-- Botones de edición/estado SOLO para no supervisores -->
                    <div v-if="!isSupervisor()">
                      <!-- Botón EDITAR -->
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="primary"
                            @click="showCableForm(item)"
                            v-on="on"
                            class="mr-1"
                          >
                            <v-icon size="20">mdi-pencil</v-icon>
                          </v-btn>
                        </template>
                        <span>Editar cable</span>
                      </v-tooltip>

                      <!-- Botón HABILITAR/DESHABILITAR -->
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="error"
                            @click="deleteCable(item)"
                            v-on="on"
                            class="mr-1"
                          >
                            <v-icon size="20">mdi-delete</v-icon>
                          </v-btn>
                        </template>
                        <span>Eliminar cable</span>
                      </v-tooltip>

                      <v-tooltip top v-if="item.estado">
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="error"
                            @click="disableCable(item)"
                            v-on="on"
                            class="mr-1"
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
                            @click="enableCable(item)"
                            v-on="on"
                            class="mr-1"
                          >
                            <v-icon size="20">mdi-check-circle</v-icon>
                          </v-btn>
                        </template>
                        <span>Habilitar</span>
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
                  <div class="text-center py-8" v-if="!loadingItems">
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-transit-connection-variant</v-icon>
                    <h3 class="title grey--text text--darken-2">No se encontraron cables</h3>
                    <p class="body-1 grey--text">No hay cables que coincidan con los criterios de búsqueda</p>
                    <v-btn
                      color="primary"
                      @click="showCableForm(null)"
                      class="mt-2"
                      :disabled="isSupervisor()"
                    >
                      <v-icon left>mdi-plus</v-icon>
                      Crear primer cable
                    </v-btn>
                  </div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>

          <!-- Diálogo para ver información del cable -->
          <v-dialog v-model="visibleViewDialog" max-width="700px">
            <v-card class="form-card">
              <v-card-title class="title primary white--text">
                <v-icon left color="white">mdi-cable-data</v-icon>
                Información Detallada del Cable
              </v-card-title>

              <v-card-text class="pt-4 form-content">
                <v-container v-if="selectedCable">
                  <!-- Información Básica -->
                  <v-row class="section-border primary-light mb-4">
                    <v-col cols="12" class="pb-0">
                      <h3 class="section-title primary--text">
                        <v-icon small color="primary" class="mr-2">mdi-information</v-icon>
                        Información Básica
                      </h3>
                    </v-col>
                    <v-col cols="12" md="6" class="pt-0">
                      <v-list-item class="px-0">
                        <v-list-item-icon>
                          <v-icon color="primary">mdi-tag</v-icon>
                        </v-list-item-icon>
                        <v-list-item-content>
                          <v-list-item-title class="font-weight-bold">Código</v-list-item-title>
                          <v-list-item-subtitle class="body-1">{{ selectedCable.codigo || 'N/A' }}</v-list-item-subtitle>
                        </v-list-item-content>
                      </v-list-item>
                    </v-col>
                    <v-col cols="12" md="6" class="pt-0">
                      <v-list-item class="px-0">
                        <v-list-item-icon>
                          <v-icon color="primary">mdi-form-select</v-icon>
                        </v-list-item-icon>
                        <v-list-item-content>
                          <v-list-item-title class="font-weight-bold">Tipo</v-list-item-title>
                          <v-list-item-subtitle class="body-1">{{ selectedCable.tipo || 'N/A' }}</v-list-item-subtitle>
                        </v-list-item-content>
                      </v-list-item>
                    </v-col>
                  </v-row>

                  <!-- Estado y Totales -->
                  <v-row class="section-border success-light mb-4">
                    <v-col cols="12" class="pb-0">
                      <h3 class="section-title success--text">
                        <v-icon small color="success" class="mr-2">mdi-chart-box</v-icon>
                        Estado y Capacidad
                      </h3>
                    </v-col>
                    <v-col cols="12" md="6" class="pt-0">
                      <v-list-item class="px-0">
                        <v-list-item-icon>
                          <v-icon color="primary">mdi-counter</v-icon>
                        </v-list-item-icon>
                        <v-list-item-content>
                          <v-list-item-title class="font-weight-bold">Total de Hilos</v-list-item-title>
                          <v-list-item-subtitle class="text-h6 primary--text">{{ selectedCable.cant_hilos || 0 }}</v-list-item-subtitle>
                        </v-list-item-content>
                      </v-list-item>
                    </v-col>
                    <v-col cols="12" md="6" class="pt-0">
                      <v-list-item class="px-0">
                        <v-list-item-icon>
                          <v-icon :color="selectedCable.estado ? 'success' : 'error'">
                            {{ selectedCable.estado ? 'mdi-check-circle' : 'mdi-close-circle' }}
                          </v-icon>
                        </v-list-item-icon>
                        <v-list-item-content>
                          <v-list-item-title class="font-weight-bold">Estado</v-list-item-title>
                          <v-list-item-subtitle
                            :class="selectedCable.estado ? 'success--text' : 'error--text'"
                            class="text-h6 font-weight-bold"
                          >
                            {{ selectedCable.estado ? 'HABILITADO' : 'DESHABILITADO' }}
                          </v-list-item-subtitle>
                        </v-list-item-content>
                      </v-list-item>
                    </v-col>
                  </v-row>

                  <!-- Hilos Ocupados -->
                  <v-row class="section-border error-light mb-4">
                    <v-col cols="12" class="pb-0">
                      <h3 class="section-title error--text">
                        <v-icon small color="error" class="mr-2">mdi-close-circle</v-icon>
                        Hilos Ocupados
                      </h3>
                    </v-col>
                    <v-col cols="12" class="pt-0">
                      <v-row align="center">
                        <v-col cols="12" sm="4">
                          <div class="text-h4 error--text text--darken-2 text-center">
                            {{ hilosOcupadosSet.size }}
                          </div>
                          <div class="text-caption grey--text text-center">Cantidad</div>
                        </v-col>
                        <v-col cols="12" sm="8">
                          <div class="body-2">
                            <strong>Rango ocupado:</strong>
                            <span v-if="hilosOcupadosSet.size > 0" class="ml-2">
                              {{ getHilosOcupadosRango() }}
                            </span>
                            <span v-else class="grey--text ml-2">No hay hilos ocupados</span>
                          </div>
                          <div class="text-caption grey--text mt-1" v-if="hilosOcupadosSet.size > 0">
                            Hilos específicos: {{ getHilosOcupadosLista() }}
                          </div>
                        </v-col>
                      </v-row>
                    </v-col>
                  </v-row>

                  <!-- Hilos Disponibles -->
                  <v-row class="section-border success-light mb-4">
                    <v-col cols="12" class="pb-0">
                      <h3 class="section-title success--text">
                        <v-icon small color="success" class="mr-2">mdi-check-circle</v-icon>
                        Hilos Disponibles
                      </h3>
                    </v-col>
                    <v-col cols="12" class="pt-0">
                      <v-row align="center">
                        <v-col cols="12" sm="4">
                          <div class="text-h4 success--text text--darken-2 text-center">
                            {{ hilosDisponiblesSet.size }}
                          </div>
                          <div class="text-caption grey--text text-center">Cantidad</div>
                        </v-col>
                        <v-col cols="12" sm="8">
                          <div class="body-2">
                            <strong>Rango disponible:</strong>
                            <span v-if="hilosDisponiblesSet.size > 0" class="ml-2">
                              {{ getHilosDisponiblesRango() }}
                            </span>
                            <span v-else class="grey--text ml-2">No hay hilos disponibles</span>
                          </div>
                          <div class="text-caption grey--text mt-1" v-if="hilosDisponiblesSet.size > 0">
                            Hilos específicos: {{ getHilosDisponiblesLista() }}
                          </div>
                        </v-col>
                      </v-row>
                    </v-col>
                  </v-row>

                  <!-- Resumen Visual -->
                  <v-row class="section-border info-light">
                    <v-col cols="12" class="pb-0">
                      <h3 class="section-title info--text">
                        <v-icon small color="info" class="mr-2">mdi-chart-bar</v-icon>
                        Resumen de Estado
                      </h3>
                    </v-col>
                    <v-col cols="12" class="pt-0">
                      <v-row>
                        <v-col cols="12" sm="6">
                          <div class="d-flex align-center mb-2">
                            <v-icon small color="error" class="mr-2">mdi-circle</v-icon>
                            <span class="text-caption">Ocupados: {{ hilosOcupadosSet.size }}</span>
                          </div>
                          <v-progress-linear
                            :value="getPorcentajeOcupados()"
                            color="error"
                            height="12"
                            rounded
                          ></v-progress-linear>
                        </v-col>
                        <v-col cols="12" sm="6">
                          <div class="d-flex align-center mb-2">
                            <v-icon small color="success" class="mr-2">mdi-circle</v-icon>
                            <span class="text-caption">Disponibles: {{ hilosDisponiblesSet.size }}</span>
                          </div>
                          <v-progress-linear
                            :value="getPorcentajeDisponibles()"
                            color="success"
                            height="12"
                            rounded
                          ></v-progress-linear>
                        </v-col>
                      </v-row>
                      <div class="text-center mt-3">
                        <span class="text-body-2 font-weight-medium">
                          Uso total: {{ getPorcentajeOcupados() }}% ocupado • {{ getPorcentajeDisponibles() }}% disponible
                        </span>
                      </div>
                    </v-col>
                  </v-row>
                </v-container>
              </v-card-text>

              <v-card-actions class="pa-4 actions">
                <v-spacer></v-spacer>
                <v-btn
                  color="grey"
                  text
                  @click="visibleViewDialog = false"
                  class="mr-2"
                >
                  <v-icon left>mdi-close</v-icon>
                  Cerrar
                </v-btn>
              </v-card-actions>
            </v-card>
          </v-dialog>

          <!-- Formulario -->
          <cable-form
            v-if="visibleForm"
            :value="editItem"
            :edited-id="editItem ? editItem.id : null"
            :is-new-record="!editItem"
            :visible="visibleForm"
            @input="editItem = $event"
            @save="updateDataTable"
            @cancel="visibleForm = false"
          ></cable-form>

        </v-col>
      </v-row>
    </v-container>
  </div>
</template>

<script>
import _ from 'lodash'
import { mapGetters, mapActions } from 'vuex'
import FilterMenu from '../../components/FilterMenu'
import ConexionCableOdfService from '@/services/ConexionCableOdfService'
import PermissionsMixin from '@/mixins/permissions'

const STATUS_DISABLED = 0
const STATUS_ENABLED = 1

export default {
  name: 'Cable',
  mixins: [PermissionsMixin],
  components: {
    FilterMenu,
    CableForm: () => import(/* webpackPrefetch: true */ './CableForm')
  },
  mounted () {
    this.loadData()
  },

  data: () => ({
    STATUS_ENABLED,
    STATUS_DISABLED,

    loadingItems: false,
    tableId: 0,

    headers: [
      { text: 'Código de Cable', value: 'codigo', sortable: true, width: '20%' },
      { text: 'Tipo', value: 'tipo', sortable: true, width: '20%' },
      { text: 'Cant. Hilos', value: 'cant_hilos', sortable: true, width: '20%' },
      { text: 'Estado', value: 'estado', sortable: true, width: '15%' },
      { text: 'Acciones', value: 'action', sortable: false, align: 'center', width: '25%' }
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
    editItem: null,

    // Propiedades para el diálogo de ver
    visibleViewDialog: false,
    selectedCable: null,
    conexionesCable: [],
    hilosOcupadosSet: new Set(),
    hilosDisponiblesSet: new Set(),

    // Variables internas para control de paginación
    localPagination: {
      page: 1,
      itemsPerPage: 10,
      sortBy: ['codigo'],
      sortDesc: [false]
    }
  }),

  computed: {
    ...mapGetters('cable', ['CABLES', 'CURRENT_CABLE', 'TOTAL_ITEMS']),

    tableCables () {
      return this.CABLES || []
    },

    totalItems () {
      return this.TOTAL_ITEMS || 0
    },

    paginationOptions: {
      get () {
        return {
          page: this.localPagination.page,
          itemsPerPage: this.localPagination.itemsPerPage,
          sortBy: this.localPagination.sortBy,
          sortDesc: this.localPagination.sortDesc
        }
      },
      set (value) {
        this.onPaginationUpdate(value)
      }
    },

    searchTerm () {
      return this.filter.search
    }
  },

  methods: {
    ...mapActions('cable', [
      'LOAD_CABLES',
      'LOAD_CABLE',
      'DISABLE_CABLE',
      'ENABLE_CABLE',
      'DELETE_CABLE',
      'CREATE_CABLE',
      'UPDATE_CABLE'
    ]),

    async loadData () {
      this.loadingItems = true

      try {
        await this.LOAD_CABLES({
          search: this.filter.search,
          estado: this.filter.estado,
          ...this.localPagination
        })
      } catch (error) {
        console.error('❌ Error al cargar cables:', error)
      } finally {
        this.loadingItems = false
      }
    },

    reloadData () {
      this.localPagination.page = 1
      this.loadData()
    },

    debouncedLoadData: _.debounce(function () {
      this.localPagination.page = 1
      this.loadData()
    }, 800),

    updateDataTable ({ insert, data }) {
      this.visibleForm = false

      if (insert) {
        this.reloadData()
      } else {
        this.reloadData()
      }
    },

    refreshDataTable () {
      this.tableId++
    },

    commitFilter () {
      this.currentFilter = { ...this.filter }
      this.localPagination.page = 1
      this.loadData()
    },

    rollbackFilter () {
      this.filter = { ...this.currentFilter }
    },

    onPaginationUpdate (options) {
      const { page, itemsPerPage, sortBy, sortDesc } = options

      if (page !== this.localPagination.page ||
          itemsPerPage !== this.localPagination.itemsPerPage ||
          JSON.stringify(sortBy) !== JSON.stringify(this.localPagination.sortBy) ||
          JSON.stringify(sortDesc) !== JSON.stringify(this.localPagination.sortDesc)) {
        this.localPagination = {
          page: page || 1,
          itemsPerPage: itemsPerPage || 10,
          sortBy: sortBy || ['codigo'],
          sortDesc: sortDesc || [false]
        }

        this.loadData()
      }
    },

    async showCableForm (item) {
      if (!this.checkPermission('edit')) {
        return
      }

      if (item && item.id) {
        try {
          this.loadingItems = true
          await this.LOAD_CABLE(item.id)
          this.editItem = { ...this.CURRENT_CABLE }
        } catch (error) {
          console.error('Error al cargar cable:', error)
          this.editItem = { ...item }
        } finally {
          this.loadingItems = false
        }
      } else {
        this.editItem = null
      }
      this.visibleForm = true
    },

    // El resto de los métodos (viewCable, cargarConexionesCable, etc.) se mantienen igual
    async viewCable (item) {
      this.selectedCable = { ...item }

      try {
        await this.LOAD_CABLE(item.id)
        if (this.CURRENT_CABLE && this.CURRENT_CABLE.id) {
          this.selectedCable = { ...this.CURRENT_CABLE }
        }
        await this.cargarConexionesCable(item.id)
        this.calcularHilosOcupadosYDisponibles()
        this.visibleViewDialog = true
      } catch (error) {
        console.error('Error al cargar conexiones del cable:', error)
        this.visibleViewDialog = true
      }
    },

    async cargarConexionesCable (cableId) {
      try {
        const response = await ConexionCableOdfService.get({
          page: 1,
          itemsPerPage: 10000,
          sortBy: 'id'
        })
        let todasLasConexiones = []

        if (response?.data?.items) {
          todasLasConexiones = response.data.items
        } else if (response?.data?.data) {
          todasLasConexiones = response.data.data
        } else if (response?.data?.results) {
          todasLasConexiones = response.data.results
        } else if (Array.isArray(response?.data)) {
          todasLasConexiones = response.data
        }

        this.conexionesCable = todasLasConexiones.filter(
          conexion => Number(conexion.cable_id) === Number(cableId)
        )
      } catch (error) {
        console.error('Error al cargar conexiones:', error)
        this.conexionesCable = []
      }
    },

    calcularHilosOcupadosYDisponibles () {
      this.hilosOcupadosSet = new Set()
      this.hilosDisponiblesSet = new Set()

      if (!this.selectedCable) return

      const totalHilos = this.selectedCable.cant_hilos || 0

      this.conexionesCable.forEach(conexion => {
        const inicio = Number(conexion.num_hilo_inicio)
        const cantidad = Number(conexion.cant_hilos)

        if (inicio && cantidad) {
          const fin = inicio + cantidad - 1
          for (let hilo = inicio; hilo <= fin; hilo++) {
            this.hilosOcupadosSet.add(hilo)
          }
        }
      })

      for (let hilo = 1; hilo <= totalHilos; hilo++) {
        if (!this.hilosOcupadosSet.has(hilo)) {
          this.hilosDisponiblesSet.add(hilo)
        }
      }
    },

    getHilosOcupadosRango () {
      if (this.hilosOcupadosSet.size === 0) return 'N/A'

      const hilosOcupadosArray = Array.from(this.hilosOcupadosSet).sort((a, b) => a - b)
      return this.calcularRangos(hilosOcupadosArray)
    },

    getHilosDisponiblesRango () {
      if (this.hilosDisponiblesSet.size === 0) return 'N/A'

      const hilosDisponiblesArray = Array.from(this.hilosDisponiblesSet).sort((a, b) => a - b)
      return this.calcularRangos(hilosDisponiblesArray)
    },

    getHilosOcupadosLista () {
      if (this.hilosOcupadosSet.size === 0) return 'Ninguno'

      const hilosOcupadosArray = Array.from(this.hilosOcupadosSet).sort((a, b) => a - b)
      return this.formatearListaHilos(hilosOcupadosArray)
    },

    getHilosDisponiblesLista () {
      if (this.hilosDisponiblesSet.size === 0) return 'Ninguno'

      const hilosDisponiblesArray = Array.from(this.hilosDisponiblesSet).sort((a, b) => a - b)
      return this.formatearListaHilos(hilosDisponiblesArray)
    },

    calcularRangos (hilosArray) {
      if (hilosArray.length === 0) return ''

      const rangos = []
      let inicio = hilosArray[0]
      let fin = hilosArray[0]

      for (let i = 1; i < hilosArray.length; i++) {
        if (hilosArray[i] === fin + 1) {
          fin = hilosArray[i]
        } else {
          rangos.push(inicio === fin ? `${inicio}` : `${inicio}-${fin}`)
          inicio = hilosArray[i]
          fin = hilosArray[i]
        }
      }

      rangos.push(inicio === fin ? `${inicio}` : `${inicio}-${fin}`)
      return rangos.join(', ')
    },

    formatearListaHilos (hilosArray) {
      if (hilosArray.length <= 10) {
        return hilosArray.join(', ')
      } else {
        const primeros = hilosArray.slice(0, 10)
        return primeros.join(', ') + `, ... (${hilosArray.length} total)`
      }
    },

    getPorcentajeOcupados () {
      if (!this.selectedCable || !this.selectedCable.cant_hilos || this.selectedCable.cant_hilos === 0) {
        return 0
      }
      return Math.round((this.hilosOcupadosSet.size / this.selectedCable.cant_hilos) * 100)
    },

    getPorcentajeDisponibles () {
      if (!this.selectedCable || !this.selectedCable.cant_hilos || this.selectedCable.cant_hilos === 0) {
        return 0
      }
      return Math.round((this.hilosDisponiblesSet.size / this.selectedCable.cant_hilos) * 100)
    },

    enableCable (item) {
      if (!this.checkPermission('disable')) {
        return
      }

      this.$confirm('¿Está seguro que desea habilitar el cable?').then(result => {
        if (result) {
          this.loadingItems = true
          this.ENABLE_CABLE(item).finally(() => {
            this.loadingItems = false
            this.reloadData()
          })
        }
      })
    },

    disableCable (item) {
      if (!this.checkPermission('disable')) {
        return
      }

      this.$confirm('¿Está seguro que desea deshabilitar el cable?').then(result => {
        if (result) {
          this.loadingItems = true
          this.DISABLE_CABLE(item).finally(() => {
            this.loadingItems = false
            this.reloadData()
          })
        }
      })
    },

    deleteCable (item) {
      if (!this.checkPermission('delete')) {
        return
      }

      const message = `¿Está seguro que desea eliminar físicamente el cable "${item.codigo}"?\n\nEsta acción también eliminará todas las conexiones cable-ODF asociadas y no se puede deshacer.`
      this.$confirm(message).then(async result => {
        if (result) {
          this.loadingItems = true
          try {
            const response = await this.DELETE_CABLE(item)
            if (!response?.error) {
              this.reloadData()
            }
          } finally {
            this.loadingItems = false
          }
        }
      })
    }
  },

  watch: {
    searchTerm () {
      this.debouncedLoadData()
    },

    'filter.estado' () {
      this.debouncedLoadData()
    }
  }
}
</script>

<style scoped>
/* Los estilos se mantienen igual */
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
  gap: 4px;
}

.form-card {
  border-radius: 8px;
}

.title {
  font-weight: 600;
  font-size: 1.25rem;
  padding: 16px 24px;
}

.form-content {
  max-height: 70vh;
  overflow-y: auto;
  padding: 0;
}

.section-border {
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 20px;
  margin-bottom: 0;
}

.primary-light {
  background-color: #f5f9ff;
  border-left: 4px solid #2196F3;
}

.success-light {
  background-color: #f0f9f0;
  border-left: 4px solid #4CAF50;
}

.error-light {
  background-color: #ffebee;
  border-left: 4px solid #f44336;
}

.info-light {
  background-color: #f0f9ff;
  border-left: 4px solid #2196F3;
}

.section-title {
  font-weight: 600;
  margin-bottom: 16px;
  font-size: 1.1rem;
}

.actions {
  background-color: #f5f5f5;
  border-radius: 0 0 8px 8px;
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

/* Mejoras de scroll */
.form-content::-webkit-scrollbar {
  width: 6px;
}

.form-content::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.form-content::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.form-content::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>
