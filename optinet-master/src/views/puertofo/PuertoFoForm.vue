<template>
  <v-dialog v-model="visibleProxy" scrollable persistent max-width="800px">
    <v-card class="form-card">
      <v-card-title class="title primary white--text">
        <v-icon left color="white">mdi-fiber-optics</v-icon>
        {{ title }}
        <v-spacer></v-spacer>
        <v-switch
          v-if="!isNewRecord"
          v-model="fields.estado"
          :label="enUso ? 'Habilitado (en uso)' : (fields.estado ? 'Habilitado' : 'Deshabilitado')"
          :disabled="loading || enUso"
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
                  Información del Puerto FO
                </h3>
              </v-col>

              <!-- Número de Puerto -->
              <v-col cols="12" md="6" class="pt-0">
                <v-text-field
                  v-model="fields.num_puerto"
                  label="Número de Puerto *"
                  type="number"
                  min="1"
                  outlined
                  dense
                  :rules="[
                    v => !!v || 'Número de puerto obligatorio',
                    () => !portExistsError || 'Ya existe un puerto con este número para este activo'
                  ]"
                  required
                  prepend-inner-icon="mdi-numeric"
                  color="primary"
                  :error-messages="portExistsError ? 'Ya existe un puerto con este número para este activo' : ''"
                  @input="debouncedCheckPortExists"
                />
              </v-col>

              <!-- Activo -->
              <v-col cols="12" md="6" class="pt-0">
                <div class="d-flex justify-end mb-2">
                  <v-btn
                    v-if="!enUso"
                    small
                    color="primary"
                    text
                    @click="openActivoForm"
                  >
                    <v-icon left small>mdi-plus-circle</v-icon>
                    Agregar activo
                  </v-btn>
                </div>
                <v-autocomplete
                  v-model="fields.activo_id"
                  :items="activos"
                  item-text="descripcion"
                  item-value="id"
                  label="Activo *"
                  outlined
                  dense
                  :loading="loadingActivos"
                  :disabled="enUso"
                  :rules="[v => !!v || 'Seleccione un activo']"
                  required
                  prepend-inner-icon="mdi-server"
                  color="primary"
                  @change="debouncedCheckPortExists"
                  :filter="filtrarActivo"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.descripcion }}</v-list-item-title>
                      <v-list-item-subtitle class="caption grey--text">
                        Codigo: {{ item.codigo }} | Cuarto: {{ item.cuarto_codigo }} | Tipo: {{ item.tipo }}
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                </v-autocomplete>
              </v-col>

              <!-- Información adicional -->
              <v-col cols="12" class="pt-0">
                <v-alert
                  v-if="fields.num_puerto && fields.activo_id && !portExistsError && !validatingPort"
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-check-circle</v-icon>
                  Puerto FO configurado correctamente
                </v-alert>
                <v-alert
                  v-else-if="portExistsError"
                  type="error"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert-circle</v-icon>
                  Ya existe un puerto con este número para el activo seleccionado
                </v-alert>
                <v-alert
                  v-else-if="validatingPort"
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-loading mdi-spin</v-icon>
                  Validando disponibilidad del puerto...
                </v-alert>
                <v-alert
                  v-else
                  type="warning"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  Complete todos los campos obligatorios para guardar el puerto FO
                </v-alert>
              </v-col>
            </v-row>

            <!-- SECCIÓN ESTADO Y CONFIGURACIÓN -->
            <v-row class="section-border success-light mt-4">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title success--text">
                  <v-icon small color="success" class="mr-2">mdi-cog</v-icon>
                  Configuración del Estado
                </h3>
              </v-col>

              <v-col cols="12" class="pt-0">
                <v-alert
                  :type="enUso ? 'info' : (fields.estado ? 'success' : 'warning')"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>
                    {{ enUso ? 'mdi-link-variant' : (fields.estado ? 'mdi-check-circle' : 'mdi-alert-circle') }}
                  </v-icon>
                  {{ enUso ? 'Este puerto está en uso por un enlace: no se puede deshabilitar ni cambiar de activo.' : (fields.estado ? 'El puerto FO estará habilitado y disponible para uso' : 'El puerto FO estará deshabilitado y no estará disponible') }}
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
          :disabled="portExistsError || validatingPort"
        >
          <v-icon left>mdi-content-save</v-icon>
          {{ isNewRecord ? 'Crear' : 'Actualizar' }}
        </v-btn>
      </v-card-actions>
    </v-card>
    <!-- Diálogo para crear activo -->
    <activo-form
      v-if="showActivoForm"
      :visible="showActivoForm"
      :is-new-record="true"
      :value="null"
      @save="onActivoCreated"
      @cancel="showActivoForm = false"
    />
  </v-dialog>
