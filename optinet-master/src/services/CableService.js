import apiClient from './apiClient'

const route = 'cable'

export default {
  get (params = {}) {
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

  delete (id) {
    return apiClient.delete(`${route}/${id}/`)
  },

  create (payload) {
    return apiClient.post(`${route}/`, payload)
  },

  update (id, payload) {
    return apiClient.put(`${route}/${id}/`, payload)
  },

  getDisponibles (params) {
    return apiClient.get(`${route}/disponibles/`, { params })
  }
}
