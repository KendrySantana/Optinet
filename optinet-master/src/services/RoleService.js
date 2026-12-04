// services/RoleService.js
import apiClient from './apiClient'

export default {
  // Obtener lista de roles
  get (params = {}) {
    return apiClient.get('roles/', { params })
  },

  // Obtener todos los roles
  getAll () {
    return apiClient.get('roles/')
  },

  // Obtener un rol específico
  getById (id) {
    return apiClient.get(`roles/${id}/`)
  },

  // Crear rol
  create (payload) {
    return apiClient.post('roles/', payload)
  },

  // Actualizar rol
  update (id, payload) {
    return apiClient.put(`roles/${id}/`, payload)
  },

  // Eliminar rol
  delete (id) {
    return apiClient.delete(`roles/${id}/`)
  }
}
