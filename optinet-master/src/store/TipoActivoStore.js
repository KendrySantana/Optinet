import { normalizeSort } from '../utils'
import TipoActivoService from '../services/TipoActivoService'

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
  CURRENT_TIPOACTIVO: null
})

const getters = {
  TIPOACTIVOS: state => state.list,
  TIPOACTIVOS_PAG: state => state.pagination,
  CURRENT_TIPOACTIVO: state => state.CURRENT_TIPOACTIVO
}

const mutations = {
  SET_TIPOACTIVOS: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_TIPOACTIVO (state, tipoactivo) {
    state.CURRENT_TIPOACTIVO = tipoactivo ?? null
  },
  SET_TIPOACTIVOS_PAG: (state, payload) => {
    state.pagination = payload
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  DISABLE_TIPOACTIVO: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 0
      item.estado = false
    }
  },
  ENABLE_TIPOACTIVO: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 1
      item.estado = true
    }
  },
  DELETE_TIPOACTIVO: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  },
  ADD_TIPOACTIVO: (state, payload) => {
    state.list.push(payload)
  },
  UPDATE_TIPOACTIVO: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) {
      state.list.splice(index, 1, payload)
    }
  }

}

const actions = {
  async LOAD_TIPOACTIVOS ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : null

      if (filters.search !== undefined) state.search = filters.search

      const { data } = await TipoActivoService.get({
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc),
        search: search,
        estado: estado
      })

      let tipoactivos = []
      let totalItems = 0

      // Verificar la estructura de la respuesta
      console.log('Respuesta de API:', data)

      if (data && data.items && Array.isArray(data.items)) {
        // Nueva estructura con paginación
        tipoactivos = data.items
        totalItems = data._meta?.totalCount || 0
      } else if (data && data.results && Array.isArray(data.results)) {
        // Estructura DRF estándar
        tipoactivos = data.results
        totalItems = data.count || 0
      } else if (data && data.data && Array.isArray(data.data)) {
        // Otra estructura posible
        tipoactivos = data.data
        totalItems = data.total || 0
      } else if (Array.isArray(data)) {
        // Si es un array directo
        tipoactivos = data
        totalItems = data.length
      }

      commit('SET_TIPOACTIVOS', tipoactivos)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar tipos de activo:', error)
      commit('SET_TIPOACTIVOS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_TIPOACTIVO ({ commit }, id) {
    try {
      const { data } = await TipoActivoService.getById(id)
      const tipoactivoCompleto = {
        id: data.id,
        descripcion: data.descripcion || '',
        estado: data.estado,
        ...data
      }
      commit('SET_CURRENT_TIPOACTIVO', tipoactivoCompleto)
      return tipoactivoCompleto
    } catch (error) {
      console.error('Error al cargar tipo activo:', error)
      commit('SET_CURRENT_TIPOACTIVO', null)
      throw error
    }
  },

  async ADD_TIPOACTIVO ({ commit }, payload) {
    try {
      const { data } = await TipoActivoService.create(payload)
      commit('ADD_TIPOACTIVO', data)
      window.app.$toast.success('El tipo de activo ha sido registrado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al crear tipo activo:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async UPDATE_TIPOACTIVO ({ commit }, payload) {
    try {
      const { data } = await TipoActivoService.update(payload.id, payload)
      commit('UPDATE_TIPOACTIVO', data)
      window.app.$toast.success('El tipo de activo ha sido actualizado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al actualizar tipo activo:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DISABLE_TIPOACTIVO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await TipoActivoService.disable(id)
      commit('DISABLE_TIPOACTIVO', data)
      window.app.$toast.success('El tipo de activo ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al deshabilitar tipo activo:', error)
      window.app.$toast.error('Ocurrió un problema al deshabilitar el tipo de activo')
    }
  },

  async ENABLE_TIPOACTIVO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await TipoActivoService.enable(id)
      commit('ENABLE_TIPOACTIVO', data)
      window.app.$toast.success('El tipo de activo ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al habilitar tipo activo:', error)
      window.app.$toast.error('Ocurrió un problema al habilitar el tipo de activo')
    }
  },

  async DELETE_TIPOACTIVO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await TipoActivoService.delete(id)
      commit('DELETE_TIPOACTIVO', { id })
      window.app.$toast.success(data?.detail || 'Tipo de activo eliminado correctamente')
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar el tipo de activo'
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
