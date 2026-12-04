<template>
  <v-dialog v-model="visibleProxy" scrollable persistent max-width="900px">
    <v-card class="form-card">
      <v-card-title class="title primary white--text">
        <v-icon left color="white">mdi-lan-connect</v-icon>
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
            <!-- SECCIN INFORMACIN BASICA -->
            <v-row class="section-border primary-light">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title primary--text">
                  <v-icon small color="primary" class="mr-2">mdi-information</v-icon>
                  Informacion del ODF
                </h3>
              </v-col>

              <!-- Codigo ODF -->
              <v-col cols="12" md="6" class="pt-0">
                <v-text-field
                  v-model="fields.codigo_odf"
                  label="Codigo ODF *"
                  outlined
                  dense
                  :rules="[v => !!v || 'El Codigo ODF es obligatorio']"
                  required
                  :error-messages="formErrors.codigo_odf"
                  prepend-inner-icon="mdi-tag"
                  color="primary"
                />
              </v-col>

              <!-- Cuarto -->
              <v-col cols="12" md="6" class="pt-0">
                <v-autocomplete
                  v-model="fields.cuarto_id"
                  :items="cuartos"
                  item-text="codigo"
                  item-value="id"
                  label="Codigo de Cuarto *"
                  outlined
                  dense
                  :loading="loading"
                  :disabled="isCuartoDisabled"
                  :rules="isNewRecord ? [v => !!v || 'El codigo de cuarto es obligatorio'] : []"
                  required
                  :hint="getCuartoHint()"
                  :persistent-hint="true"
                  :error-messages="formErrors.cuarto_id"
                  prepend-inner-icon="mdi-door"
                  color="primary"
                  :filter="filtrarCuarto"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.codigo }}</v-list-item-title>
                      <v-list-item-subtitle v-if="item.descripcion" class="caption grey--text">
                        {{ item.descripcion }}
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                  <template
                    v-slot:selection="{ item, index }"
                    v-if="!isNewRecord && cuartoActualDeshabilitado"
                  >
                    <span class="grey--text text-caption">
                      Aviso: Cuarto actual asignado (deshabilitado)
                    </span>
                  </template>
                </v-autocomplete>
              </v-col>

              <!-- Informan adicional -->
              <v-col cols="12" class="pt-0">
                <v-alert
                  v-if="!fields.codigo_odf || !fields.cuarto_id"
                  type="warning"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  Complete los campos obligatorios para guardar el ODF
                </v-alert>
                <v-alert
                  v-else
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-check-circle</v-icon>
                  Informacion basica completada correctamente
                </v-alert>
              </v-col>
            </v-row>

            <!-- SECCIN CONFIGURACIN TECNICA -->
            <v-row class="section-border success-light mt-4">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title success--text">
                  <v-icon small color="success" class="mr-2">mdi-cog</v-icon>
                  Configuracion Tecnica
                </h3>
              </v-col>

              <!-- Tipo ODF -->
              <v-col cols="12" md="6" class="pt-0">
                <v-select
                  v-model="fields.tipo_id"
                  :items="tiposOdf"
                  item-text="descripcion"
                  item-value="id"
                  :label="isNewRecord ? 'Tipo ODF *' : 'Tipo ODF'"
                  outlined
                  dense
                  :loading="loading"
                  :disabled="isTipoDisabled"
                  :rules="isNewRecord ? [v => !!v || 'El Tipo ODF es obligatorio'] : []"
                  :hint="getTipoOdfHint()"
                  :persistent-hint="true"
                  :error-messages="formErrors.tipo_id"
                  prepend-inner-icon="mdi-cube"
                  color="primary"
                >
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.descripcion }}</v-list-item-title>
                      <v-list-item-subtitle v-if="item.caracteristicas" class="caption grey--text">
                        {{ item.caracteristicas }}
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                  <template
                    v-slot:selection="{ item, index }"
                    v-if="!isNewRecord && tipoActualDeshabilitado"
                  >
                    <span class="grey--text text-caption">
                     Aviso: Tipo ODF actual asignado (deshabilitado)
                    </span>
                  </template>
                </v-select>
              </v-col>

              <!-- Fabricante -->
              <v-col cols="12" md="6" class="pt-0">
                <v-select
                  v-model="fields.fabricante"
                  :items="fabricantesOdf"
                  item-text="descripcion"
                  item-value="descripcion"
                  label="Fabricante"
                  outlined
                  dense
                  clearable
                  :loading="loading"
                  :error-messages="formErrors.fabricante"
                  prepend-inner-icon="mdi-factory"
                  color="primary"
                />
              </v-col>

              <!-- Cantidad de Puertos -->
              <v-col cols="12" md="6" class="pt-0">
                <v-text-field
                  v-model="fields.cant_puertos"
                  label="Cantidad de Puertos"
                  type="number"
                  min="1"
                  outlined
                  dense
                  :error-messages="formErrors.cant_puertos"
                  prepend-inner-icon="mdi-ethernet"
                  color="primary"
                />
              </v-col>

              <!-- Informacion tecnica -->
              <v-col cols="12" class="pt-0">
                <v-alert
                  v-if="fields.cant_puertos && fields.cant_puertos > 0"
                  type="success"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-check-circle</v-icon>
                  ODF configurado con {{ fields.cant_puertos }} puertos disponibles
                </v-alert>
                <v-alert
                  v-else-if="isNewRecord && !fields.tipo_id"
                  type="warning"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  En modo creacin, el tipo de ODF es obligatorio
                </v-alert>
                <v-alert
                  v-else
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-information</v-icon>
                  Configure los parametros tecnicos del ODF
                </v-alert>
              </v-col>
            </v-row>

            <!-- SECCIN ESTADO -->
            <v-row class="section-border warning-light mt-4" v-if="!isNewRecord">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title warning--text">
                  <v-icon small color="warning" class="mr-2">mdi-toggle-switch</v-icon>
                  Estado del ODF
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
                  {{ fields.estado ? 'El ODF esta habilitado y disponible para uso' : 'El ODF esta deshabilitado y no estara disponible' }}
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
import odfService from '@/services/OdfService'
import cuartoService from '@/services/CuartoService'
import tipoOdfService from '@/services/TipoOdfService'
import fabricanteOdfService from '@/services/FabricanteOdfService'

