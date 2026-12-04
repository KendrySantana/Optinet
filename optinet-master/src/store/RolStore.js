// store/modules/rol.js
import RoleService from '@/services/RoleService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['name'],
    sortDesc: [false]
  }
})

const getters = {
  ROLES: state => state.list,
  ROLES_PAG: state => state.pagination
}

const mutations = {
  SET_ROLES: (state, roles) => {
    state.list = roles
  },
  SET_ROLES_PAG: (state, pagination) => {
    state.pagination = { ...state.pagination, ...pagination }
  },
  ADD_ROLE: (state, role) => {
    state.list.push(role)
  },
  UPDATE_ROLE: (state, role) => {
    const index = state.list.findIndex(r => r.id === role.id)
    if (index !== -1) {
      state.list.splice(index, 1, role)
    }
  },
  REMOVE_ROLE: (state, id) => {
    state.list = state.list.filter(r => r.id !== id)
  }
}

const actions = {
  // Cargar lista de roles
  LOAD_ROLES: async ({ commit, state }, filterParams = {}) => {
    try {
      const pagination = {
        page: state.pagination.page,
        per_page: state.pagination.itemsPerPage
      }

      // Ordenamiento
      if (state.pagination.sortBy && state.pagination.sortBy.length > 0) {
        const sortField = state.pagination.sortBy[0]
        const sortDesc = state.pagination.sortDesc[0]
        pagination.ordering = sortDesc ? `-${sortField}` : sortField
      }

      const params = { ...filterParams, ...pagination }

      // Limpiar parámetros
      Object.keys(params).forEach(key => {
        if (params[key] === undefined || params[key] === null || params[key] === '') {
          delete params[key]
        }
      })

      const response = await RoleService.get(params)

      // EL BACKEND DEVUELVE: { _meta: { totalCount, page, perPage }, data: [...] }

      if (response.data && response.data.data !== undefined) {
        // Formato actual del backend
        const roles = response.data.data || []
        commit('SET_ROLES', roles)

        return {
          success: true,
          total: response.data._meta?.totalCount || roles.length,
          roles: roles
        }
      } else if (response.data && response.data.results !== undefined) {
        // Formato DRF estándar (por si acaso)
        commit('SET_ROLES', response.data.results)
        return {
          success: true,
          total: response.data.count || 0,
          roles: response.data.results
        }
      } else if (Array.isArray(response.data)) {
        // Array directo
        commit('SET_ROLES', response.data)
        return {
          success: true,
          total: response.data.length,
          roles: response.data
        }
      } else {
        console.warn('Formato de respuesta inesperado:', response.data)
        commit('SET_ROLES', [])
        return {
          success: false,
          error: 'Formato de respuesta inesperado'
        }
      }
    } catch (error) {
      console.error('Error al cargar roles:', error)
      return {
        success: false,
        error: error.response?.data?.error || 'Error al cargar roles'
      }
    }
  },

  // Obtener un rol específico
  GET_ROLE: async ({ commit }, id) => {
    try {
      const response = await RoleService.getById(id)
      return {
        success: true,
        role: response.data
      }
    } catch (error) {
      return {
        success: false,
        error: error.response?.data?.error || 'Error al obtener rol'
      }
    }
  },

  // Obtener todos los roles (sin paginación)
  GET_ALL_ROLES: async ({ commit }) => {
    try {
      const response = await RoleService.getAll()
      return {
        success: true,
        roles: response.data
      }
    } catch (error) {
      return {
        success: false,
        error: error.response?.data?.error || 'Error al obtener roles'
      }
    }
  },

  // Crear rol
  CREATE_ROLE: async ({ commit }, roleData) => {
    try {
      const response = await RoleService.create(roleData)

      commit('ADD_ROLE', response.data)

      if (window.app && window.app.$toast) {
        window.app.$toast.success('Rol creado exitosamente')
      }

      return {
        success: true,
        role: response.data
      }
    } catch (error) {
      console.error('Error creando rol:', error)

      let errorMessage = 'Error al crear rol'
      if (error.response?.data) {
        if (typeof error.response.data === 'string') {
          errorMessage = error.response.data
        } else if (error.response.data.error) {
          errorMessage = error.response.data.error
        } else if (error.response.data.detail) {
          errorMessage = error.response.data.detail
        } else if (typeof error.response.data === 'object') {
          errorMessage = Object.values(error.response.data).flat().join(', ')
        }
      }

      if (window.app && window.app.$toast) {
        window.app.$toast.error(errorMessage)
      }

      return {
        success: false,
        error: errorMessage
      }
    }
  },

  // Actualizar rol
  UPDATE_ROLE: async ({ commit }, { id, ...roleData }) => {
    try {
      const response = await RoleService.update(id, roleData)

      commit('UPDATE_ROLE', response.data)

      if (window.app && window.app.$toast) {
        window.app.$toast.success('Rol actualizado exitosamente')
      }

      return {
        success: true,
        role: response.data
      }
    } catch (error) {
      console.error('Error actualizando rol:', error)

      if (window.app && window.app.$toast) {
        window.app.$toast.error(error.response?.data?.error || 'Error al actualizar rol')
      }

      return {
        success: false,
        error: error.response?.data?.error || error.message
      }
    }
  },

  // Eliminar rol
  DELETE_ROLE: async ({ commit }, id) => {
    try {
      await RoleService.delete(id)

      commit('REMOVE_ROLE', id)

      if (window.app && window.app.$toast) {
        window.app.$toast.success('Rol eliminado exitosamente')
      }

      return { success: true }
    } catch (error) {
      console.error('Error eliminando rol:', error)

      if (window.app && window.app.$toast) {
        window.app.$toast.error(error.response?.data?.error || 'Error al eliminar rol')
      }

      return { success: false }
    }
  }
}

export default {
  namespaced: true,
  state,
  getters,
  mutations,
  actions
}
