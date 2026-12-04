// CableStore.js - VERSIÓN CORREGIDA
import CableService from '../services/CableService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['codigo'],
    sortDesc: [false]
  },
  totalItems: 0,
  search: '',
  estado: null,
  CURRENT_CABLE: null
})

const getters = {
  CABLES: state => state.list,
  CABLES_PAG: state => state.pagination,
  CURRENT_CABLE: state => state.CURRENT_CABLE,
  TOTAL_ITEMS: state => state.totalItems // Agregar este getter
}

const mutations = {
  SET_CABLES: (state, payload) => {
    // Acepta dos formatos: {items, _meta} o directamente un array
    if (payload && payload.items && payload._meta) {
      state.list = payload.items
      state.totalItems = payload._meta.totalCount || 0
      state.pagination.page = payload._meta.page || 1
      state.pagination.itemsPerPage = payload._meta.perPage || 10
    } else if (Array.isArray(payload)) {
      state.list = payload
      state.totalItems = payload.length
    } else {
      state.list = []
      state.totalItems = 0
    }
  },

  SET_CURRENT_CABLE: (state, cable) => {
    state.CURRENT_CABLE = cable ? { ...cable } : null
  },

  SET_PAGINATION: (state, payload) => {
    state.pagination = {
      ...state.pagination,
      ...payload
    }
  },

  SET_FILTERS: (state, { search, estado }) => {
    if (search !== undefined) state.search = search
    if (estado !== undefined) state.estado = estado
  },

  SET_TOTAL_ITEMS: (state, total) => {
    state.totalItems = total
  },

  DISABLE_CABLE: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    const index = state.list.findIndex(el => el.id === id)
    if (index !== -1) {
      state.list[index] = {
        ...state.list[index],
        estado: 0
      }
    }
  },

  ENABLE_CABLE: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    const index = state.list.findIndex(el => el.id === id)
    if (index !== -1) {
      state.list[index] = {
        ...state.list[index],
        estado: 1
      }
    }
  },

  ADD_CABLE: (state, payload) => {
    state.list.unshift(payload)
  },

  UPDATE_CABLE: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) {
      state.list[index] = {
        ...state.list[index],
        ...payload,
        _updated: Date.now()
      }
    }
  },

  DELETE_CABLE: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
    state.totalItems = Math.max((state.totalItems || 0) - 1, 0)
  }
}

const actions = {
  async LOAD_CABLES ({ commit, state }, filters = {}) {
    try {
      // Actualizar filtros si se proporcionan
      if (filters.search !== undefined || filters.estado !== undefined) {
        commit('SET_FILTERS', {
          search: filters.search,
          estado: filters.estado
        })
      }

      // Actualizar paginación si se proporciona
      if (filters.page || filters.itemsPerPage || filters.sortBy || filters.sortDesc) {
        commit('SET_PAGINATION', {
          page: filters.page || state.pagination.page,
          itemsPerPage: filters.itemsPerPage || state.pagination.itemsPerPage,
          sortBy: filters.sortBy || state.pagination.sortBy,
          sortDesc: filters.sortDesc || state.pagination.sortDesc
        })
      }

      // Construir parámetros para la API
      const params = {
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        search: state.search,
        estado: state.estado
      }

      // Añadir ordenamiento si existe
      if (state.pagination.sortBy && state.pagination.sortBy.length > 0) {
        const sortFields = state.pagination.sortBy
        const sortDesc = state.pagination.sortDesc

        params.sortBy = sortFields.map((field, index) => {
          return sortDesc && sortDesc[index] ? `-${field}` : field
        }).join(',')
      }

      console.log('🔍 Parámetros enviados a API:', params)

      const { data } = await CableService.get(params)
      console.log('📦 Respuesta del backend:', data)

      // El backend devuelve {items: [...], _meta: {...}}
      commit('SET_CABLES', data)

      return data
    } catch (error) {
      console.error('❌ Error al cargar cables:', error)
      commit('SET_CABLES', [])
      throw error
    }
  },

  async LOAD_CABLE ({ commit }, id) {
    try {
      const { data } = await CableService.getById(id)
      commit('SET_CURRENT_CABLE', data)
      return data
    } catch (error) {
      console.error('Error al cargar cable:', error)
      throw error
    }
  },

  async DISABLE_CABLE ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      await CableService.disable(id)
      commit('DISABLE_CABLE', payload)
      window.app.$toast.success('Cable deshabilitado correctamente')
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Error al deshabilitar el cable')
      throw error
    }
  },

  async ENABLE_CABLE ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      await CableService.enable(id)
      commit('ENABLE_CABLE', payload)
      window.app.$toast.success('Cable habilitado correctamente')
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Error al habilitar el cable')
      throw error
    }
  },

  async CREATE_CABLE ({ commit }, payload) {
    try {
      const { data } = await CableService.create(payload)
      commit('ADD_CABLE', data)
      window.app.$toast.success('Cable creado correctamente')
      return data
    } catch (error) {
      console.error('Error al crear cable:', error)
      window.app.$toast.error(error.response?.data?.detail || 'Error al crear el cable')
      throw error
    }
  },

  async UPDATE_CABLE ({ commit }, payload) {
    try {
      const { data } = await CableService.update(payload.id, payload)
      commit('UPDATE_CABLE', data)
      window.app.$toast.success('Cable actualizado correctamente')
      return data
    } catch (error) {
      console.error('Error al actualizar cable:', error)
      window.app.$toast.error(error.response?.data?.detail || 'Error al actualizar el cable')
      throw error
    }
  },

  async DELETE_CABLE ({ commit }, payload) {
    const id = typeof payload === 'number' ? payload : payload?.id

    try {
      const { data } = await CableService.delete(id)
      commit('DELETE_CABLE', { id })
      const segmentosAfectados = Number(data?.segmentos_afectados || 0)
      const message = segmentosAfectados > 0
        ? `Cable eliminado. ${segmentosAfectados} segmento(s) quedaron en revisión.`
        : (data?.detail || 'Cable eliminado correctamente')
      window.app.$toast.success(message)
      return { error: false }
    } catch (error) {
      console.error('Error al eliminar cable:', error)
      const message = error.response?.data?.detail || 'Error al eliminar el cable'
      window.app.$toast.error(message)
      return { error: true, message }
    }
  }
}

export default {
  namespaced: true, // Importante para modularidad
  state,
  getters,
  mutations,
  actions
}
