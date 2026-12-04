<template>
  <div id="pageUser">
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
                      <v-icon dark size="32">mdi-account-supervisor</v-icon>
                    </v-avatar>
                    <div>
                      <h1 class="headline font-weight-bold primary--text mb-2">
                        Gestión de Usuarios
                      </h1>
                      <p class="subtitle-1 grey--text text--darken-2 mb-0">
                        Administre y consulte todos los usuarios del sistema
                      </p>
                    </div>
                  </div>
                </v-col>
                <v-col cols="12" md="4" class="text-right">
                  <v-btn
                    color="primary"
                    dark
                    large
                    @click="showUserForm(null)"
                    class="mb-2"
                    elevation="2"
                    :disabled="isSupervisor()"
                  >
                    <v-icon left>mdi-plus</v-icon>
                    Nuevo Usuario
                  </v-btn>
                  <div class="caption grey--text">
                    Total: {{ totalItems }} usuarios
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
                Lista de Usuarios
              </v-toolbar-title>
              <v-spacer></v-spacer>

              <!-- Buscador -->
              <v-col cols="12" sm="4" class="pr-4">
                <v-text-field
                  v-model="filter.search"
                  label="Buscar usuario..."
                  prepend-inner-icon="mdi-magnify"
                  hide-details
                  clearable
                  single-line
                  outlined
                  dense
                  background-color="white"
                  @input="debouncedLoadData"
                ></v-text-field>
              </v-col>

              <!-- Menú de filtros -->
              <filter-menu
                title="Filtrar Usuarios"
                :current-filter="currentFilter"
                @canceled="rollbackFilter()"
                @filtered="commitFilter()"
              >
                <v-row>
                  <v-col cols="12">
                    <v-select
                      v-model="filter.rol"
                      :items="availableRoles"
                      item-text="name"
                      item-value="id"
                      label="Rol"
                      outlined
                      clearable
                      hide-details
                      :loading="loadingRoles"
                      :disabled="availableRoles.length === 0"
                      prepend-icon="mdi-account-key"
                    >
                      <template v-slot:item="{ item }">
                        <v-list-item-content>
                          <v-list-item-title>{{ item.name }}</v-list-item-title>
                          <v-list-item-subtitle>{{ item.description }}</v-list-item-subtitle>
                        </v-list-item-content>
                      </template>
                    </v-select>
                  </v-col>
                </v-row>
                <v-row>
                  <v-col cols="12">
                    <v-select
                      v-model="filter.organizacion"
                      :items="availableOrganizaciones"
                      item-text="nombre"
                      item-value="id"
                      label="Organización"
                      outlined
                      clearable
                      hide-details
                      :loading="loadingOrganizaciones"
                      :disabled="availableOrganizaciones.length === 0"
                      prepend-icon="mdi-office-building"
                    ></v-select>
                  </v-col>
                </v-row>
                <v-row>
                  <v-col cols="12">
                    <v-select
                      v-model="filter.is_active"
                      :items="estados"
                      item-text="name"
                      item-value="value"
                      label="Estado"
                      outlined
                      clearable
                      hide-details
                      prepend-icon="mdi-toggle-switch"
                    ></v-select>
                  </v-col>
                </v-row>
              </filter-menu>

              <!-- Botón refrescar -->
              <v-tooltip top>
                <template v-slot:activator="{ on }">
                  <v-btn
                    icon
                    @click="reloadAllData"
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
                :items="users"
                :options.sync="paginationOptions"
                :server-items-length="totalItems"
                :loading="loadingItems"
                :footer-props="footer"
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
                      <span class="body-1 primary--text">Cargando usuarios...</span>
                    </v-col>
                  </v-row>
                </template>

                <!-- Columnas -->
                <template v-slot:item.username="{ item }">
                  <div class="d-flex align-center">
                    <v-avatar size="36" color="blue lighten-5" class="mr-3">
                      <v-icon small color="blue darken-2">mdi-account</v-icon>
                    </v-avatar>
                    <div>
                      <div class="body-2 font-weight-medium">{{ item.username || 'Sin usuario' }}</div>
                      <div class="caption grey--text">ID: {{ item.id }}</div>
                    </div>
                  </div>
                </template>

                <template v-slot:item.first_name="{ item }">
                  <v-chip small color="green lighten-5" text-color="green darken-2">
                    <v-icon left small color="green">mdi-account</v-icon>
                    {{ item.first_name || 'Sin nombre' }}
                  </v-chip>
                </template>

                <template v-slot:item.last_name="{ item }">
                  <v-chip small color="orange lighten-5" text-color="orange darken-2">
                    <v-icon left small color="orange">mdi-account</v-icon>
                    {{ item.last_name || 'Sin apellido' }}
                  </v-chip>
                </template>

                <template v-slot:item.email="{ item }">
                  <v-chip small color="purple lighten-5" text-color="purple darken-2">
                    <v-icon left small color="purple">mdi-email</v-icon>
                    {{ item.email || 'Sin email' }}
                  </v-chip>
                </template>

                <template v-slot:item.organizacion="{ item }">
                  <v-chip small color="cyan lighten-5" text-color="cyan darken-2">
                    <v-icon left small color="cyan">mdi-office-building</v-icon>
                    {{ item.organizacion_nombre || item.organizacion || 'Sin organización' }}
                  </v-chip>
                </template>

                <template v-slot:item.roles="{ item }">
                  <div class="d-flex flex-wrap">
                    <v-chip
                      v-for="(role, index) in item.roles"
                      :key="index"
                      color="blue"
                      dark
                      small
                      class="ma-1"
                    >
                      <v-icon left small>mdi-shield-account</v-icon>
                      {{ typeof role === 'object' ? role.name || role.rol_name : role }}
                    </v-chip>
                  </div>
                </template>

                <template v-slot:item.is_active="{ item }">
                  <v-chip
                    :color="item.is_active ? 'success' : 'error'"
                    dark
                    small
                    :outlined="!item.is_active"
                  >
                    <v-icon left small>{{ item.is_active ? 'mdi-check-circle' : 'mdi-close-circle' }}</v-icon>
                    {{ item.is_active ? 'Habilitado' : 'Deshabilitado' }}
                  </v-chip>
                </template>

                <!-- Botones de acción -->
                <template v-slot:item.action="{ item }">
                  <div v-if="!loadingItems && item.username !== currentUser.username" class="d-inline-flex action-column">
                    <!-- Botones para usuarios no supervisores -->
                    <div v-if="!isSupervisor()">
                      <v-tooltip top>
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="primary"
                            @click="showUserForm(item)"
                            v-on="on"
                            class="mr-2"
                          >
                            <v-icon size="20">mdi-pencil</v-icon>
                          </v-btn>
                        </template>
                        <span>Editar usuario</span>
                      </v-tooltip>

                      <v-tooltip top v-if="item.is_active">
                        <template v-slot:activator="{ on }">
                          <v-btn
                            depressed
                            icon
                            color="error"
                            @click="disableUser(item)"
                            v-on="on"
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
                            @click="enableUser(item)"
                            v-on="on"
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
                            @click="deleteUser(item)"
                            v-on="on"
                            class="ml-1"
                          >
                            <v-icon size="20">mdi-delete</v-icon>
                          </v-btn>
                        </template>
                        <span>Eliminar físicamente</span>
                      </v-tooltip>
                    </div>

                    <!-- Indicador de solo lectura para supervisores -->
                    <div v-else class="d-inline-flex action-column">
                      <v-chip small color="grey" text-color="white">
                        <v-icon left small>mdi-eye</v-icon>
                        Solo lectura
                      </v-chip>
                    </div>
                  </div>
                </template>

                <!-- Mensaje cuando no hay datos -->
                <template v-slot:no-data>
                  <div class="text-center py-8">
                    <v-icon size="64" color="grey lighten-2" class="mb-4">mdi-account-supervisor</v-icon>
                    <h3 class="title grey--text text--darken-2">No se encontraron usuarios</h3>
                    <p class="body-1 grey--text">No hay usuarios que coincidan con los criterios de búsqueda</p>
                    <v-btn
                      color="primary"
                      @click="showUserForm(null)"
                      class="mt-2"
                      :disabled="isSupervisor()"
                    >
                      <v-icon left>mdi-plus</v-icon>
                      Crear primer usuario
                    </v-btn>
                  </div>
                </template>
              </v-data-table>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>

      <!-- Formulario -->
      <user-form
        v-if="visibleForm"
        :value="editItem"
        :edited-id="editItem ? editItem.id : null"
        :is-new-record="!editItem"
        :visible="visibleForm"
        @updated="handleUserUpdated"
        @cancel="visibleForm = false"
        @close="visibleForm = false"
      ></user-form>
    </v-container>
  </div>
