<template>
  <v-dialog v-model="visibleProxy" scrollable persistent max-width="1000px">
    <v-card class="form-card">
      <v-card-title class="title primary white--text">
        <v-icon left color="white">mdi-connection</v-icon>
        {{ title }}
        <v-spacer></v-spacer>
        <v-switch
          v-if="!isNewRecord"
          v-model="estado_field"
          :label="estado_field ? 'Habilitado' : 'Deshabilitado'"
          :disabled="loading"
          color="white"
          class="ma-0"
          hide-details
        />
      </v-card-title>

      <v-divider />

      <v-card-text class="form-content">
        <v-form ref="form" lazy-validation>
          <v-container fluid class="pa-4">
            <!-- SECCIÓN ENLACE -->
            <v-row class="section-border primary-light">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title primary--text">
                  <v-icon small color="primary" class="mr-2">mdi-link</v-icon>
                  Información del Enlace
                </h3>
              </v-col>
              <v-col cols="12" md="8" class="pt-0">
                <v-autocomplete
                  v-model="enlace_id"
                  :items="enlaces"
                  item-text="info"
                  item-value="id"
                  label="Enlace *"
                  outlined
                  dense
                  :loading="loadingEnlaces"
                  :rules="[v => !!v || 'El Enlace es obligatorio']"
                  required
                  prepend-inner-icon="mdi-connection"
                  color="primary"
                  clearable
                ></v-autocomplete>
              </v-col>
            </v-row>

            <!-- SECCIÓN CUARTOS DE COMUNICACIONES (10.1) -->
            <v-row class="section-border info-light mt-4">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title info--text">
                  <v-icon small color="info" class="mr-2">mdi-door</v-icon>
                  Cuartos de Comunicaciones
                </h3>
              </v-col>

              <!-- Cuarto Comunicaciones ODF A (10.1) -->
              <v-col cols="12" md="6" class="pt-0">
                <v-autocomplete
                  v-model="cuarto_a_id"
                  :items="cuartos"
                  item-text="codigo"
                  item-value="id"
                  label="Cuarto Comunicaciones ODF A *"
                  outlined
                  dense
                  :loading="loadingCuartos"
                  :rules="[v => !!v || 'El Cuarto A es obligatorio']"
                  required
                  prepend-inner-icon="mdi-map-marker"
                  color="primary"
                  @change="onCuartoAChange"
                  clearable
                  auto-select-first
                  :filter="filtrarCuarto"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.codigo }}</v-list-item-title>
                      <v-list-item-subtitle v-if="item.piso">
                        Piso: {{ item.piso }}
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                </v-autocomplete>
              </v-col>

              <!-- Cuarto Comunicaciones ODF B (solo lectura - 10.1 y 10.4) -->
              <v-col cols="12" md="6" class="pt-0">
                <v-text-field
                  :value="cuarto_b_nombre"
                  label="Cuarto Comunicaciones ODF B"
                  outlined
                  dense
                  readonly
                  disabled
                  prepend-inner-icon="mdi-map-marker"
                  color="primary"
                  :placeholder="cuarto_b_nombre || 'Seleccione ODF B'"
                ></v-text-field>
              </v-col>
            </v-row>

            <!-- SECCIÓN ODFS -->
            <v-row class="section-border success-light mt-4">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title success--text">
                  <v-icon small color="success" class="mr-2">mdi-cable-data</v-icon>
                  Configuración de ODFs
                </h3>
              </v-col>

              <!-- ODF A (filtrado por cuarto) -->
              <v-col cols="12" md="6" class="pt-0">
                <v-autocomplete
                  v-model="odf_a_id"
                  :items="filteredOdfsA"
                  item-text="info"
                  item-value="id"
                  label="ODF A (Origen) *"
                  outlined
                  dense
                  :loading="loadingOdfsA"
                  :rules="[v => !!v || 'El ODF A es obligatorio']"
                  required
                  :disabled="!cuarto_a_id"
                  prepend-inner-icon="mdi-arrow-right"
                  color="primary"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.codigo_odf }} - {{ item.tipo }}</v-list-item-title>
                      <v-list-item-subtitle
                        :class="item.puertos_disponibles === 0 ? 'error--text' : 'success--text'"
                      >
                        {{ item.puertos_disponibles }} puertos disponibles de {{ item.cant_puertos }}
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                  <template v-slot:selection="{ item }">
                    <span>{{ item.codigo_odf }} - {{ item.tipo }} ({{ item.puertos_disponibles }}/{{ item.cant_puertos }} disp.)</span>
                  </template>
                </v-autocomplete>
              </v-col>

              <!-- ODF B (solo habilitado después de ODF ) -->
              <v-col cols="12" md="6" class="pt-0">
                <v-autocomplete
                  v-model="odf_b_id"
                  :items="filteredOdfsB"
                  item-text="info"
                  item-value="id"
                  item-disabled="disabled"
                  label="ODF B (Destino) *"
                  outlined
                  dense
                  :loading="loadingOdfsB"
                  :rules="[v => !!v || 'El ODF B es obligatorio']"
                  required
                  :disabled="!odf_a_id"
                  prepend-inner-icon="mdi-arrow-left"
                  color="primary"
                  @change="onOdfBChange"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.codigo_odf }} - {{ item.tipo }}</v-list-item-title>
                      <v-list-item-subtitle
                        :class="item.sin_puertos ? 'error--text' : 'success--text'"
                      >
                        <span v-if="item.sin_puertos">
                          Sin puertos disponibles
                        </span>
                        <span v-else>
                          {{ item.puertos_disponibles }} puertos disponibles de {{ item.cant_puertos }}
                        </span>
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                  <template v-slot:selection="{ item }">
                    <span>{{ item.codigo_odf }} - {{ item.tipo }} ({{ item.puertos_disponibles }}/{{ item.cant_puertos }} disp.)</span>
                  </template>
                </v-autocomplete>
              </v-col>

              <!-- CONEXIÓN DE CABLE -->
              <v-col cols="12" v-if="conexionesCable.length > 0" class="pt-0">
                <v-select
                  v-model="conexionSeleccionada"
                  :items="conexionesCable"
                  item-text="descripcion"
                  item-value="id"
                  label="Conexión de Cable *"
                  outlined
                  dense
                  :rules="[v => !!v || 'La conexión de cable es obligatoria']"
                  :disabled="!odf_a_id || !odf_b_id"
                  prepend-inner-icon="mdi-cable-data"
                  color="primary"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>Cable: {{ item.codigo_cable }}</v-list-item-title>
                      <v-list-item-subtitle>
                        Puertos: {{ item.num_pto_inicio_a }}-{{ item.num_pto_inicio_a + item.cant_hilos - 1 }} (A)
                        → {{ item.num_pto_inicio_b }}-{{ item.num_pto_inicio_b + item.cant_hilos - 1 }} (B)
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                  <template v-slot:selection="{ item }">
                    <span v-if="item">
                      Cable: {{ item.codigo_cable }} ({{ item.num_pto_inicio_a }}-{{ item.num_pto_inicio_a + item.cant_hilos - 1 }} → {{ item.num_pto_inicio_b }}-{{ item.num_pto_inicio_b + item.cant_hilos - 1 }})
                    </span>
                  </template>
                </v-select>
              </v-col>
            </v-row>

            <!-- SECCIÓN DE PUERTOS -->
            <v-row class="section-border warning-light mt-4">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title warning--text">
                  <v-icon small color="warning" class="mr-2">mdi-ethernet</v-icon>
                  Configuración de Puertos
                </h3>
              </v-col>

              <!-- COLUMNA IZQUIERDA: PUERTOS ODF A -->
              <v-col cols="12" md="6">
                <v-row>
                  <v-col cols="12" class="pb-0">
                    <h4 class="subtitle-1 primary--text mb-2">
                      <v-icon small color="primary" class="mr-1">mdi-arrow-right</v-icon>
                      Puertos ODF A
                    </h4>
                  </v-col>

                  <!-- Puerto 1 ODF A -->
                  <v-col cols="12">
                    <v-select
                      v-model="puerto_odf_a_1_id"
                      :items="puertosDisponiblesPara1"
                      item-text="info"
                      item-value="id"
                      label="Puerto A 1 *"
                      outlined
                      dense
                      :loading="loadingPuertosA"
                      :disabled="!odf_a_id"
                      :rules="[v => !!v || 'El Puerto A 1 es obligatorio']"
                      required
                      prepend-inner-icon="mdi-ethernet-cable"
                      color="primary"
                      @change="onPuertoAChange"
                    >
                      <template v-slot:item="{ item }">
                        <v-list-item-content>
                          <v-list-item-title>{{ item.info }}</v-list-item-title>
                          <v-list-item-subtitle
                            :class="item.estado === 1 ? 'success--text' : 'error--text'"
                          >
                            {{ item.estado === 1 ? 'Disponible' : 'Ocupado' }}
                          </v-list-item-subtitle>
                        </v-list-item-content>
                      </template>
                      <template v-slot:no-data>
                        <v-list-item>
                          <v-list-item-content>
                            <v-list-item-title class="text-caption">
                              No hay puertos disponibles para este ODF
                            </v-list-item-title>
                          </v-list-item-content>
                        </v-list-item>
                      </template>
                    </v-select>
                  </v-col>

                  <!-- Puerto 2 ODF A -->
                  <v-col cols="12">
                    <v-select
                      v-model="puerto_odf_a_2_id"
                      :items="puertosDisponiblesPara2"
                      item-text="info"
                      item-value="id"
                      label="Puerto A 2"
                      outlined
                      dense
                      :loading="loadingPuertosA"
                      :disabled="!odf_a_id || !usarDosPuertos"
                      :required="usarDosPuertos"
                      prepend-inner-icon="mdi-ethernet-cable"
                      color="primary"
                      @change="onPuertoAChange"
                    >
                      <template v-slot:item="{ item }">
                        <v-list-item-content>
                          <v-list-item-title>{{ item.info }}</v-list-item-title>
                          <v-list-item-subtitle
                            :class="item.estado === 1 ? 'success--text' : 'error--text'"
                          >
                            {{ item.estado === 1 ? 'Disponible' : 'Ocupado' }}
                          </v-list-item-subtitle>
                        </v-list-item-content>
                      </template>
                    </v-select>
                  </v-col>
                </v-row>
              </v-col>

              <!-- COLUMNA DERECHA: PUERTOS ODF B (SOLO LECTURA - 10.5) -->
              <v-col cols="12" md="6">
                <v-row>
                  <v-col cols="12" class="pb-0">
                    <h4 class="subtitle-1 orange--text mb-2">
                      <v-icon small color="orange" class="mr-1">mdi-arrow-left</v-icon>
                      Puertos ODF B (Calculados - Solo lectura)
                    </h4>
                  </v-col>

                  <!-- Puerto 1 ODF B (solo lectura) -->
                  <v-col cols="12">
                    <v-text-field
                      :value="puerto_odf_b_1_calculado ? `Puerto ${puerto_odf_b_1_calculado}` : ''"
                      label="Puerto B 1 (Calculado)"
                      outlined
                      dense
                      readonly
                      :error="puerto_odf_b_1_calculado === 'No hay puertos disponibles'"
                      disabled
                      prepend-inner-icon="mdi-ethernet-cable"
                      color="orange"
                      placeholder="Se calculará automáticamente"
                    >
                      <template v-slot:append>
                        <v-icon v-if="puerto_odf_b_1_calculado" color="green">mdi-check-circle</v-icon>
                        <v-icon v-else color="grey">mdi-help-circle</v-icon>
                      </template>
                    </v-text-field>
                  </v-col>

                  <!-- Puerto 2 ODF B (solo lectura) -->
                  <v-col cols="12">
                    <v-text-field
                      :value="puerto_odf_b_2_calculado ? `Puerto ${puerto_odf_b_2_calculado}` : ''"
                      label="Puerto B 2 (Calculado)"
                      outlined
                      dense
                      readonly
                      :error="puerto_odf_b_2_calculado === 'No hay puertos disponibles'"
                      disabled
                      prepend-inner-icon="mdi-ethernet-cable"
                      color="orange"
                      placeholder="Se calculará automáticamente"
                    >
                      <template v-slot:append>
                        <v-icon v-if="puerto_odf_b_2_calculado" color="green">mdi-check-circle</v-icon>
                        <v-icon v-else color="grey">mdi-help-circle</v-icon>
                      </template>
                    </v-text-field>
                  </v-col>
                </v-row>
              </v-col>

              <!-- CHECKBOX "USAR DOS PUERTOS" (por defecto marcado - 10.7) -->
              <v-col cols="12" class="pt-2">
                <v-checkbox
                  v-model="usarDosPuertos"
                  label="Usar dos puertos"
                  :disabled="loading || !odf_a_id || !tieneSuficientesPuertos"
                  color="primary"
                  hide-details
                  class="mt-0 ml-2"
                  @change="onUsarDosPuertosChange"
                ></v-checkbox>
              </v-col>

              <!-- INFO PUERTOS -->
              <v-col cols="12" v-if="odf_a_id" class="pt-0">
                <v-alert
                  v-if="!tienePuertosDisponiblesA"
                  type="warning"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  El ODF A seleccionado no tiene puertos disponibles
                </v-alert>
                <v-alert
                  v-else-if="usarDosPuertos && !tieneSuficientesPuertos"
                  type="warning"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  Se necesitan al menos 2 puertos disponibles para usar dos puertos
                </v-alert>
                <v-alert
                  v-else-if="tienePuertosDisponiblesA"
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-information</v-icon>
                  {{ puertosDisponiblesCount }} puerto(s) disponible(s) en ODF A
                </v-alert>
              </v-col>
            </v-row>
          </v-container>
        </v-form>
      </v-card-text>

      <v-divider />

      <v-card-actions class="pa-4 actions">
        <v-spacer />
        <v-btn
          color="grey"
          text
          @click="cancelForm"
          :disabled="loading"
          class="mr-2"
        >
          <v-icon left>mdi-close</v-icon>
          Cancelar
        </v-btn>
        <v-btn
          color="primary"
          :loading="loading"
          @click="saveForm"
          depressed
        >
          <v-icon left>mdi-content-save</v-icon>
          {{ isNewRecord ? 'Crear' : 'Actualizar' }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script>
import SegmentoEnlaceService from '@/services/SegmentoEnlaceService'
import PuertosOdfService from '@/services/PuertosOdfService'
import EnlaceService from '@/services/EnlaceService'
import OdfService from '@/services/OdfService'
import ConexionCableOdfService from '@/services/ConexionCableOdfService'
import CuartoService from '@/services/CuartoService'

export default {
  props: {
    visible: Boolean,
    isNewRecord: Boolean,
    editedId: Number,
    value: Object
  },

  data () {
    return {
      loading: false,
      loadingPuertosA: false,
      loadingOdfsA: false,
      loadingOdfsB: false,
      loadingEnlaces: false,
      loadingConexiones: false,
      loadingCuartos: false,

      puertosA: [],
      odfsA: [],
      odfsB: [],
      enlaces: [],
      cuartos: [],
      cuartosMap: {},
      puertosB: [],
      puertosDisponiblesB: 0,

      // Campos del formulario
      cuarto_a_id: null,
      cuarto_b_nombre: '',
      odf_a_id: null,
      puerto_odf_a_1_id: null,
      puerto_odf_a_2_id: null,
      odf_b_id: null,
      enlace_id: null,
      estado_field: true,
      visibleProxy: false,

      // Configuración
      usarDosPuertos: true,

      // Cache de datos
      loadingEditData: false,
      bloqueandoWatchers: false,
      puertosOcupados: [],
      informacionPuertosOcupados: {},
      odfsOriginales: [],
      odfsPorCuarto: {},

      // Conexiones de cable
      conexionesCable: [],
      conexionSeleccionada: null,
      informacionConexion: null,
      odfsConConexion: [],

      // Campos calculados para ODF B (solo lectura)
      puerto_odf_b_1_calculado: '',
      puerto_odf_b_2_calculado: '',
      puertosOdfBCalculados: {
        puerto1: null,
        puerto2: null
      }
    }
  },

  computed: {
    title () {
      return this.isNewRecord ? 'Nuevo Segmento de Enlace' : 'Editar Segmento de Enlace'
    },

    filteredOdfsA () {
      if (!this.cuarto_a_id) return []

      if (this.odfsPorCuarto[this.cuarto_a_id]) {
        return this.odfsPorCuarto[this.cuarto_a_id].filter(odf =>
          odf.estado === '1' && odf.puertos_disponibles > 0
        )
      }

      return []
    },

    filteredOdfsB () {
      if (!this.odf_a_id) return []

      return this.odfsB
        // SOLO ODFs con conexión al ODF A
        .filter(odf =>
          this.odfsConConexion.some(
            c => c.odf_conectado_id === odf.id
          ) &&
          odf.id !== this.odf_a_id &&
          odf.estado === '1'
        )
        // Marcar disponibilidad REAL (no filtrar)
        .map(odf => {
          const sinPuertos = odf.puertos_disponibles === 0

          return {
            ...odf,
            disabled: sinPuertos,
            sin_puertos: sinPuertos
          }
        })
    },

    tienePuertosDisponiblesA () {
      if (!this.odf_a_id) return true
      const odf = this.odfsA.find(o => o.id === this.odf_a_id)
      if (!odf) return true
      return odf.puertos_disponibles > 0
    },

    tieneSuficientesPuertos () {
      if (!this.odf_a_id) return false
      const odf = this.odfsA.find(o => o.id === this.odf_a_id)
      if (!odf) return false
      return odf.puertos_disponibles >= (this.usarDosPuertos ? 2 : 1)
    },

    puertosDisponiblesCount () {
      if (!this.odf_a_id) return 0
      const odf = this.odfsA.find(o => o.id === this.odf_a_id)
      return odf ? odf.puertos_disponibles : 0
    },

    puertosDisponiblesPara1 () {
      return this.puertosA.filter(
        (puerto) =>
          (puerto.esta_disponible || puerto.es_actual) &&
          puerto.id !== this.puerto_odf_a_2_id
      )
    },

    puertosDisponiblesPara2 () {
      return this.puertosA.filter(
        (puerto) =>
          (puerto.esta_disponible || puerto.es_actual) &&
          puerto.id !== this.puerto_odf_a_1_id
      )
    }
  },

  watch: {
    visible: {
      async handler (val) {
        this.visibleProxy = val
        if (val) {
          // Resetear el formulario
          this.resetForm()

          // Cargar datos estáticos
          await this.loadSelectData()

          // Si es edición, cargar datos del segmento
          if (!this.isNewRecord && this.editedId) {
            // Pequeño delay para asegurar que los datos estáticos estén cargados
            setTimeout(async () => {
              await this.loadEditData()
            }, 300)
          }
        }
      },
      immediate: true
    },

    cuarto_a_id (newId) {
      if (newId) {
        this.onCuartoAChange()
      }
    },

    async odf_a_id (newId) {
      if (!newId || this.bloqueandoWatchers) return

      // Resetear puertos cuando cambia el ODF A
      this.puerto_odf_a_1_id = null
      this.puerto_odf_a_2_id = null
      this.puertosOdfBCalculados = { puerto1: null, puerto2: null }
      this.puerto_odf_b_1_calculado = ''
      this.puerto_odf_b_2_calculado = ''

      await Promise.all([
        this.loadPuertosByOdf('A', newId),
        this.cargarConexionesPorOdfA()
      ])

      if (this.odf_b_id) {
        const tieneConexion = this.odfsConConexion.some(
          conexion => conexion.odf_conectado_id === this.odf_b_id
        )
        if (!tieneConexion) {
          this.odf_b_id = null
          this.cuarto_b_nombre = ''
        }
      }
    },

    async odf_b_id (newId) {
      if (this.bloqueandoWatchers) return

      if (!newId) {
        this.cuarto_b_nombre = ''
        this.puertosB = []
        this.puertosDisponiblesB = 0
        return
      }

      await this.loadPuertosByOdfB(newId)

      const puertosNecesarios = this.usarDosPuertos ? 2 : 1

      if (this.puertosDisponiblesB < puertosNecesarios) {
        this.$toast.error(
          `El ODF B seleccionado no tiene suficientes puertos disponibles (${this.puertosDisponiblesB}/${puertosNecesarios})`
        )
        this.odf_b_id = null
        return
      }

      // Si es válido, continuar flujo normal
      const odfB = this.odfsB.find(o => o.id === newId)
      if (odfB?.cuarto?.codigo) {
        this.cuarto_b_nombre = odfB.cuarto.codigo
      }

      if (this.odf_a_id) {
        await this.cargarConexionesCable()
      }
    },

    usarDosPuertos (newVal) {
      if (!newVal) {
        this.puerto_odf_a_2_id = null
        this.puertosOdfBCalculados.puerto2 = null
        this.puerto_odf_b_2_calculado = ''
      }
      this.calcularPuertosOdfB()
    },

    puerto_odf_a_1_id (newVal) {
      if (newVal && this.puerto_odf_a_2_id === newVal) {
        this.puerto_odf_a_2_id = null
      }
      this.calcularPuertosOdfB()
    },

    puerto_odf_a_2_id (newVal) {
      if (newVal && this.puerto_odf_a_1_id === newVal) {
        this.puerto_odf_a_1_id = null
      }
      this.calcularPuertosOdfB()
    },

    async conexionSeleccionada (newVal) {
      if (newVal) {
        await this.cargarInformacionConexion()
        // RECARGAR los puertos ODF A para esta conexión específica
        if (this.odf_a_id) {
          await this.loadPuertosByOdf('A', this.odf_a_id)
        }
        this.calcularPuertosOdfB()
      } else {
        this.informacionConexion = null
        this.puertosOdfBCalculados = { puerto1: null, puerto2: null }
        this.puerto_odf_b_1_calculado = ''
        this.puerto_odf_b_2_calculado = ''
        // Limpiar puertos cuando no hay conexión seleccionada
        this.puertosA = []
      }
    },

    puertosOdfBCalculados: {
      handler (newVal) {
        this.puerto_odf_b_1_calculado = newVal.puerto1 || ''
        this.puerto_odf_b_2_calculado = newVal.puerto2 || ''
      },
      deep: true
    }
  },

  methods: {
    filtrarCuarto (item, queryText, itemText) {
      const query = (queryText || '').toString().toLowerCase()
      const codigo = (itemText || '').toString().toLowerCase()
      const piso = (item && item.piso ? item.piso : '').toString().toLowerCase()
      const descripcion = (item && item.descripcion ? item.descripcion : '').toString().toLowerCase()
      return (
        codigo.includes(query) ||
        piso.includes(query) ||
        descripcion.includes(query)
      )
    },

    async loadSelectData () {
      // Cargar cuartos primero (10.1)
      await this.loadCuartos()

      // Luego cargar ODFs y Enlaces
      await Promise.all([
        this.loadOdfs(),
        this.loadEnlaces()
      ])
    },

    async loadCuartos () {
      this.loadingCuartos = true
      try {
        const response = await CuartoService.get({ itemsPerPage: 1000, estado: 1 })
        this.cuartos = response.data.items || []

        // Crear un mapa rápido de cuartos por ID para búsquedas rápidas
        this.cuartosMap = {}
        this.cuartos.forEach(cuarto => {
          this.cuartosMap[cuarto.id] = cuarto
        })
      } catch (error) {
        console.error('Error al cargar cuartos:', error)
        this.cuartos = []
        this.cuartosMap = {}
      } finally {
        this.loadingCuartos = false
      }
    },

    async loadOdfs () {
      this.loadingOdfsA = true
      this.loadingOdfsB = true
      try {
        const response = await OdfService.get({ itemsPerPage: 1000, estado: 1 })
        const odfsData = response.data.items || []

        // Procesar ODFs para incluir información del cuarto
        this.odfsOriginales = odfsData.map(odf => ({
          ...odf,
          cuarto: odf.cuarto || { id: odf.cuarto_id, codigo: odf.codigo_cuarto }
        }))

        // Inicializar cache de ODFs por cuarto
        this.odfsPorCuarto = {}
        this.odfsOriginales.forEach(odf => {
          if (!this.odfsPorCuarto[odf.cuarto_id]) {
            this.odfsPorCuarto[odf.cuarto_id] = []
          }
          this.odfsPorCuarto[odf.cuarto_id].push({
            ...odf,
            info: `${odf.codigo_odf} - ${odf.tipo}`,
            puertos_disponibles: odf.puertos_disponibles || 0
          })
        })

        // odfsB debe incluir la información del cuarto
        this.odfsB = this.odfsOriginales.map(odf => ({
          ...odf,
          info: `${odf.codigo_odf} - ${odf.tipo}`,
          puertos_disponibles: odf.puertos_disponibles || 0,
          cuarto: odf.cuarto || { id: odf.cuarto_id, codigo: odf.codigo_cuarto }
        }))
      } catch (error) {
        console.error('Error al cargar ODFs:', error)
        this.odfsA = []
        this.odfsB = []
      } finally {
        this.loadingOdfsA = false
        this.loadingOdfsB = false
      }
    },

    async loadEnlaces () {
      this.loadingEnlaces = true
      try {
        const response = await EnlaceService.get({ itemsPerPage: 1000, estado: 1 })
        const enlacesData = response.data.items || []
        this.enlaces = enlacesData.map(enlace => ({
          id: enlace.id,
          info: `Enlace ${enlace.codigo_enlace} - ${enlace.servicio || 'Sin servicio'}`
        }))
      } catch (error) {
        console.error('Error al cargar enlaces:', error)
        this.enlaces = []
      } finally {
        this.loadingEnlaces = false
      }
    },

    onCuartoAChange () {
      this.odf_a_id = null
      this.puertosA = []
      this.conexionesCable = []
      this.conexionSeleccionada = null
      this.odfsConConexion = []
      this.odf_b_id = null
      this.cuarto_b_nombre = ''

      if (this.cuarto_a_id && this.odfsPorCuarto[this.cuarto_a_id]) {
        this.odfsA = this.odfsPorCuarto[this.cuarto_a_id]
      } else {
        this.odfsA = []
      }
    },

    onPuertoAChange () {
      this.$nextTick(() => {
        this.calcularPuertosOdfB()
      })
    },

    onUsarDosPuertosChange () {
      if (!this.usarDosPuertos) {
        this.puerto_odf_a_2_id = null
        this.puertosOdfBCalculados.puerto2 = null
        this.puerto_odf_b_2_calculado = ''
      }
    },

    onOdfBChange () {
      if (this.odf_b_id) {
        const odfB = this.odfsB.find(o => o.id === this.odf_b_id)
        if (odfB) {
          if (odfB.cuarto) {
            this.cuarto_b_nombre = odfB.cuarto.codigo || 'Sin cuarto'
          } else if (odfB.cuarto_id) {
            const cuarto = this.cuartosMap[odfB.cuarto_id]
            if (cuarto) {
              this.cuarto_b_nombre = cuarto.codigo
            }
          }
        }
      }
    },

    async cargarConexionesPorOdfA () {
      if (!this.odf_a_id) {
        this.odfsConConexion = []
        return
      }

      this.loadingConexiones = true
      try {
        const response = await ConexionCableOdfService.porOdfA(this.odf_a_id)
        this.odfsConConexion = response.data || []

        if (this.odfsConConexion.length === 0) {
          this.$toast.info('El ODF A seleccionado no tiene conexiones de cable con otros ODFs')
        }
      } catch (error) {
        console.error('Error al cargar conexiones por ODF A:', error)
        this.odfsConConexion = []
        this.$toast.error('Error al cargar conexiones del ODF A')
      } finally {
        this.loadingConexiones = false
      }
    },

    async cargarConexionesCable () {
      if (!this.odf_a_id || !this.odf_b_id) {
        this.conexionesCable = []
        this.conexionSeleccionada = null
        return
      }

      this.loadingConexiones = true
      try {
        const response = await ConexionCableOdfService.getPorOdfs(this.odf_a_id, this.odf_b_id)

        this.conexionesCable = response.data || []

        if (this.conexionesCable.length === 0) {
          this.$toast.error('No existe una conexión de cable entre los ODFs seleccionados')
          this.conexionSeleccionada = null
          return
        }

        this.conexionesCable = this.conexionesCable.map(conexion => ({
          id: conexion.id,
          descripcion: `Cable: ${conexion.codigo_cable} - Puertos: ${conexion.num_pto_inicio_a}-${conexion.num_pto_inicio_a + conexion.cant_hilos - 1} (A) → ${conexion.num_pto_inicio_b}-${conexion.num_pto_inicio_b + conexion.cant_hilos - 1} (B)`,
          ...conexion
        }))

        if (this.conexionesCable.length === 1) {
          this.conexionSeleccionada = this.conexionesCable[0].id
        } else {
          this.conexionSeleccionada = null
        }
      } catch (error) {
        console.error('Error al cargar conexiones de cable:', error)
        this.conexionesCable = []
        this.conexionSeleccionada = null
        this.$toast.error('Error al cargar conexiones de cable')
      } finally {
        this.loadingConexiones = false
      }
    },

    async cargarInformacionConexion () {
      if (!this.conexionSeleccionada) {
        this.informacionConexion = null
        return
      }

      try {
        const response = await ConexionCableOdfService.getInfoCompleta(this.conexionSeleccionada)

        if (response.data) {
          this.informacionConexion = response.data

          if (response.data.odf_b_id && !this.cuarto_b_nombre) {
            const odfB = this.odfsB.find(o => o.id === response.data.odf_b_id)
            if (odfB && odfB.cuarto) {
              this.cuarto_b_nombre = odfB.cuarto.codigo || 'Sin cuarto'
            }
          }
        }
      } catch (error) {
        console.error('Error al cargar información de conexión:', error)
        this.informacionConexion = null
      }
    },

    calcularPuertosOdfB () {
      if (!this.conexionSeleccionada || !this.puerto_odf_a_1_id || !this.informacionConexion) {
        this.puertosOdfBCalculados = { puerto1: null, puerto2: null }
        this.puerto_odf_b_1_calculado = ''
        this.puerto_odf_b_2_calculado = ''
        return
      }

      const puertoA1 = this.puertosA.find(p => p.id === this.puerto_odf_a_1_id)
      if (!puertoA1) {
        this.puertosOdfBCalculados = { puerto1: null, puerto2: null }
        this.puerto_odf_b_1_calculado = ''
        this.puerto_odf_b_2_calculado = ''
        return
      }

      let numPtoInicioA, numPtoInicioB

      if (this.informacionConexion.odf_a_id === this.odf_a_id) {
        numPtoInicioA = this.informacionConexion.num_pto_inicio_a
        numPtoInicioB = this.informacionConexion.num_pto_inicio_b
      } else {
        numPtoInicioA = this.informacionConexion.num_pto_inicio_b
        numPtoInicioB = this.informacionConexion.num_pto_inicio_a
      }

      const puertoB1 = puertoA1.numero_puerto + (numPtoInicioB - numPtoInicioA)
      this.puertosOdfBCalculados.puerto1 = puertoB1
      this.puerto_odf_b_1_calculado = puertoB1

      if (this.usarDosPuertos && this.puerto_odf_a_2_id) {
        const puertoA2 = this.puertosA.find(p => p.id === this.puerto_odf_a_2_id)
        if (puertoA2) {
          const puertoB2 = puertoA2.numero_puerto + (numPtoInicioB - numPtoInicioA)
          this.puertosOdfBCalculados.puerto2 = puertoB2
          this.puerto_odf_b_2_calculado = puertoB2
        } else {
          this.puertosOdfBCalculados.puerto2 = null
          this.puerto_odf_b_2_calculado = ''
        }
      } else {
        this.puertosOdfBCalculados.puerto2 = null
        this.puerto_odf_b_2_calculado = ''
      }
    },

    async loadPuertosByOdf (tipo, odfId) {
      if (tipo === 'A') {
        this.loadingPuertosA = true
        try {
          // SOLO cargar puertos si tenemos al menos una conexión
          if (!this.odf_b_id && !this.conexionSeleccionada) {
            this.puertosA = []
            return
          }
          // Preparar parámetros para la consulta
          const params = {
            odf_a_id: odfId
          }
          // Solo agregar ODF B si está seleccionado
          if (this.odf_b_id) {
            params.odf_b_id = this.odf_b_id
          }
          // Solo agregar conexión específica si está seleccionada
          if (this.conexionSeleccionada) {
            params.conexion_id = this.conexionSeleccionada
          }
          // Si estamos editando, excluir este segmento de la validación
          if (!this.isNewRecord && this.editedId) {
            params.exclude_segmento_id = this.editedId
          }
          // Llamar al servicio
          const response = await SegmentoEnlaceService.puertosOdfADisponibles(params)
          const data = response.data
          // Verificar estructura de respuesta
          if (!data || !data.puertos_disponibles) {
            console.warn('⚠️ Estructura de respuesta inválida:', data)
            this.puertosA = []
            return
          }
          if (data.puertos_disponibles.length === 0) {
            this.$toast.warning(`No hay puertos disponibles en las conexiones de cable del ODF A "${data.odf_a_codigo}"`)
          }
          // Procesar los puertos disponibles
          const puertosProcesados = data.puertos_disponibles.map(p => {
            // Construir información detallada
            let info = `Puerto ${p.numero_puerto}`
            // Agregar información de la conexión
            if (p.codigo_cable) {
              info += ` (Cable: ${p.codigo_cable}`
              if (p.odf_otro_extremo_codigo) {
                info += ` → ODF: ${p.odf_otro_extremo_codigo}`
              }
              info += ')'
            }
            // Si tiene múltiples conexiones, indicarlo
            if (p.conexiones_multiples && p.conexiones_multiples.length > 0) {
              info += ` [+${p.conexiones_multiples.length} conexiones]`
            }
            return {
              id: p.id,
              info: info,
              estado: p.estado,
              numero_puerto: p.numero_puerto,
              odf_id: odfId,
              esta_disponible: p.esta_disponible,
              esta_ocupado: p.esta_ocupado,
              es_actual: false,
              conexion_id: p.conexion_id,
              codigo_cable: p.codigo_cable,
              rango_inicio: p.rango_inicio,
              rango_fin: p.rango_fin,
              puerto_equivalente: p.puerto_equivalente,
              odf_otro_extremo_id: p.odf_otro_extremo_id,
              odf_otro_extremo_codigo: p.odf_otro_extremo_codigo
            }
          })
          this.puertosA = puertosProcesados
          // Si estamos en modo edición, asegurar y marcar los puertos actuales
          if (!this.isNewRecord) {
            await this.marcarPuertosActualesEnEdicion()
          }
        } catch (error) {
          console.error(`❌ Error al cargar puertos para ODF ${tipo}:`, error)
          // Mostrar error específico
          if (error.response && error.response.data) {
            const errorData = error.response.data
            if (errorData.error && errorData.error.includes('No existe una conexión')) {
              this.$toast.error(`No hay conexiones de cable para el ODF A seleccionado`)
            } else {
              this.$toast.error(`Error: ${errorData.error || 'Error desconocido'}`)
            }
          }
          this.puertosA = []
        } finally {
          this.loadingPuertosA = false
        }
      }
    },

    async loadPuertosTradicional (odfId) {
      try {
        // Método tradicional: obtener todos los puertos y filtrar manualmente
        const response = await PuertosOdfService.get({
          odf_id: odfId,
          itemsPerPage: 1000,
          estado: 1
        })
        let puertosData = []
        if (response.data) {
          if (response.data.data && Array.isArray(response.data.data)) {
            puertosData = response.data.data
          } else if (response.data.items && Array.isArray(response.data.items)) {
            puertosData = response.data.items
          } else if (response.data.results && Array.isArray(response.data.results)) {
            puertosData = response.data.results
          } else if (Array.isArray(response.data)) {
            puertosData = response.data
          }
        }
        // Procesar puertos
        const puertosProcesados = puertosData
          .filter(p => p.estado === 1 || p.estado === true || p.estado === '1')
          .map(p => ({
            id: p.id,
            info: `Puerto ${p.numero_puerto}`,
            estado: p.estado,
            numero_puerto: p.numero_puerto,
            odf_id: odfId,
            esta_disponible: true,
            esta_ocupado: false,
            es_actual: false
          }))
          .sort((a, b) => (a.numero_puerto || 0) - (b.numero_puerto || 0))
        this.puertosA = puertosProcesados
      } catch (error) {
        console.error('❌ Error en loadPuertosTradicional:', error)
        this.puertosA = []
      }
    },

    // NUEVO MÉTODO AUXILIAR: marcar puertos actuales en modo edición
    async marcarPuertosActualesEnEdicion () {
      if (!this.isNewRecord) {
        const puertosActualesIds = []
        if (this.puerto_odf_a_1_id) puertosActualesIds.push(this.puerto_odf_a_1_id)
        if (this.puerto_odf_a_2_id) puertosActualesIds.push(this.puerto_odf_a_2_id)
        const puertosActualesIdsNum = puertosActualesIds.map(id => Number(id))

        // Asegurar que los puertos actuales existan en la lista aunque no estén disponibles.
        for (const puertoId of puertosActualesIds) {
          const existe = this.puertosA.some(p => Number(p.id) === Number(puertoId))
          if (existe) continue
          try {
            const resp = await PuertosOdfService.getById(puertoId)
            const p = resp?.data
            if (p && p.id) {
              this.puertosA.push({
                id: p.id,
                info: `Puerto ${p.numero_puerto} (actual)`,
                estado: p.estado,
                numero_puerto: p.numero_puerto,
                odf_id: p.odf_id || this.odf_a_id,
                esta_disponible: false,
                esta_ocupado: true,
                es_actual: true
              })
            }
          } catch (error) {
            console.warn('No se pudo cargar puerto actual en edición:', puertoId, error)
          }
        }

        // Marcar puertos actuales
        this.puertosA.forEach(p => {
          if (puertosActualesIdsNum.includes(Number(p.id))) {
            p.es_actual = true
            p.info = `Puerto ${p.numero_puerto} (actual)`
          }
        })
      }
    },

    // Modificar el método validarPuertoEspecifico:
    async validarPuertoEspecifico (puertoId, odfId) {
      try {
        const payload = {
          puerto_id: puertoId,
          odf_a_id: odfId,
          odf_b_id: this.odf_b_id,
          conexion_id: this.conexionSeleccionada
        }
        if (!this.isNewRecord && this.editedId) {
          payload.exclude_segmento_id = this.editedId
        }
        const storeResponse = await this.$store.dispatch(
          'SegmentoEnlace/VALIDAR_PUERTO_ODF_A', payload
        )
        if (storeResponse.error) {
          return {
            valido: false,
            error: storeResponse.message || 'Error al validar puerto'
          }
        }
        return storeResponse.data
      } catch (error) {
        console.error('❌ Error al validar puerto específico:', error)
        return {
          valido: false,
          error: error.message || 'Error al validar puerto'
        }
      }
    },

    async loadPuertosByOdfB (odfId) {
      try {
        const response = await PuertosOdfService.get({
          odf_id: odfId,
          itemsPerPage: 1000
        })

        const puertos = response.data?.items || response.data?.data || response.data || []

        // Filtrar puertos realmente disponibles
        const disponibles = puertos.filter(p =>
          (p.estado === 1 || p.estado === true || p.estado === '1')
        )

        this.puertosB = disponibles
        this.puertosDisponiblesB = disponibles.length
      } catch (error) {
        console.error('Error cargando puertos ODF B:', error)
        this.puertosB = []
        this.puertosDisponiblesB = 0
      }
    },

    async loadEditData () {
      this.loadingEditData = true
      this.bloqueandoWatchers = true

      try {
        // 1. Cargar el segmento existente
        const segmentoId = this.editedId
        const segmentoResponse = await SegmentoEnlaceService.getById(segmentoId)

        const segmentoData =
          segmentoResponse.data?.data ||
          segmentoResponse.data?.item ||
          segmentoResponse.data?.result ||
          segmentoResponse.data ||
          {}

        if (!segmentoData || !segmentoData.id) {
          throw new Error('No se encontraron datos del segmento')
        }

        // 2. Información básica del segmento
        this.enlace_id = segmentoData.enlace_id
        this.estado_field = segmentoData.estado === 1 || segmentoData.estado === true
        this.usarDosPuertos = !!segmentoData.puerto_2_odf_a_id

        // 3. Obtener información del puerto A1 para determinar ODF A
        if (segmentoData.puerto_1_odf_a_id) {
          try {
            const puertoResponse = await PuertosOdfService.getById(segmentoData.puerto_1_odf_a_id)
            const puertoData = puertoResponse.data

            if (puertoData) {
              // Primero: obtener el cuarto del ODF A (para que onCuartoAChange prepare odfsA)
              const odfAResponse = await OdfService.getById(puertoData.odf_id)
              if (odfAResponse.data) {
                this.cuarto_a_id =
                  odfAResponse.data.cuarto_id ||
                  odfAResponse.data.cuarto?.id ||
                  null
              }

              // Esperar que onCuartoAChange y Vue actualicen odfsA
              await this.$nextTick()

              // Ahora asignar ODF A y puertos A (después de que odfsA esté poblado)
              this.odf_a_id = puertoData.odf_id
              this.puerto_odf_a_1_id = segmentoData.puerto_1_odf_a_id
              if (segmentoData.puerto_2_odf_a_id) {
                this.puerto_odf_a_2_id = segmentoData.puerto_2_odf_a_id
              }

              // Dejar que Vue procese odf_a_id y puertos
              await this.$nextTick()
            }
          } catch (error) {
            console.error('Error cargando puerto A1:', error)
          }
        }

        // 4. Obtener información del ODF B
        if (segmentoData.odf_b_id) {
          this.odf_b_id = segmentoData.odf_b_id

          try {
            const odfBResponse = await OdfService.getById(segmentoData.odf_b_id)
            if (odfBResponse.data) {
              if (odfBResponse.data.cuarto?.codigo) {
                this.cuarto_b_nombre = odfBResponse.data.cuarto.codigo
              } else if (odfBResponse.data.codigo_cuarto) {
                this.cuarto_b_nombre = odfBResponse.data.codigo_cuarto
              } else if (odfBResponse.data.cuarto_id) {
                const cuarto = this.cuartosMap[odfBResponse.data.cuarto_id]
                if (cuarto) {
                  this.cuarto_b_nombre = cuarto.codigo
                }
              }
            }
          } catch (error) {
            console.error('Error cargando ODF B:', error)
            this.cuarto_b_nombre = 'Error al cargar'
          }
        }

        // 5. Asegurar render completo antes de cargas dependientes
        await this.$nextTick()

        // 6. Cargar puertos A y conexiones
        if (this.odf_a_id) {
          await this.loadPuertosByOdf('A', this.odf_a_id)
          await this.cargarConexionesPorOdfA()

          if (this.odf_b_id) {
            await this.cargarConexionesCable()
          }
        }

        // 7. Calcular puertos B (después de todo)
        setTimeout(() => {
          this.calcularPuertosOdfB()
        }, 300)
      } catch (error) {
        console.error('Error en loadEditData:', error)
        this.$toast.error('Error al cargar datos: ' + (error.message || 'Desconocido'))
      } finally {
        this.bloqueandoWatchers = false
        this.loadingEditData = false
      }
    },

    resetForm () {
      this.cuarto_a_id = null
      this.cuarto_b_nombre = ''
      this.odf_a_id = null
      this.puerto_odf_a_1_id = null
      this.puerto_odf_a_2_id = null
      this.odf_b_id = null
      this.enlace_id = null
      this.estado_field = true
      this.usarDosPuertos = true
      this.puertosA = []
      this.odfsA = []
      this.conexionesCable = []
      this.conexionSeleccionada = null
      this.informacionConexion = null
      this.odfsConConexion = []
      this.puertosOdfBCalculados = { puerto1: null, puerto2: null }
      this.puerto_odf_b_1_calculado = ''
      this.puerto_odf_b_2_calculado = ''
      if (this.$refs.form) {
        this.$refs.form.resetValidation()
      }
    },

    async saveForm () {
      if (!this.$refs.form.validate()) {
        this.$toast.error('Por favor, complete todos los campos requeridos')
        return
      }

      // Validaciones básicas
      if (this.odf_a_id && this.odf_b_id && this.odf_a_id === this.odf_b_id) {
        this.$toast.error('ODF A y ODF B no pueden ser el mismo')
        return
      }

      if (this.usarDosPuertos && this.puerto_odf_a_1_id === this.puerto_odf_a_2_id) {
        this.$toast.error('Los puertos A 1 y A 2 deben ser diferentes')
        return
      }

      if (!this.conexionSeleccionada) {
        this.$toast.error('Debe seleccionar una conexión de cable')
        return
      }

      // Validar que los puertos estén en conexión con ODF B
      const validarPuertoEnConexion = async (puertoId, nombre) => {
        if (!puertoId) return true

        const puerto = this.puertosA.find(p => p.id === puertoId)
        if (!puerto) {
        // Intentar validar el puerto
          try {
            const validacion = await this.validarPuertoEspecifico(puertoId, this.odf_a_id)
            if (!validacion.valido) {
              this.$toast.error(`${nombre}: ${validacion.error}`)
              return false
            }
            return true
          } catch (error) {
            this.$toast.error(`${nombre}: ${error.message}`)
            return false
          }
        }

        // Verificar que el puerto tenga conexión_id (pertenezca a una conexión)
        if (!puerto.conexion_id) {
          this.$toast.error(`${nombre}: El puerto no pertenece a una conexión válida`)
          return false
        }

        return true
      }

      if (!await validarPuertoEnConexion(this.puerto_odf_a_1_id, 'Puerto A 1')) return
      if (this.usarDosPuertos && this.puerto_odf_a_2_id && !await validarPuertoEnConexion(this.puerto_odf_a_2_id, 'Puerto A 2')) return

      // Validar disponibilidad de puertos A
      const validarPuertoA = (puertoId, nombre) => {
        if (!puertoId) return true

        const puerto = this.puertosA.find(p => p.id === puertoId)
        if (!puerto) {
          this.$toast.error(`${nombre}: Puerto no encontrado`)
          return false
        }

        if (this.isNewRecord) {
          // En creación: el puerto debe estar disponible y no ocupado
          if (!puerto.esta_disponible) {
            this.$toast.error(`${nombre}: Puerto no disponible`)
            return false
          }
          if (puerto.esta_ocupado) {
            this.$toast.error(`${nombre}: Puerto ya está ocupado por otro segmento`)
            return false
          }
        } else {
          // En edición: el puerto debe estar disponible o ser el actual
          if (!puerto.esta_disponible && !puerto.es_actual) {
            this.$toast.error(`${nombre}: Puerto no disponible`)
            return false
          }
        }

        return true
      }

      if (!validarPuertoA(this.puerto_odf_a_1_id, 'Puerto A 1')) return
      if (this.usarDosPuertos && this.puerto_odf_a_2_id && !validarPuertoA(this.puerto_odf_a_2_id, 'Puerto A 2')) return

      // Validar que los puertos B calculados sean válidos
      if (!this.puerto_odf_b_1_calculado || isNaN(parseInt(this.puerto_odf_b_1_calculado))) {
        this.$toast.error('No se pudo calcular correctamente el puerto B 1')
        return
      }

      if (this.usarDosPuertos && this.puerto_odf_a_2_id && (!this.puerto_odf_b_2_calculado || isNaN(parseInt(this.puerto_odf_b_2_calculado)))) {
        this.$toast.error('No se pudo calcular correctamente el puerto B 2')
        return
      }

      this.loading = true

      const payload = {
        puerto_1_odf_a_id: this.puerto_odf_a_1_id,
        puerto_2_odf_a_id: this.usarDosPuertos ? this.puerto_odf_a_2_id : null,
        odf_b_id: this.odf_b_id,
        enlace_id: this.enlace_id,
        estado: this.estado_field ? 1 : 0
      }

      try {
        if (this.isNewRecord) {
          await SegmentoEnlaceService.create(payload)
          await this.$store.dispatch('segmentoEnlace/LOAD_ODFS_DISPONIBLES')
          this.$toast.success('Segmento de enlace creado exitosamente')
        } else {
          await SegmentoEnlaceService.update(this.editedId, payload)
          this.$toast.success('Segmento de enlace actualizado exitosamente')
        }

        this.$emit('save', { insert: this.isNewRecord })

        // Cerrar el diálogo después de un breve retraso
        setTimeout(() => {
          this.visibleProxy = false
        }, 1000)
      } catch (error) {
        console.error('Error al guardar:', error)

        let mensajeError = 'Error al guardar el segmento de enlace'
        if (error.response && error.response.data) {
          if (typeof error.response.data === 'string') {
            mensajeError = error.response.data
          } else if (error.response.data.detail) {
            mensajeError = error.response.data.detail
          } else if (error.response.data.error) {
            mensajeError = error.response.data.error
          } else if (error.response.data.non_field_errors) {
            mensajeError = error.response.data.non_field_errors.join(', ')
          }
        }

        this.$toast.error(mensajeError)
      } finally {
        this.loading = false
      }
    },

    cancelForm () {
      this.$emit('cancel')
      this.visibleProxy = false
    }
  }
}
</script>

<style scoped>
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

.info-light {
  background-color: #f0f9ff;
  border-left: 4px solid #2196F3;
}

.warning-light {
  background-color: #fff8e1;
  border-left: 4px solid #FF9800;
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

.v-text-field--disabled ::v-deep .v-input__slot {
  background-color: #f5f5f5 !important;
}

.v-text-field--readonly ::v-deep .v-input__slot {
  background-color: #f9f9f9 !important;
}
</style>
