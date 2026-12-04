import { normalizeSort } from '../utils'
import OdfService from '../services/OdfService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['codigo_odf'],
    sortDesc: [false]
  },
  totalItems: 0,
  search: '',
  CURRENT_ODF: null
})

const getters = {
  ODFS: state => state.list,
  ODFS_PAG: state => state.pagination,
  CURRENT_ODF: state => state.CURRENT_ODF
}

const mutations = {
  SET_ODFS: (state, payload) => {
    state.list = payload
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  SET_ODFS_PAG: (state, payload) => {
    state.pagination = { ...state.pagination, ...payload }
  },
  SET_CURRENT_ODF: (state, payload) => {
    state.CURRENT_ODF = payload ?? null
  },
  ADD_ODF: (state, payload) => state.list.push(payload),
  UPDATE_ODF: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) {
      state.list.splice(index, 1, payload)
    }
  },
  // MUTACIONES SIMPLES como en CuartoStore
  DISABLE_ODF: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 0
    }
  },
  ENABLE_ODF: (state, payload) => {
    const item = state.list.find(el => el.id === payload.id)
    if (item) {
      item.estado = 1
    }
  },
  DELETE_ODF: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  }

}

const actions = {
  async LOAD_ODFS ({ commit, state }, filters = {}) {
    try {
      const search = filters.search !== undefined ? filters.search : state.search
      const estado = filters.estado !== undefined ? filters.estado : null

      if (filters.search !== undefined) state.search = filters.search

      const params = {
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        sortBy: normalizeSort(state.pagination.sortBy, state.pagination.sortDesc)
      }

      if (search) params.search = search
      if (estado !== null) params.estado = estado

      const { data } = await OdfService.get(params)

      let odfs = []
      let totalItems = 0

      if (data && data.items && Array.isArray(data.items)) {
        odfs = data.items
        totalItems = data._meta?.totalCount || 0
      } else if (Array.isArray(data)) {
        odfs = data
        totalItems = data.length
      } else if (data && data.data && Array.isArray(data.data)) {
        odfs = data.data
        totalItems = data.total || data.count || odfs.length
      }

      // Asegurar que cada ODF tenga estado como número (0 o 1)
      odfs = odfs.map(odf => ({
        ...odf,
        estado: odf.estado === true || odf.estado === 1 || odf.estado === '1' || odf.estado === 'true' ? 1 : 0
      }))

      commit('SET_ODFS', odfs)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar ODFs:', error)
      commit('SET_ODFS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_ODF ({ commit }, id) {
    try {
      const { data } = await OdfService.getById(id)

      // CONVERTIR estado a booleano para el formulario
      const estadoBoolean = data.estado === 1 || data.estado === true || data.estado === '1' || data.estado === 'true'

      const odfCompleto = {
        id: data.id,
        tipo: data.tipo || '',
        tipo_id: data.tipo_id || (data.tipo && data.tipo.id) || null,
        codigo_cuarto: data.codigo_cuarto || '',
        cuarto_id: data.cuarto_id || (data.cuarto && data.cuarto.id) || null,
        fabricante: data.fabricante || '',
        codigo_odf: data.codigo_odf || '',
        cant_puertos: data.cant_puertos || '',
        estado: estadoBoolean, // Booleano para el formulario
        estado_numero: data.estado // Numérico para la tabla
      }

      commit('SET_CURRENT_ODF', odfCompleto)
      return odfCompleto
    } catch (error) {
      console.error('Error al cargar ODF:', error)
      commit('SET_CURRENT_ODF', null)
      throw error
    }
  },

  async ADD_ODF ({ commit }, payload) {
    try {
      // Asegurar que el estado sea 0 o 1
      const cleanPayload = {
        ...payload,
        estado: payload.estado ? 1 : 0
      }

      const { data } = await OdfService.create(cleanPayload)

      // Añadir estado como número a la lista
      const odfConEstado = {
        ...data,
        estado: data.estado || 1
      }

      commit('ADD_ODF', odfConEstado)
      window.app.$toast.success('El ODF ha sido registrado satisfactoriamente')
      return { error: false, data: odfConEstado }
    } catch (error) {
      console.error('Error al crear ODF:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async UPDATE_ODF ({ commit }, payload) {
    try {
      // Asegurar que el estado sea 0 o 1
      const cleanPayload = {
        ...payload,
        estado: payload.estado ? 1 : 0
      }

      const { data } = await OdfService.update(payload.id, cleanPayload)

      // Asegurar estado como número
      const odfActualizado = {
        ...data,
        estado: data.estado || payload.estado ? 1 : 0
      }

      commit('UPDATE_ODF', odfActualizado)
      window.app.$toast.success('El ODF ha sido actualizado satisfactoriamente')
      return { error: false, data: odfActualizado }
    } catch (error) {
      console.error('Error al actualizar ODF:', error)
      return { error: true, data: error.response?.data }
    }
  },

  async DISABLE_ODF ({ commit, dispatch }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await OdfService.disable(id)

      // Actualizar en la lista
      commit('DISABLE_ODF', data)

      // Si estamos editando este ODF, actualizar CURRENT_ODF
      if (commit.state && commit.state.CURRENT_ODF && commit.state.CURRENT_ODF.id === data.id) {
        commit('SET_CURRENT_ODF', {
          ...commit.state.CURRENT_ODF,
          estado: false,
          estado_numero: 0
        })
      }

      window.app.$toast.success('El ODF ha sido deshabilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al deshabilitar ODF:', error)
      window.app.$toast.error('Ocurrió un problema al deshabilitar el ODF')
    }
  },

  async ENABLE_ODF ({ commit, dispatch }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await OdfService.enable(id)

      // Actualizar en la lista
      commit('ENABLE_ODF', data)

      // Si estamos editando este ODF, actualizar CURRENT_ODF
      if (commit.state && commit.state.CURRENT_ODF && commit.state.CURRENT_ODF.id === data.id) {
        commit('SET_CURRENT_ODF', {
          ...commit.state.CURRENT_ODF,
          estado: true,
          estado_numero: 1
        })
      }

      window.app.$toast.success('El ODF ha sido habilitado satisfactoriamente')
    } catch (error) {
      console.error('Error al habilitar ODF:', error)
      window.app.$toast.error('Ocurrió un problema al habilitar el ODF')
    }
  },

  async DELETE_ODF ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await OdfService.delete(id)
      commit('DELETE_ODF', { id })
      window.app.$toast.success(data?.detail || 'ODF eliminado correctamente')
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar el ODF'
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