</template>

<script>
import _ from 'lodash'
import FilterMenu from '../../components/FilterMenu'
import PermissionsMixin from '@/mixins/permissions'
import UserService from '@/services/UserService'
import RoleService from '@/services/RoleService'
import OrganizacionService from '@/services/OrganizacionService'

export default {
  name: 'User',
  mixins: [PermissionsMixin],
  components: {
    FilterMenu,
    UserForm: () => import('./UserForm')
  },

  data: () => ({
    loadingItems: false,
    totalItems: 0,

    headers: [
      { text: 'Usuario', value: 'username', sortable: true, width: '15%' },
      { text: 'Nombre', value: 'first_name', sortable: false, width: '12%' },
      { text: 'Apellidos', value: 'last_name', sortable: false, width: '12%' },
      { text: 'Correo Electrónico', value: 'email', sortable: true, width: '18%' },
      { text: 'Organización', value: 'organizacion', sortable: false, width: '13%' },
      { text: 'Roles', value: 'roles', sortable: false, width: '15%' },
      { text: 'Estado', value: 'is_active', sortable: true, width: '10%' },
      { text: 'Acciones', value: 'action', sortable: false, align: 'center', width: '15%' }
    ],

    footer: {
      itemsPerPageOptions: [10, 20, 30, 40, 50],
      showFirstLastPage: true,
      showCurrentPage: true
    },

    filter: {
      search: null,
      organizacion: null,
      rol: null,
      is_active: null
    },
    currentFilter: {
      organizacion: null,
      rol: null,
      is_active: null
    },

    estados: [
      { name: 'Habilitado', value: true },
      { name: 'Deshabilitado', value: false }
    ],

    availableRoles: [],
    availableOrganizaciones: [],
    loadingRoles: false,
    loadingOrganizaciones: false,

    visibleForm: false,
    editItem: null,

    // Variables locales
    localUsers: [],
    currentUser: {},

    // Paginación local
    paginationOptions: {
      page: 1,
      itemsPerPage: 10,
      sortBy: ['username'],
      sortDesc: [false]
    }
  }),

  computed: {
    // Usar directamente la variable local
    users () {
      return this.localUsers
    }
  },

  async created () {
    await this.initializeData()
  },

  methods: {
    async deleteUser (item) {
      if (!this.checkPermission('delete')) {
        return
      }

      const confirmed = await this.$confirm(`¿Está seguro que desea eliminar físicamente al usuario "${item.username}"?\n\nEsta acción no se puede deshacer.`)
      if (!confirmed) return

      this.loadingItems = true
      try {
        await UserService.delete(item.id)
        await this.loadData()
        this.$toast.success('Usuario eliminado correctamente')
      } catch (error) {
        const message = error.response?.data?.detail || 'No se pudo eliminar el usuario'
        this.$toast.error(message)
      } finally {
        this.loadingItems = false
      }
    },

    async initializeData () {
      try {
        const token = localStorage.getItem('access_token')
        if (!token) {
          console.error('❌ No autenticado')
          this.$toast.error('Por favor, inicie sesión')
          this.$router.push('/login')
          return
        }

        // Obtener usuario actual
        await this.getCurrentUser()

        // Cargar datos iniciales en secuencia
        await this.loadRoles()
        await this.loadOrganizaciones()
        await this.loadData()
      } catch (error) {
        console.error('❌ Error inicializando datos:', error)
        this.$toast.error('Error al cargar datos iniciales')
      }
    },

    async getCurrentUser () {
      try {
        const result = await UserService.getInfo()
        if (result.data && result.data.success && result.data.user) {
          this.currentUser = result.data.user
        }
      } catch (error) {
        console.error('❌ Error obteniendo usuario actual:', error)
      }
    },

    async loadRoles () {
      this.loadingRoles = true
      try {
        // Usar servicio directamente
        const response = await RoleService.getAll()

        let roles = []
        if (response.data && response.data.data) {
          roles = response.data.data
        } else if (Array.isArray(response.data)) {
          roles = response.data
        }

        this.availableRoles = Array.isArray(roles) ? roles : []
      } catch (error) {
        console.error('❌ Error cargando roles:', error)
        this.availableRoles = []
      } finally {
        this.loadingRoles = false
      }
    },

    async loadOrganizaciones () {
      this.loadingOrganizaciones = true
      try {
        // PRIMERO: Intentar el endpoint para selects
        let response
        try {
          response = await OrganizacionService.getAllForSelect()
        } catch (error) {
          console.warn('⚠️ getAllForSelect falló, intentando getAllNoPagination:', error)
          // SEGUNDO: Intentar sin paginación
          response = await OrganizacionService.getAllNoPagination()
        }

        let organizaciones = []

        // FORMATO 1: { success: true, data: [...] } - getAllForSelect
        if (response.data && response.data.success && response.data.data) {
          organizaciones = response.data.data
        } else if (response.data && response.data.data !== undefined) {
          organizaciones = response.data.data
        } else if (Array.isArray(response.data)) {
          organizaciones = response.data
        } else if (response.data && response.data.results) {
          organizaciones = response.data.results
        }

        // Asegurar que tenemos un array
        this.availableOrganizaciones = Array.isArray(organizaciones) ? organizaciones : []

        // Si está vacío, intentar cargar de otra manera
        if (this.availableOrganizaciones.length === 0) {
          console.warn('⚠️ No se encontraron organizaciones, intentando método alternativo...')
          try {
            const altResponse = await OrganizacionService.getAll()

            if (altResponse.data && Array.isArray(altResponse.data)) {
              this.availableOrganizaciones = altResponse.data
            }
          } catch (altError) {
            console.error('❌ Error en método alternativo:', altError)
          }
        }
      } catch (error) {
        console.error('❌ Error cargando organizaciones para filtro:', error)
        this.availableOrganizaciones = []
        this.$toast.error('Error al cargar organizaciones para filtro')
      } finally {
        this.loadingOrganizaciones = false
      }
    },

    async loadData () {
      this.loadingItems = true

      const params = {
        search: this.filter.search || undefined,
        organizacion: this.filter.organizacion || undefined,
        rol: this.filter.rol || undefined,
        is_active: this.filter.is_active !== null ? this.filter.is_active : undefined,
        page: this.paginationOptions.page,
        itemsPerPage: this.paginationOptions.itemsPerPage
      }

      // Ordenamiento
      if (this.paginationOptions.sortBy && this.paginationOptions.sortBy.length > 0) {
        const sortField = this.paginationOptions.sortBy[0]
        const sortDesc = this.paginationOptions.sortDesc[0]
        params.ordering = sortDesc ? `-${sortField}` : sortField
      }

      // Limpiar parámetros
      Object.keys(params).forEach(key => {
        if (params[key] === undefined || params[key] === null || params[key] === '') {
          delete params[key]
        }
      })

      try {
        const response = await UserService.get(params)

        // Manejar diferentes formatos de respuesta
        let users = []
        let totalItems = 0

        if (response.data && response.data.data !== undefined) {
          users = response.data.data || []
          const meta = response.data._meta || {}
          totalItems = meta.totalCount || users.length || 0
        } else if (response.data && response.data.results !== undefined) {
          users = response.data.results || []
          totalItems = response.data.count || users.length || 0
        } else if (Array.isArray(response.data)) {
          users = response.data || []
          totalItems = users.length || 0
        }

        this.totalItems = totalItems
        this.localUsers = users
      } catch (error) {
        console.error('❌ Error cargando usuarios:', error)
        this.$toast.error('Error al cargar usuarios')
        this.localUsers = []
        this.totalItems = 0
      } finally {
        this.loadingItems = false
      }
    },

    reloadAllData () {
      Promise.all([
        this.loadRoles(),
        this.loadOrganizaciones(),
        this.loadData()
      ]).then(() => {
        this.$toast.info('Datos actualizados')
      }).catch(error => {
        console.error('Error recargando datos:', error)
      })
    },

    debouncedLoadData: _.debounce(function () {
      this.loadData()
    }, 1000),

    handleUserUpdated (updatedUser) {
      this.visibleForm = false
      this.editItem = null

      // Forzar recarga completa de datos
      this.loadData()

      // También recargar opciones por si cambiaron
      this.loadRoles()
      this.loadOrganizaciones()

      this.$toast.success('Usuario actualizado correctamente')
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

    showUserForm (item) {
      if (!this.checkPermission('edit')) {
        return
      }

      // Pequeño retraso para asegurar que los datos se limpien
      setTimeout(() => {
        this.editItem = item
        this.visibleForm = true
      }, 100)
    },

    async enableUser (item) {
      if (!this.checkPermission('disable')) {
        return
      }

      const confirmed = await this.$confirm('¿Está seguro que desea habilitar el usuario?')
      if (!confirmed) return

      this.loadingItems = true
      try {
        await UserService.enable(item.id)
        await this.loadData()
        this.$toast.success('Usuario habilitado exitosamente')
      } catch (error) {
        console.error('Error habilitando usuario:', error)
        this.$toast.error('Error al habilitar usuario')
      } finally {
        this.loadingItems = false
      }
    },

    async disableUser (item) {
      if (!this.checkPermission('disable')) {
        return
      }

      const confirmed = await this.$confirm('¿Está seguro que desea deshabilitar el usuario?')
      if (!confirmed) return

      this.loadingItems = true
      try {
        await UserService.disable(item.id)
        await this.loadData()
        this.$toast.success('Usuario deshabilitado exitosamente')
      } catch (error) {
        console.error('Error deshabilitando usuario:', error)
        this.$toast.error('Error al deshabilitar usuario')
      } finally {
        this.loadingItems = false
      }
    }
  },

  watch: {
    paginationOptions: {
      handler () {
        this.loadData()
      },
      deep: true
    },

    'filter.rol' () {
      this.debouncedLoadData()
    },

    'filter.organizacion' () {
      this.debouncedLoadData()
    },

    'filter.is_active' () {
      this.debouncedLoadData()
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
  min-width: 120px;
  justify-content: center;
}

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

::v-deep .v-data-table tbody tr td:first-child {
  padding-left: 16px;
}
</style>
