import apiClient from './apiClient'

const baseRoute = '/tipo-odf/'

export default {
  get (params) {
    // Asegurar que los parámetros tengan los nombres correctos
    const apiParams = {
      page: params.page || 1,
      itemsPerPage: params.itemsPerPage || 10,
      search: params.search || '',
      sortBy: params.sortBy || ''
    }

    // Agregar estado solo si está definido (incluso si es 0)
    if (params.estado !== undefined && params.estado !== null && params.estado !== '') {
      apiParams.estado = params.estado
    }

    // Remover parámetros vacíos (excepto estado que puede ser 0)
    Object.keys(apiParams).forEach(key => {
      if (apiParams[key] === '' || apiParams[key] === null || apiParams[key] === undefined) {
        delete apiParams[key]
      }
    })

    return apiClient.get(baseRoute, { params: apiParams })
  },
  getById (id) {
    return apiClient.get(`${baseRoute}${id}/`)
  },
  enable (id) {
    return apiClient.post(`${baseRoute}${id}/enable/`)
  },
  disable (id) {
    return apiClient.post(`${baseRoute}${id}/disable/`)
  },
  create (data) {
    return apiClient.post(baseRoute, data)
  },
  update (id, data) {
    return apiClient.put(`${baseRoute}${id}/`, data)
  },
  delete (id) {
    return apiClient.delete(`${baseRoute}${id}/`)
  }
}
