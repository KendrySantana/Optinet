import apiClient from './apiClient'

const route = 'odf' // sin slash final

export default {
  get (params) {
    // Si params tiene 'all', enviar estado='all' para obtener todos los ODFs
    if (params && params.all) {
      const newParams = { ...params }
      newParams.estado = 'all'
      delete newParams.all
      return apiClient.get(`${route}/`, { params: newParams })
    }
    return apiClient.get(`${route}/`, { params })
  },

  // Obtener TODOS los ODFs sin paginación
  getAll (params = {}) {
    return apiClient.get(`${route}/`, {
      params: {
        ...params,
        estado: 'all',
        page: 1,
        itemsPerPage: 1000 // Un número grande para obtener todos
      }
    })
  },

  getById (id) {
    return apiClient.get(`${route}/${id}/`)
  },

  enable (id) {
    return apiClient.post(`${route}/${id}/enable/`)
  },

  disable (id) {
    return apiClient.post(`${route}/${id}/disable/`)
  },

  create (payload, params = {}) {
    return apiClient.post(`${route}/`, payload, { params })
  },

  update (id, payload, params = {}) {
    return apiClient.put(`${route}/${id}/`, payload, { params })
  },

  delete (id) {
    return apiClient.delete(`${route}/${id}/`)
  },

  // ODF disponibles (solo habilitados y con puertos libres)
  getDisponibles (params) {
    return apiClient.get(`${route}/disponibles/`, { params })
  }
}
