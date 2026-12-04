import { normalizeSort } from '../utils'
import EnlaceService from '../services/EnlaceService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['codigo_enlace'],
    sortDesc: [false]
  },
  totalItems: 0,
  search: '',
  estado: null,
  completitud: null,
  CURRENT_ENLACE: null
})

const getters = {
  ENLACES: state => state.list,
  ENLACES_PAG: state => state.pagination,
  TOTAL_ITEMS: state => state.totalItems,
  CURRENT_ENLACE: state => state.CURRENT_ENLACE
}

const mutations = {
  SET_ENLACES: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_ENLACE (state, enlace) {
    state.CURRENT_ENLACE = enlace ?? null
  },
  SET_ENLACES_PAG: (state, payload) => {
    state.pagination = { ...state.pagination, ...payload }
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  SET_SEARCH: (state, payload) => {
    state.search = payload
  },
  SET_ESTADO: (state, payload) => {
    state.estado = payload
  },
  SET_COMPLETITUD: (state, payload) => {
    state.completitud = payload
  },
  RESET_PAGINATION: (state) => {
    state.pagination.page = 1
  },
  DISABLE_ENLACE: (state, payload) => {
    payload.estado = 0
    payload.estado_description = 'Deshabilitado'
    state.list = state.list.map(el => el.id === payload.id ? payload : el)
  },
  ENABLE_ENLACE: (state, payload) => {
    payload.estado = 1
    payload.estado_description = 'Habilitado'
    state.list = state.list.map(el => el.id === payload.id ? payload : el)
  },
  ADD_ENLACE: (state, payload) => {
    state.list.push(payload)
    state.totalItems += 1
  },
  UPDATE_ENLACE: (state, payload) => {
    state.list = state.list.map(el => el.id === payload.id ? payload : el)
  },
  DELETE_ENLACE: (state, payload) => {
    const id = typeof payload === 'object' ? payload.id : payload
    state.list = state.list.filter(el => el.id !== id)
    state.totalItems = Math.max(state.totalItems - 1, 0)
  },
  // mutación para eliminación permanente (de la BD)
  DELETE_ENLACE_PERMANENT: (state, payload) => {
    state.list = state.list.filter(el => el.id !== payload.id)
    state.totalItems -= 1
  }
}

const actions = {
  async LOAD_ENLACES ({ commit, state }, filters = {}) {
    try {
      // Actualizar filtros en el estado
      if (filters.search !== undefined) {
        commit('SET_SEARCH', filters.search)
        // Cuando cambia la búsqueda, volver a la página 1
        if (filters.search !== state.search) {
          commit('RESET_PAGINATION')
        }
      }
      if (filters.estado !== undefined) {
        commit('SET_ESTADO', filters.estado)
        commit('RESET_PAGINATION')
      }
      if (filters.completitud !== undefined) {
        commit('SET_COMPLETITUD', filters.completitud)
        commit('RESET_PAGINATION')
      }
      if (filters.page !== undefined) commit('SET_ENLACES_PAG', { page: filters.page })
      if (filters.itemsPerPage !== undefined) commit('SET_ENLACES_PAG', { itemsPerPage: filters.itemsPerPage })
      if (filters.sortBy !== undefined || filters.sortDesc !== undefined) {
        commit('SET_ENLACES_PAG', {
          sortBy: filters.sortBy || state.pagination.sortBy,
          sortDesc: filters.sortDesc || state.pagination.sortDesc
        })
      }

      const { data } = await EnlaceService.get({
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc),
        search: state.search,
        estado: state.estado,
        completitud: state.completitud
      })

      let enlaces = []

      // Manejar diferentes formatos de respuesta
      if (Array.isArray(data)) {
        enlaces = data
      } else if (data && data.items) {
        enlaces = data.items
      } else if (data && data.results) {
        enlaces = data.results
      } else if (data && data.data) {
        enlaces = data.data
      }

      // Extraer el total de items
      let totalItems = 0
      if (data) {
        if (data._meta && data._meta.totalCount) {
          totalItems = data._meta.totalCount
        } else if (data.totalItems) {
          totalItems = data.totalItems
        } else if (data.total) {
          totalItems = data.total
        } else if (data.count) {
          totalItems = data.count
        } else {
          totalItems = enlaces.length
        }
      }

      commit('SET_ENLACES', enlaces)
      commit('SET_TOTAL_ITEMS', totalItems)

      return totalItems
    } catch (error) {
      console.error('Error al cargar enlaces:', error)
      commit('SET_ENLACES', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_ENLACE ({ commit }, id) {
    try {
      const { data } = await EnlaceService.getById(id)
      commit('SET_CURRENT_ENLACE', data)
    } catch (error) {
      console.error('Error al cargar enlace:', error)
      commit('SET_CURRENT_ENLACE', null)
    }
  },

  VIEW_ENLACE: async (obj, params) => {
    try {
      let { data, estado } = await EnlaceService.view(params)
      if (estado === 200) {
        return data
      }
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Ocurrió un problema al intentar obtener los detalles del enlace')
    }
  },

  ADD_ENLACE: async ({ commit }, payload) => {
    try {
      let { data, estado } = await EnlaceService.create(payload, { expand: 'first_name, last_name, estado_description' })
      if (estado === 201) {
        commit('ADD_ENLACE', data)
        window.app.$toast.success('El enlace ha sido registrado satisfactoriamente')
      }
      return { error: false, data, estado }
    } catch (error) {
      return { error: true, data: error.response.data, estado: error.response.estado }
    }
  },

  UPDATE_ENLACE: async ({ commit }, payload) => {
    try {
      let { data, estado } = await EnlaceService.update(payload.id, payload, { expand: 'first_name, last_name, estado_description' })
      if (estado === 200) {
        commit('UPDATE_ENLACE', data)
        window.app.$toast.success('El enlace ha sido actualizado satisfactoriamente')
      }
      return { error: false, data, estado }
    } catch (error) {
      return { error: true, data: error.response.data, estado: error.response.estado }
    }
  },

  async DISABLE_ENLACE ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      await EnlaceService.disable(id)
      commit('DISABLE_ENLACE', payload)
      window.app.$toast.success('El enlace ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Ocurrió un problema al deshabilitar el enlace')
    }
  },

  async ENABLE_ENLACE ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      await EnlaceService.enable(id)
      commit('ENABLE_ENLACE', payload)
      window.app.$toast.success('El enlace ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Ocurrió un problema al habilitar el enlace')
    }
  },

  async DELETE_ENLACE ({ commit }, payload) {
    try {
      console.log('DELETE_ENLACE llamado con payload:', payload)
      const id = typeof payload === 'number' ? payload : payload?.id
      console.log('ID a eliminar:', id)
      const response = await EnlaceService.delete(id)
      console.log('Respuesta del servidor:', response.data)
      // Eliminar de la lista actual
      commit('DELETE_ENLACE', { id: id })
      // Mostrar mensaje
      const message = response.data?.detail || 'Enlace eliminado correctamente'
      this._vm.$toast.success(message) // Usar this._vm en lugar de window.app
      return { error: false, data: response.data }
    } catch (error) {
      console.error('Error completo al eliminar enlace:', error)
      console.error('Datos del error:', error.response?.data)
      const message = error.response?.data?.detail || error.response?.data?.message || 'Ocurrió un problema al eliminar el enlace'
      this._vm.$toast.error(message)
      return { error: true, message: message }
    }
  },

  // para eliminar de la BD
  async DELETE_ENLACE_PERMANENT ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      await EnlaceService.deletePermanent(id)
      commit('DELETE_ENLACE_PERMANENT', payload)
      window.app.$toast.success('El enlace ha sido eliminado permanentemente de la base de datos.')
      return { error: false }
    } catch (error) {
      console.error('Error al eliminar permanentemente enlace:', error)
      const message = error.response?.data?.detail || 'Ocurrió un problema al eliminar el enlace permanentemente'
      window.app.$toast.error(message)
      return { error: true, message }
    }
  },

  async LOAD_DELETED_ENLACES ({ commit }, filters = {}) {
    try {
      const { data } = await EnlaceService.get({
        page: filters.page || 1,
        itemsPerPage: filters.itemsPerPage || 10,
        sortBy: normalizeSort(['fecha_eliminacion'], [true]),
        search: filters.search || '',
        eliminados: 'true' // Siempre filtrar eliminados
      })

      let enlaces = []
      let totalItems = 0

      // Manejar diferentes formatos de respuesta
      if (data && data.items) {
        enlaces = data.items
        totalItems = data._meta?.totalCount || data.totalItems || 0
      } else if (Array.isArray(data)) {
        enlaces = data
        totalItems = data.length
      } else if (data && data.data) {
        enlaces = data.data
        totalItems = data.total || data.count || enlaces.length
      }

      console.log('Enlaces eliminados recibidos:', enlaces)
      commit('SET_ENLACES', enlaces)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar enlaces eliminados:', error)
      commit('SET_ENLACES', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  }
}

export default {
  state,
  getters,
  mutations,
  actions
}
