import { normalizeSort } from '../utils'
import MarcaActivoService from '../services/MarcaActivoService'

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
  CURRENT_MARCAACTIVO: null
})

const getters = {
  MARCAACTIVOS: state => state.list,
  MARCAACTIVOS_PAG: state => state.pagination,
  CURRENT_MARCAACTIVO: state => state.CURRENT_MARCAACTIVO
}

const mutations = {
  SET_MARCAACTIVOS: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_MARCAACTIVO (state, marcaactivo) {
    state.CURRENT_MARCAACTIVO = marcaactivo ?? null
  },
  SET_MARCAACTIVOS_PAG: (state, payload) => {
    state.pagination = payload
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  DISABLE_MARCAACTIVO: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 0
      item.estado = false
    }
  },
  ENABLE_MARCAACTIVO: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 1
      item.estado = true
    }
  },
  DELETE_MARCAACTIVO: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  },
  ADD_MARCAACTIVO: (state, payload) => {
    state.list.push(payload)
  },
  UPDATE_MARCAACTIVO: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) {
      state.list.splice(index, 1, payload)
    }
  }

}

const actions = {
  async LOAD_MARCAACTIVOS ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : null

      if (filters.search !== undefined) state.search = filters.search

      const { data } = await MarcaActivoService.get({
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc),
        search: search,
        estado: estado
      })

      let marcaactivos = []
      let totalItems = 0

      // Verificar la estructura de la respuesta
      console.log('Respuesta de API:', data)

      if (data && data.items && Array.isArray(data.items)) {
        // Nueva estructura con paginación
        marcaactivos = data.items
        totalItems = data._meta?.totalCount || 0
      } else if (data && data.results && Array.isArray(data.results)) {
        // Estructura DRF estándar
        marcaactivos = data.results
        totalItems = data.count || 0
      } else if (data && data.data && Array.isArray(data.data)) {
        // Otra estructura posible
        marcaactivos = data.data
        totalItems = data.total || 0
      } else if (Array.isArray(data)) {
        // Si es un array directo
        marcaactivos = data
        totalItems = data.length
      }

      commit('SET_MARCAACTIVOS', marcaactivos)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar marcas de activo:', error)
      commit('SET_MARCAACTIVOS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_MARCAACTIVO ({ commit }, id) {
    try {
      const { data } = await MarcaActivoService.getById(id)
      const marcaactivoCompleto = {
        id: data.id,
        descripcion: data.descripcion || '',
        estado: data.estado,
        ...data
      }
      commit('SET_CURRENT_MARCAACTIVO', marcaactivoCompleto)
      return marcaactivoCompleto
    } catch (error) {
      console.error('Error al cargar marca activo:', error)
      commit('SET_CURRENT_MARCAACTIVO', null)
      throw error
    }
  },

  async ADD_MARCAACTIVO ({ commit }, payload) {
    try {
      const { data } = await MarcaActivoService.create(payload)
      commit('ADD_MARCAACTIVO', data)
      window.app.$toast.success('El marca de activo ha sido registrado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al crear marca activo:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async UPDATE_MARCAACTIVO ({ commit }, payload) {
    try {
      const { data } = await MarcaActivoService.update(payload.id, payload)
      commit('UPDATE_MARCAACTIVO', data)
      window.app.$toast.success('El marca de activo ha sido actualizado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al actualizar marca activo:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DISABLE_MARCAACTIVO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await MarcaActivoService.disable(id)
      commit('DISABLE_MARCAACTIVO', data)
      window.app.$toast.success('El marca de activo ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al deshabilitar marca activo:', error)
      window.app.$toast.error('Ocurrió un problema al deshabilitar el marca de activo')
    }
  },

  async ENABLE_MARCAACTIVO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await MarcaActivoService.enable(id)
      commit('ENABLE_MARCAACTIVO', data)
      window.app.$toast.success('El marca de activo ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al habilitar marca activo:', error)
      window.app.$toast.error('Ocurrió un problema al habilitar el marca de activo')
    }
  },

  async DELETE_MARCAACTIVO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await MarcaActivoService.delete(id)
      commit('DELETE_MARCAACTIVO', { id })
      window.app.$toast.success(data?.detail || 'Marca de activo eliminada correctamente')
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar la marca de activo'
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
