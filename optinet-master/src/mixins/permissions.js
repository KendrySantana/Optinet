// src/mixins/permissions.js

export default {
  methods: {
    // Verificar si el usuario tiene permiso para realizar acciones
    checkPermission (action = 'edit') {
      const user = this.$store.getters.USER

      // Si no hay usuario, denegar
      if (!user || !user.roles) {
        return false
      }

      // Si el usuario es supervisor, denegar acceso para modificar
      if (this.isSupervisor() && ['edit', 'create', 'delete', 'disable'].includes(action)) {
        this.showPermissionError()
        return false
      }

      return true
    },

    // Mostrar mensaje de error de permisos
    showPermissionError () {
      this.$toast.error('Acción no permitida. Los supervisores tienen acceso de solo lectura.')
    },

    // Verificar rol específico
    hasRole (roleName) {
      const user = this.$store.getters.USER
      if (!user || !user.roles) return false

      const userRoles = user.roles
      const roleNameLower = roleName.toLowerCase()

      // Caso 1: Los roles son strings directos
      if (Array.isArray(userRoles) && userRoles.every(role => typeof role === 'string')) {
        return userRoles.some(role => role.toLowerCase() === roleNameLower)
      }

      // Caso 2: Los roles son objetos
      if (Array.isArray(userRoles) && userRoles[0] && typeof userRoles[0] === 'object') {
        return userRoles.some(role => {
          const name = role.rol_name || role.name || role.role_name
          return name && name.toLowerCase() === roleNameLower
        })
      }

      return false
    },

    // Verificar si es Supervisor
    isSupervisor () {
      const supervisorNames = ['supervisor', 'super', 'lector', 'viewer', 'readonly', 'solo lectura']
      return supervisorNames.some(name => this.hasRole(name))
    },

    // Verificar si es Administrador
    isAdmin () {
      const adminNames = ['administrador', 'admin', 'administrator', 'superadmin']
      return adminNames.some(name => this.hasRole(name))
    },

    // Verificar si puede editar
    canEdit () {
      return !this.isSupervisor() && (this.isAdmin() || this.hasRole('editor'))
    },

    // Verificar si puede crear
    canCreate () {
      return !this.isSupervisor() && (this.isAdmin() || this.hasRole('editor'))
    },

    // Verificar si puede eliminar
    canDelete () {
      return !this.isSupervisor() && this.isAdmin()
    }
  }
}
