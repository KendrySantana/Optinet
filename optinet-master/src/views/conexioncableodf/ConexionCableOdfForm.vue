<template>
  <v-dialog v-model="visibleProxy" scrollable persistent max-width="1200px">
    <v-card class="form-card">
      <v-card-title class="title primary white--text">
        <v-icon left color="white">mdi-cable-data</v-icon>
        {{ title }}
        <v-spacer></v-spacer>
      </v-card-title>

      <v-divider />

      <v-card-text class="form-content">
        <v-form ref="form" v-model="formValid" lazy-validation>
          <v-container fluid class="pa-4">
            <!-- SECCIÓN CABLE -->
            <v-row class="section-border primary-light">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title primary--text">
                  <v-icon small color="primary" class="mr-2">mdi-cable-data</v-icon>
                  Información del Cable
                </h3>
              </v-col>

              <v-col cols="12" class="pt-0">
                <v-row>
                  <!-- CABLE -->
                  <v-col cols="12" md="6" class="pt-0">
                    <v-autocomplete
                      v-model="fields.cable_id"
                      :items="cablesOptions"
                      item-text="text"
                      item-value="value"
                      :search-input.sync="cableSearch"
                      label="Cable *"
                      outlined
                      dense
                      :loading="loadingCables"
                      :rules="readOnly ? [] : [cableRule]"
                      :error-messages="cableError"
                      :item-disabled="item => item.estado !== 1"
                      :required="!readOnly"
                      prepend-inner-icon="mdi-cable"
                      color="primary"
                      :readonly="readOnly"
                      :disabled="readOnly"
                      clearable
                      @change="onCableChange"
                      @update:search-input="onCableSearchInput"
                    ></v-autocomplete>

                    <!-- Mensaje del cable actual asignado si no está disponible -->
                    <div v-if="!isNewRecord && cableActualNoDisponible" class="text-caption grey--text mt-1">
                      {{ cableActualMensaje }}
                    </div>
                  </v-col>

                  <!-- CANTIDAD DE HILOS -->
                  <v-col cols="12" md="3" class="pt-0">
                    <v-select
                      v-model="fields.cant_hilos"
                      :items="hilosOptions"
                      item-text="label"
                      item-value="value"
                      label="Cantidad de Hilos *"
                      outlined
                      dense
                      :disabled="hilosDisabled || readOnly"
                      :rules="readOnly ? [] : [hilosRule]"
                      :error-messages="hilosError"
                      :required="!readOnly"
                      prepend-inner-icon="mdi-numeric"
                      color="primary"
                      :readonly="readOnly"
                    ></v-select>
                    <!-- Mensaje informativo cuando se ajusta automáticamente -->
                    <div v-if="hilosInfo" class="text-caption green--text mt-1">
                      {{ hilosInfo }}
                    </div>
                  </v-col>

                  <!-- NUMERO HILO INICIO -->
                  <v-col cols="12" md="3" class="pt-0">
                    <v-text-field
                      v-model="fields.num_hilo_inicio"
                      label="Número de Hilo Inicio *"
                      type="number"
                      min="1"
                      outlined
                      dense
                      :rules="readOnly ? [] : [numHiloInicioRule]"
                      :error-messages="numHiloInicioError"
                      :required="!readOnly"
                      prepend-inner-icon="mdi-play"
                      color="primary"
                      :readonly="readOnly"
                      :disabled="readOnly"
                    />
                  </v-col>
                </v-row>

                <!-- Información adicional del cable -->
                <v-col cols="12" class="pt-0">
                  <v-alert
                    v-if="cableActualNoDisponible"
                    type="warning"
                    dense
                    outlined
                    class="mb-0"
                  >
                    <v-icon small left>mdi-alert</v-icon>
                    Cable deshabilitado - No se puede establecer conexión
                  </v-alert>
                  <v-alert
                    v-else-if="fields.cable_id && fields.cant_hilos && fields.num_hilo_inicio"
                    type="success"
                    dense
                    outlined
                    class="mb-0"
                  >
                    <v-icon small left>mdi-check-circle</v-icon>
                    Cable configurado correctamente con {{ fields.cant_hilos }} hilos desde el hilo {{ fields.num_hilo_inicio }}
                  </v-alert>
                  <v-alert
                    v-else
                    type="info"
                    dense
                    outlined
                    class="mb-0"
                  >
                    <v-icon small left>mdi-information</v-icon>
                    Seleccione el cable y configure los hilos para la conexión
                  </v-alert>
                </v-col>
              </v-col>
            </v-row>

            <!-- SECCIÓN ODFs -->
            <v-row class="section-border success-light mt-4">
              <v-col cols="12" class="pb-0 d-flex justify-space-between align-center">
                <h3 class="section-title success--text">
                  <v-icon small color="success" class="mr-2">mdi-server</v-icon>
                  Configuración de ODFs
                </h3>
                <v-btn
                  v-if="!readOnly"
                  small
                  text
                  color="primary"
                  @click="goToNuevoOdf"
                >
                  <v-icon left small>mdi-plus-circle</v-icon>
                  Agregar ODF
                </v-btn>
              </v-col>

              <v-col cols="12" class="pt-0">
                <v-row>
                  <!-- COLUMNA ODF A -->
                  <v-col cols="12" md="6" class="pt-0">
                    <!-- ODF A -->
                    <v-autocomplete
                      v-model="fields.odf_a_id"
                      :items="odfsOptionsFiltered('A')"
                      item-text="text"
                      item-value="value"
                      :item-disabled="item => item.disabled"
                      label="ODF A *"
                      @change="onChangeODF('A')"
                      outlined
                      dense
                      :loading="loadingOdfs"
                      :rules="readOnly ? [] : [odfARule]"
                      :error-messages="odfAError"
                      :required="!readOnly"
                      prepend-inner-icon="mdi-arrow-right"
                      color="primary"
                      :readonly="readOnly"
                      :disabled="readOnly"
                      :filter="filtrarOdfOption"
                    >
                      <template v-slot:item="{ item }">
                        <v-list-item-content>
                          <v-list-item-title>
                            {{ item.text }} ({{ item.tipo_nombre }})
                            <span v-if="item.ocupado" class="grey--text text-caption">— Todos los puertos ocupados</span>
                            <span v-if="item.sinPuertos && !item.disabled" class="orange--text text-caption">— Sin puertos disponibles</span>
                            <span v-if="item.estado !== 1" class="red--text text-caption">— Deshabilitado</span>
                          </v-list-item-title>
                          <v-list-item-subtitle class="text-caption grey--text">
                            Cuarto: {{ item.codigo_cuarto }} — Puertos disponibles: {{ item.puertos_disponibles }}
                          </v-list-item-subtitle>
                        </v-list-item-content>
                      </template>
                    </v-autocomplete>

                    <div v-if="odfAAlerta" class="text-caption green--text mt-1">
                      {{ odfAAlerta }}
                    </div>

                    <!-- PUERTO INICIO A -->
                    <v-text-field
                      v-model="fields.num_pto_inicio_a"
                      label="Número de Puerto Inicio ODF A *"
                      type="number"
                      min="1"
                      outlined
                      dense
                      :error-messages="numPtoInicioAError"
                      @change="onPuertoInicioChange('A')"
                      @blur="onPuertoInicioBlur('A')"
                      :required="!readOnly"
                      prepend-inner-icon="mdi-ethernet"
                      color="primary"
                      :readonly="readOnly"
                      :disabled="readOnly"
                    />
                  </v-col>

                  <!-- COLUMNA ODF B -->
                  <v-col cols="12" md="6" class="pt-0">
                    <!-- ODF B -->
                    <v-autocomplete
                      v-model="fields.odf_b_id"
                      :items="odfsOptionsFiltered('B')"
                      item-text="text"
                      item-value="value"
                      :item-disabled="item => item.disabled"
                      label="ODF B *"
                      @change="onChangeODF('B')"
                      outlined
                      dense
                      :loading="loadingOdfs"
                      :rules="readOnly ? [] : [odfBRule]"
                      :error-messages="odfBError"
                      :required="!readOnly"
                      prepend-inner-icon="mdi-arrow-left"
                      color="primary"
                      :readonly="readOnly"
                      :disabled="readOnly"
                      :filter="filtrarOdfOption"
                    >
                      <template v-slot:item="{ item }">
                        <v-list-item-content>
                          <v-list-item-title>
                            {{ item.text }} ({{ item.tipo_nombre }})
                            <span v-if="item.ocupado" class="grey--text text-caption">— Todos los puertos ocupados</span>
                            <span v-if="item.sinPuertos" class="grey--text text-caption">— Sin puertos disponibles</span>
                          </v-list-item-title>
                          <v-list-item-subtitle class="text-caption grey--text">
                            Cuarto: {{ item.codigo_cuarto }} — Puertos disponibles: {{ item.puertos_disponibles }}
                          </v-list-item-subtitle>
                        </v-list-item-content>
                      </template>
                    </v-autocomplete>

                    <div v-if="odfBAlerta" class="text-caption green--text mt-1">
                      {{ odfBAlerta }}
                    </div>

                    <!-- PUERTO INICIO B -->
                    <v-text-field
                      v-model="fields.num_pto_inicio_b"
                      label="Número de Puerto Inicio ODF B *"
                      type="number"
                      min="1"
                      outlined
                      dense
                      :error-messages="numPtoInicioBError"
                      @change="onPuertoInicioChange('B')"
                      @blur="onPuertoInicioBlur('B')"
                      :required="!readOnly"
                      prepend-inner-icon="mdi-ethernet"
                      color="primary"
                      :readonly="readOnly"
                      :disabled="readOnly"
                    />
                  </v-col>
                </v-row>

                <!-- Información de ODFs -->
                <v-col cols="12" class="pt-0">
                  <v-alert
                    v-if="fields.odf_a_id && fields.odf_b_id && fields.num_pto_inicio_a && fields.num_pto_inicio_b"
                    type="success"
                    dense
                    outlined
                    class="mb-0"
                  >
                    <v-icon small left>mdi-check-circle</v-icon>
                    ODFs configurados correctamente - Puerto {{ fields.num_pto_inicio_a }} (ODF A) ↔ Puerto {{ fields.num_pto_inicio_b }} (ODF B)
                  </v-alert>
                  <v-alert
                    v-else-if="fields.odf_a_id || fields.odf_b_id"
                    type="info"
                    dense
                    outlined
                    class="mb-0"
                  >
                    <v-icon small left>mdi-information</v-icon>
                    {{ fields.odf_a_id && fields.odf_b_id ? 'Configure los puertos de inicio' : 'Seleccione ambos ODFs para la conexión' }}
                  </v-alert>
                  <v-alert
                    v-else
                    type="warning"
                    dense
                    outlined
                    class="mb-0"
                  >
                    <v-icon small left>mdi-alert</v-icon>
                    Seleccione los ODFs para establecer la conexión
                  </v-alert>
                </v-col>
              </v-col>
            </v-row>

            <!-- PREVIEW VISUAL CONEXIÓN -->
            <v-row class="section-border warning-light mt-4" v-if="mostrarPreviewParcial">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title warning--text">
                  <v-icon small color="warning" class="mr-2">mdi-chart-line</v-icon>
                  Vista Previa de la Conexión
                </h3>
              </v-col>

              <v-col cols="12" class="pt-0">
                <div class="conexion-preview pa-4">
                  <div class="text-center mb-4">
                    <h4 class="text-h6 primary--text">Diagrama de Conexión</h4>
                    <p class="text-caption grey--text">Visualización de la conexión entre ODFs</p>
                  </div>

                  <div class="conexion-diagrama-simplificado">
                    <!-- ODF A -->
                    <div class="odf-simplificado odf-a" :class="{ 'odf-incompleto': !fields.odf_a_id }">
                      <div class="odf-header-simplificado primary">
                        <v-icon small class="mr-1">mdi-server</v-icon>
                        <strong>ODF A</strong>
                      </div>
                      <div class="odf-content-simplificado">
                        <div v-if="fields.odf_a_id && odfA" class="odf-info-simplificado">
                          <div class="odf-contenedor-superior">
                            <div class="circulo-odf azul" v-if="fields.odf_a_id"></div>
                            <div class="odf-datos">
                              <div class="odf-name-simplificado">{{ odfAText }}</div>
                              <div class="odf-details-simplificado">
                                {{ odfATipoNombre }} • Cuarto: {{ odfACuartoCodigo }}
                              </div>
                            </div>
                          </div>
                          <div v-if="fields.num_pto_inicio_a && fields.cant_hilos" class="puertos-info-simplificado">
                            <div class="puertos-rango">Puertos: {{ fields.num_pto_inicio_a }} - {{ puertoFinalA }}</div>
                            <div class="puertos-ocupados" v-if="puertosOcupadosEnRangoA.length > 0">
                              ⚠️ {{ puertosOcupadosEnRangoA.length }} puerto(s) ocupado(s): {{ puertosOcupadosEnRangoA.join(', ') }}
                            </div>
                          </div>
                        </div>
                        <div v-else class="odf-placeholder-simplificado">
                          Seleccione ODF A
                        </div>
                      </div>
                    </div>

                    <!-- CONEXIÓN CENTRAL SIMPLIFICADA -->
                    <div class="conexion-central-simplificada">
                      <!-- ESTA ES LA LÍNEA CLAVE - debe mostrar línea completa cuando conexionCompletaYValida sea true -->
                      <div class="contenedor-linea-completa" v-if="conexionCompletaYValida">
                        <div class="circulo-extremo azul"></div>
                        <div class="linea-conexion-simplificada"
                            :class="{ 'linea-advertencia': cableSinHilosDisponibles }"></div>
                        <div class="circulo-extremo naranja"></div>
                      </div>

                      <!-- Línea incompleta solo cuando NO hay conexión completa -->
                      <div v-else class="contenedor-linea-incompleta">
                        <div class="circulo-extremo azul" v-if="fields.odf_a_id"></div>
                        <div class="linea-placeholder"></div>
                        <div class="circulo-extremo naranja" v-if="fields.odf_b_id"></div>
                      </div>

                      <div class="cable-info-simplificado" v-if="fields.cable_id">
                        <v-icon :color="cableActualNoDisponible ? '#9E9E9E' : (cableSinHilosDisponibles ? '#FF9800' : '#4CAF50')"
                                class="mr-2">mdi-cable-data</v-icon>
                        <div class="cable-details-simplificado">
                          <div class="cable-name-simplificado"
                              :class="{
                                'grey--text': cableActualNoDisponible,
                                'orange--text': cableSinHilosDisponibles,
                                'green--text': !cableSinHilosDisponibles && !cableActualNoDisponible
                              }">
                            {{ cableSeleccionadoNombre }}
                            <span v-if="cableActualNoDisponible" class="text-caption ml-1 red--text">
                              (deshabilitado)
                            </span>
                            <span v-if="cableSinHilosDisponibles && !cableActualNoDisponible"
                                  class="text-caption ml-1 orange--text">
                              (sin hilos disponibles)
                            </span>
                          </div>
                          <div v-if="fields.num_hilo_inicio && fields.cant_hilos" class="hilo-details-simplificado">
                            Hilo de Inicio {{ fields.num_hilo_inicio }} • {{ fields.cant_hilos }} hilo{{ fields.cant_hilos > 1 ? 's' : '' }}
                            <!-- Solo mostrar advertencia de hilos si el cable tiene hilos disponibles -->
                            <div v-if="(isNewRecord || haHabidoCambios) &&
                                      obtenerHilosOcupadosEnRango().length > 0 &&
                                      !cableSinHilosDisponibles"
                                class="hilos-ocupados-warning text-caption red--text mt-1">
                              ⚠️ {{ obtenerHilosOcupadosEnRango().length }} hilo(s) ocupado(s) en este rango
                            </div>
                          </div>
                        </div>
                      </div>
                      <div v-else class="cable-placeholder-simplificado">
                        <v-icon color="#9E9E9E" class="mr-2">mdi-cable-data</v-icon>
                        <span>Seleccione cable</span>
                      </div>
                    </div>

                    <!-- ODF B -->
                    <div class="odf-simplificado odf-b" :class="{ 'odf-incompleto': !fields.odf_b_id }">
                      <div class="odf-header-simplificado secondary">
                        <v-icon small class="mr-1">mdi-server</v-icon>
                        <strong>ODF B</strong>
                      </div>
                      <div class="odf-content-simplificado">
                        <div v-if="fields.odf_b_id && odfB" class="odf-info-simplificado">
                          <div class="odf-contenedor-superior">
                            <div class="circulo-odf naranja" v-if="fields.odf_b_id"></div>
                            <div class="odf-datos">
                              <div class="odf-name-simplificado">{{ odfBText }}</div>
                              <div class="odf-details-simplificado">
                                {{ odfBTipoNombre }} • Cuarto: {{ odfBCuartoCodigo }}
                              </div>
                            </div>
                          </div>
                          <div v-if="fields.num_pto_inicio_b && fields.cant_hilos" class="puertos-info-simplificado">
                            <div class="puertos-rango">Puertos: {{ fields.num_pto_inicio_b }} - {{ puertoFinalB }}</div>
                            <div class="puertos-ocupados" v-if="puertosOcupadosEnRangoB.length > 0">
                              ⚠️ {{ puertosOcupadosEnRangoB.length }} puerto(s) ocupado(s): {{ puertosOcupadosEnRangoB.join(', ') }}
                            </div>
                          </div>
                        </div>
                        <div v-else class="odf-placeholder-simplificado">
                          Seleccione ODF B
                        </div>
                      </div>
                    </div>
                  </div>

                  <!-- Mensaje de estado -->
                  <div class="text-center mt-4" :class="conexionCompletaYValida ? 'success-message' : 'info-message'">
                    <v-icon :color="conexionCompletaYValida ? 'success' : 'info'" class="mr-2">
                      {{ conexionCompletaYValida ? 'mdi-check-circle' : 'mdi-information' }}
                    </v-icon>
                    <span :class="conexionCompletaYValida ? 'success--text' : 'info--text'" class="font-weight-medium">
                      <span v-if="conexionCompletaYValida">
                        Conexión configurada correctamente entre {{ odfAText }} y {{ odfBText }}
                      </span>
                      <span v-else>
                        {{ mensajeEstadoConexion }}
                      </span>
                    </span>
                  </div>
                </div>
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
          {{ readOnly ? 'Cerrar' : 'Cancelar' }}
        </v-btn>

        <v-tooltip bottom v-if="!readOnly && formInvalido">
          <template v-slot:activator="{ on, attrs }">
            <v-btn
              color="primary"
              v-bind="attrs"
              v-on="on"
              :loading="loading"
              :disabled="formInvalido"
              depressed
            >
              <v-icon left>mdi-content-save</v-icon>
              Guardar
            </v-btn>
          </template>
          <span>Corrige los errores antes de guardar</span>
        </v-tooltip>

        <v-btn
          v-else-if="!readOnly"
          color="primary"
          :loading="loading"
          :disabled="formInvalido || !conexionCompletaYValida"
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
import { mapGetters } from 'vuex'
import ConexionCableOdfService from '@/services/ConexionCableOdfService'
import _ from 'lodash'

