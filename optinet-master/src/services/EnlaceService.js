import apiClient from './apiClient'

const route = 'enlace' // sin slash final

export default {
  get (params) {
    return apiClient.get(`${route}/`, { params })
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
  // MÉTODOS PARA ELIMINACIÓN SUAVE
  delete (id) {
    return apiClient.delete(`${route}/${id}/`)
  },

  getDeleted (params) {
    return apiClient.get(`${route}/eliminados/`, { params })
  },

  // Eliminación permanente (para vista de eliminados)
  deletePermanent (id) {
    return apiClient.delete(`${route}/${id}/eliminar-permanentemente/`)
  },

  // Obtener segmentos eliminados de un enlace
  getSegmentosEliminados (id) {
    return apiClient.get(`${route}/${id}/segmentos-eliminados/`)
  },

  getTopology (id) {
    return apiClient.get(`${route}/${id}/topologia/`)
  }
}
