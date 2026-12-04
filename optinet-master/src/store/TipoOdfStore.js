import { normalizeSort } from '../utils'
import TipoOdfService from '../services/TipoOdfService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['descripcion'],
    sortDesc: [false]
  },
  totalItems: 0,
  search: '',
  CURRENT_TIPOODF: null
})

const getters = {
  TIPOODFS: state => state.list,
  TIPOODFS_PAG: state => state.pagination,
  CURRENT_TIPOODF: state => state.CURRENT_TIPOODF
}

const mutations = {
  SET_TIPOODFS: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_TIPOODF (state, tipoodf) {
    state.CURRENT_TIPOODF = tipoodf ?? null
  },
  SET_TIPOODFS_PAG: (state, payload) => {
    state.pagination = payload
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  DISABLE_TIPOODF: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 0
    }
  },
  ENABLE_TIPOODF: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 1
    }
  },
  DELETE_TIPOODF: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  },
  ADD_TIPOODF: (state, payload) => {
    state.list.push(payload)
  },
  UPDATE_TIPOODF: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) {
      state.list.splice(index, 1, payload)
    }
  }

}

const actions = {
  async LOAD_TIPOODFS ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : null

      if (filters.search !== undefined) state.search = filters.search

      const { data } = await TipoOdfService.get({
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc),
        search: search,
        estado: estado
      })

      let tipoodfs = []
      let totalItems = 0

      // Manejar diferentes formatos de respuesta
      if (data.items && Array.isArray(data.items)) {
        // Formato de CustomPagination
        tipoodfs = data.items
        totalItems = data._meta ? data._meta.totalCount : 0
      } else if (data.data && Array.isArray(data.data)) {
        // Formato alternativo
        tipoodfs = data.data
        totalItems = data.total || data.count || 0
      } else if (Array.isArray(data)) {
        // Sin paginación
        tipoodfs = data
        totalItems = data.length
      } else if (data.results && Array.isArray(data.results)) {
        // Formato DRF estándar
        tipoodfs = data.results
        totalItems = data.count || 0
      }

      commit('SET_TIPOODFS', tipoodfs)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar tipos de ODF:', error)
      commit('SET_TIPOODFS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_TIPOODF ({ commit }, id) {
    try {
      const { data } = await TipoOdfService.getById(id)
      const tipoodfCompleto = {
        id: data.id,
        descripcion: data.descripcion || '',
        estado: data.estado
      }
      commit('SET_CURRENT_TIPOODF', tipoodfCompleto)
      return tipoodfCompleto
    } catch (error) {
      console.error('Error al cargar tipo de ODF:', error)
      commit('SET_CURRENT_TIPOODF', null)
      throw error
    }
  },

  async ADD_TIPOODF ({ commit }, payload) {
    try {
      const { data } = await TipoOdfService.create(payload)
      commit('ADD_TIPOODF', data)
      window.app.$toast.success('El tipo de ODF ha sido registrado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al crear tipo de ODF:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async UPDATE_TIPOODF ({ commit }, payload) {
    try {
      const { data } = await TipoOdfService.update(payload.id, payload)
      commit('UPDATE_TIPOODF', data)
      window.app.$toast.success('El tipo de ODF ha sido actualizado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al actualizar tipo de ODF:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DISABLE_TIPOODF ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await TipoOdfService.disable(id)
      commit('DISABLE_TIPOODF', data)
      window.app.$toast.success('El tipo de ODF ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al deshabilitar tipo de ODF:', error)
      window.app.$toast.error('Ocurrió un problema al deshabilitar el tipo de ODF')
    }
  },

  async ENABLE_TIPOODF ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await TipoOdfService.enable(id)
      commit('ENABLE_TIPOODF', data)
      window.app.$toast.success('El tipo de ODF ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al habilitar tipo de ODF:', error)
      window.app.$toast.error('Ocurrió un problema al habilitar el tipo de ODF')
    }
  },

  async DELETE_TIPOODF ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await TipoOdfService.delete(id)
      commit('DELETE_TIPOODF', { id })
      window.app.$toast.success(data?.detail || 'Tipo de ODF eliminado correctamente')
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar el tipo de ODF'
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
