import { normalizeSort } from '../utils'
import HiloService from '../services/HiloService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['modelo'],
    sortDesc: [false]
  },
  totalItems: 0,
  search: '',
  CURRENT_HILO: null // ← Inicializado en null
})

const getters = {
  HILOS: state => state.list,
  HILOS_PAG: state => state.pagination,
  CURRENT_HILO: state => state.CURRENT_HILO //  getter para acceder fácil
}

const mutations = {
  SET_HILOS: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_HILO (state, hilo) {
    state.CURRENT_HILO = hilo ?? null
  },
  SET_HILOS_PAG: (state, payload) => {
    state.pagination = payload
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  DISABLE_HILO: (state, payload) => {
    payload.estado = 0
    payload.estado_description = 'Deshabilitado'
    state.list = state.list.map(el => el.id === payload.id ? payload : el)
  },
  ENABLE_HILO: (state, payload) => {
    payload.estado = 1
    payload.estado_description = 'Habilitado'
    state.list = state.list.map(el => el.id === payload.id ? payload : el)
  },
  ADD_HILO: (state, payload) => {
    state.list.push(payload)
  },
  UPDATE_HILO: (state, payload) => {
    state.list = state.list.map(el => el.id === payload.id ? payload : el)
  }
}

const actions = {
  async LOAD_HILOS ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : state.estado
      const page = filters.page !== undefined ? filters.page : state.pagination.page
      const itemsPerPage = filters.itemsPerPage !== undefined ? filters.itemsPerPage : state.pagination.itemsPerPage

      if (filters.search !== undefined) state.search = filters.search
      if (filters.estado !== undefined) state.estado = filters.estado
      if (filters.page !== undefined) state.pagination.page = filters.page
      if (filters.itemsPerPage !== undefined) state.pagination.itemsPerPage = filters.itemsPerPage

      const { data } = await HiloService.get({
        page: page,
        itemsPerPage: itemsPerPage, // ENVIAR itemsPerPage
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc),
        search: search,
        estado: estado
      })

      let hilos = []
      let totalItems = 0

      if (Array.isArray(data)) {
        hilos = data
        totalItems = data.length
      } else if (Array.isArray(data.items)) {
        hilos = data.items
        totalItems = data.totalItems || data.total || data.items.length
      } else if (Array.isArray(data.results)) {
        hilos = data.results
        totalItems = data.count || data.results.length
      } else if (data.data && Array.isArray(data.data)) {
        hilos = data.data
        totalItems = data.totalItems || data.total || data.data.length
      } else {
        // Si no viene array, puede que sea objeto paginado
        hilos = data?.items || data?.results || data?.data || []
        totalItems = data?.totalItems || data?.total || data?.count || hilos.length
      }

      commit('SET_HILOS', hilos)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('❌ Error al cargar hilos:', error)
      commit('SET_HILOS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_HILO ({ commit }, id) {
    try {
      const { data } = await HiloService.getById(id)
      const hiloCompleto = {
        id: data.id,
        num_orden: data.num_orden || '',
        cable: data.cable || '',
        cable_id: data.cable_id || (data.cable && data.cable.id) || null,
        estado: data.estado,
        ...data
      }
      commit('SET_CURRENT_HILO', hiloCompleto)
      return hiloCompleto
    } catch (error) {
      console.error('Error al cargar hilo:', error)
      commit('SET_CURRENT_HILO', null)
      throw error
    }
  },

  VIEW_HILO: async (obj, params) => {
    try {
      let { data, estado } = await HiloService.view(params)
      if (estado === 200) {
        return data
      }
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Ocurrió un problema al intentar obtener los detalles del hilo')
    }
  },

  ADD_HILO: async ({ commit }, payload) => {
    try {
      let { data, estado } = await HiloService.create(payload, { expand: 'first_name, last_name, estado_description' })
      if (estado === 201) {
        commit('ADD_HILO', data)
        window.app.$toast.success('El hilo ha sido registrado satisfactoriamente')
      }
      return { error: false, data, estado }
    } catch (error) {
      return { error: true, data: error.response.data, estado: error.response.estado }
    }
  },

  UPDATE_HILO: async ({ commit }, payload) => {
    try {
      let { data, estado } = await HiloService.update(payload.id, payload, { expand: 'first_name, last_name, estado_description' })
      if (estado === 200) {
        commit('UPDATE_HILO', data)
        window.app.$toast.success('El hilo ha sido actualizado satisfactoriamente')
      }
      return { error: false, data, estado }
    } catch (error) {
      return { error: true, data: error.response.data, estado: error.response.estado }
    }
  },

  async DISABLE_HILO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      await HiloService.disable(id)
      commit('DISABLE_HILO', payload)
      window.app.$toast.success('El hilo ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Ocurrió un problema al deshabilitar el hilo')
    }
  },

  async ENABLE_HILO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      await HiloService.enable(id)
      commit('ENABLE_HILO', payload)
      window.app.$toast.success('El hilo ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Ocurrió un problema al habilitar el hilo')
    }
  }
}

export default {
  state,
  getters,
  mutations,
  actions
}
