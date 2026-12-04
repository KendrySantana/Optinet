// AuthService.js - CON DEBUG MEJORADO
import apiClient from './apiClient'

class AuthService {
  async login (credentials) {
    try {
      const response = await apiClient.post('/auth/login/', {
        username: credentials.username,
        password: credentials.password
      })

      // Guardar tokens y datos
      if (response.data.success) {
        this.saveAuthData(response.data)
      } else {
      }

      return response
    } catch (error) {
      console.error('💥 Error en AuthService.login!')
      console.error('💥 Error completo:', error)
      console.error('💥 Error message:', error.message)
      console.error('💥 Error response:', error.response)
      console.error('💥 Error status:', error.response?.status)
      console.error('💥 Error data:', error.response?.data)

      if (!error.response) {
        console.error('💥 NO HAY RESPUESTA DEL SERVIDOR - Posible CORS o red')
      }

      throw new Error(error.response?.data?.error || 'Error de autenticación')
    }
  }

  async verifyLDAP (username) {
    try {
      return await apiClient.post('/verificar-ldap/', { username })
    } catch (error) {
      // Si hay error de conexión, devolver datos por defecto
      if (!error.response) {
        return {
          data: {
            success: false,
            exists_in_ldap: false,
            message: 'No se pudo conectar al servidor LDAP'
          }
        }
      }
      throw error
    }
  }

  async createUser (userData) {
    try {
      const response = await apiClient.post('/crear-usuario/', userData)
      return response
    } catch (error) {
      console.error('❌ AuthService.createUser - Error!')
      console.error('💥 Error completo:', error)
      console.error('💥 Error message:', error.message)
      console.error('💥 Error response:', error.response)
      console.error('💥 Error status:', error.response?.status)
      console.error('💥 Error data:', error.response?.data)
      throw error
    }
  }

  async getUserInfo () {
    return apiClient.get('/me/')
  }

  async refreshToken (refreshToken) {
    return apiClient.post('/auth/refresh/', {
      refresh: refreshToken
    })
  }

  saveAuthData (authData) {
    if (authData.access) {
      localStorage.setItem('access_token', authData.access)
    }
    if (authData.refresh) {
      localStorage.setItem('refresh_token', authData.refresh)
    }
    if (authData.user) {
      localStorage.setItem('user', JSON.stringify(authData.user))
    }
  }

  logout () {
    // Lista completa de items a eliminar
    const itemsToRemove = [
      'access_token',
      'refresh_token',
      'user',
      'token',
      'user.avatar',
      'user.rol_id',
      'last_login_time',
      'auth_expiry'
    ]
    itemsToRemove.forEach(item => {
      localStorage.removeItem(item)
      sessionStorage.removeItem(item)
    })
  }

  getCurrentUser () {
    const userStr = localStorage.getItem('user')
    try {
      return userStr ? JSON.parse(userStr) : null
    } catch {
      return null
    }
  }

  isAuthenticated () {
    const token = localStorage.getItem('access_token')
    const user = this.getCurrentUser()

    return !!token && !!user && user.is_active !== false
  }

  getAuthHeaders () {
    const token = localStorage.getItem('access_token')
    return token ? { Authorization: `Bearer ${token}` } : {}
  }

  hasRole (roles) {
    const user = this.getCurrentUser()
    if (!user || !user.roles) return false

    const roleArray = Array.isArray(roles) ? roles : [roles]
    return roleArray.some(role => user.roles.includes(role))
  }
}

export default new AuthService()
