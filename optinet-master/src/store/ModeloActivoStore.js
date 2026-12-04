import { normalizeSort } from '../utils'
import ModeloActivoService from '../services/ModeloActivoService'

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
  CURRENT_MODELOACTIVO: null
})

const getters = {
  MODELOACTIVOS: state => state.list,
  MODELOACTIVOS_PAG: state => state.pagination,
  CURRENT_MODELOACTIVO: state => state.CURRENT_MODELOACTIVO
}

const mutations = {
  SET_MODELOACTIVOS: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_MODELOACTIVO (state, modeloactivo) {
    state.CURRENT_MODELOACTIVO = modeloactivo ?? null
  },
  SET_MODELOACTIVOS_PAG: (state, payload) => {
    state.pagination = payload
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  DISABLE_MODELOACTIVO: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 0
      item.estado = false
    }
  },
  ENABLE_MODELOACTIVO: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 1
      item.estado = true
    }
  },
  DELETE_MODELOACTIVO: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  },
  ADD_MODELOACTIVO: (state, payload) => {
    state.list.push(payload)
  },
  UPDATE_MODELOACTIVO: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) {
      state.list.splice(index, 1, payload)
    }
  }

}

const actions = {
  async LOAD_MODELOACTIVOS ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : null

      if (filters.search !== undefined) state.search = filters.search

      const { data } = await ModeloActivoService.get({
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc),
        search: search,
        estado: estado
      })

      let modeloactivos = []
      let totalItems = 0

      // Verificar la estructura de la respuesta
      console.log('Respuesta de API:', data)

      if (data && data.items && Array.isArray(data.items)) {
        // Nueva estructura con paginación
        modeloactivos = data.items
        totalItems = data._meta?.totalCount || 0
      } else if (data && data.results && Array.isArray(data.results)) {
        // Estructura DRF estándar
        modeloactivos = data.results
        totalItems = data.count || 0
      } else if (data && data.data && Array.isArray(data.data)) {
        // Otra estructura posible
        modeloactivos = data.data
        totalItems = data.total || 0
      } else if (Array.isArray(data)) {
        // Si es un array directo
        modeloactivos = data
        totalItems = data.length
      }

      commit('SET_MODELOACTIVOS', modeloactivos)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar modelos de activo:', error)
      commit('SET_MODELOACTIVOS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_MODELOACTIVO ({ commit }, id) {
    try {
      const { data } = await ModeloActivoService.getById(id)
      const modeloactivoCompleto = {
        id: data.id,
        descripcion: data.descripcion || '',
        estado: data.estado,
        ...data
      }
      commit('SET_CURRENT_MODELOACTIVO', modeloactivoCompleto)
      return modeloactivoCompleto
    } catch (error) {
      console.error('Error al cargar modelo activo:', error)
      commit('SET_CURRENT_MODELOACTIVO', null)
      throw error
    }
  },

  async ADD_MODELOACTIVO ({ commit }, payload) {
    try {
      const { data } = await ModeloActivoService.create(payload)
      commit('ADD_MODELOACTIVO', data)
      window.app.$toast.success('El modelo de activo ha sido registrado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al crear modelo activo:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async UPDATE_MODELOACTIVO ({ commit }, payload) {
    try {
      const { data } = await ModeloActivoService.update(payload.id, payload)
      commit('UPDATE_MODELOACTIVO', data)
      window.app.$toast.success('El modelo de activo ha sido actualizado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al actualizar modelo activo:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DISABLE_MODELOACTIVO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await ModeloActivoService.disable(id)
      commit('DISABLE_MODELOACTIVO', data)
      window.app.$toast.success('El modelo de activo ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al deshabilitar modelo activo:', error)
      window.app.$toast.error('Ocurrió un problema al deshabilitar el modelo de activo')
    }
  },

  async ENABLE_MODELOACTIVO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await ModeloActivoService.enable(id)
      commit('ENABLE_MODELOACTIVO', data)
      window.app.$toast.success('El modelo de activo ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al habilitar modelo activo:', error)
      window.app.$toast.error('Ocurrió un problema al habilitar el modelo de activo')
    }
  },

  async DELETE_MODELOACTIVO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await ModeloActivoService.delete(id)
      commit('DELETE_MODELOACTIVO', { id })
      window.app.$toast.success(data?.detail || 'Modelo de activo eliminado correctamente')
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar el modelo de activo'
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
