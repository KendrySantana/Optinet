import axios from 'axios'
import store from '../store'
import router from '../router'

const getBaseURL = () => {
  if (process.env.NODE_ENV === 'development') {
    // En desarrollo, Vue dev server + proxy
    return process.env.VUE_APP_API_BASE_URL || 'http://localhost:8000/api'
  }

  // ruta relativa en producción
  return '/api'
}

// Función para limpiar tokens expirados al inicio
const cleanupExpiredTokens = () => {
  const token = localStorage.getItem('access_token')
  const userStr = localStorage.getItem('user')

  // Si no hay token o usuario, limpiar todo
  if (!token || !userStr) {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user')
    return
  }

  try {
    // Verificar si el token parece un JWT (contiene puntos)
    if (!token.includes('.') || token.split('.').length !== 3) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('user')
      return
    }

    // Intentar decodificar el token JWT para verificar expiración
    const tokenParts = token.split('.')
    if (tokenParts.length === 3) {
      try {
        const payload = JSON.parse(atob(tokenParts[1]))
        const expirationTime = payload.exp * 1000 // Convertir a milisegundos
        const currentTime = Date.now()

        if (currentTime > expirationTime) {
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
          localStorage.removeItem('user')

          if (store && store.dispatch) {
            store.dispatch('LOGOUT')
          }
        } else {
        }
      } catch (decodeError) {
        console.error('❌ Error decodificando JWT:', decodeError)
        // Si no podemos decodificar, asumir que es inválido
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        localStorage.removeItem('user')
      }
    }
  } catch (error) {
    console.error('Error verificando tokens:', error)
  }
}

// Ejecutar limpieza inmediatamente
cleanupExpiredTokens()

const apiClient = axios.create({
  baseURL: getBaseURL(),
  withCredentials: true,
  headers: {
    'Accept': 'application/json',
    'Content-Type': 'application/json'
  },
  timeout: 30000
})

let isRefreshing = false
let failedQueue = []

const processQueue = (error, token = null) => {
  failedQueue.forEach(prom => {
    if (error) {
      prom.reject(error)
    } else {
      prom.resolve(token)
    }
  })
  failedQueue = []
}

// ========== INTERCEPTOR DE REQUEST ==========
apiClient.interceptors.request.use(config => {
  // Obtener token de MÚLTIPLES fuentes
  let token = null

  // 1. Del store Vuex
  if (store && store.getters) {
    token = store.getters.TOKEN
  }

  // 2. Del localStorage
  if (!token) {
    token = localStorage.getItem('access_token')
  }

  // 3. Del sessionStorage
  if (!token) {
    token = sessionStorage.getItem('access_token')
  }

  // ✅ IMPORTANTE: NO añadir token a rutas de autenticación
  const isAuthRoute = config.url.includes('/auth/login') ||
                      config.url.includes('/auth/refresh') ||
                      config.url.includes('/auth/logout')

  if (token && !isAuthRoute) {
    config.headers.Authorization = `Bearer ${token}`
  } else if (isAuthRoute) {
    // Para rutas de auth, quitar token si existe
    delete config.headers.Authorization
  } else if (token) {
    config.headers.Authorization = `Bearer ${token}`
  } else {
  }

  return config
}, error => {
  console.error('💥 Error en request interceptor:', error)
  return Promise.reject(error)
})

