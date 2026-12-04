<template>
  <v-dialog v-model="visibleProxy" scrollable persistent max-width="800px">
    <v-card class="form-card">
      <v-card-title class="title primary white--text">
        <v-icon left color="white">mdi-playlist-check</v-icon>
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
            <!-- SECCIÓN CÓDIGO -->
            <v-row class="section-border primary-light mb-4">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title primary--text">
                  <v-icon small color="primary" class="mr-2">mdi-barcode</v-icon>
                  Código de Identificación
                </h3>
              </v-col>

              <!-- Código -->
              <v-col cols="12" class="pt-0">
                <v-text-field
                  v-model="fields.codigo"
                  label="Código del Activo"
                  outlined
                  dense
                  prepend-inner-icon="mdi-numeric"
                  color="primary"
                  :rules="[v => !!v || 'El código es requerido']"
                  required
                />
              </v-col>
            </v-row>
            <!-- SECCIÓN INFORMACIÓN BÁSICA -->
            <v-row class="section-border primary-light">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title primary--text">
                  <v-icon small color="primary" class="mr-2">mdi-information</v-icon>
                  Información del Activo
                </h3>
              </v-col>

              <!-- Modelo -->
              <v-col cols="12" md="6" class="pt-0">
                <v-select
                  v-model="fields.modelo_id"
                  :items="modelos"
                  item-text="descripcion"
                  item-value="id"
                  label="Modelo"
                  outlined
                  dense
                  prepend-inner-icon="mdi-tag"
                  color="primary"
                  :loading="loadingModelos"
                  clearable
                >
                  <template v-slot:selection="{ item }">
                    {{ item.descripcion }}
                  </template>
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.descripcion }}</v-list-item-title>
                    </v-list-item-content>
                  </template>
                </v-select>
              </v-col>

              <!-- Marca -->
              <v-col cols="12" md="6" class="pt-0">
                <v-select
                  v-model="fields.marca_id"
                  :items="marcas"
                  item-text="descripcion"
                  item-value="id"
                  label="Marca"
                  outlined
                  dense
                  prepend-inner-icon="mdi-factory"
                  color="primary"
                  :loading="loadingMarcas"
                  clearable
                >
                  <template v-slot:selection="{ item }">
                    {{ item.descripcion }}
                  </template>
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.descripcion }}</v-list-item-title>
                    </v-list-item-content>
                  </template>
                </v-select>
              </v-col>

              <!-- Descripción -->
              <v-col cols="12" class="pt-0">
                <v-text-field
                  v-model="fields.descripcion"
                  label="Descripción"
                  outlined
                  dense
                  prepend-inner-icon="mdi-text"
                  color="primary"
                />
              </v-col>

              <!-- Información adicional -->
              <v-col cols="12" class="pt-0">
                <v-alert
                  v-if="fields.modelo_id && fields.marca_id && fields.descripcion"
                  type="success"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-check-circle</v-icon>
                  Información básica del activo completada correctamente
                </v-alert>
                <v-alert
                  v-else
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-information</v-icon>
                  Complete la información básica del activo
                </v-alert>
              </v-col>
            </v-row>

            <!-- SECCIÓN UBICACIÓN Y CLASIFICACIÓN -->
            <v-row class="section-border success-light mt-4">
              <v-col cols="12" class="pb-0 d-flex justify-space-between align-center">
                <h3 class="section-title success--text">
                  <v-icon small color="success" class="mr-2">mdi-cube</v-icon>
                  Ubicación y Clasificación
                </h3>
                <div class="d-flex">
                  <v-btn
                    small
                    text
                    color="primary"
                    class="mr-2"
                    @click="goToNuevoCuarto"
                  >
                    <v-icon left small>mdi-plus-circle</v-icon>
                    Agregar Cuarto
                  </v-btn>
                  <v-btn
                    small
                    text
                    color="primary"
                    @click="goToNuevoTipoActivo"
                  >
                    <v-icon left small>mdi-plus-circle</v-icon>
                    Agregar Tipo Activo
                  </v-btn>
                </div>
              </v-col>

              <!-- Cuarto -->
              <v-col cols="12" md="6" class="pt-0">
                <v-autocomplete
                  v-model="fields.cuarto_id"
                  :items="cuartos"
                  item-text="codigo"
                  item-value="id"
                  label="Cuarto *"
                  outlined
                  dense
                  prepend-inner-icon="mdi-door"
                  color="primary"
                  :loading="loadingCuartos"
                  :rules="[v => !!v || 'El cuarto es requerido']"
                  required
                  :filter="filtrarCuarto"
                >
                  <template v-slot:selection="{ item }">
                    {{ item.codigo }} - {{ item.descripcion || 'Sin descripción' }}
                  </template>
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.codigo }}</v-list-item-title>
                      <v-list-item-subtitle v-if="item.descripcion" class="caption grey--text">
                        {{ item.descripcion }}
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                </v-autocomplete>
              </v-col>

              <!-- Tipo -->
              <v-col cols="12" md="6" class="pt-0">
                <v-select
                  v-model="fields.tipo_id"
                  :items="tipos"
                  item-text="descripcion"
                  item-value="id"
                  label="Tipo de Activo *"
                  outlined
                  dense
                  prepend-inner-icon="mdi-shape"
                  color="primary"
                  :loading="loadingTipos"
                  :rules="[v => !!v || 'El tipo de activo es requerido']"
                  required
                >
                  <template v-slot:selection="{ item }">
                    {{ item.descripcion }}
                  </template>
                  <template v-slot:item="{ item }">
                    <v-list-item-content>
                      <v-list-item-title>{{ item.descripcion }}</v-list-item-title>
                      <v-list-item-subtitle v-if="item.caracteristicas" class="caption grey--text">
                        {{ item.caracteristicas }}
                      </v-list-item-subtitle>
                    </v-list-item-content>
                  </template>
                </v-select>
              </v-col>

              <!-- Información de ubicación -->
              <v-col cols="12" class="pt-0">
                <v-alert
                  v-if="fields.cuarto_id && fields.tipo_id"
                  type="success"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-check-circle</v-icon>
                  Activo clasificado y ubicado correctamente
                </v-alert>
                <v-alert
                  v-else-if="fields.cuarto_id || fields.tipo_id"
                  type="info"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-information</v-icon>
                  {{ fields.cuarto_id ? 'Seleccione el tipo de activo' : 'Seleccione el cuarto' }}
                </v-alert>
                <v-alert
                  v-else
                  type="warning"
                  dense
                  outlined
                  class="mb-0"
                >
                  <v-icon small left>mdi-alert</v-icon>
                  Seleccione el cuarto y tipo para clasificar el activo
                </v-alert>
              </v-col>
            </v-row>

            <!-- SECCIÓN ESTADO -->
            <v-row class="section-border warning-light mt-4" v-if="!isNewRecord">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title warning--text">
                  <v-icon small color="warning" class="mr-2">mdi-toggle-switch</v-icon>
                  Estado del Activo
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
                  {{ fields.estado ? 'El activo está habilitado y disponible para uso' : 'El activo está deshabilitado y no estará disponible' }}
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
import activoService from '@/services/ActivoService'
import cuartoService from '@/services/CuartoService'
import tipoActivoService from '@/services/TipoActivoService'
import marcaActivoService from '@/services/MarcaActivoService'
import modeloActivoService from '@/services/ModeloActivoService'

