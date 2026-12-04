import apiClient from './apiClient'

const route = 'conexion-cable-odf'

export default {
  get (params = {}) {
    // Asegurar que los parámetros estén presentes
    const queryParams = {
      page: params.page || 1,
      itemsPerPage: params.itemsPerPage || 10,
      search: params.search || '',
      sortBy: params.sortBy || ''
    }

    // Limpiar parámetros vacíos
    Object.keys(queryParams).forEach(key => {
      if (queryParams[key] === '' || queryParams[key] === null || queryParams[key] === undefined) {
        delete queryParams[key]
      }
    })

    return apiClient.get(`${route}/`, { params: queryParams })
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

  create (data) {
    return apiClient.post(`${route}/`, data)
  },

  update (id, data) {
    return apiClient.put(`${route}/${id}/`, data)
  },

  async checkPuertoOcupado (data) {
    return apiClient.post(`${route}/check-puerto-ocupado/`, data)
  },

  // MÉTODOS PARA CÁLCULO AUTOMÁTICO
  getPorOdfs (odfAId, odfBId) {
    return apiClient.get(`${route}/por-odfs/`, {
      params: {
        odf_a_id: odfAId,
        odf_b_id: odfBId
      }
    })
  },

  getInfoCompleta (id) {
    return apiClient.get(`${route}/${id}/info-completa/`)
  },

  porOdfA (odfAId) {
    return apiClient.get(`${route}/por-odf-a/`, {
      params: { odf_a_id: odfAId }
    })
  }
}
