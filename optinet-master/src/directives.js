// src/directives.js - Usando getters GLOBALES
import store from './store'

export const HasRoleDirective = {
  inserted: function (el, binding) {
    // AHORA ES GLOBAL, sin 'auth/'
    const hasRoleFn = store.getters.HAS_ROLE

    if (typeof hasRoleFn !== 'function') {
      console.warn('Getter HAS_ROLE no disponible')
      return
    }

    if (!hasRoleFn(binding.value)) {
      el.style.display = 'none'
    }
  },

  update: function (el, binding) {
    const hasRoleFn = store.getters.HAS_ROLE
    if (typeof hasRoleFn !== 'function') return

    if (hasRoleFn(binding.value)) {
      el.style.display = ''
    } else {
      el.style.display = 'none'
    }
  }
}

export const HasPermissionDirective = {
  inserted: function (el, binding) {
    // AHORA ES GLOBAL
    const user = store.getters.USER

    if (!user) {
      el.style.display = 'none'
      return
    }

    // Si es admin, mostrar siempre
    const isAdmin = store.getters.IS_ADMIN
    if (isAdmin) {
      el.style.display = ''
      return
    }

    // Lógica de permisos
    const hasAccess = checkPermission(user, binding.value)
    el.style.display = hasAccess ? '' : 'none'
  }
}

function checkPermission (user, permissionConfig) {
  if (!permissionConfig) return true

  if (typeof permissionConfig === 'string' || Array.isArray(permissionConfig)) {
    const roles = Array.isArray(permissionConfig) ? permissionConfig : [permissionConfig]
    return roles.some(role => user.roles?.includes(role))
  }

  if (permissionConfig.roles && permissionConfig.organizacion_id) {
    const hasRole = permissionConfig.roles.some(role =>
      user.roles?.includes(role)
    )

    const hasOrg = user.organizaciones?.some(org =>
      org.id === permissionConfig.organizacion_id
    )

    return hasRole && hasOrg
  }

  return false
}
