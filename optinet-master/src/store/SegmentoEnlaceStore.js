import { normalizeSort } from '../utils'
import SegmentoEnlaceService from '../services/SegmentoEnlaceService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['fecha_modificacion'],
    sortDesc: [true]
  },
  totalItems: 0,
  search: '',
  estado: null, // filtro adicional
  requiere_revision: null,
  CURRENT_SEGMENTOENLACE: null
})

const getters = {
  SEGMENTOENLACES: state => state.list,
  SEGMENTOENLACES_PAG: state => state.pagination,
  CURRENT_SEGMENTOENLACE: state => state.CURRENT_SEGMENTOENLACE
}

const mutations = {
  SET_SEGMENTOENLACES: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_SEGMENTOENLACE (state, segmento) {
    state.CURRENT_SEGMENTOENLACE = segmento ?? null
  },
  SET_SEGMENTOENLACES_PAG: (state, payload) => {
    state.pagination = payload
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  ADD_SEGMENTOENLACE: (state, payload) => {
    state.list.push(payload)
  },
  UPDATE_SEGMENTOENLACE: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) {
      state.list.splice(index, 1, payload)
    }
  }
}

const actions = {
  async LOAD_SEGMENTOENLACES ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : state.estado
      const requiereRevision = filters.requiere_revision !== undefined ? filters.requiere_revision : state.requiere_revision

      if (filters.search !== undefined) state.search = filters.search
      if (filters.estado !== undefined) state.estado = filters.estado
      if (filters.requiere_revision !== undefined) state.requiere_revision = filters.requiere_revision

      const { data } = await SegmentoEnlaceService.get({
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc),
        search,
        estado,
        requiere_revision: requiereRevision
      })

      let segmentos = []
      let totalItems = 0

      if (data && data.items && Array.isArray(data.items)) {
        segmentos = data.items
        totalItems = data._meta?.totalCount || 0
      } else if (data && data.data && Array.isArray(data.data)) {
        segmentos = data.data
        totalItems = data._meta?.totalCount || 0
      } else if (data && data.results && Array.isArray(data.results)) {
        segmentos = data.results
        totalItems = data.count || 0
      } else if (Array.isArray(data)) {
        segmentos = data
        totalItems = data.length
      }

      commit('SET_SEGMENTOENLACES', segmentos)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar segmentos enlace:', error)
      commit('SET_SEGMENTOENLACES', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_SEGMENTOENLACE ({ commit }, id) {
    try {
      const { data } = await SegmentoEnlaceService.getById(id)
      commit('SET_CURRENT_SEGMENTOENLACE', data)
      return data
    } catch (error) {
      console.error('Error al cargar segmento enlace:', error)
      commit('SET_CURRENT_SEGMENTOENLACE', null)
      throw error
    }
  },

  async ADD_SEGMENTOENLACE ({ commit }, payload) {
    try {
      const { data } = await SegmentoEnlaceService.create(payload)
      commit('ADD_SEGMENTOENLACE', data)
      window.app.$toast.success('El segmento de enlace ha sido registrado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al crear segmento enlace:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async UPDATE_SEGMENTOENLACE ({ commit }, payload) {
    try {
      const { data } = await SegmentoEnlaceService.update(payload.id, payload)
      commit('UPDATE_SEGMENTOENLACE', data)
      window.app.$toast.success('El segmento de enlace ha sido actualizado satisfactoriamente')
      return { error: false, data }
    } catch (error) {
      console.error('Error al actualizar segmento enlace:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async ENABLE_SEGMENTOENLACE ({ commit }, id) {
    try {
      const { data } = await SegmentoEnlaceService.enable(id)
      commit('UPDATE_SEGMENTOENLACE', data)
      window.app.$toast.success('El segmento de enlace ha sido habilitado')
      return { error: false, data }
    } catch (error) {
      console.error('Error al habilitar segmento enlace:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DISABLE_SEGMENTOENLACE ({ commit }, id) {
    try {
      const { data } = await SegmentoEnlaceService.disable(id)
      commit('UPDATE_SEGMENTOENLACE', data)
      window.app.$toast.success('El segmento de enlace ha sido deshabilitado')
      return { error: false, data }
    } catch (error) {
      console.error('Error al deshabilitar segmento enlace:', error)
      return { error: true, data: error.response?.data }
    }
  },
  async GET_PUERTOS_ODF_A_DISPONIBLES ({ commit }, params) {
    try {
      const { data } = await SegmentoEnlaceService.puertosOdfADisponibles(params)
      return { error: false, data }
    } catch (error) {
      console.error('Error al obtener puertos ODF A disponibles:', error)
      return {
        error: true,
        message: error.response?.data?.error || 'Error al cargar puertos',
        data: error.response?.data
      }
    }
  },

  async VALIDAR_PUERTO_ODF_A ({ commit }, payload) {
    try {
      const { data } = await SegmentoEnlaceService.validarPuertoOdfA(payload)
      return { error: false, data }
    } catch (error) {
      console.error('Error al validar puerto ODF A:', error)
      return {
        error: true,
        message: error.response?.data?.error || 'Error al validar puerto',
        data: error.response?.data
      }
    }
  }
}

export default {
  state,
  getters,
  mutations,
  actions
}
