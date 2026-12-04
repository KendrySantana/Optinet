import apiClient from './apiClient'

const route = 'activo'

export default {
  get (params) {
    const backendParams = { ...params }
    if (backendParams.itemsPerPage !== undefined) {
      backendParams.perPage = backendParams.itemsPerPage
      delete backendParams.itemsPerPage
    }

    return apiClient.get(`${route}/`, { params: backendParams })
  },

  getById (id) {
    return apiClient.get(`${route}/${id}/`)
  },

  // Método para obtener puertos FO de un activo
  getPuertos (activoId) {
    return apiClient.get(`puerto-fo/`, { params: { activo: activoId } })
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
  }
}