export default {
  props: {
    visible: Boolean,
    isNewRecord: Boolean,
    editedId: Number,
    value: Object,
    ODFS: Array
  },

  data () {
    return {
      loading: false,
      cuartos: [],
      tiposOdf: [],
      fabricantesOdf: [],
      fields: {
        id: null,
        codigo_odf: '',
        tipo_id: null,
        cuarto_id: null,
        fabricante: '',
        cant_puertos: '',
        estado: true
      },
      formErrors: {},
      visibleProxy: false
    }
  },

  computed: {
    title () {
      return this.isNewRecord ? 'Nuevo ODF' : 'Editar ODF'
    },

    cuartoActualDeshabilitado () {
      return (
        !this.isNewRecord &&
        this.fields.cuarto_id &&
        !this.cuartos.find(c => c.id === this.fields.cuarto_id)
      )
    },

    tipoActualDeshabilitado () {
      return (
        !this.isNewRecord &&
        this.fields.tipo_id &&
        !this.tiposOdf.find(t => t.id === this.fields.tipo_id)
      )
    },

    isCuartoDisabled () {
      return this.loading || this.cuartos.length === 0 || this.cuartoActualDeshabilitado
    },

    isTipoDisabled () {
      return this.loading || this.tiposOdf.length === 0 || this.tipoActualDeshabilitado
    }
  },

  watch: {
    visible: {
      async handler (val) {
        this.visibleProxy = val
        if (val) {
          if (!this.isNewRecord && this.value) {
            // Usar el CURRENT_ODF del store que ya fue cargado
            this.setFields(this.value)
          } else if (this.isNewRecord) {
            this.resetForm()
          }

          try {
            await Promise.all([
              this.loadCuartos(),
              this.loadTiposOdf(),
              this.loadFabricantesOdf()
            ])
          } catch (error) {
            console.error('Error en carga de datos:', error)
          }
        }
      },
      immediate: true
    },

    // Observar cambios en CURRENT_ODF del store
    '$store.getters.CURRENT_ODF': {
      handler (currentOdf) {
        if (!this.isNewRecord && currentOdf) {
          this.setFields(currentOdf)
        }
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

    setFields (odf) {
      let estadoBoolean = true // Por defecto habilitado

      if (odf.estado !== undefined && odf.estado !== null) {
        if (typeof odf.estado === 'boolean') {
          estadoBoolean = odf.estado
        } else if (typeof odf.estado === 'number') {
          estadoBoolean = odf.estado === 1
        } else if (typeof odf.estado === 'string') {
          estadoBoolean = odf.estado === '1' || odf.estado.toLowerCase() === 'true'
        }
      }

      this.fields = {
        id: odf.id || null,
        codigo_odf: odf.codigo_odf || '',
        tipo_id: odf.tipo_id || (odf.tipo && odf.tipo.id) || null,
        cuarto_id: odf.cuarto_id || (odf.cuarto && odf.cuarto.id) || null,
        fabricante: odf.fabricante || '',
        cant_puertos: odf.cant_puertos || '',
        estado: estadoBoolean
      }
    },

    getTipoOdfHint () {
      if (this.tiposOdf.length === 0) {
        return 'Aviso: No hay tipos de ODF habilitados disponibles'
      } else if (!this.fields.tipo_id) {
        return this.isNewRecord
          ? 'Aviso: Campo obligatorio - debe seleccionar un tipo de ODF'
          : 'Seleccione un tipo de ODF (opcional)'
      } else if (this.tipoActualDeshabilitado) {
        return 'Aviso: Tipo ODF actual preservado (deshabilitado)'
      } else {
        return 'Tipo ODF seleccionado'
      }
    },

    getCuartoHint () {
      if (this.cuartos.length === 0) {
        return 'Aviso: No hay cuartos habilitados disponibles'
      } else if (!this.fields.cuarto_id) {
        return this.isNewRecord
          ? 'Aviso: Campo obligatorio - debe seleccionar un codigo de cuarto'
          : 'Seleccione un cuarto (opcional)'
      } else if (this.cuartoActualDeshabilitado) {
        return 'Aviso: Codigo de Cuarto actual preservado (deshabilitado)'
      } else {
        return 'Codigo de Cuarto seleccionado'
      }
    },

    async loadCuartos () {
      try {
        const response = await cuartoService.get({ itemsPerPage: 1000, estado: 1 })
        let datos = response.data
        this.cuartos = datos.data || datos.items || (Array.isArray(datos) ? datos : [])
      } catch (error) {
        console.error('Error al cargar cuartos:', error)
        this.cuartos = []
      }
    },

    async loadTiposOdf () {
      try {
        const response = await tipoOdfService.get({ itemsPerPage: 1000, estado: 1 })
        let datos = response.data
        this.tiposOdf = datos.data || datos.items || (Array.isArray(datos) ? datos : [])
      } catch (error) {
        console.error('Error al cargar tipos ODF:', error)
        this.tiposOdf = []
      }
    },

    async loadFabricantesOdf () {
      try {
        const response = await fabricanteOdfService.get({ itemsPerPage: 1000, estado: 1 })
        const datos = response.data
        this.fabricantesOdf = datos.data || datos.items || (Array.isArray(datos) ? datos : [])
      } catch (error) {
        console.error('Error al cargar fabricantes ODF:', error)
        this.fabricantesOdf = []
      }
    },

    resetForm () {
      this.fields = {
        id: null,
        codigo_odf: '',
        tipo_id: null,
        cuarto_id: null,
        fabricante: '',
        cant_puertos: '',
        estado: true
      }
      this.formErrors = {}
      if (this.$refs.form) {
        this.$refs.form.resetValidation()
      }
    },

    async saveForm () {
      this.loading = true
      this.formErrors = {}

      const payload = {
        codigo_odf: this.fields.codigo_odf,
        fabricante: this.fields.fabricante,
        cant_puertos: parseInt(this.fields.cant_puertos) || 0,
        estado: this.fields.estado ? 1 : 0,
        cuarto_id: this.fields.cuarto_id,
        tipo_id: this.fields.tipo_id
      }

      if (!this.isNewRecord && this.fields.id) {
        payload.id = this.fields.id
      }

      try {
        let response
        if (this.isNewRecord) {
          response = await odfService.create(payload)
        } else {
          response = await odfService.update(this.editedId, payload)
        }

        this.$emit('save', {
          insert: this.isNewRecord,
          data: response.data || payload
        })
        this.visibleProxy = false

        if (this.$toast && this.$toast.success) {
          this.$toast.success(this.isNewRecord
            ? 'ODF creado satisfactoriamente'
            : 'ODF actualizado satisfactoriamente')
        }
      } catch (error) {
        console.error('Error al guardar:', error.response || error)
        if (error.response && error.response.status === 400) {
          const errors = error.response.data
          Object.keys(errors).forEach(field => {
            this.$set(this.formErrors, field, errors[field][0])
          })
          if (this.$toast && this.$toast.error) {
            this.$toast.error('Revise los errores en el formulario')
          }
        } else {
          if (this.$toast && this.$toast.error) {
            this.$toast.error('Error al guardar ODF: ' + error.message)
          }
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
