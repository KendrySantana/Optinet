// ActivoStore.js - AJUSTADO al patron de CuartoStore
import ActivoService from '../services/ActivoService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['codigo'],
    sortDesc: [false]
  },
  totalItems: 0,
  search: '',
  estado: null,
  CURRENT_ACTIVO: null
})

const getters = {
  ACTIVOS: state => state.list,
  ACTIVOS_PAG: state => state.pagination,
  CURRENT_ACTIVO: state => state.CURRENT_ACTIVO
}

const mutations = {
  SET_ACTIVOS: (state, payload) => {
    const activosConCampos = payload.map(activo => ({
      id: activo.id,
      codigo: activo.codigo || '',
      descripcion: activo.descripcion || '',
      tipo: activo.tipo || activo.tipo_nombre || '',
      tipo_nombre: activo.tipo_nombre || activo.tipo || '',
      cuarto: activo.cuarto || activo.cuarto_codigo || '',
      cuarto_codigo: activo.cuarto_codigo || activo.cuarto || '',
      marca: activo.marca || activo.marca_nombre || '',
      marca_nombre: activo.marca_nombre || activo.marca || '',
      modelo: activo.modelo || activo.modelo_nombre || '',
      modelo_nombre: activo.modelo_nombre || activo.modelo || '',
      estado: activo.estado,
      tipo_id: activo.tipo_id || null,
      cuarto_id: activo.cuarto_id || null,
      marca_id: activo.marca_id || null,
      modelo_id: activo.modelo_id || null
    }))
    state.list = activosConCampos
  },

  SET_CURRENT_ACTIVO: (state, activo) => {
    if (activo) {
      state.CURRENT_ACTIVO = {
        id: activo.id,
        codigo: activo.codigo || '',
        descripcion: activo.descripcion || '',
        tipo: activo.tipo || activo.tipo_nombre || '',
        tipo_nombre: activo.tipo_nombre || activo.tipo || '',
        cuarto: activo.cuarto || activo.cuarto_codigo || '',
        cuarto_codigo: activo.cuarto_codigo || activo.cuarto || '',
        marca: activo.marca || '',
        modelo: activo.modelo || '',
        estado: activo.estado,
        tipo_id: activo.tipo_id || null,
        cuarto_id: activo.cuarto_id || null,
        ...activo
      }
    } else {
      state.CURRENT_ACTIVO = null
    }
  },

  SET_ACTIVOS_PAG: (state, payload) => {
    state.pagination = {
      ...state.pagination,
      ...payload
    }
  },

  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },

  DISABLE_ACTIVO: (state, payload) => {
    const id = typeof payload === 'number' ? payload : (payload && payload.id)
    const idx = state.list.findIndex(el => el.id === id)
    if (idx !== -1) {
      state.list.splice(idx, 1, {
        ...state.list[idx],
        estado: 0,
        estado_description: 'Deshabilitado'
      })
    }
  },

  ENABLE_ACTIVO: (state, payload) => {
    const id = typeof payload === 'number' ? payload : (payload && payload.id)
    const idx = state.list.findIndex(el => el.id === id)
    if (idx !== -1) {
      state.list.splice(idx, 1, {
        ...state.list[idx],
        estado: 1,
        estado_description: 'Habilitado'
      })
    }
  },

  DELETE_ACTIVO: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
  },

  ADD_ACTIVO: (state, payload) => {
    const nuevoActivo = {
      id: payload.id,
      codigo: payload.codigo || '',
      descripcion: payload.descripcion || '',
      tipo: payload.tipo || payload.tipo_nombre || '',
      tipo_nombre: payload.tipo_nombre || payload.tipo || '',
      cuarto: payload.cuarto || payload.cuarto_codigo || '',
      cuarto_codigo: payload.cuarto_codigo || payload.cuarto || '',
      marca: payload.marca || '',
      modelo: payload.modelo || '',
      estado: payload.estado,
      tipo_id: payload.tipo_id || null,
      cuarto_id: payload.cuarto_id || null,
      ...payload
    }
    state.list.push(nuevoActivo)
  },

  UPDATE_ACTIVO: (state, payload) => {
    const idx = state.list.findIndex(el => el.id === payload.id)
    if (idx !== -1) {
      state.list.splice(idx, 1, {
        ...state.list[idx],
        codigo: payload.codigo || '',
        descripcion: payload.descripcion || '',
        tipo: payload.tipo || payload.tipo_nombre || state.list[idx].tipo,
        tipo_nombre: payload.tipo_nombre || payload.tipo || state.list[idx].tipo_nombre,
        cuarto: payload.cuarto || payload.cuarto_codigo || state.list[idx].cuarto,
        cuarto_codigo: payload.cuarto_codigo || payload.cuarto || state.list[idx].cuarto_codigo,
        marca: payload.marca || '',
        modelo: payload.modelo || '',
        estado: payload.estado,
        tipo_id: payload.tipo_id || state.list[idx].tipo_id,
        cuarto_id: payload.cuarto_id || state.list[idx].cuarto_id,
        ...payload
      })
    }
  }
}

