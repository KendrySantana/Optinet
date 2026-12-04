// store/modules/organizacion.js
import OrganizacionService from '@/services/OrganizacionService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['nombre'],
    sortDesc: [false]
  }
})

const getters = {
  ORGANIZACIONES: state => state.list,
  ORGANIZACIONES_PAG: state => state.pagination
}

const mutations = {
  SET_ORGANIZACIONES: (state, organizaciones) => {
    state.list = organizaciones
  },
  SET_ORGANIZACIONES_PAG: (state, pagination) => {
    state.pagination = { ...state.pagination, ...pagination }
  },
  ADD_ORGANIZACION: (state, organizacion) => {
    state.list.push(organizacion)
  },
  UPDATE_ORGANIZACION: (state, organizacion) => {
    const index = state.list.findIndex(o => o.id === organizacion.id)
    if (index !== -1) {
      state.list.splice(index, 1, organizacion)
    }
  },
  REMOVE_ORGANIZACION: (state, id) => {
    state.list = state.list.filter(o => o.id !== id)
  }
}

const actions = {
  // Cargar lista de organizaciones para tabla (con paginación)
  LOAD_ORGANIZACIONES: async ({ commit, state }, filterParams = {}) => {
    try {
      const pagination = {
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage
      }

      // Ordenamiento
      if (state.pagination.sortBy && state.pagination.sortBy.length > 0) {
        const sortField = state.pagination.sortBy[0]
        const sortDesc = state.pagination.sortDesc[0]
        pagination.ordering = sortDesc ? `-${sortField}` : sortField
      }

      const params = { ...filterParams, ...pagination }

      // Limpiar parámetros vacíos
      Object.keys(params).forEach(key => {
        if (params[key] === undefined || params[key] === null || params[key] === '') {
          delete params[key]
        }
      })

      const response = await OrganizacionService.get(params)

      // FORMATO 1: { data: [...], _meta: { ... } }
      if (response.data && response.data.data !== undefined) {
        const organizaciones = response.data.data || []
        commit('SET_ORGANIZACIONES', organizaciones)

        return {
          success: true,
          total: response.data._meta?.totalCount || organizaciones.length,
          organizaciones: organizaciones
        }
      } else if (Array.isArray(response.data)) {
        commit('SET_ORGANIZACIONES', response.data)
        return {
          success: true,
          total: response.data.length,
          organizaciones: response.data
        }
      } else if (response.data && response.data.results !== undefined) {
        commit('SET_ORGANIZACIONES', response.data.results)
        return {
          success: true,
          total: response.data.count || 0,
          organizaciones: response.data.results
        }
      } else if (response.data && response.data.success && response.data.data) {
        commit('SET_ORGANIZACIONES', response.data.data)
        return {
          success: true,
          total: response.data.total || response.data.data.length,
          organizaciones: response.data.data
        }
      } else {
        console.warn('Formato de respuesta inesperado:', response.data)
        commit('SET_ORGANIZACIONES', [])
        return {
          success: false,
          error: 'Formato de respuesta inesperado'
        }
      }
    } catch (error) {
      console.error('Error al cargar organizaciones:', error)
      return {
        success: false,
        error: error.response?.data?.error || 'Error al cargar organizaciones'
      }
    }
  },

  // Obtener todas las organizaciones para selects
  LOAD_ALL_ORGANIZACIONES: async ({ commit }) => {
    try {
      // Intentar primero el nuevo endpoint
      let response
      try {
        response = await OrganizacionService.getAllForSelect()
      } catch (e) {
        // Si falla, usar el endpoint normal sin paginación
        response = await OrganizacionService.getAllNoPagination()
      }

      // Procesar respuesta
      let organizaciones = []

      if (response.data && response.data.data !== undefined) {
        organizaciones = response.data.data
      } else if (Array.isArray(response.data)) {
        organizaciones = response.data
      } else if (response.data && response.data.success && response.data.data) {
        organizaciones = response.data.data
      } else if (response.data && response.data.results) {
        organizaciones = response.data.results
      }

      commit('SET_ORGANIZACIONES', organizaciones)

      return {
        success: true,
        organizaciones: organizaciones,
        total: organizaciones.length
      }
    } catch (error) {
      console.error('Error al cargar todas las organizaciones:', error)
      return {
        success: false,
        error: error.response?.data?.error || 'Error al cargar organizaciones'
      }
    }
  },

  // Obtener una organización específica
  GET_ORGANIZACION: async ({ commit }, id) => {
    try {
      const response = await OrganizacionService.getById(id)
      return {
        success: true,
        organizacion: response.data
      }
    } catch (error) {
      return {
        success: false,
        error: error.response?.data?.error || 'Error al obtener organización'
      }
    }
  },

  // Crear organización
  CREATE_ORGANIZACION: async ({ commit }, organizacionData) => {
    try {
      const response = await OrganizacionService.create(organizacionData)

      commit('ADD_ORGANIZACION', response.data)

      if (window.app && window.app.$toast) {
        window.app.$toast.success('Organización creada exitosamente')
      }

      return {
        success: true,
        organizacion: response.data
      }
    } catch (error) {
      console.error('Error creando organización:', error)

      let errorMessage = 'Error al crear organización'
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

  // Actualizar organización
  UPDATE_ORGANIZACION: async ({ commit }, { id, ...organizacionData }) => {
    try {
      const response = await OrganizacionService.update(id, organizacionData)

      commit('UPDATE_ORGANIZACION', response.data)

      if (window.app && window.app.$toast) {
        window.app.$toast.success('Organización actualizada exitosamente')
      }

      return {
        success: true,
        organizacion: response.data
      }
    } catch (error) {
      console.error('Error actualizando organización:', error)

      if (window.app && window.app.$toast) {
        window.app.$toast.error(error.response?.data?.error || 'Error al actualizar organización')
      }

      return {
        success: false,
        error: error.response?.data?.error || error.message
      }
    }
  },

  // Eliminar organización
  DELETE_ORGANIZACION: async ({ commit }, id) => {
    try {
      await OrganizacionService.delete(id)

      commit('REMOVE_ORGANIZACION', id)

      if (window.app && window.app.$toast) {
        window.app.$toast.success('Organización eliminada exitosamente')
      }

      return { success: true }
    } catch (error) {
      console.error('Error eliminando organización:', error)

      if (window.app && window.app.$toast) {
        window.app.$toast.error(error.response?.data?.error || 'Error al eliminar organización')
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
