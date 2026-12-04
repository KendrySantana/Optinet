<template>
  <v-dialog v-model="visibleProxy" scrollable persistent max-width="1000px">
    <v-card class="form-card">
      <v-card-title class="title primary white--text">
        <v-icon left color="white">mdi-link-plus</v-icon>
        {{ title }}
        <v-spacer></v-spacer>
        <v-switch
          v-if="!isNewRecord && !readOnly"
          v-model="fields.estado"
          :label="fields.estado ? 'Habilitado' : 'Deshabilitado'"
          :disabled="loading"
          color="white"
          class="ma-0"
          hide-details
        />
        <span v-else-if="!isNewRecord" class="white--text caption">
          Estado: {{ fields.estado ? 'Habilitado' : 'Deshabilitado' }}
        </span>
      </v-card-title>

      <v-divider />

      <v-card-text class="form-content">
        <v-form ref="form" lazy-validation>
          <v-container fluid class="pa-4">
            <!-- SECCIÓN INFORMACIÓN BÁSICA -->
            <v-row class="section-border primary-light">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title primary--text">
                  <v-icon small color="primary" class="mr-2">mdi-information</v-icon>
                  Información del Enlace
                </h3>
              </v-col>

              <!-- Código de Enlace -->
              <v-col cols="12" md="6" class="pt-0">
                <v-text-field
                  v-model="fields.codigo_enlace"
                  label="Código de Enlace *"
                  outlined
                  dense
                  :rules="[codigoRule]"
                  required
                  prepend-inner-icon="mdi-tag"
                  color="primary"
                  :readonly="readOnly"
                  :disabled="readOnly"
                  :error-messages="fieldErrors.codigo_enlace || []"
                />
              </v-col>

              <!-- Servicio -->
              <v-col cols="12" md="6" class="pt-0">
                <v-autocomplete
                  v-model="fields.servicio_id"
                  :items="servicios"
                  item-text="descripcion"
                  item-value="id"
                  label="Servicio"
                  outlined
                  dense
                  clearable
                  :loading="loadingServicios"
                  :error-messages="fieldErrors.servicio_id || []"
                  prepend-inner-icon="mdi-wan"
                  color="primary"
                  :readonly="readOnly"
                  :disabled="readOnly"
                  :filter="filtrarServicio"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.descripcion }}</v-list-item-title>
                    </v-list-item-content>
                  </template>
                </v-autocomplete>
              </v-col>
            </v-row>

            <!-- SECCIÓN CONFIGURACIÓN DE PUERTOS -->
            <v-row class="section-border success-light mt-4">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title success--text">
                  <v-icon small color="success" class="mr-2">mdi-connection</v-icon>
                  Configuración de Puertos
                </h3>
              </v-col>

              <!-- Lista de Cuartos Extremo A -->
              <v-col cols="12" md="6" class="pt-0">
                <v-autocomplete
                  v-model="cuartoExtremoAId"
                  :items="cuartos"
                  item-text="codigo"
                  item-value="id"
                  label="Cuarto de Comunicaciones Extremo A"
                  outlined
                  dense
                  clearable
                  :loading="loadingCuartos"
                  prepend-inner-icon="mdi-door"
                  color="primary"
                  :readonly="readOnly"
                  :disabled="readOnly"
                  @change="filtrarPuertosPorCuarto('A')"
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

              <!-- Lista de Cuartos Extremo B -->
              <v-col cols="12" md="6" class="pt-0">
                <v-autocomplete
                  v-model="cuartoExtremoBId"
                  :items="cuartos"
                  item-text="codigo"
                  item-value="id"
                  label="Cuarto de Comunicaciones Extremo B"
                  outlined
                  dense
                  clearable
                  :loading="loadingCuartos"
                  prepend-inner-icon="mdi-door"
                  color="primary"
                  :readonly="readOnly"
                  :disabled="readOnly"
                  @change="filtrarPuertosPorCuarto('B')"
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

              <!-- Puerto FO de Activo en Extremo A -->
              <v-col cols="12" md="6" class="pt-0">
                <div class="d-flex justify-end mb-2">
                  <v-btn
                    v-if="!readOnly"
                    small
                    color="primary"
                    text
                    @click="openPuertoFoForm('A')"
                    :disabled="loadingPuertos"
                  >
                    <v-icon left small>mdi-plus-circle</v-icon>
                    Agregar puerto
                  </v-btn>
                </div>
                <v-autocomplete
                  v-model="fields.puerto_fo_extremo_a_id"
                  :items="puertosFoDisponibles('A')"
                  :item-text="getPuertoText"
                  item-value="id"
                  label="Puerto FO de Activo en Extremo A *"
                  outlined
                  dense
                  clearable
                  :loading="loadingPuertos"
                  :rules="readOnly ? [] : [v => !!v || 'El puerto A es obligatorio']"
                  :required="!readOnly"
                  :error-messages="fieldErrors.puerto_fo_extremo_a_id || []"
                  prepend-inner-icon="mdi-arrow-right"
                  color="primary"
                  :readonly="readOnly"
                  :disabled="readOnly || !cuartoExtremoAId"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ getPuertoText(item) }}</v-list-item-title>
                      <v-list-item-subtitle class="success--text" v-if="item.estado === 1">
                        Disponible
                      </v-list-item-subtitle>
                      <v-list-item-subtitle class="warning--text" v-else-if="item.estado === 2">
                        En uso
                      </v-list-item-subtitle>
                      <v-list-item-subtitle class="error--text" v-else>
                        Deshabilitado
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                </v-autocomplete>
              </v-col>

              <!-- Puerto FO de Activo en Extremo B -->
              <v-col cols="12" md="6" class="pt-0">
                <div class="d-flex justify-end mb-2">
                  <v-btn
                    v-if="!readOnly"
                    small
                    color="primary"
                    text
                    @click="openPuertoFoForm('B')"
                    :disabled="loadingPuertos"
                  >
                    <v-icon left small>mdi-plus-circle</v-icon>
                    Agregar puerto
                  </v-btn>
                </div>
                <v-autocomplete
                  v-model="fields.puerto_fo_extremo_b_id"
                  :items="puertosFoDisponibles('B')"
                  :item-text="getPuertoText"
                  item-value="id"
                  label="Puerto FO de Activo en Extremo B *"
                  outlined
                  dense
                  clearable
                  :loading="loadingPuertos"
                  :rules="readOnly ? [] : [v => !!v || 'El puerto B es obligatorio']"
                  :required="!readOnly"
                  :error-messages="fieldErrors.puerto_fo_extremo_b_id || []"
                  prepend-inner-icon="mdi-arrow-left"
                  color="primary"
                  :readonly="readOnly"
                  :disabled="readOnly || !cuartoExtremoBId"
                  class="flex-grow-1"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ getPuertoText(item) }}</v-list-item-title>
                      <v-list-item-subtitle class="success--text" v-if="item.estado === 1">
                        Disponible
                      </v-list-item-subtitle>
                      <v-list-item-subtitle class="warning--text" v-else-if="item.estado === 2">
                        En uso
                      </v-list-item-subtitle>
                      <v-list-item-subtitle class="error--text" v-else>
                        Deshabilitado
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                </v-autocomplete>
              </v-col>

              <puerto-fo-form
                v-if="showPuertoFoForm"
                :visible="showPuertoFoForm"
                :is-new-record="true"
                :value="null"
                @save="onPuertoFoCreated"
                @cancel="showPuertoFoForm = false"
              />

              <!-- Información de validación -->
              <v-col cols="12" class="pt-0">
                <v-alert
                  v-if="fields.puerto_fo_extremo_a_id && fields.puerto_fo_extremo_b_id && fields.puerto_fo_extremo_a_id === fields.puerto_fo_extremo_b_id"
                  type="error"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  Los puertos A y B no pueden ser el mismo
                </v-alert>
                <v-alert
                  v-else-if="enlaceCompleto"
                  type="success"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-check-circle</v-icon>
                  Enlace configurado correctamente
                </v-alert>
                <v-alert
                  v-else
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-information</v-icon>
                  Complete todos los campos para configurar el enlace
                </v-alert>
              </v-col>
            </v-row>

            <!-- DIAGRAMA VISUAL DEL ENLACE - MODIFICADO -->
            <v-row class="section-border warning-light mt-4" v-if="mostrarDiagrama">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title warning--text">
                  <v-icon small color="warning" class="mr-2">mdi-chart-line</v-icon>
                  Vista Previa del Enlace
                </h3>
              </v-col>

              <v-col cols="12" class="pt-0">
                <div class="diagrama-enlace pa-4">
                  <v-card outlined>
                    <v-card-text class="text-center">
                      <svg
                        :width="svgWidth"
                        :height="svgHeight"
                        style="display: block; margin: 0 auto; border: 1px solid #e0e0e0; border-radius: 8px; background: #fafafa;"
                      >
                        <!-- Cuarto A -->
                        <g v-if="cuartoA">
                          <rect
                            :x="30"
                            :y="svgHeight/2 - 60"
                            width="90"
                            height="30"
                            rx="5"
                            fill="#bbdefb"
                            stroke="#2196f3"
                            stroke-width="1"
                          />
                          <text
                            :x="75"
                            :y="svgHeight/2 - 45"
                            font-size="10"
                            text-anchor="middle"
                            fill="#1565c0"
                            font-weight="bold"
                          >
                            {{ cuartoA.codigo }}
                          </text>
                          <text
                            :x="75"
                            :y="svgHeight/2 - 35"
                            font-size="8"
                            text-anchor="middle"
                            fill="#1976d2"
                          >
                            Cuarto A
                          </text>
                        </g>

                        <!-- Puerto FO Extremo A -->
                        <g v-if="puertoA">
                          <image
                            :x="50"
                            :y="svgHeight/2 - 20"
                            width="50"
                            height="50"
                            :href="require('@/assets/puerto-fo-A-icon.png')"
                          />
                          <rect
                            :x="45"
                            :y="svgHeight/2 + 35"
                            width="60"
                            height="20"
                            rx="3"
                            fill="#2196f3"
                            stroke="#1976d2"
                            stroke-width="1"
                          />
                          <text
                            :x="75"
                            :y="svgHeight/2 + 48"
                            font-size="10"
                            text-anchor="middle"
                            fill="white"
                            font-weight="bold"
                          >
                            Puerto A
                          </text>
                          <text
                            :x="75"
                            :y="svgHeight/2 + 65"
                            font-size="9"
                            text-anchor="middle"
                            fill="#333"
                            font-weight="bold"
                          >
                            {{ getActivoCodigo(puertoA) }} - {{ puertoA.num_puerto }}
                          </text>
                        </g>

                        <!-- Línea de conexión A -> Servicio -->
                        <line
                          v-if="puertoA && servicio"
                          :x1="100"
                          :y1="svgHeight/2 + 10"
                          :x2="svgWidth/2 - 60"
                          :y2="svgHeight/2 + 10"
                          :stroke="fields.estado ? '#757575' : '#bdbdbd'"
                          stroke-width="2"
                          :stroke-dasharray="fields.estado ? '5,5' : '3,3'"
                        />

                        <!-- Servicio -->
                        <g v-if="servicio">
                          <image
                            :x="svgWidth/2 - 30"
                            :y="svgHeight/2 - 30"
                            width="60"
                            height="60"
                            :href="require('@/assets/servicio-icon.png')"
                          />
                          <rect
                            :x="svgWidth/2 - 40"
                            :y="svgHeight/2 + 35"
                            width="80"
                            height="20"
                            rx="3"
                            :fill="fields.estado ? '#4caf50' : '#9e9e9e'"
                            :stroke="fields.estado ? '#388e3c' : '#757575'"
                            stroke-width="1"
                          />
                          <text
                            :x="svgWidth/2"
                            :y="svgHeight/2 + 48"
                            font-size="11"
                            text-anchor="middle"
                            fill="white"
                            font-weight="bold"
                          >
                            Servicio
                          </text>
                          <text
                            :x="svgWidth/2"
                            :y="svgHeight/2 + 65"
                            font-size="9"
                            text-anchor="middle"
                            fill="#333"
                            font-weight="bold"
                            class="servicio-text"
                          >
                            {{ servicioDescripcionCorta }}
                          </text>
                        </g>

                        <!-- Línea de conexión Servicio -> B -->
                        <line
                          v-if="servicio && puertoB"
                          :x1="svgWidth/2 + 60"
                          :y1="svgHeight/2 + 10"
                          :x2="svgWidth - 100"
                          :y2="svgHeight/2 + 10"
                          :stroke="fields.estado ? '#757575' : '#bdbdbd'"
                          stroke-width="2"
                          :stroke-dasharray="fields.estado ? '5,5' : '3,3'"
                        />

                        <!-- Puerto FO Extremo B -->
                        <g v-if="puertoB">
                          <image
                            :x="svgWidth - 100"
                            :y="svgHeight/2 - 20"
                            width="50"
                            height="50"
                            :href="require('@/assets/puerto-fo-B-icon.png')"
                          />
                          <rect
                            :x="svgWidth - 105"
                            :y="svgHeight/2 + 35"
                            width="60"
                            height="20"
                            rx="3"
                            fill="#ff9800"
                            stroke="#f57c00"
                            stroke-width="1"
                          />
                          <text
                            :x="svgWidth - 75"
                            :y="svgHeight/2 + 48"
                            font-size="10"
                            text-anchor="middle"
                            fill="white"
                            font-weight="bold"
                          >
                            Puerto B
                          </text>
                          <text
                            :x="svgWidth - 75"
                            :y="svgHeight/2 + 65"
                            font-size="9"
                            text-anchor="middle"
                            fill="#333"
                            font-weight="bold"
                          >
                            {{ getActivoCodigo(puertoB) }} - {{ puertoB.num_puerto }}
                          </text>
                        </g>

                        <!-- Cuarto B -->
                        <g v-if="cuartoB">
                          <rect
                            :x="svgWidth - 120"
                            :y="svgHeight/2 - 60"
                            width="90"
                            height="30"
                            rx="5"
                            fill="#ffe0b2"
                            stroke="#ff9800"
                            stroke-width="1"
                          />
                          <text
                            :x="svgWidth - 75"
                            :y="svgHeight/2 - 45"
                            font-size="10"
                            text-anchor="middle"
                            fill="#e65100"
                            font-weight="bold"
                          >
                            {{ cuartoB.codigo }}
                          </text>
                          <text
                            :x="svgWidth - 75"
                            :y="svgHeight/2 - 35"
                            font-size="8"
                            text-anchor="middle"
                            fill="#f57c00"
                          >
                            Cuarto B
                          </text>
                        </g>

                        <!-- Línea principal del enlace (solo si está habilitado) -->
                        <line
                          v-if="enlaceCompleto && fields.estado"
                          :x1="100"
                          :y1="svgHeight/2 + 10"
                          :x2="svgWidth - 100"
                          :y2="svgHeight/2 + 10"
                          stroke="#e91e63"
                          stroke-width="3"
                          class="animated-line"
                        />

                        <!-- Flechas de dirección (solo si está habilitado) -->
                        <g v-if="enlaceCompleto && fields.estado">
                          <polygon
                            :points="flechaAPoints"
                            fill="#e91e63"
                          />
                          <polygon
                            :points="flechaBPoints"
                            fill="#e91e63"
                          />
                        </g>

                        <!-- Etiqueta del enlace (solo si está habilitado) -->
                        <g v-if="enlaceCompleto && fields.estado">
                          <rect
                            :x="svgWidth/2 - 40"
                            :y="svgHeight/2 - 80"
                            width="80"
                            height="20"
                            rx="10"
                            fill="#e91e63"
                            stroke="#c2185b"
                            stroke-width="1"
                          />
                          <text
                            :x="svgWidth/2"
                            :y="svgHeight/2 - 68"
                            font-size="10"
                            text-anchor="middle"
                            fill="white"
                            font-weight="bold"
                          >
                            Enlace Activo
                          </text>
                        </g>

                        <!-- Etiqueta de deshabilitado -->
                        <g v-if="enlaceCompleto && !fields.estado">
                          <rect
                            :x="svgWidth/2 - 50"
                            :y="svgHeight/2 - 80"
                            width="100"
                            height="20"
                            rx="10"
                            fill="#9e9e9e"
                            stroke="#757575"
                            stroke-width="1"
                          />
                          <text
                            :x="svgWidth/2"
                            :y="svgHeight/2 - 68"
                            font-size="10"
                            text-anchor="middle"
                            fill="white"
                            font-weight="bold"
                          >
                            Enlace Inactivo
                          </text>
                        </g>
                      </svg>

                      <!-- Mensaje de estado MODIFICADO -->
                      <transition name="fade">
                        <div v-if="enlaceCompleto && fields.estado" class="text-caption green--text mt-3">
                          ✅ Enlace completo y ACTIVO:
                          "{{ cuartoA ? cuartoA.codigo : '' }}" "{{ getActivoCodigo(puertoA) }}" "{{ puertoA ? puertoA.num_puerto : '' }}"
                          ↔
                          {{ servicio ? servicio.descripcion : '' }}
                          ↔
                          "{{ cuartoB ? cuartoB.codigo : '' }}" "{{ getActivoCodigo(puertoB) }}" "{{ puertoB ? puertoB.num_puerto : '' }}"
                        </div>
                        <div v-else-if="enlaceCompleto && !fields.estado" class="text-caption orange--text mt-3">
                          ⚠️ Enlace completo pero INACTIVO:
                          "{{ cuartoA ? cuartoA.codigo : '' }}" "{{ getActivoCodigo(puertoA) }}" "{{ puertoA ? puertoA.num_puerto : '' }}"
                          ↔
                          {{ servicio ? servicio.descripcion : '' }}
                          ↔
                          "{{ cuartoB ? cuartoB.codigo : '' }}" "{{ getActivoCodigo(puertoB) }}" "{{ puertoB ? puertoB.num_puerto : '' }}"
                        </div>
                        <div v-else-if="camposParciales" class="text-caption blue--text mt-3">
                          🔄 Selecciona todos los componentes para ver el enlace completo
                        </div>
                        <div v-else class="text-caption grey--text mt-3">
                          ⚡ Selecciona al menos un componente para ver la vista previa
                        </div>
                      </transition>
                    </v-card-text>
                  </v-card>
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
          @click="cancelForm()"
          :disabled="loading"
          class="mr-2"
        >
          <v-icon left>mdi-close</v-icon>
          {{ readOnly ? 'Cerrar' : 'Cancelar' }}
        </v-btn>
        <v-btn
          v-if="!readOnly"
          color="primary"
          :loading="loading"
          @click="saveForm()"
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
import enlaceService from '@/services/EnlaceService'
import servicioService from '@/services/ServicioService'
import puertoFoService from '@/services/PuertoFoService'
import cuartoService from '@/services/CuartoService'
import PuertoFoForm from '@/views/puertofo/PuertoFoForm'