</template>

<script>
import PuertoFoService from '@/services/PuertoFoService'
import ActivoService from '@/services/ActivoService'
import ActivoForm from '@/views/activo/ActivoForm'
import _ from 'lodash'

export default {
  components: { ActivoForm },
  name: 'PuertoFoForm',
  props: {
    visible: Boolean,
    isNewRecord: Boolean,
    editedId: Number,
    value: Object
  },

  data () {
    return {
      loading: false,
      loadingActivos: false,
      activos: [],
      fields: {
        num_puerto: null,
        activo_id: null,
        estado: true
      },
      visibleProxy: false,
      portExistsError: false,
      validatingPort: false,
      showActivoForm: false
    }
  },

  computed: {
    title () {
      return this.isNewRecord ? 'Nuevo Puerto FO' : 'Editar Puerto FO'
    },
    enUso () {
      return !this.isNewRecord && !!this.value && this.value.estado === 2
    }
  },

  watch: {
    visible: {
      async handler (val) {
        this.visibleProxy = val
        if (val) {
          await this.loadActivos()
          if (!this.isNewRecord && this.value) {
            this.$nextTick(() => {
              this.fields = {
                num_puerto: this.value.num_puerto,
                activo_id: this.value.activo,
                estado: this.value.estado !== 0
              }
            })
          } else {
            this.resetForm()
          }
        }
      },
      immediate: true
    }
  },

  created () {
    // Crear una función debounced para evitar demasiadas llamadas API
    this.debouncedCheckPortExists = _.debounce(this.checkPortExists, 500)
  },

  methods: {
    filtrarActivo (item, queryText, itemText) {
      const query = (queryText || '').toString().toLowerCase()
      const descripcion = (itemText || '').toString().toLowerCase()
      const codigo = (item && item.codigo ? item.codigo : '').toString().toLowerCase()
      const tipo = (item && item.tipo ? item.tipo : '').toString().toLowerCase()
      const cuarto = (item && item.cuarto_codigo ? item.cuarto_codigo : '').toString().toLowerCase()
      return descripcion.includes(query) || codigo.includes(query) || tipo.includes(query) || cuarto.includes(query)
    },

    async loadActivos () {
      this.loadingActivos = true
      try {
        const { data } = await ActivoService.get({
          itemsPerPage: 1000,
          estado: 1,
          sortBy: 'codigo' // Ordenar por código ascendente
        })
        const activosData = data.items ?? data.results ?? []

        // Modificar para mostrar Código y Tipo
        this.activos = activosData.map(a => ({
          id: a.id,
          descripcion: `${a.codigo || 'Sin codigo'} - ${a.cuarto_codigo || a.cuarto || 'Sin cuarto'} - ${a.tipo_nombre || a.tipo || 'Sin tipo'}`,
          codigo: a.codigo || 'Sin codigo',
          tipo: a.tipo_nombre || a.tipo || 'Sin tipo',
          cuarto_codigo: a.cuarto_codigo || a.cuarto || 'Sin cuarto'
        }))

        // Ordenar por código (asegurarse)
        this.activos.sort((a, b) => {
          if (!a.codigo) return 1
          if (!b.codigo) return -1
          return a.codigo.localeCompare(b.codigo)
        })
      } catch (error) {
        console.error('Error cargando activos:', error)
        this.activos = []
      } finally {
        this.loadingActivos = false
      }
    },

    resetForm () {
      this.fields = { num_puerto: null, activo_id: null, estado: true }
      this.portExistsError = false
      this.validatingPort = false
      if (this.$refs.form) this.$refs.form.resetValidation()
    },

    async checkPortExists () {
      // Solo validar si ambos campos tienen valores
      if (!this.fields.num_puerto || !this.fields.activo_id) {
        this.portExistsError = false
        return
      }

      this.validatingPort = true

      try {
        const payload = {
          num_puerto: this.fields.num_puerto,
          activo_id: this.fields.activo_id
        }

        // Si estamos editando, excluir el ID actual
        if (!this.isNewRecord && this.editedId) {
          payload.exclude_id = this.editedId
        }

        // USAR PuertoFoService.validateUnique en lugar de this.$http
        const response = await PuertoFoService.validateUnique(payload)

        if (response.data.valid === false && response.data.exists) {
          this.portExistsError = true
        } else {
          this.portExistsError = false
        }
      } catch (error) {
        console.error('Error validando puerto único:', error)
        // En caso de error, no bloquear el formulario
        this.portExistsError = false
      } finally {
        this.validatingPort = false
      }
    },
    openActivoForm () {
      this.showActivoForm = true
    },
    async onActivoCreated (activo) {
      this.showActivoForm = false
      await this.reloadActivos()
      // Seleccionar el nuevo activo
      this.fields.activo_id = activo.id
      this.$toast.success('Activo creado y seleccionado correctamente')
      // Validar puerto (por si el número ya existe)
      this.debouncedCheckPortExists()
    },
    async reloadActivos () {
      this.loadingActivos = true
      try {
        const { data } = await ActivoService.get({
          itemsPerPage: 1000,
          estado: 1,
          sortBy: 'codigo'
        })
        const activosData = data.items ?? data.results ?? []
        this.activos = activosData.map(a => ({
          id: a.id,
          descripcion: `${a.codigo || 'Sin codigo'} - ${a.cuarto_codigo || a.cuarto || 'Sin cuarto'} - ${a.tipo_nombre || a.tipo || 'Sin tipo'}`,
          codigo: a.codigo || 'Sin codigo',
          tipo: a.tipo_nombre || a.tipo || 'Sin tipo',
          cuarto_codigo: a.cuarto_codigo || a.cuarto || 'Sin cuarto'
        }))
        this.activos.sort((a, b) => (a.codigo || '').localeCompare(b.codigo || ''))
      } catch (error) {
        console.error('Error recargando activos:', error)
        this.$toast.error('Error al recargar activos')
      } finally {
        this.loadingActivos = false
      }
    },

    async saveForm () {
      // Primero validar manualmente si el puerto ya existe
      if (this.portExistsError) {
        this.$toast && this.$toast.error && this.$toast.error('Ya existe un puerto con este número para el activo seleccionado')
        return
      }

      if (!this.$refs.form.validate()) return
      this.loading = true

      const payload = {
        num_puerto: this.fields.num_puerto,
        activo_input: this.fields.activo_id,
        estado: this.fields.estado ? 1 : 0
      }

      try {
        let response
        if (this.isNewRecord) {
          response = await PuertoFoService.create(payload)
        } else {
          response = await PuertoFoService.update(this.editedId, payload)
        }
        // Emitir el objeto del puerto (se asume que la respuesta contiene el puerto en response.data)
        this.$emit('save', response.data)
        this.visibleProxy = false
      } catch (error) {
        console.error('Error guardando Puerto FO:', error)
        // Mostrar mensaje de error específico si está disponible
        if (error.response && error.response.data) {
          if (error.response.data.num_puerto) {
            this.portExistsError = true
            this.$toast && this.$toast.error && this.$toast.error(error.response.data.num_puerto[0])
          } else if (error.response.data.detail) {
            this.$toast && this.$toast.error && this.$toast.error(error.response.data.detail)
          } else {
            this.$toast && this.$toast.error && this.$toast.error('No se pudo guardar el puerto FO')
          }
        } else {
          this.$toast && this.$toast.error && this.$toast.error('No se pudo guardar el puerto FO')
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
