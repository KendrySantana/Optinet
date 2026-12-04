import apiClient from './apiClient'

const route = 'puerto-fo' // sin slash final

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
  delete (id) {
    return apiClient.delete(`${route}/${id}/`)
  },
  getByActivo (activoId, params = {}) {
    return apiClient.get(`${route}/by-activo/${activoId}/`, { params })
  }
}
