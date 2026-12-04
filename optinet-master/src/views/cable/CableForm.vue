<template>
  <v-dialog v-model="visibleProxy" scrollable persistent max-width="800px">
    <v-card class="form-card">
      <v-card-title class="title primary white--text">
        <v-icon left color="white">mdi-cable-data</v-icon>
        {{ title }}
        <v-spacer></v-spacer>
        <v-switch
          v-if="!isNewRecord"
          v-model="fields.estado"
          :label="fields.estado ? 'Habilitado' : 'Deshabilitado'"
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
            <!-- SECCIÓN INFORMACIÓN BÁSICA -->
            <v-row class="section-border primary-light">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title primary--text">
                  <v-icon small color="primary" class="mr-2">mdi-information</v-icon>
                  Información del Cable
                </h3>
              </v-col>

              <!-- Código de Cable -->
              <v-col cols="12" md="6" class="pt-0">
                <v-text-field
                  v-model="fields.codigo"
                  label="Código de Cable *"
                  outlined
                  dense
                  :rules="[codigoRule]"
                  required
                  prepend-inner-icon="mdi-tag"
                  color="primary"
                  placeholder="Ingrese el código identificador del cable"
                />
              </v-col>

              <!-- Tipo de Cable -->
              <v-col cols="12" md="6" class="pt-0">
                <v-select
                  v-model="fields.tipo_id"
                  :items="tiposCable"
                  item-text="tipo"
                  item-value="id"
                  label="Tipo de Cable *"
                  outlined
                  dense
                  clearable
                  :loading="loading"
                  :rules="[v => !!v || 'El tipo de cable es obligatorio']"
                  required
                  prepend-inner-icon="mdi-cable-data"
                  color="primary"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.tipo }}</v-list-item-title>
                      <v-list-item-subtitle v-if="item.descripcion" class="caption grey--text">
                        {{ item.descripcion }}
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                </v-select>
              </v-col>

              <!-- Información adicional -->
              <v-col cols="12" class="pt-0">
                <v-alert
                  v-if="fields.codigo && fields.tipo_id"
                  type="success"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-check-circle</v-icon>
                  Información básica del cable completada correctamente
                </v-alert>
                <v-alert
                  v-else
                  type="warning"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  Complete los campos obligatorios para guardar el cable
                </v-alert>
              </v-col>
            </v-row>

            <!-- SECCIÓN CONFIGURACIÓN TÉCNICA -->
            <v-row class="section-border success-light mt-4">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title success--text">
                  <v-icon small color="success" class="mr-2">mdi-cog</v-icon>
                  Configuración Técnica
                </h3>
              </v-col>

              <!-- Cantidad de Hilos -->
              <v-col cols="12" md="6" class="pt-0">
                <v-text-field
                  v-model="fields.cant_hilos"
                  label="Cantidad de Hilos *"
                  type="number"
                  min="1"
                  outlined
                  dense
                  :rules="[v => !!v || 'La cantidad de hilos es obligatoria', v => v > 0 || 'Debe tener al menos 1 hilo']"
                  required
                  prepend-inner-icon="mdi-counter"
                  color="primary"
                  placeholder="Ej: 12, 24, 48, 96"
                />
              </v-col>

              <!-- Información de capacidad -->
              <v-col cols="12" md="6" class="pt-0 d-flex align-center">
                <div v-if="fields.cant_hilos && fields.cant_hilos > 0" class="capacity-info">
                  <v-chip
                    small
                    color="orange lighten-5"
                    text-color="orange darken-2"
                    class="mr-2"
                  >
                    <v-icon left small color="orange">mdi-chart-bar</v-icon>
                    {{ fields.cant_hilos }} hilos
                  </v-chip>
                  <span class="caption grey--text">
                    Capacidad configurada
                  </span>
                </div>
                <div v-else class="capacity-info">
                  <v-chip
                    small
                    color="grey lighten-4"
                    text-color="grey darken-1"
                  >
                    <v-icon left small color="grey">mdi-help-circle</v-icon>
                    Sin capacidad
                  </v-chip>
                </div>
              </v-col>

              <!-- Información técnica -->
              <v-col cols="12" class="pt-0">
                <v-alert
                  v-if="fields.cant_hilos && fields.cant_hilos > 0"
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-information</v-icon>
                  El cable tendrá {{ fields.cant_hilos }} hilos disponibles para conexiones
                </v-alert>
                <v-alert
                  v-else-if="fields.cant_hilos && fields.cant_hilos <= 0"
                  type="error"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  La cantidad de hilos debe ser mayor a 0
                </v-alert>
                <v-alert
                  v-else
                  type="warning"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  Ingrese la cantidad de hilos del cable
                </v-alert>
              </v-col>
            </v-row>

            <!-- SECCIÓN ESTADO -->
            <v-row class="section-border warning-light mt-4" v-if="!isNewRecord">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title warning--text">
                  <v-icon small color="warning" class="mr-2">mdi-toggle-switch</v-icon>
                  Estado del Cable
                </h3>
              </v-col>

              <v-col cols="12" class="pt-0">
                <v-alert
                  :type="fields.estado ? 'success' : 'warning'"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>
                    {{ fields.estado ? 'mdi-check-circle' : 'mdi-alert-circle' }}
                  </v-icon>
                  {{ fields.estado ? 'El cable está habilitado y disponible para conexiones' : 'El cable está deshabilitado y no estará disponible para nuevas conexiones' }}
                </v-alert>
              </v-col>
            </v-row>

            <!-- SECCIÓN CREACIÓN -->
            <v-row class="section-border info-light mt-4" v-if="isNewRecord">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title info--text">
                  <v-icon small color="info" class="mr-2">mdi-plus-circle</v-icon>
                  Creación de Nuevo Cable
                </h3>
              </v-col>

              <v-col cols="12" class="pt-0">
                <v-alert
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-information</v-icon>
                  Al crear un nuevo cable, estará automáticamente habilitado y disponible para ser utilizado en conexiones de la infraestructura.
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
          @click="cancelForm()"
          :disabled="loading"
          class="mr-2"
        >
          <v-icon left>mdi-close</v-icon>
          Cancelar
        </v-btn>
        <v-btn
          color="primary"
          :loading="loading"
          @click="saveForm()"
          depressed
        >
          <v-icon left>mdi-content-save</v-icon>
          {{ isNewRecord ? 'Crear Cable' : 'Actualizar Cable' }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script>
import cableService from '@/services/CableService'
import tipoCableService from '@/services/TipoCableService'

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
      tiposCable: [],
      fields: {
        codigo: '',
        tipo_id: null,
        cant_hilos: '',
        estado: true
      },
      visibleProxy: false
    }
  },
  computed: {
    title () {
      return this.isNewRecord ? 'Nuevo Cable' : 'Editar Cable'
    }
  },
  watch: {
    visible: {
      async handler (val) {
        this.visibleProxy = val
        if (val) {
          await this.loadTiposCable()
          if (!this.isNewRecord) {
            if (this.value) {
              this.fields = {
                codigo: this.value.codigo || '',
                tipo_id: this.value.tipo_id || (this.value.tipo && this.value.tipo.id) || null,
                cant_hilos: this.value.cant_hilos || '',
                estado: this.value.estado === 1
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
    }
  },

  methods: {
    async loadTiposCable () {
      try {
        const response = await tipoCableService.get({
          itemsPerPage: 1000,
          estado: 1 // Solo cargar tipos habilitados
        })

        // Diferentes formatos de respuesta posibles
        let datos = response.data
        if (Array.isArray(datos)) {
          this.tiposCable = datos
        } else if (Array.isArray(datos.items)) {
          this.tiposCable = datos.items
        } else if (Array.isArray(datos.results)) {
          this.tiposCable = datos.results
        } else if (Array.isArray(datos.data)) {
          this.tiposCable = datos.data
        } else {
          this.tiposCable = []
        }
      } catch (error) {
        console.error('Error al cargar tipos de cable:', error)
        this.tiposCable = []
      }
    },

    async loadData () {
      this.loading = true
      try {
        const response = await cableService.getById(this.editedId)
        const cable = response.data

        this.fields = {
          codigo: cable.codigo || '',
          tipo_id: cable.tipo_id || null,
          cant_hilos: cable.cant_hilos || '',
          estado: cable.estado === 1
        }

        // Si no viene tipo_id, intentar obtenerlo del objeto tipo
        if (!this.fields.tipo_id && cable.tipo && cable.tipo.id) {
          this.fields.tipo_id = cable.tipo.id
        }
      } catch (error) {
        console.error('Error al cargar cable:', error)
      } finally {
        this.loading = false
      }
    },

    resetForm () {
      this.fields = {
        codigo: '',
        tipo_id: null,
        cant_hilos: '',
        estado: true
      }
      if (this.$refs.form) {
        this.$refs.form.resetValidation()
      }
    },

    codigoRule (v) {
      if (!v) return 'El código de cable es obligatorio'
      // Validación adicional: solo letras, números y guiones
      if (!/^[A-Za-z0-9-_]+$/.test(v)) {
        return 'Solo se permiten letras, números, guiones y guiones bajos'
      }
      return true
    },

    async saveForm () {
      if (!this.$refs.form.validate()) return
      this.loading = true

      try {
        // Verificar si el código ya existe ANTES de guardar
        if (this.isNewRecord) {
          const checkResponse = await cableService.get({
            search: this.fields.codigo,
            itemsPerPage: 1
          })

          if (checkResponse.data.items && checkResponse.data.items.length > 0) {
            window.app.$toast.error('El código de cable ya existe')
            this.loading = false
            return
          }
        }

        const payload = {
          codigo: this.fields.codigo,
          tipo_id: this.fields.tipo_id,
          cant_hilos: parseInt(this.fields.cant_hilos),
          estado: this.fields.estado ? 1 : 0
        }

        let response
        if (this.isNewRecord) {
          response = await cableService.create(payload)
        } else {
          response = await cableService.update(this.editedId, payload)
        }

        this.$emit('save', {
          insert: this.isNewRecord,
          data: response.data
        })
        this.visibleProxy = false
      } catch (error) {
        if (error.response && error.response.data) {
          // Mostrar error del backend
          const errorMsg = error.response.data.codigo ||
                          error.response.data.detail ||
                          'Error al guardar el cable'
          window.app.$toast.error(errorMsg)
        } else {
          console.error('Error al guardar cable:', error)
          window.app.$toast.error('Error al guardar el cable')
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

.capacity-info {
  display: flex;
  align-items: center;
  height: 100%;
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
