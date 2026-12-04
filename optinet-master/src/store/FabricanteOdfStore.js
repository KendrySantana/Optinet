import { normalizeSort } from '../utils'
import FabricanteOdfService from '../services/FabricanteOdfService'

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
  CURRENT_FABRICANTEODF: null
})

const getters = {
  FABRICANTEODFS: state => state.list,
  FABRICANTEODFS_PAG: state => state.pagination,
  CURRENT_FABRICANTEODF: state => state.CURRENT_FABRICANTEODF
}

const mutations = {
  SET_FABRICANTEODFS: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_FABRICANTEODF (state, fabricanteOdf) {
    state.CURRENT_FABRICANTEODF = fabricanteOdf ?? null
  },
  SET_FABRICANTEODFS_PAG: (state, payload) => {
    state.pagination = payload
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  DISABLE_FABRICANTEODF: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 0
      item.estado = false
    }
  },
  ENABLE_FABRICANTEODF: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 1
      item.estado = true
    }
  },
  DELETE_FABRICANTEODF: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  },
  ADD_FABRICANTEODF: (state, payload) => {
    state.list.push(payload)
  },
  UPDATE_FABRICANTEODF: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) {
      state.list.splice(index, 1, payload)
    }
  }
}

const actions = {
  async LOAD_FABRICANTEODFS ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : null

      if (filters.search !== undefined) state.search = filters.search

      const { data } = await FabricanteOdfService.get({
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc),
        search: search,
        estado: estado
      })

      let fabricanteodfs = []
      let totalItems = 0

      if (data && data.items && Array.isArray(data.items)) {
        fabricanteodfs = data.items
        totalItems = data._meta?.totalCount || 0
      } else if (data && data.results && Array.isArray(data.results)) {
        fabricanteodfs = data.results
        totalItems = data.count || 0
      } else if (data && data.data && Array.isArray(data.data)) {
        fabricanteodfs = data.data
        totalItems = data.total || 0
      } else if (Array.isArray(data)) {
        fabricanteodfs = data
        totalItems = data.length
      }

      commit('SET_FABRICANTEODFS', fabricanteodfs)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar fabricantes ODF:', error)
      commit('SET_FABRICANTEODFS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_FABRICANTEODF ({ commit }, id) {
    try {
      const { data } = await FabricanteOdfService.getById(id)
      const fabricanteOdfCompleto = {
        id: data.id,
        descripcion: data.descripcion || '',
        estado: data.estado,
        ...data
      }
      commit('SET_CURRENT_FABRICANTEODF', fabricanteOdfCompleto)
      return fabricanteOdfCompleto
    } catch (error) {
      console.error('Error al cargar fabricante ODF:', error)
      commit('SET_CURRENT_FABRICANTEODF', null)
      throw error
    }
  },

  async ADD_FABRICANTEODF ({ commit }, payload) {
    try {
      const { data } = await FabricanteOdfService.create(payload)
      commit('ADD_FABRICANTEODF', data)
      window.app.$toast.success('El fabricante ODF ha sido registrado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al crear fabricante ODF:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async UPDATE_FABRICANTEODF ({ commit }, payload) {
    try {
      const { data } = await FabricanteOdfService.update(payload.id, payload)
      commit('UPDATE_FABRICANTEODF', data)
      window.app.$toast.success('El fabricante ODF ha sido actualizado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al actualizar fabricante ODF:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DISABLE_FABRICANTEODF ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await FabricanteOdfService.disable(id)
      commit('DISABLE_FABRICANTEODF', data)
      window.app.$toast.success('El fabricante ODF ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al deshabilitar fabricante ODF:', error)
      window.app.$toast.error('Ocurrio un problema al deshabilitar el fabricante ODF')
    }
  },

  async ENABLE_FABRICANTEODF ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await FabricanteOdfService.enable(id)
      commit('ENABLE_FABRICANTEODF', data)
      window.app.$toast.success('El fabricante ODF ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al habilitar fabricante ODF:', error)
      window.app.$toast.error('Ocurrio un problema al habilitar el fabricante ODF')
    }
  },

  async DELETE_FABRICANTEODF ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await FabricanteOdfService.delete(id)
      commit('DELETE_FABRICANTEODF', { id })
      window.app.$toast.success(data?.detail || 'Fabricante ODF eliminado correctamente')
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar el fabricante ODF'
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
