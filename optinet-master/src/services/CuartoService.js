import apiClient from './apiClient'

const route = 'cuarto'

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
    return apiClient.post(`${route}/`, payload)
  },

  update (id, payload, params = {}) {
    return apiClient.put(`${route}/${id}/`, payload)
  },

  delete (id) {
    return apiClient.delete(`${route}/${id}/`)
  },

  getInfo () {
    return apiClient.get(`${route}/info/`)
  }
}