const actions = {
  async LOAD_ACTIVOS ({ commit, state }, filters = {}) {
    try {
      if (filters.search !== undefined) {
        state.search = filters.search
      }
      if (filters.estado !== undefined) {
        state.estado = filters.estado
      }

      const params = {
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        search: state.search
      }

      if (state.estado !== null && state.estado !== undefined) {
        params.estado = state.estado
      }

      if (state.pagination.sortBy && state.pagination.sortBy.length > 0) {
        params.sortBy = state.pagination.sortBy.join(',')
      }
      if (state.pagination.sortDesc && state.pagination.sortDesc.length > 0) {
        params.sortDesc = state.pagination.sortDesc.map(d => d ? 'true' : 'false').join(',')
      }

      const { data } = await ActivoService.get(params)

      let activos = []

      if (Array.isArray(data)) {
        activos = data
      } else if (Array.isArray(data.items)) {
        activos = data.items
      } else if (Array.isArray(data.results)) {
        activos = data.results
      } else if (data.data && Array.isArray(data.data)) {
        activos = data.data
      }

      const totalItems =
        data._meta?.totalCount ??
        data.totalItems ??
        data.total ??
        data.count ??
        activos.length

      commit('SET_ACTIVOS', activos)
      commit('SET_TOTAL_ITEMS', totalItems)
      return totalItems
    } catch (error) {
      console.error('Error al cargar activos:', error)
      commit('SET_ACTIVOS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_ACTIVO ({ commit }, id) {
    try {
      const { data } = await ActivoService.getById(id)

      const activoCompleto = {
        id: data.id,
        codigo: data.codigo || '',
        modelo: data.modelo || '',
        marca: data.marca || '',
        descripcion: data.descripcion || '',
        estado: data.estado,
        tipo_id: data.tipo_id || (data.tipo && data.tipo.id) || null,
        tipo: data.tipo || data.tipo_nombre || '',
        tipo_nombre: data.tipo_nombre || data.tipo || '',
        cuarto_id: data.cuarto_id || (data.cuarto && data.cuarto.id) || null,
        cuarto: data.cuarto || data.cuarto_codigo || '',
        cuarto_codigo: data.cuarto_codigo || data.cuarto || '',
        ...data
      }
      commit('SET_CURRENT_ACTIVO', activoCompleto)
      return activoCompleto
    } catch (error) {
      console.error('Error al cargar activo:', error)
      commit('SET_CURRENT_ACTIVO', null)
      throw error
    }
  },

  ADD_ACTIVO: async ({ commit }, payload) => {
    try {
      const { data } = await ActivoService.create(payload)
      commit('ADD_ACTIVO', data)
      if (window.app && window.app.$toast && window.app.$toast.success) {
        window.app.$toast.success('El activo ha sido registrado satisfactoriamente')
      }
      return { error: false, data }
    } catch (error) {
      console.error('Error al crear activo:', error)
      return { error: true, data: error.response?.data }
    }
  },

  UPDATE_ACTIVO: async ({ commit }, payload) => {
    try {
      const { data } = await ActivoService.update(payload.id, payload)
      commit('UPDATE_ACTIVO', data)
      if (window.app && window.app.$toast && window.app.$toast.success) {
        window.app.$toast.success('El activo ha sido actualizado satisfactoriamente')
      }
      return { error: false, data }
    } catch (error) {
      console.error('Error al actualizar activo:', error)
      return { error: true, data: error.response?.data }
    }
  },

  DISABLE_ACTIVO: async ({ commit }, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    if (!id) {
      console.error('DISABLE_ACTIVO: id invalido', payload)
      if (window.app && window.app.$toast && window.app.$toast.error) {
        window.app.$toast.error('ID invalido al deshabilitar')
      }
      return
    }
    try {
      await ActivoService.disable(id)
      commit('DISABLE_ACTIVO', id)
      if (window.app && window.app.$toast && window.app.$toast.success) {
        window.app.$toast.success('El activo ha sido deshabilitado satisfactoriamente')
      }
    } catch (error) {
      console.error(error)
      if (window.app && window.app.$toast && window.app.$toast.error) {
        window.app.$toast.error('Ocurrio un problema al deshabilitar el activo')
      }
    }
  },

  ENABLE_ACTIVO: async ({ commit }, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    if (!id) {
      console.error('ENABLE_ACTIVO: id invalido', payload)
      if (window.app && window.app.$toast && window.app.$toast.error) {
        window.app.$toast.error('ID invalido al habilitar')
      }
      return
    }
    try {
      await ActivoService.enable(id)
      commit('ENABLE_ACTIVO', id)
      if (window.app && window.app.$toast && window.app.$toast.success) {
        window.app.$toast.success('El activo ha sido habilitado satisfactoriamente')
      }
    } catch (error) {
      console.error(error)
      if (window.app && window.app.$toast && window.app.$toast.error) {
        window.app.$toast.error('Ocurrio un problema al habilitar el activo')
      }
    }
  },

  DELETE_ACTIVO: async ({ commit }, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    if (!id) {
      return { error: true, message: 'ID invalido al eliminar' }
    }
    try {
      const { data } = await ActivoService.delete(id)
      commit('DELETE_ACTIVO', { id })
      if (window.app && window.app.$toast && window.app.$toast.success) {
        window.app.$toast.success(data?.detail || 'Activo eliminado correctamente')
      }
      return { error: false }
    } catch (error) {
      const message = error.response?.data?.detail || 'No se pudo eliminar el activo'
      if (window.app && window.app.$toast && window.app.$toast.error) {
        window.app.$toast.error(message)
      }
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
