<template>
  <v-dialog v-model="visibleProxy" scrollable persistent max-width="1000px">
    <v-card class="form-card">
      <v-card-title class="title primary white--text">
        <v-icon left color="white">mdi-account</v-icon>
        {{ title }}
        <v-spacer></v-spacer>
        <v-switch
          v-if="!isNewRecord"
          v-model="fields.is_active"
          :label="fields.is_active ? 'Habilitado' : 'Deshabilitado'"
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
            <!-- SECCIÓN INFORMACIÓN PERSONAL -->
            <v-row class="section-border primary-light">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title primary--text">
                  <v-icon small color="primary" class="mr-2">mdi-account-circle</v-icon>
                  Información Personal
                </h3>
              </v-col>

              <!-- Usuario -->
              <v-col cols="12" md="6">
                <v-text-field
                  v-model="fields.username"
                  label="Usuario *"
                  :disabled="!isNewRecord || loading"
                  :rules="[v => !!v || 'El usuario es obligatorio']"
                  outlined
                  dense
                  required
                  prepend-inner-icon="mdi-account"
                  color="primary"
                  @blur="verifyLDAP"
                />
                <small class="grey--text">* Se buscará automáticamente en LDAP</small>
              </v-col>

              <!-- Campos de LDAP solo visibles después de la verificación -->
              <template v-if="showLDAPFields">
                <v-col cols="12" md="6">
                  <v-text-field
                    v-model="fields.email"
                    label="Email"
                    outlined
                    dense
                    prepend-inner-icon="mdi-email"
                    color="primary"
                    :disabled="true"
                    readonly
                  />
                </v-col>

                <v-col cols="12" md="6">
                  <v-text-field
                    v-model="fields.first_name"
                    label="Nombre"
                    outlined
                    dense
                    prepend-inner-icon="mdi-card-account-details"
                    color="primary"
                    :disabled="true"
                    readonly
                  />
                </v-col>

                <v-col cols="12" md="6">
                  <v-text-field
                    v-model="fields.last_name"
                    label="Apellido"
                    outlined
                    dense
                    prepend-inner-icon="mdi-card-account-details-outline"
                    color="primary"
                    :disabled="true"
                    readonly
                  />
                </v-col>
              </template>

              <!-- Campos de solo lectura para edición -->
              <template v-if="!isNewRecord">
                <v-col cols="12" md="6">
                  <v-text-field
                    v-model="fields.email"
                    label="Email"
                    outlined
                    dense
                    prepend-inner-icon="mdi-email"
                    color="primary"
                    :disabled="true"
                    readonly
                  />
                </v-col>

                <v-col cols="12" md="6">
                  <v-text-field
                    v-model="fields.first_name"
                    label="Nombre"
                    outlined
                    dense
                    prepend-inner-icon="mdi-card-account-details"
                    color="primary"
                    :disabled="true"
                    readonly
                  />
                </v-col>

                <v-col cols="12" md="6">
                  <v-text-field
                    v-model="fields.last_name"
                    label="Apellido"
                    outlined
                    dense
                    prepend-inner-icon="mdi-card-account-details-outline"
                    color="primary"
                    :disabled="true"
                    readonly
                  />
                </v-col>
              </template>
            </v-row>

            <!-- SECCIÓN ORGANIZACIÓN Y ROLES -->
            <v-row class="section-border success-light mt-4">
              <v-col cols="12" class="pb-0">
                <h3 class="section-title success--text">
                  <v-icon small color="success" class="mr-2">mdi-shield-account</v-icon>
                  Configuración de Acceso
                </h3>
              </v-col>

              <!-- Organización -->
              <v-col cols="12" md="6">
                <v-select
                  v-model="fields.organizacion_id"
                  :items="organizaciones"
                  item-text="nombre"
                  item-value="id"
                  label="Organización *"
                  :rules="[v => !!v || 'La organización es obligatoria']"
                  outlined
                  dense
                  required
                  prepend-inner-icon="mdi-office-building"
                  color="primary"
                  :loading="loadingOrganizaciones"
                />
              </v-col>

              <!-- Roles -->
              <v-col cols="12" md="6">
                <v-select
                  v-model="fields.roles_ids"
                  :items="roles"
                  item-text="name"
                  item-value="id"
                  label="Roles *"
                  multiple
                  :rules="[v => v.length > 0 || 'Seleccione al menos un rol']"
                  outlined
                  dense
                  required
                  prepend-inner-icon="mdi-account-key"
                  color="primary"
                  :loading="loadingRoles"
                >
                  <template v-slot:selection="{ item }">
                    <v-chip small color="blue" dark class="ma-1">
                      {{ item.name }}
                    </v-chip>
                  </template>
                </v-select>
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
import OrganizacionService from '@/services/OrganizacionService'
import RoleService from '@/services/RoleService'
import UserService from '@/services/UserService'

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
      loadingOrganizaciones: false,
      loadingRoles: false,
      organizaciones: [],
      roles: [],
      fields: {
        username: '',
        email: '',
        first_name: '',
        last_name: '',
        organizacion_id: null,
        is_active: true,
        roles_ids: []
      },
      visibleProxy: false,
      ldapData: null,
      usernameExists: false
    }
  },

  computed: {
    title () {
      return this.isNewRecord ? 'Nuevo Usuario' : 'Editar Usuario'
    },
    showLDAPFields () {
      return this.isNewRecord && this.ldapData
    }
  },

  watch: {
    visible: {
      async handler (val) {
        this.visibleProxy = val

        if (val) {
          this.loading = true

          try {
            this.resetForm()
            await this.loadOptions()

            if (!this.isNewRecord && this.editedId) {
              await this.loadUserData()
              await this.$nextTick()
            }
          } catch (error) {
            this.$toast.error('Error al cargar el formulario')
          } finally {
            this.loading = false
          }
        }
      },
      immediate: true
    }
  },

  methods: {
    // En el método loadOptions de UserForm.vue
    async loadOptions () {
      try {
        // Cargar organizaciones usando el endpoint especial para selects
        this.loadingOrganizaciones = true
        const orgResponse = await OrganizacionService.getAllForSelect()

        let organizacionesData = []
        // FORMATO ESPERADO: { success: true, data: [...], total: X }
        if (orgResponse.data && orgResponse.data.success && orgResponse.data.data) {
          organizacionesData = orgResponse.data.data
        } else if (Array.isArray(orgResponse.data)) {
          organizacionesData = orgResponse.data
        }

        this.organizaciones = organizacionesData.map(org => ({
          id: org.id ? String(org.id) : null,
          nombre: org.nombre || org.name || 'Sin nombre'
        })).filter(org => org.id)

        // Cargar roles (similar corrección si es necesario)
        this.loadingRoles = true
        const rolesResponse = await RoleService.getAll()

        let rolesData = []
        // FORMATO ESPERADO: { _meta: {...}, data: [...] }
        if (rolesResponse.data && rolesResponse.data.data) {
          rolesData = rolesResponse.data.data
        } else if (Array.isArray(rolesResponse.data)) {
          rolesData = rolesResponse.data
        }

        this.roles = rolesData.map(role => ({
          id: role.id ? String(role.id) : null,
          name: role.name || role.nombre || 'Sin nombre'
        })).filter(role => role.id)
      } catch (error) {
        console.error('❌ Error cargando opciones:', error)
        this.$toast.error('Error cargando opciones del formulario')
      } finally {
        this.loadingOrganizaciones = false
        this.loadingRoles = false
      }
    },

    async loadUserData () {
      try {
        const response = await UserService.getById(this.editedId)

        let userData = null
        if (response.data && response.data.success && response.data.user) {
          userData = response.data.user
        } else if (response.data && response.data.id) {
          userData = response.data
        }

        if (!userData) throw new Error('Formato de respuesta inesperado')

        // EXTRAER ORGANIZACIÓN - SIMPLIFICADO
        let organizacionId = null

        // Usar organizacion_id si está disponible (directo del backend)
        if (userData.organizacion_id !== undefined && userData.organizacion_id !== null) {
          organizacionId = String(userData.organizacion_id)
        } else if (userData.organizacion && typeof userData.organizacion === 'object') {
          organizacionId = String(userData.organizacion.id || userData.organizacion.pk)
        } else if (userData.organizacion_nombre && this.organizaciones.length > 0) {
          const orgEncontrada = this.organizaciones.find(org => {
            const orgNombre = org.nombre || org.name || ''
            return orgNombre.toLowerCase() === userData.organizacion_nombre.toLowerCase()
          })

          if (orgEncontrada) {
            organizacionId = String(orgEncontrada.id)
          }
        }
        if (!organizacionId && this.organizaciones.length > 0) {
          organizacionId = String(this.organizaciones[0].id)
          console.warn('⚠️ Usando primera organización disponible como fallback:', organizacionId)
        }

        // EXTRAER ROLES - Mejorado
        let rolesIds = []

        // Usar roles_ids si está disponible
        if (userData.roles_ids && Array.isArray(userData.roles_ids)) {
          rolesIds = userData.roles_ids.map(id => String(id))
        } else if (userData.roles && Array.isArray(userData.roles)) {
          // Para cada nombre de rol, buscar el ID correspondiente
          for (const rolNombre of userData.roles) {
            const rolEncontrado = this.roles.find(rol => {
              const rolName = rol.name || rol.nombre || ''
              return rolName.toLowerCase() === rolNombre.toLowerCase()
            })

            if (rolEncontrado && rolEncontrado.id) {
              rolesIds.push(String(rolEncontrado.id))
            }
          }
        }

        // Asignar los campos - ASEGURAR que organizacionId sea string
        this.fields = {
          username: userData.username || '',
          email: userData.email || '',
          first_name: userData.first_name || '',
          last_name: userData.last_name || '',
          organizacion_id: organizacionId, // ← Ahora siempre tendrá el valor correcto
          is_active: userData.is_active !== undefined ? userData.is_active : true,
          roles_ids: rolesIds
        }
      } catch (error) {
        console.error('❌ Error cargando datos del usuario:', error)
        console.error('❌ Error completo:', error.response || error)
        this.$toast.error('Error al cargar datos del usuario')
      }
    },

    async checkUserExistsInDB (username) {
      try {
        const response = await UserService.get({ search: username, per_page: 1 })

        let users = []
        if (response.data && response.data.data && Array.isArray(response.data.data)) {
          users = response.data.data
        } else if (response.data && response.data.results && Array.isArray(response.data.results)) {
          users = response.data.results
        } else if (Array.isArray(response.data)) {
          users = response.data
        }

        const exists = users.some(user =>
          user.username && user.username.toLowerCase() === username.toLowerCase()
        )

        this.usernameExists = exists

        if (exists) {
          this.$toast.error('El usuario ya existe en el sistema')
          return true
        }
        return false
      } catch (error) {
        return false
      }
    },

    async verifyLDAP () {
      if (!this.fields.username || !this.isNewRecord) return

      this.loading = true
      try {
        const existsInDB = await this.checkUserExistsInDB(this.fields.username)
        if (existsInDB) return

        const result = await this.$store.dispatch('VERIFY_LDAP', this.fields.username)

        if (result && result.success && result.exists_in_ldap) {
          this.ldapData = result.data_available

          if (this.ldapData) {
            this.fields.email = this.ldapData.email || ''
            this.fields.first_name = this.ldapData.first_name || ''
            this.fields.last_name = this.ldapData.last_name || ''
          }

          this.$toast.info('Datos obtenidos automáticamente de LDAP')
        } else if (result && !result.exists_in_ldap) {
          this.$toast.error('Usuario no válido para Active Directory. No se puede crear.')
          this.fields.email = ''
          this.fields.first_name = ''
          this.fields.last_name = ''
          this.ldapData = null
          this.usernameExists = false
        }
      } catch (error) {
        this.$toast.error('Error al verificar usuario en LDAP')
      } finally {
        this.loading = false
      }
    },

    resetForm () {
      this.fields = {
        username: '',
        email: '',
        first_name: '',
        last_name: '',
        organizacion_id: null,
        is_active: true,
        roles_ids: []
      }
      this.ldapData = null
      this.usernameExists = false
      if (this.$refs.form) {
        this.$refs.form.resetValidation()
      }
    },

    async saveForm () {
      if (!this.$refs.form.validate()) {
        return
      }

      // Validaciones adicionales para creación
      if (this.isNewRecord) {
        if (this.usernameExists) {
          this.$toast.error('El usuario ya existe en el sistema')
          return
        }

        if (!this.ldapData) {
          this.$toast.error('El usuario no existe en LDAP. No se pueden crear usuarios locales.')
          return
        }

        if (!this.fields.email || !this.fields.first_name || !this.fields.last_name) {
          this.$toast.error('Faltan datos requeridos del usuario en LDAP')
          return
        }
      }

      this.loading = true

      try {
        let result

        if (this.isNewRecord) {
          const payload = {
            username: this.fields.username.trim(),
            email: this.fields.email.trim(),
            first_name: this.fields.first_name.trim(),
            last_name: this.fields.last_name.trim(),
            organizacion_id: this.fields.organizacion_id,
            roles_ids: this.fields.roles_ids,
            is_active: this.fields.is_active
          }

          // CORREGIDO: Usar el namespace 'user/' para la acción CREATE_USER
          result = await this.$store.dispatch('user/CREATE_USER', payload)

          if (result && result.success) {
            this.$toast.success('Usuario creado exitosamente')
            this.resetForm()
            this.$emit('close')
            this.$emit('updated')
          } else {
            const errorMsg = result?.error || 'Error creando usuario'
            this.$toast.error(errorMsg)
          }
        } else {
          const payload = {
            id: this.editedId,
            organizacion_id: this.fields.organizacion_id ? parseInt(this.fields.organizacion_id) : null,
            roles_ids: this.fields.roles_ids.map(id => parseInt(id)),
            is_active: this.fields.is_active
          }

          result = await this.$store.dispatch('user/UPDATE_USER', payload)

          if (result && result.success) {
            this.$toast.success('Usuario actualizado exitosamente')
            this.$emit('updated', result.user || {})
            this.resetForm()
            this.$emit('close')
          } else {
            throw new Error(result?.error || 'Error actualizando usuario')
          }
        }
      } catch (error) {
        this.$toast.error(error.message || 'No se pudo guardar el usuario')
      } finally {
        this.loading = false
      }
    },

    cancelForm () {
      this.$emit('cancel')
      this.$emit('close')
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
