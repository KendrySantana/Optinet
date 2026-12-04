<template>
  <div id="pageActivo">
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
                      <v-icon dark size="32">mdi-playlist-check</v-icon>
                    </v-avatar>
                    <div>
                      <h1 class="headline font-weight-bold primary--text mb-2">
                        Gestión de Activos
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Administre y consulte todos los activos de la infraestructura
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="showActivoForm(null)"
                    class="mb-2"
                    elevation="2"
                    :disabled="isSupervisor()"
                  >
                    <v-icon left>mdi-plus</v-icon>
                    Nuevo Activo
                  </v-btn>
                  <div class="caption grey--text">
                    Total: {{ totalItems }} activos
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
                Lista de Activos
              </v-toolbar-title>
              <v-spacer></v-spacer>

              <!-- Buscador -->
              <v-col cols="12" sm="4" class="pr-4">
                <v-text-field
                  v-model="filter.search"
                  label="Buscar activo..."
                  prepend-inner-icon="mdi-magnify"
                  hide-details
                  clearable
                  single-line
                  outlined
                  dense
                  background-color="white"
                />
              </v-col>

              <!-- Menú de filtros -->
              <filter-menu
                title="Filtrar Activos"
                :current-filter="currentFilter"
                @canceled="rollbackFilter"
                @filtered="commitFilter"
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
                :items="ACTIVOS"
                :options.sync="pagination"
                :server-items-length="totalItems"
                :loading="loadingItems"
                :footer-props="footerProps"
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
                      <span class="body-1 primary--text">Cargando activos...</span>
                    </v-col>
                  </v-row>
                </template>

                <!-- Columnas -->
                <template v-slot:item.codigo="{ item }">
                  <v-chip small color="indigo lighten-5" text-color="indigo darken-3">
                    <v-icon left small color="indigo">mdi-barcode</v-icon>
                    {{ item.codigo || 'N/A' }}
                  </v-chip>
                </template>

                <template v-slot:item.tipo="{ item }">
                  <v-chip small color="blue lighten-5" text-color="blue darken-2">
                    <v-icon left small color="blue">mdi-cube</v-icon>
                    {{ item.tipo || 'Sin tipo' }}
                  </v-chip>
                </template>

                <template v-slot:item.descripcion="{ item }">
                  <div class="d-flex align-center">
                    <v-avatar size="36" color="green lighten-5" class="mr-3">
                      <v-icon small color="green darken-2">mdi-information</v-icon>
                    </v-avatar>
                    <div>
                      <div class="body-2 font-weight-medium">{{ item.descripcion || 'Sin descripción' }}</div>
                      <div class="caption grey--text">ID: {{ item.id }}</div>
                    </div>
                  </div>
                </template>

                <template v-slot:item.cuarto="{ item }">
                  <v-chip small color="purple lighten-5" text-color="purple darken-2">
                    <v-icon left small color="purple">mdi-door</v-icon>
                    {{ item.cuarto || 'Sin cuarto' }}
                  </v-chip>
                </template>

                <template v-slot:item.marca="{ item }">
                  <v-chip small color="orange lighten-5" text-color="orange darken-2">
                    <v-icon left small color="orange">mdi-factory</v-icon>
                    {{ item.marca_nombre || item.marca || 'Sin marca' }}
                  </v-chip>
                </template>

                <template v-slot:item.modelo="{ item }">
                  <v-chip small color="cyan lighten-5" text-color="cyan darken-2">
                    <v-icon left small color="cyan">mdi-tag</v-icon>
                    {{ item.modelo_nombre || item.modelo || 'Sin modelo' }}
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

                <!-- Botones de acción - ACTUALIZADO: igual que Cuarto.vue -->
                <template v-slot:item.action="{ item }">
                  <div class="d-inline-flex action-column">
                    <!-- Botones para usuarios no supervisores -->
                    <div v-if="!isSupervisor()">
                      <!-- Botón Ver -->
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="info"
                            @click="verActivo(item)"
                            v-on="on"
                            class="mr-2"
                            small
                          >
                            <v-icon size="20">mdi-eye</v-icon>
                          </v-btn>
                        </template>
                        <span>Ver detalles del activo</span>
                      </v-tooltip>

                      <!-- Botón Editar -->
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="primary"
                            @click="showActivoForm(item)"
                            v-on="on"
                            class="mr-2"
                            small
                          >
                            <v-icon size="20">mdi-pencil</v-icon>
                          </v-btn>
                        </template>
                        <span>Editar activo</span>
                      </v-tooltip>

                      <!-- Botón Habilitar/Deshabilitar -->
                      <v-tooltip top v-if="item.estado">
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="error"
                            @click="disableActivo(item)"
                            v-on="on"
                            small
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
                            @click="enableActivo(item)"
                            v-on="on"
                            small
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
                            @click="deleteActivo(item)"
                            v-on="on"
                            small
                          >
                            <v-icon size="20">mdi-delete</v-icon>
                          </v-btn>
                        </template>
                        <span>Eliminar físicamente</span>
                      </v-tooltip>
                    </div>

                    <!-- Indicador de solo lectura para supervisores -->
                    <div v-else class="d-inline-flex action-column">
                      <!-- Botón Ver para supervisores -->
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="info"
                            @click="verActivo(item)"
                            v-on="on"
                            class="mr-2"
                            small
                          >
                            <v-icon size="20">mdi-eye</v-icon>
                          </v-btn>
                        </template>
                        <span>Ver detalles del activo</span>
                      </v-tooltip>

                      <v-chip small color="grey" text-color="white" class="ml-2">
                        <v-icon left small>mdi-eye</v-icon>
                        Solo lectura
                      </v-chip>
                    </div>
                  </div>
                </template>

                <!-- Mensaje cuando no hay datos -->
                <template v-slot:no-data>
                  <div class="text-center py-8">
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-playlist-check</v-icon>
                    <h3 class="title grey--text text--darken-2">No se encontraron activos</h3>
                    <p class="body-1 grey--text">No hay activos que coincidan con los criterios de búsqueda</p>
                    <v-btn
                      color="primary"
                      @click="showActivoForm(null)"
                      class="mt-2"
                      :disabled="isSupervisor()"
                    >
                      <v-icon left>mdi-plus</v-icon>
                      Crear primer activo
                    </v-btn>
                  </div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Diálogo para ver activo -->
      <v-dialog v-model="dialogVerActivo" max-width="800px">
        <v-card>
          <v-card-title class="primary white--text">
            <v-icon left color="white">mdi-eye</v-icon>
            Detalles del Activo
          </v-card-title>
          <v-card-text class="pt-4">
            <v-row v-if="activoSeleccionado">
              <v-col cols="12" md="6">
                <v-list>
                  <v-list-item>
                    <v-list-item-icon>
                      <v-icon>mdi-barcode</v-icon>
                    </v-list-item-icon>
                    <v-list-item-content>
                      <v-list-item-title><strong>Código:</strong></v-list-item-title>
                      <v-list-item-subtitle>{{ activoSeleccionado.codigo }}</v-list-item-subtitle>
                    </v-list-item-content>
                  </v-list-item>

                  <v-list-item>
                    <v-list-item-icon>
                      <v-icon>mdi-text</v-icon>
                    </v-list-item-icon>
                    <v-list-item-content>
                      <v-list-item-title><strong>Descripción:</strong></v-list-item-title>
                      <v-list-item-subtitle>{{ activoSeleccionado.descripcion }}</v-list-item-subtitle>
                    </v-list-item-content>
                  </v-list-item>

                  <v-list-item>
                    <v-list-item-icon>
                      <v-icon>mdi-cube</v-icon>
                    </v-list-item-icon>
                    <v-list-item-content>
                      <v-list-item-title><strong>Tipo:</strong></v-list-item-title>
                      <v-list-item-subtitle>{{ activoSeleccionado.tipo }}</v-list-item-subtitle>
                    </v-list-item-content>
                  </v-list-item>

                  <v-list-item>
                    <v-list-item-icon>
                      <v-icon>mdi-door</v-icon>
                    </v-list-item-icon>
                    <v-list-item-content>
                      <v-list-item-title><strong>Cuarto:</strong></v-list-item-title>
                      <v-list-item-subtitle>{{ activoSeleccionado.cuarto }}</v-list-item-subtitle>
                    </v-list-item-content>
                  </v-list-item>
                </v-list>
              </v-col>

              <v-col cols="12" md="6">
                <v-list>
                  <v-list-item>
                    <v-list-item-icon>
                      <v-icon>mdi-factory</v-icon>
                    </v-list-item-icon>
                    <v-list-item-content>
                      <v-list-item-title><strong>Marca:</strong></v-list-item-title>
                      <v-list-item-subtitle>{{ activoSeleccionado.marca }}</v-list-item-subtitle>
                    </v-list-item-content>
                  </v-list-item>

                  <v-list-item>
                    <v-list-item-icon>
                      <v-icon>mdi-tag</v-icon>
                    </v-list-item-icon>
                    <v-list-item-content>
                      <v-list-item-title><strong>Modelo:</strong></v-list-item-title>
                      <v-list-item-subtitle>{{ activoSeleccionado.modelo }}</v-list-item-subtitle>
                    </v-list-item-content>
                  </v-list-item>

                  <v-list-item>
                    <v-list-item-icon>
                      <v-icon>mdi-toggle-switch</v-icon>
                    </v-list-item-icon>
                    <v-list-item-content>
                      <v-list-item-title><strong>Estado:</strong></v-list-item-title>
                      <v-list-item-subtitle>
                        <v-chip :color="activoSeleccionado.estado ? 'success' : 'error'" small dark>
                          {{ activoSeleccionado.estado ? 'Habilitado' : 'Deshabilitado' }}
                        </v-chip>
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </v-list-item>
                </v-list>
              </v-col>

              <!-- Sección de Puertos FO -->
              <v-col cols="12">
                <v-divider class="my-4"></v-divider>
                <h3 class="subtitle-1 font-weight-medium mb-3">
                  <v-icon left color="primary">mdi-connection</v-icon>
                  Puertos de Fibra Óptica
                </h3>
                <v-data-table
                  :headers="puertosHeaders"
                  :items="puertosActivo"
                  :loading="cargandoPuertos"
                  hide-default-footer
                  class="elevation-1"
                >
                  <template v-slot:loading>
                    <v-row justify="center" align="center" class="py-4">
                      <v-col cols="auto">
                        <v-progress-circular indeterminate color="primary"></v-progress-circular>
                      </v-col>
                    </v-row>
                  </template>

                  <template v-slot:item.estado="{ item }">
                    <v-chip :color="getColorEstadoPuerto(item.estado)" small dark>
                      {{ getTextoEstadoPuerto(item.estado) }}
                    </v-chip>
                  </template>

                  <template v-slot:no-data>
                    <div class="text-center py-4">
                      <v-icon size="48" color="grey lighten-2" class="mb-2">mdi-connection</v-icon>
                      <p class="body-1 grey--text">No hay puertos de fibra óptica asociados</p>
                    </div>
                  </template>
                </v-data-table>
              </v-col>
            </v-row>
          </v-card-text>
          <v-card-actions>
            <v-spacer></v-spacer>
            <v-btn color="primary" text @click="dialogVerActivo = false">Cerrar</v-btn>
          </v-card-actions>
        </v-card>
      </v-dialog>

      <!-- Formulario -->
      <activo-form
        v-if="visibleForm"
        :value="editItem"
        :edited-id="editItem && editItem.id ? editItem.id : null"
        :is-new-record="!editItem"
        :visible="visibleForm"
        @input="editItem = $event"
        @save="updateDataTable"
        @cancel="visibleForm = false"
      />
    </v-container>
  </div>