export default {
  props: {
    visible: Boolean,
    isNewRecord: Boolean,
    editedId: Number,
    value: Object,
    readOnly: { // Nueva prop para modo solo lectura
      type: Boolean,
      default: false
    }
  },

  data () {
    return {
      loading: false,
      loadingCables: false,
      loadingOdfs: false,
      formValid: false,
      visibleProxy: false,
      odfAAlerta: '',
      odfBAlerta: '',
      fields: {
        cable_id: null,
        odf_a_id: null,
        odf_b_id: null,
        num_hilo_inicio: null,
        cant_hilos: null,
        num_pto_inicio_a: null,
        num_pto_inicio_b: null
      },
      ajusteAutomaticoHilos: false,

      // Controlar si ha habido cambios en edición
      haHabidoCambios: false,
      cableSearch: '',
      lastCableSearch: '',
      suppressCableSearch: false,
      cablesOptions: [],
      hilosOptions: [],
      hilosDisabled: true,
      cableError: '',
      hilosError: '',
      hilosInfo: '',
      numHiloInicioError: '',
      odfAError: '',
      odfBError: '',
      numPtoInicioAError: '',
      numPtoInicioBError: '',
      // Mapa de puertos ocupados por ODF
      puertosOcupadosMap: {
        A: new Set(),
        B: new Set()
      },

      // Mapa de hilos ocupados por cable
      hilosOcupadosMap: {}, // { cable_id: Set([hilos_ocupados]) }

      // Cache para todas las conexiones existentes
      todasLasConexiones: []
    }
  },

  computed: {
    ...mapGetters('conexionCableOdf', ['CABLES_DISPONIBLES', 'ODFS_DISPONIBLES']),
    title () {
      if (this.readOnly) {
        return 'Visualizar Conexión Cable-ODF'
      }
      return this.isNewRecord ? 'Nueva Conexión Cable-ODF' : 'Editar Conexión Cable-ODF'
    },

    formInvalido () {
      return (
        !this.formValid ||
        !!this.numHiloInicioError ||
        !!this.numPtoInicioAError ||
        !!this.numPtoInicioBError ||
        !!this.odfAError ||
        !!this.odfBError ||
        !!this.cableError ||
        !!this.hilosError
      )
    },

    // Computada para validar conexión completa
    conexionCompletaYValida () {
      // Validaciones básicas de campos obligatorios
      const camposCompletos = this.fields.odf_a_id &&
        this.fields.odf_b_id &&
        this.fields.cable_id &&
        this.fields.cant_hilos &&
        this.fields.num_hilo_inicio &&
        this.fields.num_pto_inicio_a &&
        this.fields.num_pto_inicio_b

      // Validaciones de errores
      const sinErrores = !this.numPtoInicioAError &&
        !this.numPtoInicioBError &&
        !this.numHiloInicioError &&
        !this.odfAError &&
        !this.odfBError &&
        !this.cableError &&
        !this.hilosError

      // Validaciones de puertos ocupados
      const puertosLibres = this.puertosOcupadosEnRangoA.length === 0 &&
        this.puertosOcupadosEnRangoB.length === 0

      // SI EL CABLE ESTÁ HABILITADO PERO SIN HILOS, IGNORAR la validación de hilos ocupados
      if (this.cableSinHilosDisponibles && !this.cableActualNoDisponible) {
        return camposCompletos && sinErrores && puertosLibres
      }

      // Para cables con hilos disponibles, validar normalmente
      const hilosOcupadosEnRango = this.obtenerHilosOcupadosEnRango()
      const validarHilosOcupados = this.isNewRecord || this.haHabidoCambios
      const hilosEstanLibres = validarHilosOcupados ? hilosOcupadosEnRango.length === 0 : true

      return camposCompletos && sinErrores && puertosLibres && hilosEstanLibres && !this.cableActualNoDisponible
    },

    odfsOptions () {
      // Usar todos los ODFs cargados
      const todosLosOdFs = this.ODFS_DISPONIBLES || []
      return todosLosOdFs.map(o => {
        const puertosDisponibles = o.puertos_disponibles_conexion ?? o.puertos_disponibles ?? 0
        const estadoNumerico = Number(o.estado) || 0

        return {
          value: o.id,
          text: o.codigo_odf || `ODF ${o.id}`,
          tipo_nombre: o.tipo_nombre || (o.tipo && o.tipo.descripcion) || 'Sin tipo',
          codigo_cuarto: o.codigo_cuarto || (o.cuarto && o.cuarto.codigo) || 'Sin cuarto',
          puertos_disponibles: puertosDisponibles,
          cant_puertos: o.cant_puertos || 0,
          estado: estadoNumerico,
          ocupado: false,
          disabled: false
        }
      })
    },

    cableSeleccionado () {
      return (this.CABLES_DISPONIBLES || []).find(c => Number(c.id) === Number(this.fields.cable_id))
    },

    cableSeleccionadoNombre () {
      const cable = this.cableSeleccionado
      return cable ? cable.codigo || 'Cable' : 'Cable'
    },

    cableActualNoDisponible () {
      if (!this.fields.cable_id) return false
      const cable = (this.CABLES_DISPONIBLES || []).find(c => Number(c.id) === Number(this.fields.cable_id))

      // SOLO deshabilitado si estado no es 1 - IGNORAR completamente los hilos disponibles
      return !cable || cable.estado !== 1
    },

    cableSinHilosDisponibles () {
      if (!this.fields.cable_id) return false
      const cable = (this.CABLES_DISPONIBLES || []).find(c => Number(c.id) === Number(this.fields.cable_id))
      // Solo verificar hilos disponibles, no el estado
      return cable && cable.hilos_disponibles === 0
    },

    cableActualMensaje () {
      if (this.cableActualNoDisponible) {
        return '(deshabilitado)'
      }

      if (this.cableSinHilosDisponibles) {
        return '(sin hilos disponibles)'
      }

      return ''
    },

    odfA () {
      return this.odfsOptions.find(o => Number(o.value) === Number(this.fields.odf_a_id))
    },

    odfB () {
      return this.odfsOptions.find(o => Number(o.value) === Number(this.fields.odf_b_id))
    },

    // Propiedades seguras para ODF A
    odfAText () {
      return this.odfA ? this.odfA.text : 'ODF A'
    },

    odfATipoNombre () {
      return this.odfA ? this.odfA.tipo_nombre : 'Sin tipo'
    },

    odfACuartoCodigo () {
      return this.odfA ? this.odfA.codigo_cuarto : 'Sin cuarto'
    },

    // Propiedades seguras para ODF B
    odfBText () {
      return this.odfB ? this.odfB.text : 'ODF B'
    },

    odfBTipoNombre () {
      return this.odfB ? this.odfB.tipo_nombre : 'Sin tipo'
    },

    odfBCuartoCodigo () {
      return this.odfB ? this.odfB.codigo_cuarto : 'Sin cuarto'
    },

    // Calcula el puerto final para ODF A
    puertoFinalA () {
      if (!this.fields.num_pto_inicio_a || !this.fields.cant_hilos) return null
      return Number(this.fields.num_pto_inicio_a) + Number(this.fields.cant_hilos) - 1
    },

    // Calcula el puerto final para ODF B
    puertoFinalB () {
      if (!this.fields.num_pto_inicio_b || !this.fields.cant_hilos) return null
      return Number(this.fields.num_pto_inicio_b) + Number(this.fields.cant_hilos) - 1
    },

    // Calcula puertos ocupados en el rango seleccionado para ODF A
    puertosOcupadosEnRangoA () {
      if (!this.fields.num_pto_inicio_a || !this.fields.cant_hilos) return []
      const inicio = Number(this.fields.num_pto_inicio_a)
      const cantidad = Number(this.fields.cant_hilos)
      const fin = inicio + cantidad - 1

      // Obtener todos los puertos ocupados en el rango
      const puertosOcupados = []
      for (let puerto = inicio; puerto <= fin; puerto++) {
        if (this.puertosOcupadosMap.A.has(puerto)) {
          puertosOcupados.push(puerto)
        }
      }

      return puertosOcupados
    },

    // Calcula puertos ocupados en el rango seleccionado para ODF B
    puertosOcupadosEnRangoB () {
      if (!this.fields.num_pto_inicio_b || !this.fields.cant_hilos) return []
      const inicio = Number(this.fields.num_pto_inicio_b)
      const cantidad = Number(this.fields.cant_hilos)
      const fin = inicio + cantidad - 1

      // Obtener todos los puertos ocupados en el rango
      const puertosOcupados = []
      for (let puerto = inicio; puerto <= fin; puerto++) {
        if (this.puertosOcupadosMap.B.has(puerto)) {
          puertosOcupados.push(puerto)
        }
      }

      return puertosOcupados
    },

    // Muestra el preview cuando hay al menos un campo completado
    mostrarPreviewParcial () {
      return this.fields.cable_id || this.fields.odf_a_id || this.fields.odf_b_id ||
            this.fields.num_pto_inicio_a || this.fields.num_pto_inicio_b ||
            this.fields.cant_hilos || this.fields.num_hilo_inicio
    },

    // Mensaje de estado según lo completado
    mensajeEstadoConexion () {
      // Primero verificar si el cable está deshabilitado
      if (this.cableActualNoDisponible) {
        return 'Cable deshabilitado - No se puede establecer conexión'
      }

      // Mostrar conexión satisfactoria si está habilitado pero sin hilos
      if (this.conexionCompletaYValida && this.cableSinHilosDisponibles) {
        return `Conexión configurada correctamente entre ${this.odfAText} y ${this.odfBText} - Cable habilitado pero todos los hilos están ocupados`
      }

      if (this.conexionCompletaYValida) {
        return `Conexión configurada correctamente entre ${this.odfAText} y ${this.odfBText}`
      }

      if (this.fields.odf_a_id && this.fields.odf_b_id && this.fields.cable_id &&
          this.fields.num_pto_inicio_a && this.fields.num_pto_inicio_b &&
          this.fields.cant_hilos && this.fields.num_hilo_inicio) {
        if (this.puertosOcupadosEnRangoA.length > 0 || this.puertosOcupadosEnRangoB.length > 0) {
          return 'Hay puertos ocupados en el rango seleccionado. Corrija los puertos de inicio.'
        }

        // Solo mostrar error de hilos si es nuevo registro o hubo cambios Y el cable tiene hilos disponibles
        const hilosOcupadosEnRango = this.obtenerHilosOcupadosEnRango()
        const mostrarErrorHilos = (this.isNewRecord || this.haHabidoCambios) && !this.cableSinHilosDisponibles

        if (mostrarErrorHilos && hilosOcupadosEnRango.length > 0) {
          return 'Hay hilos ocupados en el rango seleccionado. Corrija el número de hilo de inicio.'
        }

        return 'Complete las validaciones para establecer la conexión'
      }

      if (this.fields.odf_a_id && this.fields.odf_b_id) {
        return 'Seleccionados ambos ODFs - Complete los puertos y cable'
      }

      if (this.fields.odf_a_id || this.fields.odf_b_id) {
        const odfSeleccionado = this.fields.odf_a_id ? 'ODF A' : 'ODF B'
        return `Seleccionado ${odfSeleccionado} - Seleccione el otro ODF`
      }

      if (this.fields.cable_id) {
        return 'Cable seleccionado - Seleccione los ODFs'
      }

      return 'Seleccione los componentes para ver la conexión'
    },

    cableRule () {
      return v => !!v || this.cableError || 'El cable es obligatorio'
    },
    hilosRule () {
      return v => !!v || this.hilosError || 'La cantidad de hilos es obligatoria'
    },
    numHiloInicioRule () {
      return v => !v ? (this.numHiloInicioError || 'Número de hilo inicio obligatorio') : true
    },
    odfARule () {
      return v => !!v || this.odfAError || 'ODF A obligatorio'
    },
    odfBRule () {
      return v => !!v || this.odfBError || 'ODF B obligatorio'
    }
  },

  watch: {
    visible: {
      async handler (val) {
        this.visibleProxy = val
        if (val) await this.initForm()
      },
      immediate: true
    },
    'fields.cable_id': {
      async handler (newVal, oldVal) {
        await this.updateHilosOptions()
        this.validateNumHiloInicio()

        // Marcar que hubo cambios si estamos en edición
        if (!this.isNewRecord && oldVal !== null && newVal !== oldVal) {
          this.haHabidoCambios = true
        }

        // Solo validar si hay valores
        if (newVal && this.fields.num_hilo_inicio && this.fields.cant_hilos) {
          this.validarHilosOcupados()
        }
      }
    },
    CABLES_DISPONIBLES: {
      handler () {
        this.configurarCablesOptions()
      },
      deep: true
    },
    'fields.num_hilo_inicio': {
      handler (newVal, oldVal) {
        this.validateNumHiloInicio()

        // Marcar que hubo cambios si estamos en edición y el valor cambió
        if (!this.isNewRecord && oldVal !== null && newVal !== oldVal) {
          this.haHabidoCambios = true
        }

        this.validarHilosOcupados()
      }
    },
    'fields.num_pto_inicio_a': {
      handler () {
        this.checkPuertoOcupado('A')
      }
    },
    'fields.num_pto_inicio_b': {
      handler () {
        this.checkPuertoOcupado('B')
      }
    },
    'fields.cant_hilos': {
      handler (newVal, oldVal) {
        // SIEMPRE validar ambos ODFs cuando cambia la cantidad de hilos
        this.$nextTick(() => {
          this.validarHilosODF('A')
        })

        this.checkPuertoOcupado('A')
        this.checkPuertoOcupado('B')

        // Marcar que hubo cambios si estamos en edición y el valor cambió
        if (!this.isNewRecord && oldVal !== null && newVal !== oldVal) {
          this.haHabidoCambios = true
          this.actualizarHilosOcupados() // Recalcular hilos ocupados
        }

        this.validarHilosOcupados()

        if (oldVal !== null && newVal !== oldVal) {
          // Solo limpiar si NO fue un ajuste automático
          if (!this.ajusteAutomaticoHilos && this.hilosInfo && this.hilosInfo.includes('ajustada automáticamente')) {
            this.hilosInfo = ''
          }

          // Resetear el flag para próximos cambios
          this.ajusteAutomaticoHilos = false
        }
      }
    },
    'fields.odf_a_id': {
      handler (newVal, oldVal) {
        // Marcar que hubo cambios si estamos en edición y el valor cambió
        if (!this.isNewRecord && oldVal !== null && newVal !== oldVal) {
          this.haHabidoCambios = true
        }

        // Validar después de un pequeño delay para asegurar que los datos estén actualizados
        this.$nextTick(() => {
          setTimeout(() => {
            this.validarHilosODF('A')
            this.actualizarPuertosOcupados('A')
          }, 150)
        })
      }
    },
    'fields.odf_b_id': {
      handler (newVal, oldVal) {
        // Marcar que hubo cambios si estamos en edición y el valor cambió
        if (!this.isNewRecord && oldVal !== null && newVal !== oldVal) {
          this.haHabidoCambios = true
        }

        // Validar después de un pequeño delay para asegurar que los datos estén actualizados
        this.$nextTick(() => {
          setTimeout(() => {
            this.validarHilosODF('B')
            this.actualizarPuertosOcupados('B')
          }, 150)
        })
      }
    },
    'ODFS_DISPONIBLES': {
      handler (newVal) {
        // Cuando se cargan los ODFs, verificar que odfA y odfB estén definidos
        if (newVal && newVal.length > 0) {
          this.$nextTick(() => {
            if (this.fields.odf_a_id && !this.odfA) {
              console.warn('ODF A no encontrado en ODFS_DISPONIBLES, intentando agregar...')
            }
            if (this.fields.odf_b_id && !this.odfB) {
              console.warn('ODF B no encontrado en ODFS_DISPONIBLES, intentando agregar...')
            }
          })
        }
      },
      deep: true
    }
  },

  methods: {
    onCableChange () {
      this.suppressCableSearch = true
      this.$nextTick(() => {
        this.suppressCableSearch = false
      })
    },

    onCableSearchInput (search) {
      if (this.readOnly) return
      if (this.suppressCableSearch) return

      const normalizedSearch = (search || '').toString().trim()
      const selectedOption = this.cablesOptions.find(item => Number(item.value) === Number(this.fields.cable_id))

      if (selectedOption && (!normalizedSearch || normalizedSearch === selectedOption.text)) {
        return
      }

      this.debouncedBuscarCables(normalizedSearch)
    },

    debouncedBuscarCables: _.debounce(async function (search) {
      await this.buscarCables(search)
    }, 350),

    async buscarCables (search = '') {
      if (search === this.lastCableSearch) return
      this.lastCableSearch = search
      this.loadingCables = true
      try {
        await this.$store.dispatch('conexionCableOdf/LOAD_CABLES_DISPONIBLES', {
          includeAll: !this.isNewRecord,
          search,
          page: 1,
          itemsPerPage: 1000
        })
        this.configurarCablesOptions()
      } catch (error) {
        console.error('Error buscando cables:', error)
      } finally {
        this.loadingCables = false
      }
    },

    filtrarOdfOption (item, queryText, itemText) {
      const query = (queryText || '').toString().toLowerCase()
      const text = (itemText || '').toString().toLowerCase()
      const tipo = (item && item.tipo_nombre ? item.tipo_nombre : '').toString().toLowerCase()
      const cuarto = (item && item.codigo_cuarto ? item.codigo_cuarto : '').toString().toLowerCase()
      return text.includes(query) || tipo.includes(query) || cuarto.includes(query)
    },
    // Método auxiliar para detectar superposición de rangos
    haySuperposicionRangos (inicio1, fin1, inicio2, fin2) {
      return inicio1 <= fin2 && fin1 >= inicio2
    },

    async initForm () {
      try {
        this.loadingCables = true
        this.loadingOdfs = true

        // Resetear flag de cambios al inicializar
        this.haHabidoCambios = false

        // PRIMERO: Cargar conexiones existentes
        await this.cargarTodasLasConexiones()

        // SEGUNDO: Cargar cables y ODFs (incluyendo deshabilitados)
        await Promise.all([
          this.$store.dispatch('conexionCableOdf/LOAD_CABLES_DISPONIBLES', {
            includeAll: !this.isNewRecord
          }),
          this.$store.dispatch('conexionCableOdf/LOAD_ODFS_DISPONIBLES', {
            all: !this.isNewRecord,
            contexto: 'conexion'
          })
        ])
      } catch (error) {
        console.error('Error en initForm:', error)
      } finally {
        this.loadingCables = false
        this.loadingOdfs = false
      }

      // CONFIGURACIÓN DE FIELDS DESPUÉS de tener todos los datos
      if (!this.isNewRecord && this.value) {
        // Usar los objetos completos de ODFs del backend si están disponibles
        const odfAObj = this.value.odf_a_obj || {}
        const odfBObj = this.value.odf_b_obj || {}

        this.fields = {
          cable_id: this.value.cable_id ? Number(this.value.cable_id) : null,
          odf_a_id: this.value.odf_a_id ? Number(this.value.odf_a_id) : null,
          odf_b_id: this.value.odf_b_id ? Number(this.value.odf_b_id) : null,
          num_hilo_inicio: this.value.num_hilo_inicio ? Number(this.value.num_hilo_inicio) : null,
          cant_hilos: this.value.cant_hilos ? Number(this.value.cant_hilos) : null,
          num_pto_inicio_a: this.value.num_pto_inicio_a ? Number(this.value.num_pto_inicio_a) : null,
          num_pto_inicio_b: this.value.num_pto_inicio_b ? Number(this.value.num_pto_inicio_b) : null
        }

        // Actualizar ODFS_DISPONIBLES con los ODFs actuales si no están
        if (odfAObj.id && !this.ODFS_DISPONIBLES.some(o => Number(o.id) === Number(odfAObj.id))) {
          this.ODFS_DISPONIBLES.push({
            id: odfAObj.id,
            codigo_odf: odfAObj.codigo_odf,
            tipo_nombre: odfAObj.tipo_nombre,
            codigo_cuarto: odfAObj.codigo_cuarto,
            puertos_disponibles: odfAObj.puertos_disponibles || 0,
            cant_puertos: odfAObj.cant_puertos || 0,
            estado: Number(odfAObj.estado) || 0
          })
        }

        // Para ODF B (hacer lo mismo)
        if (odfBObj.id && !this.ODFS_DISPONIBLES.some(o => Number(o.id) === Number(odfBObj.id))) {
          this.ODFS_DISPONIBLES.push({
            id: odfBObj.id,
            codigo_odf: odfBObj.codigo_odf,
            tipo_nombre: odfBObj.tipo_nombre,
            codigo_cuarto: odfBObj.codigo_cuarto,
            puertos_disponibles: odfBObj.puertos_disponibles || 0,
            cant_puertos: odfBObj.cant_puertos || 0,
            estado: Number(odfBObj.estado) || 0
          })
        }

        // Configurar opciones de cables incluyendo deshabilitados
        this.configurarCablesOptions()

        // FORZAR ACTUALIZACIÓN DE OPCIONES DE HILOS
        await this.updateHilosOptions()

        // Actualizar puertos ocupados
        this.actualizarPuertosOcupados('A')
        this.actualizarPuertosOcupados('B')

        this.validateNumHiloInicio()
        this.validateODFsAlerta()
      } else {
        // Código para nuevo registro...
        this.fields = {
          cable_id: null,
          odf_a_id: null,
          odf_b_id: null,
          num_hilo_inicio: null,
          cant_hilos: null,
          num_pto_inicio_a: null,
          num_pto_inicio_b: null
        }
        this.hilosOptions = []
        this.hilosDisabled = true
        this.odfAAlerta = ''
        this.odfBAlerta = ''
        this.hilosInfo = ''
        this.puertosOcupadosMap = { A: new Set(), B: new Set() }
        this.cableError = this.hilosError = this.numHiloInicioError = ''

        // En nuevo registro, permitir ajustes desde el inicio
        this.haHabidoCambios = true

        this.configurarCablesOptions()
        this.hilosOptions = []
        this.hilosDisabled = false
      }

      await this.updateHilosOptions()
      this.$nextTick(() => this.$refs.form && this.$refs.form.resetValidation())
    },

    async cargarTodasLasConexiones () {
      try {
        // Obtener TODAS las conexiones sin paginación
        const response = await ConexionCableOdfService.get({
          page: 1,
          itemsPerPage: 1000 // Número grande para obtener todas
        })

        let conexiones = []

        // Manejar diferentes formatos de respuesta
        if (response?.data?.items && Array.isArray(response.data.items)) {
          conexiones = response.data.items
        } else if (response?.data?.results && Array.isArray(response.data.results)) {
          conexiones = response.data.results
        } else if (Array.isArray(response?.data)) {
          conexiones = response.data
        } else {
          console.error('❌ Formato de respuesta no reconocido:', response?.data)
          conexiones = []
        }
        this.todasLasConexiones = conexiones
        // Actualizar mapas inmediatamente
        this.actualizarHilosOcupados()
        return conexiones
      } catch (error) {
        console.error('❌ Error al cargar conexiones:', error)
        this.todasLasConexiones = []
        return []
      }
    },

    configurarCablesOptions () {
      // Incluir todos los cables, no solo los habilitados
      const todosLosCables = this.CABLES_DISPONIBLES || []
      const cableActual = todosLosCables.find(c => Number(c.id) === Number(this.fields.cable_id))

      let options = []

      // Si hay un cable actual, agregarlo primero
      if (cableActual) {
        options.push({
          value: cableActual.id,
          text: this.formatearCableTexto(cableActual),
          tipo: cableActual.tipo?.tipo || cableActual.tipo,
          cantHilos: cableActual.cant_hilos,
          hilosDisponibles: cableActual.hilos_disponibles || 0,
          estado: cableActual.estado || 0
        })
      }

      // Agregar el resto de cables
      const otrosCables = todosLosCables
        .filter(c => !cableActual || Number(c.id) !== Number(cableActual.id))
        .map(c => ({
          value: c.id,
          text: this.formatearCableTexto(c),
          tipo: c.tipo?.tipo || c.tipo,
          cantHilos: c.cant_hilos,
          hilosDisponibles: c.hilos_disponibles || 0,
          estado: c.estado || 0
        }))

      this.cablesOptions = [...options, ...otrosCables]
    },

    // Método para formatear texto del cable
    formatearCableTexto (cable) {
      const codigo = cable.codigo || ''
      const tipo = cable.tipo?.tipo || cable.tipo || ''
      const cantHilos = cable.cant_hilos || 0
      const hilosDisponibles = cable.hilos_disponibles || 0
      const estado = cable.estado || 0

      let texto = codigo
      if (tipo) texto += ` (${tipo})`
      if (cantHilos) texto += ` — Total: ${cantHilos} hilos`
      if (hilosDisponibles !== undefined) texto += ` — Disponibles: ${hilosDisponibles}`
      if (estado !== 1) texto += ' [DESHABILITADO]'

      return texto
    },

    // Nuevo método para actualizar todos los puertos ocupados
    actualizarTodosLosPuertosOcupados () {
      if (this.fields.odf_a_id) {
        this.actualizarPuertosOcupados('A')
      }
      if (this.fields.odf_b_id) {
        this.actualizarPuertosOcupados('B')
      }
    },

    // Método: Actualizar puertos ocupados para un ODF específico
    actualizarPuertosOcupados (tipo) {
      const odfId = tipo === 'A' ? this.fields.odf_a_id : this.fields.odf_b_id

      if (!odfId) {
        this.puertosOcupadosMap[tipo] = new Set()
        return
      }

      // Limpiar el set actual
      this.puertosOcupadosMap[tipo] = new Set()

      // Si no hay conexiones, no hacer nada
      if (!this.todasLasConexiones || this.todasLasConexiones.length === 0) {
        return
      }

      // Filtrar conexiones para este ODF
      const conexionesDelOdf = this.todasLasConexiones.filter(conexion => {
        const odfAId = conexion.odf_a_id || conexion.odf_a?.id
        const odfBId = conexion.odf_b_id || conexion.odf_b?.id
        return Number(odfAId) === Number(odfId) || Number(odfBId) === Number(odfId)
      })
      // Excluir la conexión actual si estamos editando
      const conexionesFiltradas = conexionesDelOdf.filter(conexion => {
        const esConexionActual = !this.isNewRecord &&
          (Number(conexion.id) === Number(this.editedId))
        // En modo edición, excluir la conexión actual si no ha habido cambios
        if (esConexionActual && !this.haHabidoCambios) {
          return false
        }
        return true
      })

      // Llenar puertos ocupados
      conexionesFiltradas.forEach(conexion => {
        const odfAId = conexion.odf_a_id || conexion.odf_a?.id
        const numPtoInicioA = conexion.num_pto_inicio_a
        const numPtoInicioB = conexion.num_pto_inicio_b
        const cantidadHilos = conexion.cant_hilos
        // Determinar si este ODF es A o B en la conexión
        const esODFA = Number(odfAId) === Number(odfId)
        // Ahora SÍ usamos odfBId para determinar qué puerto de inicio usar
        const inicioPuerto = esODFA ? numPtoInicioA : numPtoInicioB
        if (inicioPuerto && cantidadHilos) {
          const inicio = Number(inicioPuerto)
          const fin = inicio + Number(cantidadHilos) - 1
          for (let puerto = inicio; puerto <= fin; puerto++) {
            this.puertosOcupadosMap[tipo].add(puerto)
          }
        }
      })
    },

    async updateHilosOptions () {
      const selId = this.fields.cable_id
      const cable = (this.CABLES_DISPONIBLES || []).find(c => Number(c.id) === Number(selId))

      if (!cable) {
        if (!this.isNewRecord && this.fields.cant_hilos) {
          // En modo edición, mostrar al menos el valor actual
          this.hilosOptions = [{ value: this.fields.cant_hilos, label: String(this.fields.cant_hilos) }]
          this.hilosDisabled = true
        } else {
          this.hilosOptions = []
          this.hilosDisabled = true
        }
        return
      }

      try {
        if (!this.isNewRecord) {
          const totalHilos = Number(cable.cant_hilos) || 0
          const opcionesEdicion = Array.from({ length: Math.max(totalHilos, 0) }, (_, i) => i + 1)
          this.hilosOptions = opcionesEdicion.map(n => ({ value: n, label: String(n) }))
          this.hilosDisabled = false
          return
        }

        const arr = await this.$store.dispatch('conexionCableOdf/getHilosDisponibles', cable)

        // En creación: solo hilos disponibles reales
        arr.sort((a, b) => a - b)

        this.hilosOptions = arr.map(n => ({ value: n, label: String(n) }))
        this.hilosDisabled = false
      } catch (e) {
        console.error('Error obteniendo hilos:', e)
        // En caso de error, al menos mostrar el valor actual en edición
        if (!this.isNewRecord && this.fields.cant_hilos) {
          this.hilosOptions = [{ value: this.fields.cant_hilos, label: String(this.fields.cant_hilos) }]
          this.hilosDisabled = true
        }
      }
    },

    // Actualizar hilos ocupados por cable
    actualizarHilosOcupados () {
      // Limpiar el mapa anterior
      this.hilosOcupadosMap = {}

      if (!this.todasLasConexiones || this.todasLasConexiones.length === 0) {
        return
      }
      this.todasLasConexiones.forEach(conexion => {
        const cableId = conexion.cable_id || conexion.cable?.id
        const inicioHilo = conexion.num_hilo_inicio
        const cantidadHilos = conexion.cant_hilos

        // En modo edición, excluir la conexión actual si no ha habido cambios
        const esConexionActual = !this.isNewRecord &&
          (Number(conexion.id) === Number(this.editedId))

        const excluir = esConexionActual && !this.haHabidoCambios

        if (excluir) {
          return
        }

        if (!cableId || !inicioHilo || !cantidadHilos) {
          console.warn(`❌ Conexión ${conexion.id} tiene datos de hilos inválidos:`, {
            cableId,
            inicioHilo,
            cantidadHilos
          })
          return
        }

        // Inicializar Set para este cable si no existe
        const key = Number(cableId)
        if (!this.hilosOcupadosMap[key]) {
          this.hilosOcupadosMap[key] = new Set()
        }

        // Agregar todos los hilos ocupados en esta conexión
        const finHilo = Number(inicioHilo) + Number(cantidadHilos) - 1
        const inicio = Number(inicioHilo)
        for (let hilo = inicio; hilo <= finHilo; hilo++) {
          this.hilosOcupadosMap[key].add(hilo)
        }
      })
    },

    // Validar hilos ocupados en el rango seleccionado
    validarHilosOcupados () {
      const cableId = this.fields.cable_id
      const numHiloInicio = Number(this.fields.num_hilo_inicio)
      const cantHilos = Number(this.fields.cant_hilos)

      // Resetear error
      this.numHiloInicioError = ''

      // En modo edición sin cambios, NO validar hilos ocupados
      if (!this.isNewRecord && !this.haHabidoCambios) {
        return
      }

      // Validaciones básicas
      if (!numHiloInicio) {
        this.numHiloInicioError = 'Número de hilo inicio obligatorio'
        return
      }

      if (!cableId) {
        this.numHiloInicioError = 'Primero seleccione un cable'
        return
      }

      if (!cantHilos) {
        this.numHiloInicioError = 'Primero seleccione la cantidad de hilos'
        return
      }

      // Validar contra el cable seleccionado
      const cable = (this.CABLES_DISPONIBLES || []).find(c => Number(c.id) === Number(cableId))
      if (cable) {
        const hiloFinal = numHiloInicio + cantHilos - 1
        if (hiloFinal > cable.cant_hilos) {
          this.numHiloInicioError = `❌ El rango de hilos ${numHiloInicio}-${hiloFinal} excede la cantidad total de hilos del cable (${cable.cant_hilos}).`
          return
        }
      }

      // Validar hilos ocupados
      const hilosOcupadosEnRango = this.obtenerHilosOcupadosEnRango()

      if (hilosOcupadosEnRango.length > 0) {
        const msg = `❌ El rango de hilos ${numHiloInicio}-${numHiloInicio + cantHilos - 1} contiene ${hilosOcupadosEnRango.length} hilo(s) ocupado(s): ${hilosOcupadosEnRango.join(', ')}`
        this.numHiloInicioError = msg
      } else {
      }
    },

    // Obtener hilos ocupados en el rango seleccionado
    obtenerHilosOcupadosEnRango () {
      const cableId = Number(this.fields.cable_id)
      const numHiloInicio = Number(this.fields.num_hilo_inicio)
      const cantHilos = Number(this.fields.cant_hilos)
      if (!cableId || !numHiloInicio || !cantHilos) {
        return []
      }

      const hilosOcupados = this.hilosOcupadosMap[cableId]
      if (!hilosOcupados || hilosOcupados.size === 0) {
        return []
      }

      const inicio = numHiloInicio
      const fin = inicio + cantHilos - 1
      // Obtener todos los hilos ocupados en el rango
      const hilosOcupadosEnRango = []
      for (let hilo = inicio; hilo <= fin; hilo++) {
        if (hilosOcupados.has(hilo)) {
          hilosOcupadosEnRango.push(hilo)
        }
      }
      return hilosOcupadosEnRango
    },

    validateNumHiloInicio () {
      const num = Number(this.fields.num_hilo_inicio) || 0
      const cable = (this.CABLES_DISPONIBLES || []).find(c => Number(c.id) === Number(this.fields.cable_id))
      if (cable && num > cable.cant_hilos) {
        this.numHiloInicioError = `?? Número de hilo inicio (${num}) excede la cantidad total de hilos del cable (${cable.cant_hilos}).`
      } else {
        this.numHiloInicioError = ''
      }
    },

    validateODFsAlerta () {
      this.validarHilosODF('A')
      this.validarHilosODF('B')
    },

    onChangeODF (tipo) {
      // Forzar validación inmediata cuando cambia un ODF
      this.$nextTick(() => {
        setTimeout(() => {
          this.validarHilosODF(tipo)
          this.actualizarPuertosOcupados(tipo)
        }, 100)
      })
    },

    odfsOptionsFiltered (tipo) {
      const otroOdfId = tipo === 'A' ? this.fields.odf_b_id : this.fields.odf_a_id
      const actualId = tipo === 'A' ? this.fields.odf_a_id : this.fields.odf_b_id

      // Usar todos los ODFs disponibles en el estado
      const todosLosOdFs = this.odfsOptions

      return todosLosOdFs
        .map(o => {
          const estadoNumerico = Number(o.estado) || 0
          const esElOtroOdfSeleccionado = Number(otroOdfId) === Number(o.value)
          const esOdfActual = !this.isNewRecord && Number(actualId) === Number(o.value)
          const tienePuertosDisponibles = (o.puertos_disponibles_conexion ?? o.puertos_disponibles ?? 0) > 0

          // Determinar si el ODF debe mostrarse
          let mostrar = true

          // Reglas de filtrado:
          // 1. Si es el otro ODF seleccionado → NO mostrar
          if (esElOtroOdfSeleccionado) {
            mostrar = false
          } else if (this.isNewRecord) {
            if (estadoNumerico !== 1 || !tienePuertosDisponibles) {
              mostrar = false
            }
          } else {
            if (!esOdfActual && estadoNumerico !== 1) {
              mostrar = false
            }
            // En edición, permitir ODFs sin puertos (excepto el actual)
          }

          return {
            ...o,
            estado: estadoNumerico,
            ocupado: false,
            disabled: !mostrar,
            sinPuertos: !tienePuertosDisponibles,
            esOdfActual
          }
        })
        // Filtrar solo los que se deben mostrar
        .filter(o => !o.disabled || o.esOdfActual)
        // Ordenar: ODFs actuales primero, luego por código
        .sort((a, b) => {
          if (a.esOdfActual && !b.esOdfActual) return -1
          if (!a.esOdfActual && b.esOdfActual) return 1
          return a.text.localeCompare(b.text)
        })
    },

    async checkPuertoOcupado (tipo) {
      const odfId = tipo === 'A' ? this.fields.odf_a_id : this.fields.odf_b_id
      const numPtoInicio = Number(tipo === 'A' ? this.fields.num_pto_inicio_a : this.fields.num_pto_inicio_b)
      const cantHilos = Number(this.fields.cant_hilos) || 0

      if (!numPtoInicio) {
        const msg = 'Número de puerto inicio obligatorio'
        if (tipo === 'A') {
          this.numPtoInicioAError = msg
        } else {
          this.numPtoInicioBError = msg
        }
        return
      }

      if (numPtoInicio < 1) {
        const msg = 'El número de puerto debe ser mayor a 0'
        if (tipo === 'A') {
          this.numPtoInicioAError = msg
        } else {
          this.numPtoInicioBError = msg
        }
        return
      }

      if (!odfId) {
        const msg = 'Primero seleccione un ODF'
        if (tipo === 'A') {
          this.numPtoInicioAError = msg
        } else {
          this.numPtoInicioBError = msg
        }
        return
      }

      if (!cantHilos) {
        const msg = 'Primero seleccione la cantidad de hilos'
        if (tipo === 'A') {
          this.numPtoInicioAError = msg
        } else {
          this.numPtoInicioBError = msg
        }
        return
      }

      const odf = (this.ODFS_DISPONIBLES || []).find(o => Number(o.id) === Number(odfId))

      const puertoFinal = numPtoInicio + cantHilos - 1
      if (odf && puertoFinal > odf.cant_puertos) {
        const msg = `?? El cable ocupa hasta el puerto ${puertoFinal} según la cantidad de hilos seleccionada, excediendo el total (${odf.cant_puertos}) del ODF seleccionado.`
        if (tipo === 'A') {
          this.numPtoInicioAError = msg
        } else {
          this.numPtoInicioBError = msg
        }
        return
      }

      // Validar puertos ocupados en el rango usando el mapa actualizado
      const puertosOcupados = tipo === 'A' ? this.puertosOcupadosEnRangoA : this.puertosOcupadosEnRangoB

      if (puertosOcupados.length > 0) {
        const msg = `?? El rango de puertos ${numPtoInicio}-${puertoFinal} contiene ${puertosOcupados.length} puerto(s) ocupado(s): ${puertosOcupados.join(', ')}`
        if (tipo === 'A') {
          this.numPtoInicioAError = msg
        } else {
          this.numPtoInicioBError = msg
        }
        return
      }

      if (tipo === 'A') {
        this.numPtoInicioAError = ''
      } else {
        this.numPtoInicioBError = ''
      }
    },

    onPuertoInicioChange (tipo) {
      this.checkPuertoOcupado(tipo)
    },

    onPuertoInicioBlur (tipo) {
      this.checkPuertoOcupado(tipo)
    },

    validarHilosODF (tipo) {
      // Obtener información actualizada de los ODFs
      const odfA = (this.ODFS_DISPONIBLES || []).find(o => Number(o.id) === Number(this.fields.odf_a_id))
      const odfB = (this.ODFS_DISPONIBLES || []).find(o => Number(o.id) === Number(this.fields.odf_b_id))
      const cantHilosActual = Number(this.fields.cant_hilos) || 0

      // --- NUEVO: Verificar si los ODFs están habilitados ---
      const odfAHabilitado = odfA && Number(odfA.estado) === 1
      const odfBHabilitado = odfB && Number(odfB.estado) === 1

      // Si alguno de los ODFs no está habilitado, no hacer ajuste automático
      if (!odfAHabilitado || !odfBHabilitado) {
        const msgA = odfA
          ? (Number(odfA.estado) === 1
            ? `ODF A: ${odfA.puertos_disponibles || 0} puertos libres disponibles`
            : 'ODF A: Deshabilitado')
          : 'ODF A: No seleccionado'

        const msgB = odfB
          ? (Number(odfB.estado) === 1
            ? `ODF B: ${odfB.puertos_disponibles || 0} puertos libres disponibles`
            : 'ODF B: Deshabilitado')
          : 'ODF B: No seleccionado'

        this.odfAAlerta = msgA
        this.odfBAlerta = msgB
        return
      }

      // Solo continuar con el ajuste automático si ambos ODFs están habilitados
      const puertosLibresA = odfA ? odfA.puertos_disponibles || 0 : 0
      const puertosLibresB = odfB ? odfB.puertos_disponibles || 0 : 0
      // --- FIN NUEVO ---

      // Asegurar que existe el timestamp en data()
      if (this.ultimoAjusteHilos === undefined) {
        this.ultimoAjusteHilos = 0
      }

      // Si no tenemos ambos ODFs, mostrar información básica
      if (!odfA || !odfB) {
        const odfActual = tipo === 'A' ? odfA : odfB
        if (odfActual) {
          const estado = Number(odfActual.estado) || 0
          const puertosLibres = odfActual.puertos_disponibles || 0

          let msg = ''
          if (estado === 1) {
            msg = puertosLibres > 0
              ? `ODF ${tipo}: ${puertosLibres} puertos libres disponibles`
              : `ODF ${tipo}: Sin puertos disponibles`
          } else {
            msg = `ODF ${tipo}: Deshabilitado`
          }

          if (tipo === 'A') this.odfAAlerta = msg
          else this.odfBAlerta = msg
        }
        return
      }

      // Encontrar el ODF con menos puertos disponibles (el límite)
      const puertosMinimos = Math.min(puertosLibresA, puertosLibresB)
      const odfLimitante = puertosLibresA <= puertosLibresB ? 'A' : 'B'

      // Permitir ajuste automático si es nuevo registro o hay cambios
      const permitirAjuste = this.isNewRecord || this.haHabidoCambios

      // Verificar si aplica ajuste automático
      if (cantHilosActual > 0 && cantHilosActual > puertosMinimos && puertosMinimos > 0 && permitirAjuste) {
        // Guardar valor anterior
        const valorAnterior = this.fields.cant_hilos

        // Ajustar automáticamente la cantidad de hilos al mínimo disponible
        this.fields.cant_hilos = puertosMinimos

        // Marcar cambios si aplica
        if (!this.isNewRecord && valorAnterior !== puertosMinimos) {
          this.haHabidoCambios = true
        }

        // Marcar la hora del ajuste automático
        this.ultimoAjusteHilos = Date.now()

        // Mensajes por ODF
        const msgOdfA = puertosLibresA === puertosMinimos
          ? `⚠️ Cantidad de hilos ajustada a ${puertosMinimos} (máximo disponible en este ODF)`
          : `ODF A: ${puertosLibresA} puertos libres disponibles`

        const msgOdfB = puertosLibresB === puertosMinimos
          ? `⚠️ Cantidad de hilos ajustada a ${puertosMinimos} (máximo disponible en este ODF)`
          : `ODF B: ${puertosLibresB} puertos libres disponibles`

        this.odfAAlerta = msgOdfA
        this.odfBAlerta = msgOdfB

        // Asignar mensaje informativo y forzar render
        this.$nextTick(() => {
          this.hilosInfo = `⚠️ Cantidad ajustada automáticamente a ${puertosMinimos} hilos (límite del ODF ${odfLimitante})`
          this.$forceUpdate()
        })

        // Limpiar errores previos
        this.hilosError = ''

        // Forzar validaciones tras el ajuste
        this.$nextTick(() => {
          this.validarHilosOcupados()
          this.checkPuertoOcupado('A')
          this.checkPuertoOcupado('B')
          this.updateHilosOptions()
        })
      } else {
        const msgA = puertosLibresA > 0
          ? `ODF A: ${puertosLibresA} puertos libres disponibles`
          : `ODF A: Sin puertos disponibles`

        const msgB = puertosLibresB > 0
          ? `ODF B: ${puertosLibresB} puertos libres disponibles`
          : `ODF B: Sin puertos disponibles`

        this.odfAAlerta = msgA
        this.odfBAlerta = msgB

        // Evitar limpiar hilosInfo inmediatamente si el último ajuste fue hace < 2s
        const tiempoDesdeUltimoAjuste = Date.now() - this.ultimoAjusteHilos
        if (this.hilosInfo && this.hilosInfo.includes('ajustada automáticamente')) {
          if (tiempoDesdeUltimoAjuste > 2000) {
            this.hilosInfo = ''
          }
        }
      }
    },

    limpiarMensajeAjuste () {
      // Limpiar mensaje de ajuste solo si ya no aplica
      const odfA = (this.ODFS_DISPONIBLES || []).find(o => Number(o.id) === Number(this.fields.odf_a_id))
      const odfB = (this.ODFS_DISPONIBLES || []).find(o => Number(o.id) === Number(this.fields.odf_b_id))
      const cantHilos = Number(this.fields.cant_hilos) || 0

      const puertosLibresA = odfA ? odfA.puertos_disponibles || 0 : 0
      const puertosLibresB = odfB ? odfB.puertos_disponibles || 0 : 0

      // Si la cantidad de hilos es menor o igual a los puertos disponibles en ambos ODFs, limpiar mensaje
      if (cantHilos <= puertosLibresA && cantHilos <= puertosLibresB) {
        this.hilosInfo = ''
      }
    },

    goToNuevoOdf () {
      this.$emit('cancel')
      this.visibleProxy = false
      this.$router.push({ path: '/odf', query: { new: '1' } })
    },

    async saveForm () {
      if (!this.$refs.form.validate()) return

      // Validación final antes de guardar
      if (!this.conexionCompletaYValida) {
        this.$store.dispatch('showSnackbar', {
          message: 'No se puede guardar. Hay errores en el formulario o puertos ocupados.',
          color: 'error'
        })
        return
      }

      this.loading = true
      try {
        const payload = { ...this.fields }
        if (this.isNewRecord) await ConexionCableOdfService.create(payload)
        else await ConexionCableOdfService.update(this.editedId, payload)
        this.$emit('save', { insert: this.isNewRecord })
        this.visibleProxy = false
      } finally { this.loading = false }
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

.warning-light {
  background-color: #fffbf0;
  border-left: 4px solid #FFC107;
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

/* Los estilos del diagrama se mantienen igual */
.conexion-preview {
  border: 1px solid #e0e0e0;
  padding: 20px;
  border-radius: 12px;
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}

.conexion-diagrama-simplificado {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  min-height: 200px;
}

.odf-simplificado {
  flex: 0 0 250px;
  border: 2px solid #e0e0e0;
  border-radius: 12px;
  background: white;
  box-shadow: 0 4px 8px rgba(0,0,0,0.08);
  display: flex;
  flex-direction: column;
  transition: all 0.3s ease;
}

.odf-simplificado.odf-incompleto {
  opacity: 0.7;
  border-style: dashed;
  background: #fafafa;
}

.odf-header-simplificado {
  padding: 12px 16px;
  color: white;
  border-radius: 10px 10px 0 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.odf-header-simplificado.primary {
  background: linear-gradient(135deg, #2196F3, #1976D2);
}

.odf-header-simplificado.secondary {
  background: linear-gradient(135deg, #FF9800, #F57C00);
}

.odf-content-simplificado {
  padding: 16px;
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.odf-info-simplificado {
  text-align: left;
}

.odf-contenedor-superior {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.circulo-odf {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  flex-shrink: 0;
}

.circulo-odf.azul {
  background: linear-gradient(135deg, #2196F3, #1976D2);
  box-shadow: 0 2px 4px rgba(33, 150, 243, 0.3);
}

.circulo-odf.naranja {
  background: linear-gradient(135deg, #FF9800, #F57C00);
  box-shadow: 0 2px 4px rgba(255, 152, 0, 0.3);
}

.odf-datos {
  flex: 1;
}

.odf-name-simplificado {
  font-weight: bold;
  font-size: 16px;
  color: #333;
  margin-bottom: 2px;
}

.odf-details-simplificado {
  font-size: 12px;
  color: #666;
}

.odf-placeholder-simplificado {
  font-style: italic;
  color: #9E9E9E;
  text-align: center;
  padding: 20px 0;
}

.puertos-info-simplificado {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid #f0f0f0;
}

.puertos-rango {
  font-size: 13px;
  font-weight: 500;
  color: #2196F3;
  margin-bottom: 4px;
}

.puertos-ocupados {
  font-size: 11px;
  color: #f44336;
  font-weight: 500;
}

.conexion-central-simplificada {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  position: relative;
}

.contenedor-linea-completa {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  max-width: 300px;
  position: relative;
}

.contenedor-linea-incompleta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  max-width: 300px;
}

.circulo-extremo {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  flex-shrink: 0;
}

.circulo-extremo.azul {
  background: linear-gradient(135deg, #2196F3, #1976D2);
  box-shadow: 0 2px 4px rgba(33, 150, 243, 0.3);
}

.circulo-extremo.naranja {
  background: linear-gradient(135deg, #FF9800, #F57C00);
  box-shadow: 0 2px 4px rgba(255, 152, 0, 0.3);
}

.linea-conexion-simplificada {
  flex: 1;
  height: 3px;
  background: linear-gradient(90deg, #2196F3, #FF9800);
  border-radius: 2px;
  position: relative;
  animation: pulseLinea 2s ease-in-out infinite;
  margin: 0 8px;
}

@keyframes pulseLinea {
  0%, 100% {
    opacity: 0.7;
  }
  50% {
    opacity: 1;
  }
}

.linea-placeholder {
  flex: 1;
  height: 2px;
  background: #e0e0e0;
  border-radius: 1px;
  border: 1px dashed #bdbdbd;
}

.linea-advertencia {
  background: linear-gradient(90deg, #2196F3, #FF9800, #F57C00) !important;
  animation: pulseAdvertencia 2s ease-in-out infinite !important;
}

@keyframes pulseAdvertencia {
  0%, 100% {
    opacity: 0.5;
  }
  50% {
    opacity: 1;
  }
}

.linea-normal {
  background: linear-gradient(90deg, #2196F3, #FF9800);
  animation: pulseLinea 2s ease-in-out infinite;
}

.cable-info-simplificado {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: white;
  border-radius: 8px;
  border: 1px solid #e0e0e0;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.cable-details-simplificado {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.cable-name-simplificado {
  font-weight: bold;
  font-size: 13px;
  color: #333;
}

.hilo-details-simplificado {
  font-size: 11px;
  color: #666;
}

.hilos-ocupados-warning {
  font-size: 10px;
  font-weight: 500;
}

.cable-placeholder-simplificado {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: #fafafa;
  border-radius: 8px;
  border: 1px dashed #e0e0e0;
  color: #9E9E9E;
  font-size: 13px;
}

.success-message {
  padding: 12px;
  background: rgba(76, 175, 80, 0.1);
  border-radius: 8px;
  border: 1px solid rgba(76, 175, 80, 0.3);
}

.info-message {
  padding: 12px;
  background: rgba(33, 150, 243, 0.1);
  border-radius: 8px;
  border: 1px solid rgba(33, 150, 243, 0.3);
}

.text-caption.red--text {
  font-size: 13px;
}
.text-caption.blue--text {
  font-size: 13px;
}
.text-caption.green--text {
  font-size: 13px;
  font-weight: 500;
}
</style>
