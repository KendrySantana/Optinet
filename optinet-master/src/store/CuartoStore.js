import { normalizeSort } from '../utils'
import CuartoService from '../services/CuartoService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['codigo'], // ← CAMBIADO: de 'numero' a 'codigo'
    sortDesc: [false]
  },
  totalItems: 0,
  search: '', // ← AGREGADO: para manejar búsquedas persistentes
  CURRENT_CUARTO: null
})

const getters = {
  CUARTOS: state => state.list,
  CUARTOS_PAG: state => state.pagination,
  CURRENT_CUARTO: state => state.CURRENT_CUARTO
}

const mutations = {
  SET_CUARTOS: (state, payload) => { state.list = payload },
  SET_TOTAL_ITEMS: (state, payload) => { state.totalItems = payload },
  SET_CUARTOS_PAG: (state, payload) => {
    state.pagination = { ...state.pagination, ...payload }
  },
  SET_CURRENT_CUARTO: (state, payload) => {
    state.CURRENT_CUARTO = payload ?? null
  },
  ADD_CUARTO: (state, payload) => state.list.push(payload),
  UPDATE_CUARTO: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) {
      state.list.splice(index, 1, payload)
    }
  },
  DISABLE_CUARTO: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 0
    }
  },
  ENABLE_CUARTO: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 1
    }
  },
  DELETE_CUARTO: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  }

}

const actions = {
  // CORREGIDO: Usar parámetros consistentes con otras vistas
  async LOAD_CUARTOS ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : null

      // Actualizar search en el state si se proporcionó
      if (filters.search !== undefined) state.search = filters.search

      // Preparar parámetros para la API
      const params = {
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc)
      }

      // Agregar filtros solo si tienen valor
      if (search) params.search = search
      if (estado !== null) params.estado = estado

      const { data } = await CuartoService.get(params)

      let cuartos = []
      let totalItems = 0

      // Manejar el formato de respuesta de CuartoPagination
      if (data && data.items && Array.isArray(data.items)) {
        cuartos = data.items
        totalItems = data._meta?.totalCount || 0
      } else if (Array.isArray(data)) {
        cuartos = data
        totalItems = data.length
      }

      commit('SET_CUARTOS', cuartos)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar cuartos:', error)
      commit('SET_CUARTOS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_CUARTO ({ commit }, id) {
    try {
      const { data } = await CuartoService.getById(id)
      const cuartoCompleto = {
        id: data.id,
        codigo: data.codigo || '',
        piso: data.piso || '',
        descripcion: data.descripcion || '',
        estado: data.estado
      }
      commit('SET_CURRENT_CUARTO', cuartoCompleto)
      return cuartoCompleto
    } catch (error) {
      console.error('Error al cargar cuarto:', error)
      commit('SET_CURRENT_CUARTO', null)
      throw error
    }
  },

  async ADD_CUARTO ({ commit }, payload) {
    try {
      const { data } = await CuartoService.create(payload)
      commit('ADD_CUARTO', data)
      window.app.$toast.success('El cuarto de comunicaciones ha sido registrado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al crear cuarto:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async UPDATE_CUARTO ({ commit }, payload) {
    try {
      const { data } = await CuartoService.update(payload.id, payload)
      commit('UPDATE_CUARTO', data)
      window.app.$toast.success('El cuarto de comunicaciones ha sido actualizado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al actualizar cuarto:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DISABLE_CUARTO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await CuartoService.disable(id)
      commit('DISABLE_CUARTO', data)
      window.app.$toast.success('El cuarto de comunicaciones ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al deshabilitar cuarto:', error)
      window.app.$toast.error('Ocurrió un problema al deshabilitar el cuarto de comunicaciones')
    }
  },

  async ENABLE_CUARTO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await CuartoService.enable(id)
      commit('ENABLE_CUARTO', data)
      window.app.$toast.success('El cuarto de comunicaciones ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al habilitar cuarto:', error)
      window.app.$toast.error('Ocurrió un problema al habilitar el cuarto de comunicaciones')
    }
  },

  async DELETE_CUARTO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await CuartoService.delete(id)
      commit('DELETE_CUARTO', { id })
      window.app.$toast.success(data?.detail || 'Cuarto eliminado correctamente')
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar el cuarto'
      window.app.$toast.error(message)
      return { error: true, message, data: error.response?.data }
    }
  }
}

export default { state, getters, mutations, actions }