export default {
  components: { PuertoFoForm },
  props: {
    visible: Boolean,
    isNewRecord: Boolean,
    editedId: Number,
    value: Object,
    readOnly: {
      type: Boolean,
      default: false
    }
  },
  data () {
    return {
      servicios: [],
      puertosFo: [],
      cuartos: [],
      showPuertoFoForm: false,
      puertoFormTipo: null, // 'A' o 'B',
      enlacesExistentes: [],
      loading: false,
      loadingServicios: false,
      loadingPuertos: false,
      loadingCuartos: false,
      loadingEnlaces: false,
      fields: {
        codigo_enlace: '',
        servicio_id: '',
        puerto_fo_extremo_a_id: '',
        puerto_fo_extremo_b_id: '',
        estado: true
      },
      fieldErrors: {},
      cuartoExtremoAId: null,
      cuartoExtremoBId: null,
      visibleProxy: false,
      svgWidth: 700,
      svgHeight: 280
    }
  },
  computed: {
    title () {
      if (this.readOnly) {
        return 'Visualizar Enlace'
      }
      return this.isNewRecord ? 'Nuevo Enlace' : 'Editar Enlace'
    },
    codigoRule () {
      return v => !!v || 'El código de enlace es obligatorio'
    },
    puertosFoDisponibles () {
      return (tipo) => {
        if (!this.puertosFo.length) return []

        const cuartoId = tipo === 'A' ? this.cuartoExtremoAId : this.cuartoExtremoBId

        const puertosOcupados = this.enlacesExistentes.map(enlace => [
          enlace.puerto_fo_extremo_a_id,
          enlace.puerto_fo_extremo_b_id
        ]).flat().filter(id => id !== null && id !== undefined)

        const otroExtremoId = tipo === 'A' ? this.fields.puerto_fo_extremo_b_id : this.fields.puerto_fo_extremo_a_id
        const otroPuerto = this.puertosFo.find(p => p.id === otroExtremoId)
        const activoOtroExtremo = this.activoIdDePuerto(otroPuerto)

        return this.puertosFo.filter(puerto => {
          if (!this.isNewRecord) {
            const esPuertoActual =
              (tipo === 'A' && puerto.id === this.fields.puerto_fo_extremo_a_id) ||
              (tipo === 'B' && puerto.id === this.fields.puerto_fo_extremo_b_id)

            if (esPuertoActual) return true
          }

          const mismoPuerto = otroExtremoId && puerto.id === otroExtremoId
          if (mismoPuerto) return false

          const mismoActivo = activoOtroExtremo && this.activoIdDePuerto(puerto) === activoOtroExtremo
          if (mismoActivo) return false

          if (puertosOcupados.includes(puerto.id)) return false

          if (cuartoId && puerto.cuarto_id !== cuartoId) return false

          // 0 = deshabilitado, 2 = en uso por otro enlace.
          if (puerto.estado === 0 || puerto.estado === 2) return false

          const activoDeshabilitado =
            puerto.activo_estado === 0 ||
            (puerto.activo && typeof puerto.activo === 'object' && puerto.activo.estado === 0)
          if (activoDeshabilitado) return false

          return true
        })
      }
    },
    puertoA () {
      return this.puertosFo.find(p => p.id === this.fields.puerto_fo_extremo_a_id)
    },
    puertoB () {
      return this.puertosFo.find(p => p.id === this.fields.puerto_fo_extremo_b_id)
    },
    servicio () {
      return this.servicios.find(s => s.id === this.fields.servicio_id)
    },
    servicioDescripcionCorta () {
      if (!this.servicio) return ''
      const desc = this.servicio.descripcion || ''
      return desc.length > 12 ? desc.substring(0, 12) + '...' : desc
    },
    cuartoA () {
      if (this.cuartoExtremoAId) {
        return this.cuartos.find(c => c.id === this.cuartoExtremoAId)
      }
      if (this.puertoA && this.puertoA.cuarto_id) {
        return this.cuartos.find(c => c.id === this.puertoA.cuarto_id)
      }
      return null
    },
    cuartoB () {
      if (this.cuartoExtremoBId) {
        return this.cuartos.find(c => c.id === this.cuartoExtremoBId)
      }
      if (this.puertoB && this.puertoB.cuarto_id) {
        return this.cuartos.find(c => c.id === this.puertoB.cuarto_id)
      }
      return null
    },
    mostrarDiagrama () {
      return this.puertoA || this.puertoB || this.servicio || this.cuartoA || this.cuartoB
    },
    camposParciales () {
      return (this.puertoA || this.puertoB || this.servicio || this.cuartoA || this.cuartoB) && !this.enlaceCompleto
    },
    enlaceCompleto () {
      return this.puertoA && this.puertoB && this.servicio && this.cuartoA && this.cuartoB
    },
    flechaAPoints () {
      const x = this.svgWidth / 2 - 25
      const y = this.svgHeight / 2 + 10
      return `${x},${y - 5} ${x + 10},${y} ${x},${y + 5}`
    },
    flechaBPoints () {
      const x = this.svgWidth / 2 + 25
      const y = this.svgHeight / 2 + 10
      return `${x},${y - 5} ${x - 10},${y} ${x},${y + 5}`
    }
  },
  watch: {
    visible: {
      async handler (val) {
        this.visibleProxy = val
        if (val) {
          await this.loadOptions()
          if (!this.isNewRecord) {
            if (this.value) {
              this.fields = {
                codigo_enlace: this.value.codigo_enlace || '',
                servicio_id: this.value.servicio_id || null,
                puerto_fo_extremo_a_id: this.value.puerto_fo_extremo_a_id || null,
                puerto_fo_extremo_b_id: this.value.puerto_fo_extremo_b_id || null,
                estado: this.value.estado === true || this.value.estado === 1
              }
              if (this.value.puerto_fo_extremo_a_info && this.value.puerto_fo_extremo_a_info.cuarto_id) {
                this.cuartoExtremoAId = this.value.puerto_fo_extremo_a_info.cuarto_id
              }
              if (this.value.puerto_fo_extremo_b_info && this.value.puerto_fo_extremo_b_info.cuarto_id) {
                this.cuartoExtremoBId = this.value.puerto_fo_extremo_b_info.cuarto_id
              }
            } else {
              await this.loadData()
            }
          } else {
            this.resetForm()
          }
        }
      },
      immediate: true
    },
    'fields.puerto_fo_extremo_a_id': function () {
      this.$nextTick(() => {
        if (this.puertoA && this.puertoA.cuarto_id) {
          this.cuartoExtremoAId = this.puertoA.cuarto_id
        }
      })
    },
    'fields.puerto_fo_extremo_b_id': function () {
      this.$nextTick(() => {
        if (this.puertoB && this.puertoB.cuarto_id) {
          this.cuartoExtremoBId = this.puertoB.cuarto_id
        }
      })
    }
  },

  methods: {
    filtrarCuarto (item, queryText, itemText) {
      const query = (queryText || '').toString().toLowerCase()
      const codigo = (itemText || '').toString().toLowerCase()
      const piso = (item && item.piso ? item.piso : '').toString().toLowerCase()
      const descripcion = (item && item.descripcion ? item.descripcion : '').toString().toLowerCase()
      return codigo.includes(query) || piso.includes(query) || descripcion.includes(query)
    },

    filtrarServicio (item, queryText, itemText) {
      const query = (queryText || '').toString().toLowerCase()
      const descripcion = (itemText || '').toString().toLowerCase()
      const codigo = (item && item.codigo ? item.codigo : '').toString().toLowerCase()
      return descripcion.includes(query) || codigo.includes(query)
    },

    async loadData () {
      this.loading = true
      try {
        const result = await enlaceService.getById(this.editedId)
        const enlace = result.data
        this.fields = {
          codigo_enlace: enlace.codigo_enlace || '',
          servicio_id: enlace.servicio_id || null,
          puerto_fo_extremo_a_id: enlace.puerto_fo_extremo_a_id,
          puerto_fo_extremo_b_id: enlace.puerto_fo_extremo_b_id,
          estado: enlace.estado === true || enlace.estado === 1
        }

        if (enlace.puerto_fo_extremo_a_info && enlace.puerto_fo_extremo_a_info.cuarto_id) {
          this.cuartoExtremoAId = enlace.puerto_fo_extremo_a_info.cuarto_id
        }
        if (enlace.puerto_fo_extremo_b_info && enlace.puerto_fo_extremo_b_info.cuarto_id) {
          this.cuartoExtremoBId = enlace.puerto_fo_extremo_b_info.cuarto_id
        }
      } catch (error) {
        console.error('Error al cargar el enlace:', error)
      } finally {
        this.loading = false
      }
    },

    async loadOptions () {
      this.loadingCuartos = true
      try {
        const response = await cuartoService.get({ itemsPerPage: 1000, estado: 1 })
        this.cuartos = response.data.results || response.data.items || response.data.data || response.data
      } catch (error) {
        console.error('Error al cargar cuartos:', error)
        this.$toast.error('Error al cargar cuartos')
      } finally {
        this.loadingCuartos = false
      }

      this.loadingServicios = true
      try {
        const response = await servicioService.get({ itemsPerPage: 1000 })
        const serviciosData = response.data?.results || response.data?.items || response.data?.data || response.data || []
        this.servicios = Array.isArray(serviciosData) ? serviciosData : []
      } catch (error) {
        console.error('Error al cargar servicios:', error)
        this.$toast.error('Error al cargar servicios')
      } finally {
        this.loadingServicios = false
      }

      this.loadingPuertos = true
      try {
        this.puertosFo = await this.loadAllPuertosFo()
      } catch (error) {
        console.error('Error al cargar puertos FO:', error)
        this.$toast.error('Error al cargar puertos FO')
      } finally {
        this.loadingPuertos = false
      }

      this.loadingEnlaces = true
      try {
        const response = await enlaceService.get({ itemsPerPage: 1000 })
        this.enlacesExistentes = response.data.data || response.data.results || response.data.items || response.data

        if (!this.isNewRecord && this.editedId) {
          this.enlacesExistentes = this.enlacesExistentes.filter(enlace => enlace.id !== this.editedId)
        }
      } catch (error) {
        console.error('Error al cargar enlaces existentes:', error)
      } finally {
        this.loadingEnlaces = false
      }
    },

    getPuertoText (item) {
      const codigoActivo = this.getTipoActivo(item)
      const cuarto = item.cuarto_codigo ? ` - Cuarto: ${item.cuarto_codigo}` : ''
      const estado = item.estado === 1 ? ' (Disponible)' : item.estado === 2 ? ' (En uso)' : ' (Deshabilitado)'
      return `Puerto ${item.num_puerto} - Activo: ${codigoActivo}${cuarto}${estado}`
    },

    activoIdDePuerto (puerto) {
      if (!puerto) return null
      if (puerto.activo && typeof puerto.activo === 'object') return puerto.activo.id
      return puerto.activo_id ?? puerto.activo ?? null
    },

    getTipoActivo (puerto) {
      if (!puerto) return ''
      return puerto.activo_codigo || 'Sin codigo'
    },

    getActivoCodigo (puerto) {
      return puerto?.activo_codigo || puerto?.activo?.codigo || 'Sin código'
    },

    filtrarPuertosPorCuarto (tipo) {
      if (tipo === 'A') {
        this.fields.puerto_fo_extremo_a_id = null
      } else {
        this.fields.puerto_fo_extremo_b_id = null
      }
    },
    openPuertoFoForm (tipo) {
      this.puertoFormTipo = tipo
      this.showPuertoFoForm = true
    },
    async onPuertoFoCreated (puerto) {
      // Puerto es el objeto devuelto por PuertoFoForm al guardar
      this.showPuertoFoForm = false
      await this.reloadPuertos()
      const puertoNormalizado = this.normalizarPuertoFo(puerto)
      const existePuerto = this.puertosFo.some(p => Number(p.id) === Number(puertoNormalizado.id))
      if (!existePuerto) {
        this.puertosFo.push(puertoNormalizado)
      }

      if (puertoNormalizado.cuarto_id) {
        if (this.puertoFormTipo === 'A') {
          this.cuartoExtremoAId = puertoNormalizado.cuarto_id
        } else if (this.puertoFormTipo === 'B') {
          this.cuartoExtremoBId = puertoNormalizado.cuarto_id
        }
      }

      // Asignar el nuevo puerto al extremo correspondiente
      if (this.puertoFormTipo === 'A') {
        this.fields.puerto_fo_extremo_a_id = puerto.id
        // Limpiar error de campo si existía
        if (this.fieldErrors.codigo_enlace) delete this.fieldErrors.codigo_enlace
      } else if (this.puertoFormTipo === 'B') {
        this.fields.puerto_fo_extremo_b_id = puerto.id
      }
      this.puertoFormTipo = null
      this.$toast.success('Puerto FO creado y seleccionado correctamente')
    },
    normalizarPuertoFo (puerto) {
      const activo = puerto.activo && typeof puerto.activo === 'object' ? puerto.activo : null
      return {
        ...puerto,
        activo_id: puerto.activo_id || (activo ? activo.id : null) || (typeof puerto.activo === 'number' ? puerto.activo : null),
        activo_codigo: puerto.activo_codigo || (activo ? activo.codigo : ''),
        cuarto_id: puerto.cuarto_id || (activo ? activo.cuarto_id : null),
        cuarto_codigo: puerto.cuarto_codigo || (activo && activo.cuarto ? activo.cuarto.codigo : '')
      }
    },
    extractList (payload) {
      return payload?.data || payload?.results || payload?.items || payload || []
    },
    async loadAllPuertosFo () {
      const params = {
        page: 1,
        itemsPerPage: 100,
        expand: 'activo_descripcion,activo_codigo,cuarto_id,cuarto_codigo'
      }
      const response = await puertoFoService.get(params)
      let puertos = this.extractList(response.data)
      const meta = response.data && response.data._meta ? response.data._meta : null
      const pageCount = meta ? Number(meta.pageCount || 1) : 1

      for (let page = 2; page <= pageCount; page++) {
        const pageResponse = await puertoFoService.get({ ...params, page })
        puertos = puertos.concat(this.extractList(pageResponse.data))
      }

      return puertos.map(this.normalizarPuertoFo)
    },
    async reloadPuertos () {
      // Recargar lista de puertos FO
      try {
        this.puertosFo = await this.loadAllPuertosFo()
      } catch (error) {
        console.error('Error recargando puertos FO:', error)
        this.$toast.error('Error al recargar puertos FO')
      }
    },

    resetForm () {
      this.fields = {
        codigo_enlace: '',
        servicio_id: null,
        puerto_fo_extremo_a_id: null,
        puerto_fo_extremo_b_id: null,
        estado: true
      }
      this.cuartoExtremoAId = null
      this.cuartoExtremoBId = null
      if (this.$refs.form) {
        this.$refs.form.resetValidation()
      }
    },

    async saveForm () {
      if (!this.$refs.form.validate()) return
      this.loading = true
      this.fieldErrors = {} // limpiar errores previos

      const payload = {
        codigo_enlace: this.fields.codigo_enlace,
        servicio_id: this.fields.servicio_id,
        puerto_fo_extremo_a_id: this.fields.puerto_fo_extremo_a_id,
        puerto_fo_extremo_b_id: this.fields.puerto_fo_extremo_b_id,
        estado: this.fields.estado ? 1 : 0
      }

      try {
        if (this.isNewRecord) {
          await enlaceService.create(payload)
        } else {
          await enlaceService.update(this.editedId, payload)
        }
        this.$emit('save', payload)
        this.visibleProxy = false
      } catch (error) {
        console.error('Error al guardar el enlace:', error)
        if (error.response && error.response.status === 400) {
          const errorData = error.response.data || {}
          const mapped = {}
          ;['codigo_enlace', 'servicio_id', 'puerto_fo_extremo_a_id', 'puerto_fo_extremo_b_id'].forEach(campo => {
            if (!errorData[campo]) return
            mapped[campo] = Array.isArray(errorData[campo]) ? errorData[campo] : [errorData[campo]]
          })
          this.fieldErrors = mapped

          const general = errorData.non_field_errors || errorData.detail
          if (Object.keys(mapped).length > 0) {
            this.$toast.warning('Por favor, revise los errores en el formulario')
          } else if (general) {
            this.$toast.error(Array.isArray(general) ? general[0] : general)
          } else {
            this.$toast.error('No se pudo guardar el enlace. Revise los datos.')
          }
        } else {
          this.$toast.error('Error de conexión. Intente nuevamente.')
        }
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

.diagrama-enlace {
  border-radius: 8px;
  background-color: #fafafa;
}

.animated-line {
  stroke-dasharray: 600;
  stroke-dashoffset: 600;
  animation: drawEnlace 1.5s ease-out forwards;
}

@keyframes drawEnlace {
  to {
    stroke-dashoffset: 0;
  }
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.4s ease;
}
.fade-enter,
.fade-leave-to {
  opacity: 0;
}

.servicio-text {
  font-size: 10px;
  word-spacing: 0px;
  font-weight: bold;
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
</style>
