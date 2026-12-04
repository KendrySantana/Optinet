// services/OrganizacionService.js
import apiClient from './apiClient'

export default {
  // Obtener lista de organizaciones con filtros
  get (params = {}) {
    return apiClient.get('organizaciones/', { params })
  },
  // Obtener todas las organizaciones (sin paginar)
  getAllNoPagination () {
    return apiClient.get('organizaciones/', { params: { no_pagination: 'true' } })
  },

  // Obtener todas las organizaciones para selects
  getAllForSelect () {
    return apiClient.get('organizaciones/all/') // Nueva ruta que crearemos
  },

  // Obtener todas las organizaciones
  getAll () {
    return apiClient.get('organizaciones/')
  },

  // Obtener una organización específica
  getById (id) {
    return apiClient.get(`organizaciones/${id}/`)
  },

  // Crear organización
  create (payload) {
    return apiClient.post('organizaciones/', payload)
  },

  // Actualizar organización
  update (id, payload) {
    return apiClient.put(`organizaciones/${id}/`, payload)
  },

  // Eliminar organización
  delete (id) {
    return apiClient.delete(`organizaciones/${id}/`)
  }
}
