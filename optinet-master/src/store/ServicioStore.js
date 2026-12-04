import { normalizeSort } from '../utils'
import ServicioService from '../services/ServicioService'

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
  CURRENT_SERVICIO: null // ← Inicializado en null
})

const getters = {
  SERVICIOS: state => state.list,
  SERVICIOS_PAG: state => state.pagination,
  CURRENT_SERVICIO: state => state.CURRENT_SERVICIO // 👈 getter para acceder fácil
}

const mutations = {
  SET_SERVICIOS: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_SERVICIO (state, servicio) {
    state.CURRENT_SERVICIO = servicio ?? null
  },
  SET_SERVICIOS_PAG: (state, payload) => {
    state.pagination = payload
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  DELETE_SERVICIO: (state, payload) => {
    payload.estado = 0
    payload.estado_description = 'Deshabilitado'
    state.list = state.list.map(el => el.id === payload.id ? payload : el)
  },
  ENABLE_SERVICIO: (state, payload) => {
    payload.estado = 1
    payload.estado_description = 'Habilitado'
    state.list = state.list.map(el => el.id === payload.id ? payload : el)
  },
  ADD_SERVICIO: (state, payload) => {
    state.list.push(payload)
  },
  UPDATE_SERVICIO: (state, payload) => {
    state.list = state.list.map(el => el.id === payload.id ? payload : el)
  },
  DELETE_SERVICIO_FISICO: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  }

}

const actions = {
  async LOAD_SERVICIOS ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : state.estado

      if (filters.search !== undefined) state.search = filters.search
      if (filters.estado !== undefined) state.estado = filters.estado

      // CORRECCIÓN: Enviar correctamente los parámetros de paginación y ordenamiento
      const { data } = await ServicioService.get({
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc),
        search: search,
        estado: estado
      })

      // CORRECCIÓN: Manejar correctamente la respuesta paginada
      let servicios = []
      let totalItems = 0

      // Si hay paginación (estructura con _meta)
      if (data._meta && data.items) {
        servicios = data.items
        totalItems = data._meta.totalCount || 0
      } else if (Array.isArray(data)) {
        servicios = data
        totalItems = data.length
      } else if (Array.isArray(data.items)) {
        servicios = data.items
        totalItems = data.totalItems ?? data.total ?? data.count ?? servicios.length
      } else if (Array.isArray(data.results)) {
        servicios = data.results
        totalItems = data.totalItems ?? data.total ?? data.count ?? servicios.length
      } else if (data.data && Array.isArray(data.data)) {
        servicios = data.data
        totalItems = data.totalItems ?? data.total ?? data.count ?? servicios.length
      }

      commit('SET_SERVICIOS', servicios)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar servicios:', error)
      commit('SET_SERVICIOS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_SERVICIO ({ commit }, id) {
    try {
      const { data } = await ServicioService.getById(id)
      const servicioCompleto = {
        id: data.id,
        descripcion: data.descripcion || '',
        estado: data.estado,
        ...data
      }
      commit('SET_CURRENT_SERVICIO', servicioCompleto)
      return servicioCompleto
    } catch (error) {
      console.error('Error al cargar servicio:', error)
      commit('SET_CURRENT_SERVICIO', null)
      throw error
    }
  },

  VIEW_SERVICIO: async (obj, params) => {
    try {
      let { data, estado } = await ServicioService.view(params)
      if (estado === 200) {
        return data
      }
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Ocurrió un problema al intentar obtener los detalles del servicio')
    }
  },

  ADD_SERVICIO: async ({ commit }, payload) => {
    try {
      let { data, estado } = await ServicioService.create(payload, { expand: 'first_name, last_name, estado_description' })
      if (estado === 201) {
        commit('ADD_SERVICIO', data)
        window.app.$toast.success('El servicio ha sido registrado satisfactoriamente')
      }
      return { error: false, data, estado }
    } catch (error) {
      return { error: true, data: error.response.data, estado: error.response.estado }
    }
  },

  UPDATE_SERVICIO: async ({ commit }, payload) => {
    try {
      let { data, estado } = await ServicioService.update(payload.id, payload, { expand: 'first_name, last_name, estado_description' })
      if (estado === 200) {
        commit('UPDATE_SERVICIO', data)
        window.app.$toast.success('El servicio ha sido actualizado satisfactoriamente')
      }
      return { error: false, data, estado }
    } catch (error) {
      return { error: true, data: error.response.data, estado: error.response.estado }
    }
  },

  async DISABLE_SERVICIO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      await ServicioService.disable(id)
      commit('DELETE_SERVICIO', payload)
      window.app.$toast.success('El servicio ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Ocurrió un problema al deshabilitar el servicio')
    }
  },

  async ENABLE_SERVICIO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      await ServicioService.enable(id)
      commit('ENABLE_SERVICIO', payload)
      window.app.$toast.success('El servicio ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error(error)
      window.app.$toast.error('Ocurrió un problema al habilitar el servicio')
    }
  },

  async DELETE_SERVICIO_FISICO ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await ServicioService.delete(id)
      commit('DELETE_SERVICIO_FISICO', { id })
      window.app.$toast.success(data?.detail || 'Servicio eliminado correctamente')
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar el servicio'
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
