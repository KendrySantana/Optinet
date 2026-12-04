// import { normalizeSort } from '../utils'
import PuertoFoService from '../services/PuertoFoService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['id'],
    sortDesc: [true]
  },
  totalItems: 0,
  search: '',
  estado: null,
  CURRENT_PUERTOFO: null
})

const getters = {
  PUERTOFO_LIST: state => state.list,
  PUERTOFO_PAG: state => state.pagination,
  CURRENT_PUERTOFO: state => state.CURRENT_PUERTOFO
}

const mutations = {
  SET_PUERTOFO_LIST: (state, payload) => { state.list = payload },
  SET_CURRENT_PUERTOFO: (state, item) => { state.CURRENT_PUERTOFO = item ?? null },
  SET_PUERTOFO_PAG: (state, payload) => { state.pagination = payload },
  SET_TOTAL_ITEMS: (state, payload) => { state.totalItems = payload },
  ADD_PUERTOFO: (state, payload) => { state.list.push(payload) },
  UPDATE_PUERTOFO: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) state.list.splice(index, 1, payload)
  },
  DELETE_PUERTOFO: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  }
}

const actions = {
  async LOAD_PUERTOFO ({ commit, state }, filters = {}) {
    try {
      const search = filters.search ?? state.search
      const estado = filters.estado ?? state.estado
      const activo = filters.activo ?? null

      if (filters.search !== undefined) state.search = filters.search
      if (filters.estado !== undefined) state.estado = filters.estado

      const params = {
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        search: search || ''
      }

      // Solo agregar estado si no es 'all' o null
      if (estado !== 'all' && estado !== null && estado !== undefined) {
        params.estado = estado
      }

      // Si es 'all', no enviar el parámetro o enviar 'all' (depende del backend)
      if (estado === 'all') {
        // Opción 1: No enviar el parámetro (recomendado)
        // Opción 2: Enviar 'all' (si el backend lo espera)
        params.estado = 'all'
      }

      if (activo !== null) {
        params.activo = activo
      }

      // Agregar ordenamiento si existe
      if (state.pagination.sortBy && state.pagination.sortBy.length > 0) {
        // Crear array de campos de ordenamiento
        const sortFields = state.pagination.sortBy.map((field, index) => {
          const sortOrder = state.pagination.sortDesc[index] ? '-' : ''
          return `${sortOrder}${field}`
        })
        params.sortBy = sortFields.join(',')
      }

      const { data } = await PuertoFoService.get(params)

      // Ajustar para la estructura de respuesta paginada
      let puertos = []
      let totalItems = 0

      if (data && data.items) {
        // Estructura paginada
        puertos = data.items
        totalItems = data._meta ? data._meta.totalCount : 0
      } else if (Array.isArray(data)) {
        // Estructura de array simple
        puertos = data
        totalItems = data.length
      } else if (data && data.results) {
        // Estructura DRF estándar
        puertos = data.results
        totalItems = data.count || 0
      }

      commit('SET_PUERTOFO_LIST', puertos)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar puertos FO:', error)
      commit('SET_PUERTOFO_LIST', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_PUERTOFO_ITEM ({ commit }, id) {
    try {
      const { data } = await PuertoFoService.getById(id)
      commit('SET_CURRENT_PUERTOFO', data)
      return data
    } catch (error) {
      console.error('Error al cargar puerto FO:', error)
      commit('SET_CURRENT_PUERTOFO', null)
      throw error
    }
  },

  async ADD_PUERTOFO ({ commit }, payload) {
    try {
      const { data } = await PuertoFoService.create(payload)
      commit('ADD_PUERTOFO', data)
      window.app.$toast.success('Puerto FO creado correctamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al crear puerto FO:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async UPDATE_PUERTOFO ({ commit }, payload) {
    try {
      const { data } = await PuertoFoService.update(payload.id, payload)
      commit('UPDATE_PUERTOFO', data)
      window.app.$toast.success('Puerto FO actualizado correctamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al actualizar puerto FO:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async ENABLE_PUERTOFO ({ commit }, id) {
    try {
      const { data } = await PuertoFoService.enable(id)
      commit('UPDATE_PUERTOFO', data)
      window.app.$toast.success('Puerto FO habilitado')
      return { error: false, data }
    } catch (error) {
      console.error('Error al habilitar puerto FO:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DISABLE_PUERTOFO ({ commit }, id) {
    try {
      const { data } = await PuertoFoService.disable(id)
      commit('UPDATE_PUERTOFO', data)
      window.app.$toast.success('Puerto FO deshabilitado')
      return { error: false, data }
    } catch (error) {
      console.error('Error al deshabilitar puerto FO:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DELETE_PUERTOFO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await PuertoFoService.delete(id)
      commit('DELETE_PUERTOFO', { id })
      window.app.$toast.success(data?.detail || 'Puerto FO eliminado correctamente')
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar el puerto FO'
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
