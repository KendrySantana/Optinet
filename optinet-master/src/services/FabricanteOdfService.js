import apiClient from './apiClient'

const baseRoute = '/fabricante-odf/'

export default {
  get (params) {
    return apiClient.get(baseRoute, {
      params: {
        page: params.page,
        itemsPerPage: params.itemsPerPage,
        sortBy: params.sortBy,
        search: params.search,
        estado: params.estado
      }
    })
  },
  getById (id) {
    return apiClient.get(`${baseRoute}${id}/`)
  },
  create (data) {
    return apiClient.post(baseRoute, data)
  },
  update (id, data) {
    return apiClient.put(`${baseRoute}${id}/`, data)
  },
  delete (id) {
    return apiClient.delete(`${baseRoute}${id}/`)
  },
  disable (id) {
    return apiClient.post(`${baseRoute}${id}/disable/`)
  },
  enable (id) {
    return apiClient.post(`${baseRoute}${id}/enable/`)
  }
}
