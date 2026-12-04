<template>
  <v-dialog v-model="visibleProxy" scrollable persistent max-width="800px">
    <v-card class="form-card">
      <v-card-title class="title primary white--text">
        <v-icon left color="white">mdi-home-city-outline</v-icon>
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
                  Información del Cuarto de Comunicación
                </h3>
              </v-col>

              <!-- Código - MODIFICADO: siempre editable, permite cualquier carácter -->
              <v-col cols="12" class="pt-0">
                <v-text-field
                  v-model="fields.codigo"
                  label="Código *"
                  outlined
                  dense
                  :rules="[v => !!v || 'El código es obligatorio']"
                  required
                  prepend-inner-icon="mdi-tag"
                  color="primary"
                  :disabled="loading"
                  placeholder="Ingrese código (puede contener letras, números y caracteres especiales)"
                />
              </v-col>

              <!-- Piso -->
              <v-col cols="12" md="6" class="pt-0">
                <v-text-field
                  v-model="fields.piso"
                  label="Piso"
                  outlined
                  dense
                  prepend-inner-icon="mdi-stairs"
                  color="primary"
                  :disabled="loading"
                  placeholder="Ej: Planta Baja, 1er Piso, etc."
                />
              </v-col>

              <!-- Descripción -->
              <v-col cols="12" md="6" class="pt-0">
                <v-text-field
                  v-model="fields.descripcion"
                  label="Descripción"
                  outlined
                  dense
                  prepend-inner-icon="mdi-text"
                  color="primary"
                  :disabled="loading"
                  placeholder="Descripción detallada del cuarto"
                />
              </v-col>

              <!-- Información adicional -->
              <v-col cols="12" class="pt-0">
                <v-alert
                  v-if="fields.codigo"
                  type="success"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-check-circle</v-icon>
                  Código del cuarto de comunicaciones ingresado correctamente
                </v-alert>
                <v-alert
                  v-else
                  type="warning"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  Ingrese un código para el cuarto de comunicaciones
                </v-alert>
              </v-col>
            </v-row>

            <!-- La ubicación geográfica no se edita aquí: el SIG la asigna
                 automáticamente al ubicar el cuarto en el mapa. -->

            <!-- SECCIÓN ESTADO -->
            <v-row class="section-border warning-light mt-4" v-if="!isNewRecord">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title warning--text">
                  <v-icon small color="warning" class="mr-2">mdi-toggle-switch</v-icon>
                  Estado del Cuarto de Comunicación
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
                  {{ fields.estado ? 'El cuarto de comunicaciones está habilitado y disponible para uso' : 'El cuarto de comunicaciones está deshabilitado y no estará disponible' }}
                </v-alert>
              </v-col>
            </v-row>

            <!-- SECCIÓN INFORMACIÓN ADICIONAL -->
            <v-row class="section-border info-light mt-4" v-if="!isNewRecord && fields.id">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title info--text">
                  <v-icon small color="info" class="mr-2">mdi-information-outline</v-icon>
                  Información Adicional
                </h3>
              </v-col>

              <v-col cols="12" class="pt-0">
                <v-alert
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-identifier</v-icon>
                  ID del Cuarto de Comunicación: <strong>{{ fields.id }}</strong>
                </v-alert>
              </v-col>
            </v-row>

            <!-- SECCIÓN CREACIÓN -->
            <v-row class="section-border success-light mt-4" v-if="isNewRecord">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title success--text">
                  <v-icon small color="success" class="mr-2">mdi-plus-circle</v-icon>
                  Creación de Nuevo Cuarto de Comunicación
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
                  Al crear un nuevo cuarto de comunicaciones, estará automáticamente habilitado y disponible para ser asignado a activos de la infraestructura. Su posición en el mapa se asigna después desde el módulo <strong>SIG</strong> del menú.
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
import cuartoService from '@/services/CuartoService'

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
      fields: {
        id: null,
        codigo: '',
        piso: '',
        descripcion: '',
        estado: true
      },
      visibleProxy: false
    }
  },
  computed: {
    title () {
      return this.isNewRecord ? 'Nuevo Cuarto de Comunicación' : 'Editar Cuarto de Comunicación'
    }
  },
  watch: {
    visible: {
      handler (val) {
        this.visibleProxy = val
        if (val && !this.isNewRecord && this.value) {
          this.setFields(this.value)
        } else if (val && this.isNewRecord) {
          this.resetForm()
        }
      },
      immediate: true
    }
  },
  methods: {
    setFields (cuarto) {
      this.fields = {
        id: cuarto.id,
        codigo: cuarto.codigo || '',
        piso: cuarto.piso || '',
        descripcion: cuarto.descripcion || '',
        estado: cuarto.estado === true || cuarto.estado === 1
      }
    },
    resetForm () {
      this.fields = {
        id: null,
        codigo: '',
        piso: '',
        descripcion: '',
        estado: true
      }
      if (this.$refs.form) {
        this.$refs.form.resetValidation()
      }
    },
    async saveForm () {
      if (!this.$refs.form.validate()) return
      this.loading = true

      // La ubicación geográfica no forma parte del formulario: el SIG la
      // asigna automáticamente al ubicar el cuarto en el mapa.
      const payload = {
        codigo: this.fields.codigo,
        piso: this.fields.piso,
        descripcion: this.fields.descripcion,
        estado: this.fields.estado ? 1 : 0
      }

      // Si es edición, añadir el ID al payload
      if (!this.isNewRecord && this.fields.id) {
        payload.id = this.fields.id
      }

      try {
        let response
        if (this.isNewRecord) {
          response = await cuartoService.create(payload)
        } else {
          response = await cuartoService.update(this.editedId, payload)
        }

        this.$emit('updated', {
          insert: this.isNewRecord,
          data: response.data || payload
        })
        this.visibleProxy = false

        if (this.$toast && this.$toast.success) {
          this.$toast.success(this.isNewRecord
            ? 'Cuarto de comunicación creado'
            : 'Cuarto de comunicación actualizado')
        }
      } catch (error) {
        console.error('Error al guardar el cuarto de comunicaciones:', error)
        if (this.$toast && this.$toast.error) {
          this.$toast.error('No se pudo guardar el cuarto de comunicaciones')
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
