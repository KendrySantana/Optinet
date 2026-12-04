import AuthService from '../services/AuthService'

const state = () => ({
  token: null,
  refreshToken: null,
  user: null,
  isAuthenticated: false,
  ldapVerification: null,
  loading: false,
  error: null
})

const getters = {
  IS_AUTHENTICATED: state => state.isAuthenticated,
  USER: state => state.user,
  USER_ROLES: state => state.user?.roles || [],
  USER_ORGANIZATIONS: state => state.user?.organizaciones || [],
  TOKEN: state => state.token,
  REFRESH_TOKEN: state => state.refreshToken,
  LOADING: state => state.loading,
  ERROR: state => state.error,
  LDAP_VERIFICATION: state => state.ldapVerification,
  IS_ADMIN: state => {
    const user = state.user
    return (user?.roles?.includes('administrador') || user?.roles?.includes('admin')) ||
           user?.is_superuser === true
  },

  // HAS_ROLE actualizado para aceptar array o string
  HAS_ROLE: (state) => (roleOrArray) => {
    if (!state.user || !state.user.roles) return false

    // Si es array, verificar si tiene ALGUNO de los roles
    if (Array.isArray(roleOrArray)) {
      return roleOrArray.some(role => state.user.roles.includes(role))
    }

    // Si es string, verificar ese rol específico
    return state.user.roles.includes(roleOrArray)
  },

  CURRENT_USER_ROLES: (state) => {
    return state.user?.roles_map || {}
  },

  HAS_PERMISSION: (state) => (permission) => {
    if (!state.user || !state.user.permissions) return false
    return state.user.permissions.includes(permission)
  }
}

const mutations = {
  SET_TOKEN: (state, token) => {
    state.token = token
    localStorage.setItem('access_token', token)
  },

  SET_REFRESH_TOKEN: (state, refreshToken) => {
    state.refreshToken = refreshToken
    localStorage.setItem('refresh_token', refreshToken)
  },

  SET_USER: (state, user) => {
    state.user = user
    localStorage.setItem('user', JSON.stringify(user))
  },

  SET_AUTHENTICATED: (state, value) => {
    state.isAuthenticated = value
  },

  SET_LOADING: (state, value) => {
    state.loading = value
  },

  SET_ERROR: (state, error) => {
    state.error = error
  },

  SET_LDAP_VERIFICATION: (state, data) => {
    state.ldapVerification = data
  },

  RESTORE_FROM_STORAGE: (state) => {
    const token = localStorage.getItem('access_token')
    const refreshToken = localStorage.getItem('refresh_token')
    const userStr = localStorage.getItem('user')

    if (token && userStr) {
      try {
        state.token = token
        state.refreshToken = refreshToken
        state.user = JSON.parse(userStr)
        state.isAuthenticated = true
      } catch (error) {
        console.error('Error parseando usuario:', error)
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        localStorage.removeItem('user')
      }
    }
  },

  CLEAR_AUTH: (state) => {
    state.token = null
    state.refreshToken = null
    state.user = null
    state.isAuthenticated = false
    state.ldapVerification = null
    state.error = null

    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user')
  }
}