export default {
  props: {
    visible: Boolean,
    isNewRecord: Boolean,
    editedId: {
      type: [Number, String],
      default: null
    },
    value: Object
  },
  data () {
    return {
      loading: false,
      loadingCuartos: false,
      loadingTipos: false,
      loadingMarcas: false,
      loadingModelos: false,
      marcas: [],
      modelos: [],
      cuartos: [],
      tipos: [],
      fields: {
        codigo: '',
        tipo_id: null,
        cuarto_id: null,
        modelo_id: null, // Cambiado de 'modelo' (string) a 'modelo_id' (number)
        marca_id: null, // Cambiado de 'marca' (string) a 'marca_id' (number)
        descripcion: '',
        estado: true
      },
      visibleProxy: false,
      originalData: null // Para guardar los datos originales
    }
  },
  computed: {
    title () {
      return this.isNewRecord ? 'Nuevo Activo' : 'Editar Activo'
    }
  },
  watch: {
    visible: {
      async handler (val) {
        this.visibleProxy = val
        if (val) {
          // Cargar los selects primero y ESPERAR a que terminen
          await this.loadSelects()

          if (!this.isNewRecord && this.value) {
            // Ahora asignar los valores después de que los selects estén cargados
            this.setFormData(this.value)
          } else if (this.isNewRecord) {
            this.resetForm()
          }
        }
      },
      immediate: true
    }
  },
  methods: {
    filtrarCuarto (item, queryText, itemText) {
      const query = (queryText || '').toString().toLowerCase()
      const codigo = (itemText || '').toString().toLowerCase()
      const descripcion = (item && item.descripcion ? item.descripcion : '').toString().toLowerCase()
      return codigo.includes(query) || descripcion.includes(query)
    },
    async loadSelects () {
      // Cargar cuartos, tipos, marcas y modelos en paralelo
      await Promise.all([
        this.loadCuartos(),
        this.loadTipos(),
        this.loadMarcas(),
        this.loadModelos()
      ])
    },

    async loadCuartos () {
      this.loadingCuartos = true
      try {
        const { data } = await cuartoService.get({ itemsPerPage: 1000 })

        // Manejar diferentes estructuras de respuesta
        let cuartosData = []

        if (Array.isArray(data.items)) {
          cuartosData = data.items
        } else if (Array.isArray(data.data)) {
          cuartosData = data.data
        } else if (Array.isArray(data)) {
          cuartosData = data
        } else {
          console.warn('Estructura de datos de cuartos no reconocida:', data)
          cuartosData = []
        }

        // Mapear correctamente los datos
        this.cuartos = cuartosData.map(cuarto => ({
          id: cuarto.id,
          codigo: cuarto.codigo || `C-${cuarto.id}`,
          descripcion: cuarto.descripcion || ''
        }))
      } catch (error) {
        console.error('Error al cargar cuartos:', error)
        this.cuartos = []
      } finally {
        this.loadingCuartos = false
      }
    },

    async loadTipos () {
      this.loadingTipos = true
      try {
        const { data } = await tipoActivoService.get({ itemsPerPage: 1000 })

        // Manejar diferentes estructuras de respuesta
        let tiposData = []

        if (Array.isArray(data.data)) {
          tiposData = data.data
        } else if (Array.isArray(data.items)) {
          tiposData = data.items
        } else if (Array.isArray(data)) {
          tiposData = data
        } else {
          console.warn('Estructura de datos de tipos no reconocida:', data)
          tiposData = []
        }

        // Mapear correctamente los datos
        this.tipos = tiposData.map(tipo => ({
          id: tipo.id,
          descripcion: tipo.descripcion || tipo.nombre || `Tipo ${tipo.id}`,
          caracteristicas: tipo.caracteristicas || ''
        }))
      } catch (error) {
        console.error('Error al cargar tipos:', error)
        this.tipos = []
      } finally {
        this.loadingTipos = false
      }
    },

    async loadMarcas () {
      this.loadingMarcas = true
      try {
        const { data } = await marcaActivoService.get({
          estado: 1, // Solo marcas habilitadas
          itemsPerPage: 1000
        })

        let marcasData = []
        if (Array.isArray(data.items)) {
          marcasData = data.items
        } else if (Array.isArray(data.data)) {
          marcasData = data.data
        } else if (Array.isArray(data)) {
          marcasData = data
        }

        this.marcas = marcasData.map(marca => ({
          id: marca.id,
          descripcion: marca.descripcion || `Marca ${marca.id}`
        }))
      } catch (error) {
        console.error('Error al cargar marcas:', error)
        this.marcas = []
      } finally {
        this.loadingMarcas = false
      }
    },

    async loadModelos () {
      this.loadingModelos = true
      try {
        const { data } = await modeloActivoService.get({
          estado: 1, // Solo modelos habilitados
          itemsPerPage: 1000
        })

        let modelosData = []
        if (Array.isArray(data.items)) {
          modelosData = data.items
        } else if (Array.isArray(data.data)) {
          modelosData = data.data
        } else if (Array.isArray(data)) {
          modelosData = data
        }

        this.modelos = modelosData.map(modelo => ({
          id: modelo.id,
          descripcion: modelo.descripcion || `Modelo ${modelo.id}`
        }))
      } catch (error) {
        console.error('Error al cargar modelos:', error)
        this.modelos = []
      } finally {
        this.loadingModelos = false
      }
    },

    setFormData (value) {
      const v = value
      console.log('Datos recibidos para editar:', v)

      // Guardar datos originales para referencia
      this.originalData = { ...v }

      // Extraer IDs directamente en la asignación
      this.fields = {
        codigo: v.codigo || '',
        // Extraer marca_id de diferentes formas
        marca_id:
          v.marca_id !== undefined && v.marca_id !== null ? v.marca_id
            : (v.marca && typeof v.marca === 'object' && v.marca.id) ? v.marca.id
              : (v.marca && typeof v.marca === 'number') ? v.marca
                : null,
        // Extraer modelo_id de diferentes formas
        modelo_id:
          v.modelo_id !== undefined && v.modelo_id !== null ? v.modelo_id
            : (v.modelo && typeof v.modelo === 'object' && v.modelo.id) ? v.modelo.id
              : (v.modelo && typeof v.modelo === 'number') ? v.modelo
                : null,
        descripcion: v.descripcion || '',
        // Extraer cuarto_id
        cuarto_id:
          v.cuarto_id !== undefined && v.cuarto_id !== null ? v.cuarto_id
            : (v.cuarto && typeof v.cuarto === 'object' && v.cuarto.id) ? v.cuarto.id
              : (v.cuarto && typeof v.cuarto === 'number') ? v.cuarto
                : (v.cuarto_codigo && this.cuartos.find(c => c.codigo === v.cuarto_codigo)) ? this.cuartos.find(c => c.codigo === v.cuarto_codigo).id
                  : null,
        // Extraer tipo_id
        tipo_id:
          v.tipo_id !== undefined && v.tipo_id !== null ? v.tipo_id
            : (v.tipo && typeof v.tipo === 'object' && v.tipo.id) ? v.tipo.id
              : (v.tipo && typeof v.tipo === 'number') ? v.tipo
                : (v.tipo_nombre && this.tipos.find(t => t.descripcion === v.tipo_nombre)) ? this.tipos.find(t => t.descripcion === v.tipo_nombre).id
                  : null,
        estado: v.estado === 1 || v.estado === true
      }

      console.log('Campos asignados:', this.fields)

      // Verificar y cargar marcas/modelos específicos si no están en las listas
      this.verificarYCargarMarcaEspecifica(this.fields.marca_id)
      this.verificarYCargarModeloEspecifico(this.fields.modelo_id)
      this.verificarYCargarCuartoEspecifico(this.fields.cuarto_id)
      this.verificarYCargarTipoEspecifico(this.fields.tipo_id)
    },

    async cargarCuartoEspecifico (cuartoId) {
      try {
        const { data } = await cuartoService.getById(cuartoId)
        console.log('Cuarto específico cargado:', data)
        // Agregar a la lista si no existe
        if (!this.cuartos.find(c => c.id === cuartoId)) {
          this.cuartos.push({
            id: data.id,
            codigo: data.codigo || `C-${data.id}`,
            descripcion: data.descripcion || ''
          })
        }
      } catch (error) {
        console.error('Error al cargar cuarto específico:', error)
      }
    },

    async cargarTipoEspecifico (tipoId) {
      try {
        const { data } = await tipoActivoService.getById(tipoId)
        console.log('Tipo específico cargado:', data)
        // Agregar a la lista si no existe
        if (!this.tipos.find(t => t.id === tipoId)) {
          this.tipos.push({
            id: data.id,
            descripcion: data.descripcion || `Tipo ${data.id}`,
            caracteristicas: ''
          })
        }
      } catch (error) {
        console.error('Error al cargar tipo específico:', error)
      }
    },

    async cargarMarcaEspecifica (marcaId) {
      try {
        const { data } = await marcaActivoService.getById(marcaId)
        console.log('Marca específica cargada:', data)
        // Agregar a la lista si no existe
        if (!this.marcas.find(m => m.id === marcaId)) {
          this.marcas.push({
            id: data.id,
            descripcion: data.descripcion || `Marca ${data.id}`
          })
        }
      } catch (error) {
        console.error('Error al cargar marca específica:', error)
      }
    },

    async cargarModeloEspecifico (modeloId) {
      try {
        const { data } = await modeloActivoService.getById(modeloId)
        console.log('Modelo específico cargado:', data)
        // Agregar a la lista si no existe
        if (!this.modelos.find(m => m.id === modeloId)) {
          this.modelos.push({
            id: data.id,
            descripcion: data.descripcion || `Modelo ${data.id}`
          })
        }
      } catch (error) {
        console.error('Error al cargar modelo específico:', error)
      }
    },

    verificarYCargarMarcaEspecifica (marcaId) {
      if (marcaId && !this.marcas.find(m => m.id === marcaId)) {
        console.warn(`Marca ID ${marcaId} no encontrada en la lista`)
        this.cargarMarcaEspecifica(marcaId)
      }
    },

    verificarYCargarModeloEspecifico (modeloId) {
      if (modeloId && !this.modelos.find(m => m.id === modeloId)) {
        console.warn(`Modelo ID ${modeloId} no encontrado en la lista`)
        this.cargarModeloEspecifico(modeloId)
      }
    },

    verificarYCargarCuartoEspecifico (cuartoId) {
      if (cuartoId && !this.cuartos.find(c => c.id === cuartoId)) {
        console.warn(`Cuarto ID ${cuartoId} no encontrado en la lista`)
        this.cargarCuartoEspecifico(cuartoId)
      }
    },

    verificarYCargarTipoEspecifico (tipoId) {
      if (tipoId && !this.tipos.find(t => t.id === tipoId)) {
        console.warn(`Tipo ID ${tipoId} no encontrado en la lista`)
        this.cargarTipoEspecifico(tipoId)
      }
    },

    goToNuevoCuarto () {
      this.$emit('cancel')
      this.visibleProxy = false
      this.$router.push({ path: '/cuarto', query: { new: '1' } })
    },

    goToNuevoTipoActivo () {
      this.$emit('cancel')
      this.visibleProxy = false
      this.$router.push({ path: '/tipo-activo', query: { new: '1' } })
    },

    resetForm () {
      this.fields = {
        codigo: '',
        tipo_id: null,
        cuarto_id: null,
        modelo_id: null,
        marca_id: null,
        descripcion: '',
        estado: true
      }
      if (this.$refs.form) {
        this.$refs.form.resetValidation()
      }
    },

    async saveForm () {
      try {
        console.log('saveForm called, refs.form:', this.$refs.form)
        if (this.$refs.form) {
          const isValid = this.$refs.form.validate()
          console.log('validate() returned:', isValid)
          if (!isValid) return
        } else {
          console.warn('this.$refs.form is undefined!')
          return
        }
      } catch (e) {
        console.error('Error during validate():', e)
        return
      }
      console.log('Validation passed, setting loading=true')
      this.loading = true

      const payload = {
        codigo: this.fields.codigo,
        marca_id: this.fields.marca_id,
        modelo_id: this.fields.modelo_id,
        descripcion: this.fields.descripcion,
        cuarto_id: this.fields.cuarto_id,
        tipo_id: this.fields.tipo_id,
        estado: this.fields.estado ? 1 : 0
      }

      try {
        if (this.isNewRecord) {
          await activoService.create(payload)
        } else {
          if (!this.editedId) throw new Error('ID de edición ausente')
          await activoService.update(this.editedId, payload)
        }
        this.$emit('save', payload)
        this.visibleProxy = false
      } catch (error) {
        console.error('Error al guardar el activo:', error)
        if (this.$toast && this.$toast.error) {
          this.$toast.error(error.response?.data?.detail || 'No se pudo guardar el activo')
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
