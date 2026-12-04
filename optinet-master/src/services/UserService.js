// UserService.js - CORREGIDO según rutas reales del backend
import apiClient from './apiClient'

export default {
  // GET /user/ - Lista de usuarios con filtros
  get (params = {}) {
    return apiClient.get('user/', { params })
  },

  // GET /user/{id}/ - Detalles de usuario (ViewSet detail)
  getById (id) {
    return apiClient.get(`user/${id}/`)
  },

  // POST /user/{id}/enable/ - Acción de habilitar (ViewSet action)
  enable (id) {
    return apiClient.post(`user/${id}/enable/`)
  },

  // POST /user/{id}/disable/ - Acción de deshabilitar
  disable (id) {
    return apiClient.post(`user/${id}/disable/`)
  },

  // POST /user/{id}/reset-password/ - Acción de reset password
  resetPassword (id, newPassword) {
    return apiClient.post(`user/${id}/reset-password/`, {
      new_password: newPassword
    })
  },

  // POST /crear-usuario/ - Creación especial de usuarios
  create (payload) {
    return apiClient.post('crear-usuario/', payload)
  },

  // PUT /user/{id}/ - Actualizar usuario
  update (id, payload) {
    return apiClient.put(`user/${id}/`, payload)
  },

  // PATCH /user/{id}/ - Actualización parcial
  patch (id, payload) {
    return apiClient.patch(`user/${id}/`, payload)
  },

  // DELETE /user/{id}/ - Eliminación física
  delete (id) {
    return apiClient.delete(`user/${id}/`)
  },

  // GET /user/stats/ - Estadísticas
  getStats () {
    return apiClient.get('user/stats/')
  },

  // GET /user/roles/ - Roles del usuario autenticado
  getRoles () {
    return apiClient.get('user/roles/')
  },

  // GET /me/ o /user/info/ - Info del usuario autenticado
  getInfo () {
    return apiClient.get('me/') // Ambas funcionan
  }
}
