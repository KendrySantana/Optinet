import apiClient from './apiClient'

const route = 'gis'

export default {
  meta () {
    return apiClient.get(`${route}/meta/`)
  },

  basemap () {
    return apiClient.get(`${route}/basemap/`)
  },

  resumen () {
    return apiClient.get(`${route}/resumen/`)
  },

  cuartos (params = {}) {
    return apiClient.get(`${route}/cuartos/`, { params })
  },

  cuartoDetalle (id) {
    return apiClient.get(`${route}/cuartos/${id}/`)
  },

  moverCuarto (id, latitud, longitud) {
    return apiClient.patch(`${route}/cuartos/${id}/ubicacion/`, { latitud, longitud })
  },

  conexiones () {
    return apiClient.get(`${route}/conexiones/`)
  },

  enlaces () {
    return apiClient.get(`${route}/enlaces/`)
  },

  enlaceRuta (id) {
    return apiClient.get(`${route}/enlaces/${id}/ruta/`)
  }
}