const actions = {
  INITIALIZE_AUTH ({ commit }) {
    commit('RESTORE_FROM_STORAGE')
    return Promise.resolve()
  },

  // Login con JWT + LDAP
  LOGIN: async ({ commit }, credentials) => {
    commit('SET_LOADING', true)
    commit('SET_ERROR', null)

    try {
      const response = await AuthService.login(credentials)

      if (response.data.success) {
        commit('SET_TOKEN', response.data.access)
        commit('SET_REFRESH_TOKEN', response.data.refresh)
        commit('SET_USER', response.data.user)
        commit('SET_AUTHENTICATED', true)

        if (window.app && window.app.$toast) {
          window.app.$toast.success('Inicio de sesión exitoso')
        }

        return Promise.resolve({
          success: true,
          user: response.data.user
        })
      } else {
        const errorMsg = response.data.error || 'Error de autenticación'
        commit('SET_ERROR', errorMsg)

        if (window.app && window.app.$toast) {
          window.app.$toast.error(errorMsg)
        }

        return Promise.resolve({
          success: false,
          error: errorMsg
        })
      }
    } catch (error) {
      console.error('Login error in store:', error)

      const errorMsg = error.message || 'Error en el inicio de sesión'
      commit('SET_ERROR', errorMsg)

      if (window.app && window.app.$toast) {
        window.app.$toast.error(errorMsg)
      }

      return Promise.resolve({
        success: false,
        error: errorMsg
      })
    } finally {
      commit('SET_LOADING', false)
    }
  },

  // Verificar usuario en LDAP
  VERIFY_LDAP: async ({ commit }, username) => {
    commit('SET_LOADING', true)

    try {
      const response = await AuthService.verifyLDAP(username)

      commit('SET_LDAP_VERIFICATION', response.data)

      return {
        success: response.data.success,
        exists_in_ldap: response.data.exists_in_ldap,
        data_available: response.data.data_available,
        message: response.data.message
      }
    } catch (error) {
      console.error('Error verificando LDAP:', error)

      const fallbackData = {
        success: true,
        exists_in_ldap: false,
        data_available: null,
        message: 'No se pudo conectar al servidor LDAP'
      }

      commit('SET_LDAP_VERIFICATION', fallbackData)

      return fallbackData
    } finally {
      commit('SET_LOADING', false)
    }
  },

  // Crear usuario (admin)
  CREATE_USER: async ({ commit, dispatch }, userData) => {
    commit('SET_LOADING', true)

    try {
      // 1. Llamar a AuthService.createUser
      const response = await AuthService.createUser(userData)

      // 2. Verificar la respuesta
      if (response.data && response.data.success) {
        // Mostrar toast
        if (window.app && window.app.$toast) {
          window.app.$toast.success(response.data.message || 'Usuario creado exitosamente')
        }

        // 3. Intentar recargar la lista de usuarios
        try {
          await dispatch('user/LOAD_USERS', null, { root: true })
        } catch (dispatchError) {
          console.warn('⚠️ No se pudo recargar la lista de usuarios:', dispatchError)
          // No es crítico, continuamos
        }

        // 4. Retornar éxito
        return {
          success: true,
          user: response.data.user,
          message: response.data.message
        }
      } else {
        // El backend devolvió success: false
        console.error('❌ Backend reportó success: false')
        const errorMsg = response.data?.error || 'Error creando usuario'
        throw new Error(errorMsg)
      }
    } catch (error) {
      console.error('❌ Error en CREATE_USER (global):', error)
      console.error('❌ Error name:', error.name)
      console.error('❌ Error message:', error.message)

      // Verificar si es error de red o del backend
      let errorMessage = 'Error creando usuario'

      if (error.response) {
        // Error del servidor con respuesta
        console.error('❌ Error response data:', error.response.data)
        console.error('❌ Error response status:', error.response.status)

        if (error.response.data) {
          if (typeof error.response.data === 'string') {
            errorMessage = error.response.data
          } else if (error.response.data.error) {
            errorMessage = error.response.data.error
          } else if (error.response.data.detail) {
            errorMessage = error.response.data.detail
          } else if (typeof error.response.data === 'object') {
            // Para errores de validación de Django
            const errors = []
            for (const [key, value] of Object.entries(error.response.data)) {
              if (Array.isArray(value)) {
                errors.push(`${key}: ${value.join(', ')}`)
              } else {
                errors.push(`${key}: ${value}`)
              }
            }
            errorMessage = errors.join('; ')
          }
        }
      } else if (error.request) {
        // Error de red (sin respuesta)
        console.error('❌ Error de red - no hubo respuesta:', error.request)
        errorMessage = 'Error de conexión con el servidor'
      } else {
        // Error en la configuración de la petición
        console.error('❌ Error en la petición:', error.message)
        errorMessage = error.message
      }

      console.error('❌ Mensaje de error final:', errorMessage)

      if (window.app && window.app.$toast) {
        window.app.$toast.error(errorMessage)
      }

      return {
        success: false,
        error: errorMessage
      }
    } finally {
      commit('SET_LOADING', false)
    }
  },

  // Obtener información del usuario actual
  GET_USER_INFO: async ({ commit }) => {
    try {
      const response = await AuthService.getUserInfo()

      let userData = response.data

      if (response.data.success && response.data.user) {
        userData = response.data.user
      } else if (response.data.id) {
        userData = response.data
      }

      commit('SET_USER', userData)
      localStorage.setItem('user', JSON.stringify(userData))

      return {
        success: true,
        user: userData
      }
    } catch (error) {
      console.error('Error obteniendo info del usuario:', error)

      if (error.response?.status === 401) {
        commit('CLEAR_AUTH')
      }

      return { success: false }
    }
  },

  // Logout
  LOGOUT: async ({ commit }) => {
    try {
      AuthService.logout()
      commit('CLEAR_AUTH')

      if (window.app && window.app.$toast) {
        window.app.$toast.info('Sesión cerrada exitosamente')
      }

      return { success: true }
    } catch (error) {
      console.error('Error en logout:', error)
      return { success: false }
    }
  },

  // Refresh token
  REFRESH_TOKEN: async ({ commit, state }) => {
    try {
      const refreshToken = state.refreshToken || localStorage.getItem('refresh_token')

      if (!refreshToken) {
        throw new Error('No hay token de refresh')
      }

      const response = await AuthService.refreshToken(refreshToken)

      commit('SET_TOKEN', response.data.access)
      if (response.data.refresh) {
        commit('SET_REFRESH_TOKEN', response.data.refresh)
      }

      return { success: true, token: response.data.access }
    } catch (error) {
      console.error('Error refrescando token:', error)

      commit('CLEAR_AUTH')

      return { success: false }
    }
  },

  // Verificar autenticación (usado en router guards)
  CHECK_AUTH: ({ commit, state }) => {
    const token = localStorage.getItem('access_token')
    const userStr = localStorage.getItem('user')

    if (token && userStr) {
      try {
        const user = JSON.parse(userStr)
        commit('SET_TOKEN', token)
        commit('SET_USER', user)
        commit('SET_AUTHENTICATED', true)
        return true
      } catch {
        return false
      }
    }

    return false
  }
}

export default {
  state,
  getters,
  mutations,
  actions
}