// ========== INTERCEPTOR DE RESPONSE ==========
apiClient.interceptors.response.use(
  response => {
    // Guardar timestamp del token si es una respuesta de login exitoso
    if (response.config.url.includes('/auth/login') && response.data && response.data.access) {
      try {
        const token = response.data.access
        const tokenParts = token.split('.')
        if (tokenParts.length === 3) {
          localStorage.setItem('token_timestamp', Date.now())
        }
      } catch (error) {
        console.error('Error guardando token timestamp:', error)
      }
    }

    return response
  },
  async error => {
    console.error('💥 Error en response interceptor!')
    console.error('💥 URL:', error.config?.url)
    console.error('💥 Method:', error.config?.method)
    console.error('💥 Status:', error.response?.status)
    console.error('💥 Data:', error.response?.data)
    console.error('💥 Headers:', error.response?.headers)

    const originalRequest = error.config

    // ========== MANEJO DE HTML (posible error de servidor) ==========
    // Solo cerrar sesión si es 401/403 explícito, NO para 500 con HTML
    if (error.response?.headers?.['content-type']?.includes('text/html')) {
      const status = error.response?.status
      // Solo cerrar sesión si es 401 o 403, NO para 500 (error de servidor)
      if (status === 401 || status === 403) {
        console.error('❌ EL BACKEND DEVOLVIÓ HTML con 401/403 - PROBLEMA DE AUTENTICACIÓN')

        if (store && store.dispatch) {
          store.dispatch('LOGOUT')
        }
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        localStorage.removeItem('user')

        if (router && router.currentRoute.name !== 'Login') {
          router.push({ name: 'Login' })
        }

        return Promise.reject(new Error('Sesión expirada. Por favor, inicie sesión nuevamente.'))
      } else {
        // Para 500 u otros con HTML, es error de servidor, no de autenticación
        console.error('❌ EL BACKEND DEVOLVIÓ HTML con error de servidor (no es auth)')
        return Promise.reject(new Error('Error interno del servidor. Por favor, intente más tarde.'))
      }
    }

    // ========== MANEJO DE ERRORES 401 (No autorizado) ==========
    if (error.response?.status === 401 &&
        !originalRequest.url.includes('/auth/login') &&
        !originalRequest._retry) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject })
        }).then(token => {
          originalRequest.headers.Authorization = `Bearer ${token}`
          return apiClient(originalRequest)
        }).catch(err => {
          return Promise.reject(err)
        })
      }

      originalRequest._retry = true
      isRefreshing = true

      try {
        const refreshToken = localStorage.getItem('refresh_token') ||
                            (store && store.getters ? store.getters.REFRESH_TOKEN : null)

        if (!refreshToken) {
          throw new Error('No hay token de refresh disponible')
        }

        const refreshURL = getBaseURL() + '/auth/refresh/'
        const refreshResponse = await axios.post(refreshURL, {
          refresh: refreshToken
        }, {
          headers: {
            'Content-Type': 'application/json'
          }
        })

        const newAccessToken = refreshResponse.data.access

        if (store && store.commit) {
          store.commit('SET_TOKEN', newAccessToken)
        }
        localStorage.setItem('access_token', newAccessToken)

        if (refreshResponse.data.refresh) {
          localStorage.setItem('refresh_token', refreshResponse.data.refresh)
          if (store && store.commit) {
            store.commit('SET_REFRESH_TOKEN', refreshResponse.data.refresh)
          }
        }

        originalRequest.headers.Authorization = `Bearer ${newAccessToken}`

        processQueue(null, newAccessToken)

        return apiClient(originalRequest)
      } catch (refreshError) {
        console.error('❌ Token refresh failed:', refreshError)

        // Cerrar sesión al fallar el refresh (401 o cualquier error)
        if (store && store.dispatch) {
          store.dispatch('LOGOUT')
        }
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        localStorage.removeItem('user')

        processQueue(refreshError, null)

        if (router && router.currentRoute.name !== 'Login') {
          router.push({ name: 'Login' })
        }

        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }

    // ========== MANEJO DE ERROR 403 (Prohibido) ==========
    if (error.response?.status === 403) {
      console.error('❌ Error 403 - Acceso prohibido. Cerrando sesión.')

      if (store && store.dispatch) {
        store.dispatch('LOGOUT')
      }
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('user')

      if (router && router.currentRoute.name !== 'Login') {
        router.push({ name: 'Login' })
      }

      return Promise.reject(new Error('Acceso no autorizado. Por favor, inicie sesión nuevamente.'))
    }

    // ========== MANEJO DE ERROR 404 ==========
    if (error.response?.status === 404) {
      console.error('❌ Recurso no encontrado (404):', error.config.url)
      return Promise.reject(error)
    }

    // ========== MANEJO DE ERROR 400 (Bad Request - Validación) ==========
    if (error.response?.status === 400) {
      console.error('❌ Error de validación (400):', error.response?.data)
      // NO cerrar sesión en errores 400 - son errores de negocio/validación
      return Promise.reject(error)
    }

    // ========== MANEJO DE ERROR 500 ==========
    if (error.response?.status === 500) {
      console.error('❌ Error interno del servidor (500)')
      // NO cerrar sesión en 500 - es error de servidor, no de autenticación
      return Promise.reject(new Error('Error interno del servidor. Por favor, intente más tarde.'))
    }

    // Para cualquier otro código de error NO se cierra sesión
    return Promise.reject(error)
  }
)

export default apiClient
