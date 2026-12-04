import { normalizeSort } from '../utils'
import TipoCableService from '../services/TipoCableService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['tipo'],
    sortDesc: [false]
  },
  totalItems: 0,
  search: '',
  CURRENT_TIPOCABLE: null
})

const getters = {
  TIPOCABLES: state => state.list,
  TIPOCABLES_PAG: state => state.pagination,
  CURRENT_TIPOCABLE: state => state.CURRENT_TIPOCABLE
}

const mutations = {
  SET_TIPOCABLES: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_TIPOCABLE (state, tipocable) {
    state.CURRENT_TIPOCABLE = tipocable ?? null
  },
  SET_TIPOCABLES_PAG: (state, payload) => {
    state.pagination = payload
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  DISABLE_TIPOCABLE: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 0
    }
  },
  ENABLE_TIPOCABLE: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 1
    }
  },
  DELETE_TIPOCABLE: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  },
  ADD_TIPOCABLE: (state, payload) => {
    state.list.push(payload)
  },
  UPDATE_TIPOCABLE: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) {
      state.list.splice(index, 1, payload)
    }
  }

}

const actions = {
  async LOAD_TIPOCABLES ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : null

      if (filters.search !== undefined) state.search = filters.search

      const { data } = await TipoCableService.get({
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc),
        search: search,
        estado: estado
      })

      let tipocables = []
      let totalItems = 0

      // Manejar diferentes formatos de respuesta
      if (data && data.items && Array.isArray(data.items)) {
        // Formato con paginación personalizada (items/_meta)
        tipocables = data.items
        totalItems = data._meta ? data._meta.totalCount : 0
      } else if (data && data.data && Array.isArray(data.data)) {
        // Formato alternativo con data
        tipocables = data.data
        totalItems = data.count || data.total || tipocables.length
      } else if (Array.isArray(data)) {
        // Formato simple (array directo)
        tipocables = data
        totalItems = data.length
      } else if (data && data.results && Array.isArray(data.results)) {
        // Formato DRF estándar
        tipocables = data.results
        totalItems = data.count || 0
      }

      commit('SET_TIPOCABLES', tipocables)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar tipos de cable:', error)
      commit('SET_TIPOCABLES', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_TIPOCABLE ({ commit }, id) {
    try {
      const { data } = await TipoCableService.getById(id)
      const tipocableCompleto = {
        id: data.id,
        tipo: data.tipo || '',
        estado: data.estado
      }
      commit('SET_CURRENT_TIPOCABLE', tipocableCompleto)
      return tipocableCompleto
    } catch (error) {
      console.error('Error al cargar tipo de cable:', error)
      commit('SET_CURRENT_TIPOCABLE', null)
      throw error
    }
  },

  async ADD_TIPOCABLE ({ commit }, payload) {
    try {
      const { data } = await TipoCableService.create(payload)
      commit('ADD_TIPOCABLE', data)
      window.app.$toast.success('El tipo de cable ha sido registrado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al crear tipo de cable:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async UPDATE_TIPOCABLE ({ commit }, payload) {
    try {
      const { data } = await TipoCableService.update(payload.id, payload)
      commit('UPDATE_TIPOCABLE', data)
      window.app.$toast.success('El tipo de cable ha sido actualizado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al actualizar tipo de cable:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DISABLE_TIPOCABLE ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await TipoCableService.disable(id)
      commit('DISABLE_TIPOCABLE', data)
      window.app.$toast.success('El tipo de cable ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al deshabilitar tipo de cable:', error)
      window.app.$toast.error('Ocurrió un problema al deshabilitar el tipo de cable')
    }
  },

  async ENABLE_TIPOCABLE ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await TipoCableService.enable(id)
      commit('ENABLE_TIPOCABLE', data)
      window.app.$toast.success('El tipo de cable ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al habilitar tipo de cable:', error)
      window.app.$toast.error('Ocurrió un problema al habilitar el tipo de cable')
    }
  },

  async DELETE_TIPOCABLE ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await TipoCableService.delete(id)
      commit('DELETE_TIPOCABLE', { id })
      window.app.$toast.success(data?.detail || 'Tipo de cable eliminado correctamente')
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar el tipo de cable'
      window.app.$toast.error(message)
      return { error: true, message, data: error.response?.data }
    }
  }
}

export default {
  state,
  getters,
  mutations,
  actions
}
