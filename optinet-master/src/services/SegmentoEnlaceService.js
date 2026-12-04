import apiClient from './apiClient'

const route = 'segmento-enlace' // sin slash final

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
  conexionesPorOdfs (odfAId, odfBId) {
    return apiClient.get(`${route}/conexiones-por-odfs/`, {
      params: { odf_a_id: odfAId, odf_b_id: odfBId }
    })
  },

  infoCompletaConexion (id) {
    return apiClient.get(`${route}/${id}/info-completa/`)
  },

  validarPuertosOdfB (payload) {
    return apiClient.post('validar-puertos-odf-b/', payload)
  },
  puertosOdfADisponibles (params) {
    return apiClient.get(`${route}/puertos-odf-a-disponibles/`, { params })
  },

  validarPuertoOdfA (payload) {
    return apiClient.post(`${route}/validar-puerto-odf-a/`, payload)
  }
}