</template>

<script>
import _ from 'lodash'
import { mapGetters } from 'vuex'
import FilterMenu from '../../components/FilterMenu'
import PermissionsMixin from '@/mixins/permissions'
import puertoFoService from '@/services/PuertoFoService'

const STATUS_DISABLED = 0
const STATUS_ENABLED = 1

export default {
  name: 'Activo',
  mixins: [PermissionsMixin],
  components: {
    FilterMenu,
    ActivoForm: () => import('./ActivoForm')
  },
  mounted () {
    this.loadData()
  },
  data: () => ({
    STATUS_ENABLED,
    STATUS_DISABLED,
    loadingItems: false,
    cargandoPuertos: false,
    totalItems: 0,
    tableId: 0,
    dialogVerActivo: false,
    activoSeleccionado: null,
    puertosActivo: [],

    // Headers de la tabla activos
    headers: [
      { text: 'Código', value: 'codigo', sortable: true, width: '10%' },
      { text: 'Tipo', value: 'tipo', sortable: true, width: '15%' },
      { text: 'Descripción', value: 'descripcion', sortable: true, width: '25%' },
      { text: 'Cuarto', value: 'cuarto', sortable: true, width: '12%' },
      { text: 'Marca', value: 'marca', sortable: true, width: '10%' },
      { text: 'Modelo', value: 'modelo', sortable: true, width: '10%' },
      { text: 'Estado', value: 'estado', sortable: true, width: '10%' },
      { text: 'Acciones', value: 'action', sortable: false, align: 'center', width: '18%' }
    ],

    // Headers para tabla de puertos FO
    puertosHeaders: [
      { text: 'Número', value: 'num_puerto', sortable: true },
      { text: 'Estado', value: 'estado', sortable: true },
      { text: 'Activo', value: 'activo_descripcion', sortable: true }
    ],

    // Footer props
    footerProps: {
      itemsPerPageOptions: [10, 20, 30, 40, 50, 100, 200],
      showFirstLastPage: true,
      showCurrentPage: true,
      disableItemsPerPage: false,
      disablePagination: false,
      pageText: 'Página {0} de {1}'
    },

    filter: {
      search: null,
      estado: null
    },
    // Estados para filtro
    estadosFiltro: [
      { text: 'Todos', value: null },
      { text: 'Habilitado', value: STATUS_ENABLED },
      { text: 'Deshabilitado', value: STATUS_DISABLED }
    ],
    currentFilter: {
      tipo: null,
      descripcion: null,
      cuarto: null,
      marca: null,
      modelo: null,
      estado: null
    },

    estados: [
      { name: 'Habilitado', value: STATUS_ENABLED },
      { name: 'Deshabilitado', value: STATUS_DISABLED }
    ],

    visibleForm: false,
    editItem: null
  }),

  computed: {
    ...mapGetters(['ACTIVOS', 'CURRENT_ACTIVO', 'ACTIVOS_PAG']),
    // Solo una definición de searchTerm para evitar el error de duplicado
    searchTerm () {
      return this.filter.search
    },
    // Mapear la paginación desde el store
    pagination: {
      get () {
        return this.ACTIVOS_PAG
      },
      set (value) {
        this.$store.commit('SET_ACTIVOS_PAG', value)
      }
    }
  },

  methods: {
    deleteActivo (item) {
      if (!this.checkPermission('delete')) {
        return
      }

      const message = `¿Está seguro que desea eliminar físicamente el activo "${item.codigo}"?\n\nEsta acción no se puede deshacer.`
      this.$confirm(message).then(async result => {
        if (!result) return
        this.loadingItems = true
        try {
          const response = await this.$store.dispatch('DELETE_ACTIVO', item)
          if (!response?.error) {
            this.loadData()
          }
        } finally {
          this.loadingItems = false
        }
      })
    },
    async loadData () {
      this.loadingItems = true
      try {
        const result = await this.$store.dispatch('LOAD_ACTIVOS', {
          search: this.filter.search,
          estado: this.filter.estado
        })
        this.totalItems = result
      } catch (error) {
        console.error('Error al cargar activos:', error)
        this.totalItems = 0
        if (window.app.$toast && window.app.$toast.error) {
          window.app.$toast.error('Error al cargar activos')
        }
      } finally {
        this.loadingItems = false
      }
    },

    debouncedLoadData: _.debounce(function () {
      this.loadData()
    }, 500),

    updateDataTable () {
      this.visibleForm = false
      this.loadData()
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

    // Método para ver activo
    async verActivo (item) {
      this.activoSeleccionado = item
      this.dialogVerActivo = true
      this.cargarPuertosActivo(item.id)
    },

    // Cargar puertos FO del activo
    async cargarPuertosActivo (activoId) {
      this.cargandoPuertos = true
      this.puertosActivo = []

      try {
        // Usar el nuevo endpoint específico
        const { data } = await puertoFoService.getByActivo(activoId, {
          itemsPerPage: 1000
        })

        // La nueva estructura esperada es { puertos: [...], ... }
        if (data && data.puertos && Array.isArray(data.puertos)) {
          this.puertosActivo = data.puertos
        } else if (Array.isArray(data)) {
          // Si el endpoint devuelve array directo
          this.puertosActivo = data
        } else {
          this.puertosActivo = []
        }
      } catch (error) {
        console.error('❌ Error al cargar puertos FO:', error)
        this.puertosActivo = []

        // Si falla el endpoint específico, intentar con el método general
        try {
          const { data } = await puertoFoService.get({
            activo_id: activoId,
            itemsPerPage: 1000
          })

          // Extraer puertos de cualquier estructura
          let puertos = []
          if (Array.isArray(data)) puertos = data
          else if (Array.isArray(data?.items)) puertos = data.items
          else if (Array.isArray(data?.results)) puertos = data.results
          else if (Array.isArray(data?.data)) puertos = data.data

          // Filtrar por activo_id
          puertos = puertos.filter(p => {
            const pid = p.activo_id || (p.activo && p.activo.id)
            return pid === activoId
          })

          this.puertosActivo = puertos
        } catch (fallbackError) {
          console.error('❌ Método alternativo también falló:', fallbackError)
        }
      } finally {
        this.cargandoPuertos = false
      }
    },

    // Métodos auxiliares para estados de puertos
    getColorEstadoPuerto (estado) {
      const estados = {
        0: 'error', // Deshabilitado
        1: 'success', // Habilitado libre
        2: 'warning' // Habilitado en uso
      }
      return estados[estado] || 'grey'
    },

    getTextoEstadoPuerto (estado) {
      const textos = {
        0: 'Deshabilitado',
        1: 'Libre',
        2: 'En uso'
      }
      return textos[estado] || 'Desconocido'
    },

    async showActivoForm (item) {
      // Verificar permisos antes de abrir el formulario
      if (!this.checkPermission('edit')) {
        return
      }

      if (item && item.id) {
        // edición - cargar datos completos desde API
        try {
          this.loadingItems = true
          // Esperar a que se cargue el activo completo
          const activoCargado = await this.$store.dispatch('LOAD_ACTIVO', item.id)

          // Usar el activo cargado desde el store
          this.editItem = { ...activoCargado }
          this.visibleForm = true
        } catch (error) {
          console.error('Error al cargar activo:', error)
          // Fallback: usar los datos del item de la lista
          this.editItem = { ...item }
          this.visibleForm = true
        } finally {
          this.loadingItems = false
        }
      } else {
        this.editItem = null
        this.visibleForm = true
      }
    },

    enableActivo (item) {
      // Verificar permisos antes de habilitar
      if (!this.checkPermission('disable')) {
        return
      }

      this.$confirm('¿Está seguro que desea habilitar el activo?').then(result => {
        if (result) {
          this.loadingItems = true
          this.$store.dispatch('ENABLE_ACTIVO', item.id).then(() => {
            this.loadingItems = false
          })
        }
      })
    },

    disableActivo (item) {
      // Verificar permisos antes de deshabilitar
      if (!this.checkPermission('disable')) {
        return
      }

      this.$confirm('¿Está seguro que desea deshabilitar el activo?').then(result => {
        if (result) {
          this.loadingItems = true
          this.$store.dispatch('DISABLE_ACTIVO', item.id).then(() => {
            this.loadingItems = false
          })
        }
      })
    }
  },

  watch: {
    // Watcher para la paginación
    pagination: {
      handler () {
        this.loadData()
      },
      deep: true
    },

    searchTerm () {
      this.debouncedLoadData()
    },

    'filter.estado' () {
      this.pagination.page = 1 // Resetear a primera página al cambiar estado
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

/* Estilo para la descripción del activo */
::v-deep .v-data-table tbody tr td:first-child {
  padding-left: 16px;
}

/* Asegurar que la columna de acciones tenga suficiente espacio */
::v-deep .v-data-table td:last-child {
  padding: 8px 16px !important;
}

/* Para pantallas pequeñas, mantener los botones en línea */
@media (max-width: 1264px) {
  ::v-deep .v-data-table td:last-child .d-flex {
    flex-wrap: nowrap !important;
  }

  ::v-deep .v-data-table td:last-child .v-btn {
    margin: 0 2px !important;
    min-width: 36px !important;
  }
}
</style>
