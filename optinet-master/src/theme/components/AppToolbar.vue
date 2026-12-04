<template>
  <v-app-bar color="primary" dark app>
    <v-spacer></v-spacer>

    <!-- Botón de configuración para administradores -->
    <v-btn v-has-role="['Administrador']" icon dark @click="showConf = true" class="mr-2">
      <v-icon>mdi-cogs</v-icon>
      <v-tooltip bottom>
        <template v-slot:activator="{ on }">
          <span v-on="on"></span>
        </template>
        <span>Configuración del Sistema</span>
      </v-tooltip>
    </v-btn>

    <!-- Indicador de rol del usuario -->
    <div class="role-indicator mr-3" v-if="isLoggedIn && userRoles.length > 0">
      <v-chip small color="white" text-color="primary" class="font-weight-bold">
        <v-icon left small>mdi-shield-account</v-icon>
        {{ displayRole }}
      </v-chip>
    </div>

    <!-- Menú de perfil -->
    <v-menu
      v-model="showMenu"
      v-if="isLoggedIn"
      :close-on-content-click="false"
      :nudge-width="200"
      offset-y
    >
      <template v-slot:activator="{ on }">
        <div class="profile-activator" v-on="on">
          <v-avatar size="36" class="v-avatar-mini--profile mr-1">
            <img :src="avatar || require('@/assets/avatar.gif')" alt="Avatar">
          </v-avatar>
          <v-icon small color="white" class="dropdown-arrow">mdi-chevron-down</v-icon>
        </div>
      </template>

      <v-card :img="require('@/assets/profile-bg.jpg')" class="v-card--profile white" width="300">
        <v-card-actions class="pa-2">
          <v-spacer></v-spacer>
          <v-btn @click="showMenu = false" icon small>
            <v-icon small>mdi-close</v-icon>
          </v-btn>
        </v-card-actions>

        <v-card-text class="text-center pb-0">
          <v-avatar size="100" class="v-avatar--profile mb-3">
            <img :src="avatar || require('@/assets/avatar.gif')" alt="Avatar">
          </v-avatar>

          <!-- Información del usuario -->
          <h3 class="text-h6 font-weight-bold primary--text mb-1">
            {{ currentUser.first_name }} {{ currentUser.last_name }}
          </h3>

          <p class="text-caption grey--text mb-2">
            {{ currentUser.email }}
          </p>

          <!-- Roles del usuario -->
          <div class="roles-section mb-4" v-if="userRoles.length > 0">
            <v-divider class="mb-3"></v-divider>
            <p class="text-caption font-weight-medium grey--text text--darken-2 mb-2">
              ROLES ASIGNADOS
            </p>
            <div class="d-flex justify-center flex-wrap">
              <v-chip
                v-for="role in userRoles"
                :key="role"
                small
                color="primary"
                text-color="white"
                class="ma-1"
              >
                <v-icon left small>mdi-shield-check</v-icon>
                {{ role }}
              </v-chip>
            </div>
          </div>
        </v-card-text>

        <v-card-actions class="justify-center pb-4">
          <v-btn
            @click="logout()"
            color="primary"
            outlined
            class="px-6"
          >
            <v-icon left>mdi-logout</v-icon>
            Cerrar sesión
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-menu>
  </v-app-bar>
</template>

<script>
import UserService from '@/services/UserService'

export default {
  name: 'app-toolbar',
  data: () => ({
    showMenu: false,
    showConf: false,
    localCurrentUser: null,
    isLoggedIn: false
  }),

  computed: {
    avatar () {
      try {
        const avatar = localStorage.getItem('user.avatar')
        return avatar ? JSON.parse(avatar) : null
      } catch {
        return null
      }
    },

    currentUser () {
      return this.localCurrentUser || {}
    },

    // Obtener roles del usuario
    userRoles () {
      const user = this.currentUser
      if (!user) return []

      if (user.roles && Array.isArray(user.roles)) {
        return user.roles.map(role => {
          if (typeof role === 'string') return role
          if (role.name) return role.name
          if (role.rol_name) return role.rol_name
          return 'Rol'
        })
      }

      return []
    },

    // Rol principal para mostrar en el toolbar
    displayRole () {
      if (!this.userRoles.length) return 'Usuario'

      const priorityRoles = ['Administrador', 'Supervisor']
      const mainRole = this.userRoles.find(role =>
        priorityRoles.some(priority => role.includes(priority))
      )

      return mainRole || this.userRoles[0] || 'Usuario'
    }
  },

  methods: {
    async logout () {
      try {
        // Limpiar almacenamiento local
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        localStorage.removeItem('user')
        localStorage.removeItem('user.avatar')

        // Redirigir a login
        this.$router.push({ name: 'Login' })
        this.$toast.success('Sesión cerrada exitosamente')
      } catch (error) {
        console.error('❌ Error cerrando sesión:', error)
        this.$toast.error('Error cerrando sesión')
      }
    },

    confVenta () {
      this.showConf = false
    }
  },

  async created () {
    // Verificar si está logueado
    this.isLoggedIn = !!localStorage.getItem('access_token')

    if (this.isLoggedIn) {
      // Intentar cargar usuario actual
      try {
        const result = await UserService.getInfo()
        if (result.data && result.data.success && result.data.user) {
          this.localCurrentUser = result.data.user
        }
      } catch (error) {
        console.error('❌ Error cargando usuario para toolbar:', error)
      }
    }
  }
}
</script>

<style scoped>
.profile-activator {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 24px;
  transition: background-color 0.3s ease;
}

.profile-activator:hover {
  background-color: rgba(255, 255, 255, 0.1);
}

.dropdown-arrow {
  transition: transform 0.3s ease;
}

.profile-activator:hover .dropdown-arrow {
  transform: rotate(180deg);
}

.role-indicator {
  display: flex;
  align-items: center;
}

.v-card--profile {
  background-size: 100% auto !important;
  background-position: top center !important;
  border-radius: 12px;
}

.v-avatar-mini--profile {
  cursor: pointer;
  border: 2px solid rgba(255, 255, 255, 0.3);
  transition: border-color 0.3s ease;
}

.v-avatar-mini--profile:hover {
  border-color: rgba(255, 255, 255, 0.8);
}

.v-avatar--profile {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  border: 4px solid white;
}

.roles-section {
  background-color: #f8f9fa;
  border-radius: 8px;
  padding: 12px;
  margin: 0 -16px;
}

/* Animaciones suaves */
.v-avatar--profile {
  animation: profile-float 3s ease-in-out infinite;
}

@keyframes profile-float {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-5px); }
}

/* Responsive */
@media (max-width: 600px) {
  .role-indicator {
    display: none;
  }

  .profile-activator .dropdown-arrow {
    display: none;
  }
}
</style>
