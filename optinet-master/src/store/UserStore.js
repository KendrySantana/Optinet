import UserService from '../services/UserService'

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['username'],
    sortDesc: [false],
    totalItems: 0,
    totalPages: 0
  },
  currentUser: null,
  userStats: null,
  loading: false
})

const getters = {
  USERS: state => state.list,
  USERS_PAG: state => state.pagination,
  CURRENT_USER: state => state.currentUser,
  USER_STATS: state => state.userStats
}

const mutations = {
  SET_LOADING: (state, value) => {
    state.loading = value
  },

  SET_USERS: (state, users) => {
    state.list = Array.isArray(users) ? users : []
  },

  SET_USERS_PAG: (state, pagination) => {
    if (!state) {
      console.error('❌ State is null in SET_USERS_PAG')
      return
    }

    // Inicializar state.pagination si no existe
    if (!state.pagination) {
      console.warn('⚠️ state.pagination no existe, inicializando...')
      state.pagination = {
        page: 1,
        itemsPerPage: 10,
        sortBy: ['username'],
        sortDesc: [false],
        totalItems: 0,
        totalPages: 0
      }
    }

    // Fusionar con valores existentes
    state.pagination = {
      ...state.pagination,
      ...pagination
    }
  },

  SET_CURRENT_USER: (state, user) => {
    if (state) {
      state.currentUser = user
    } else {
      console.error('❌ State is null in SET_CURRENT_USER')
    }
  },

  SET_USER_STATS: (state, stats) => {
    if (state) {
      state.userStats = stats
    }
  },
  UPDATE_USER_IN_LIST: (state, updatedUser) => {
    if (!state || !state.list) {
      console.error('❌ State o state.list no definido en UPDATE_USER_IN_LIST')
      return
    }

    const index = state.list.findIndex(user => user.id === updatedUser.id)
    if (index !== -1) {
      state.list.splice(index, 1, updatedUser)
    } else {
      console.warn('⚠️ Usuario no encontrado en lista para actualizar:', updatedUser.id)
    }
  },
  ADD_USER_TO_LIST: (state, newUser) => {
    if (!state || !state.list) {
      console.error('❌ State o state.list no definido en ADD_USER_TO_LIST')
      state.list = [] // Inicializar si no existe
    }

    state.list.unshift(newUser)
  },
  REMOVE_USER_FROM_LIST: (state, userId) => {
    state.list = state.list.filter(user => user.id !== userId)
  }
}

const actions = {
  // Cargar lista de usuarios con filtros - CORREGIDO
  LOAD_USERS: async ({ commit, state }, filterParams = {}) => {
    commit('SET_LOADING', true) // ← AÑADE ESTA LÍNEA AL INICIO
    try {
      // VERIFICAR SI state.pagination EXISTE
      if (!state || !state.pagination) {
        console.warn('⚠️ state.pagination no definido, inicializando...')
        commit('SET_USERS_PAG', {
          page: 1,
          itemsPerPage: 10,
          sortBy: ['username'],
          sortDesc: [false],
          totalItems: 0,
          totalPages: 0
        })
      }

      // Usar valores de filterParams SI están definidos, de lo contrario usar los del store
      const currentPage = filterParams.page !== undefined ? filterParams.page : (state.pagination?.page || 1)
      const currentItemsPerPage = filterParams.per_page !== undefined ? filterParams.per_page : (state.pagination?.itemsPerPage || 10)

      // Verificar si hay parámetros de ordenamiento en filterParams
      let ordering = filterParams.ordering || undefined

      // Si no hay ordering en filterParams, usar el del store si existe
      if (!ordering && state.pagination?.sortBy && state.pagination.sortBy.length > 0) {
        const sortField = state.pagination.sortBy[0]
        const sortDesc = state.pagination.sortDesc ? state.pagination.sortDesc[0] : false
        ordering = sortDesc ? `-${sortField}` : sortField
      }

      const params = {
        ...filterParams,
        page: currentPage,
        itemsPerPage: currentItemsPerPage
      }

      // Solo añadir ordering si está definido
      if (ordering) {
        params.ordering = ordering
      }

      // Limpiar parámetros vacíos
      Object.keys(params).forEach(key => {
        if (params[key] === undefined || params[key] === null || params[key] === '') {
          delete params[key]
        }
      })

      const response = await UserService.get(params)

      let users = []
      let totalItems = 0

      // FORMATO 1: { _meta: { totalCount, page, perPage }, data: [...] }
      if (response.data && response.data.data !== undefined) {
        users = response.data.data || []
        const meta = response.data._meta || {}
        totalItems = meta.totalCount || users.length || 0

        // Actualizar paginación con valores del meta
        commit('SET_USERS_PAG', {
          totalItems: totalItems,
          totalPages: meta.pageCount || Math.ceil(totalItems / (meta.perPage || currentItemsPerPage)),
          page: meta.page || currentPage,
          itemsPerPage: meta.perPage || currentItemsPerPage,
          sortBy: state.pagination?.sortBy || ['username'],
          sortDesc: state.pagination?.sortDesc || [false]
        })
      } else if (response.data && response.data.items !== undefined) {
        // FORMATO 2: { items: [...], _meta: } - formato Original
        users = response.data.items || []
        const meta = response.data._meta || {}
        totalItems = meta.totalCount || users.length || 0

        commit('SET_USERS_PAG', {
          totalItems: totalItems,
          totalPages: meta.pageCount || Math.ceil(totalItems / (meta.perPage || currentItemsPerPage)),
          page: meta.page || currentPage,
          itemsPerPage: meta.perPage || currentItemsPerPage,
          sortBy: state.pagination?.sortBy || ['username'],
          sortDesc: state.pagination?.sortDesc || [false]
        })
      } else if (Array.isArray(response.data)) {
        // FORMATO 3: Array directo
        users = response.data || []
        totalItems = users.length || 0

        commit('SET_USERS_PAG', {
          totalItems: totalItems,
          totalPages: 1,
          page: 1,
          itemsPerPage: users.length || 10,
          sortBy: state.pagination?.sortBy || ['username'],
          sortDesc: state.pagination?.sortDesc || [false]
        })
      } else {
        // FORMATO 4: Respuesta inesperada
        console.warn('⚠️ Formato de respuesta inesperado para usuarios:', response.data)
        users = []
        totalItems = 0

        commit('SET_USERS_PAG', {
          totalItems: 0,
          totalPages: 0,
          page: 1,
          itemsPerPage: 10,
          sortBy: ['username'],
          sortDesc: [false]
        })
      }

      // Guardar usuarios en el estado
      commit('SET_USERS', users)

      return {
        success: true,
        total: totalItems,
        users: users
      }
    } catch (error) {
      console.error('❌ Error al cargar usuarios:', error)

      // Manejar error 401 - Autenticación fallida
      if (error.response?.status === 401) {
        console.error('🔐 Error 401: No autorizado. Token inválido o expirado.')
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        localStorage.removeItem('user')

        if (window.location.pathname !== '/login') {
          window.location.href = '/login'
        }

        return {
          success: false,
          error: 'Sesión expirada. Por favor, inicie sesión nuevamente.',
          code: 401
        }
      }

      return {
        success: false,
        error: error.response?.data?.error ||
              error.response?.data?.detail ||
              error.message || 'Error al cargar usuarios',
        code: error.response?.status
      }
    } finally {
      commit('SET_LOADING', false) // ← AÑADE ESTA LÍNEA AL FINAL
    }
  },

  // Obtener un usuario específico - CORREGIDO
  GET_USER: async ({ commit }, userId) => {
    try {
      const result = await UserService.getById(userId)

      return {
        success: true,
        user: result.data
      }
    } catch (error) {
      console.error('❌ Error al obtener usuario:', error)

      if (error.response?.status === 401) {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
      }

      return {
        success: false,
        error: error.response?.data?.error || 'Error al obtener usuario',
        code: error.response?.status
      }
    }
  },

  // Crear usuario (flujo especial)
  CREATE_USER: async ({ commit, dispatch }, userData) => {
    try {
      // EL PAYLOAD DEBE SER EXACTAMENTE lo que espera el backend
      const payload = {
        username: userData.username.trim(),
        organizacion_id: userData.organizacion_id,
        roles_ids: userData.roles_ids || []
      }

      const result = await UserService.create(payload)

      if (result.data.success) {
        // Recargar la lista de usuarios
        await dispatch('LOAD_USERS')

        if (window.app && window.app.$toast) {
          window.app.$toast.success(result.data.message || 'Usuario creado exitosamente')
        }

        return {
          success: true,
          user: result.data.user,
          message: result.data.message
        }
      } else {
        // El backend devolvió success: false
        console.error('❌ Backend reportó error:', result.data.error)
        throw new Error(result.data.error || 'Error creando usuario')
      }
    } catch (error) {
      console.error('❌ Error en UserStore.CREATE_USER:', error)

      let errorMessage = 'Error creando usuario'

      if (error.response?.data) {
        // Intentar extraer mensaje de error
        if (error.response.data.error) {
          errorMessage = error.response.data.error
        } else if (error.response.data.detail) {
          errorMessage = error.response.data.detail
        } else if (typeof error.response.data === 'string') {
          errorMessage = error.response.data
        } else if (error.response.data.organizacion_id) {
          errorMessage = `Error en organización: ${error.response.data.organizacion_id}`
        } else if (typeof error.response.data === 'object') {
          // Validación de Django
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
      } else if (error.message) {
        errorMessage = error.message
      }

      if (window.app && window.app.$toast) {
        window.app.$toast.error(errorMessage)
      }

      return {
        success: false,
        error: errorMessage
      }
    }
  },

  // Actualizar usuario
  UPDATE_USER: async ({ commit }, userData) => {
    try {
      // Preparar payload SOLO con los campos que queremos actualizar
      const payload = {}

      // Solo incluir organizacion_id si está presente y no es nulo
      if (userData.organizacion_id !== undefined && userData.organizacion_id !== null) {
        payload.organizacion_id = userData.organizacion_id
      }

      // Solo incluir roles_ids si está presente
      if (userData.roles_ids !== undefined && userData.roles_ids !== null) {
        // Convertir a array de enteros
        let rolesIds = userData.roles_ids
        if (Array.isArray(rolesIds)) {
          // Si son strings, convertirlos a números
          rolesIds = rolesIds.map(id => {
            if (typeof id === 'string') {
              const num = parseInt(id, 10)
              return isNaN(num) ? id : num
            }
            return id
          })
        }
        payload.roles_ids = rolesIds
      }

      // Solo incluir is_active si está presente
      if (userData.is_active !== undefined) {
        payload.is_active = userData.is_active
      }

      // Verificar que hay algo para actualizar
      if (Object.keys(payload).length === 0) {
        console.warn('⚠️ No hay campos para actualizar')
        return {
          success: false,
          error: 'No hay campos para actualizar'
        }
      }

      // Usar PATCH para actualización parcial
      const result = await UserService.patch(userData.id, payload)

      if (result.data) {
        commit('UPDATE_USER_IN_LIST', result.data)

        if (window.app && window.app.$toast) {
          window.app.$toast.success('Usuario actualizado exitosamente')
        }

        return {
          success: true,
          user: result.data
        }
      } else {
        throw new Error('Respuesta inválida del servidor')
      }
    } catch (error) {
      console.error('❌ Error actualizando usuario:', error)
      console.error('❌ Detalles del error:', error.response?.data)
      console.error('❌ Status code:', error.response?.status)

      let errorMessage = 'Error actualizando usuario'

      if (error.response?.data) {
        if (typeof error.response.data === 'string') {
          errorMessage = error.response.data
        } else if (error.response.data.error) {
          errorMessage = error.response.data.error
        } else if (error.response.data.detail) {
          errorMessage = error.response.data.detail
        } else if (typeof error.response.data === 'object') {
          // Para errores de validación de Django REST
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
      } else if (error.message) {
        errorMessage = error.message
      }

      if (window.app && window.app.$toast) {
        window.app.$toast.error(errorMessage)
      }

      return {
        success: false,
        error: errorMessage
      }
    }
  },

  // Habilitar usuario
  ENABLE_USER: async ({ commit }, userId) => {
    try {
      const result = await UserService.enable(userId)

      // El backend puede devolver { success: true, user: {...} } o directamente el usuario
      const updatedUser = result.data.user || result.data
      commit('UPDATE_USER_IN_LIST', updatedUser)

      if (window.app && window.app.$toast) {
        window.app.$toast.success(result.data.message || 'Usuario habilitado exitosamente')
      }

      return { success: true }
    } catch (error) {
      console.error('❌ Error habilitando usuario:', error)

      if (window.app && window.app.$toast) {
        window.app.$toast.error(error.response?.data?.error || 'Error al habilitar usuario')
      }

      return { success: false }
    }
  },

  // Deshabilitar usuario - CORREGIDO
  DISABLE_USER: async ({ commit }, userId) => {
    try {
      const result = await UserService.disable(userId)

      const updatedUser = result.data.user || result.data
      commit('UPDATE_USER_IN_LIST', updatedUser)

      if (window.app && window.app.$toast) {
        window.app.$toast.success(result.data.message || 'Usuario deshabilitado exitosamente')
      }

      return { success: true }
    } catch (error) {
      console.error('❌ Error deshabilitando usuario:', error)

      if (window.app && window.app.$toast) {
        window.app.$toast.error(error.response?.data?.error || 'Error al deshabilitar usuario')
      }

      return { success: false }
    }
  },

  // Resetear contraseña (solo admin) - CORREGIDO
  RESET_USER_PASSWORD: async ({ commit }, { userId, newPassword }) => {
    try {
      await UserService.resetPassword(userId, newPassword)

      if (window.app && window.app.$toast) {
        window.app.$toast.success('Contraseña actualizada exitosamente')
      }

      return { success: true }
    } catch (error) {
      console.error('❌ Error reseteando contraseña:', error)

      if (window.app && window.app.$toast) {
        window.app.$toast.error(error.response?.data?.error || 'Error al resetear contraseña')
      }

      return { success: false }
    }
  },

  // Obtener estadísticas - CORREGIDO
  GET_USER_STATS: async ({ commit }) => {
    try {
      const response = await UserService.getStats()

      // EL BACKEND DEVUELVE: { success: true, data: { total, enabled, disabled } }
      if (response.data && response.data.success === true) {
        commit('SET_USER_STATS', response.data.data)

        return {
          success: true,
          stats: response.data.data
        }
      } else if (response.data && response.data.total !== undefined) { // FORMATO ALTERNATIVO: { total: X, enabled: Y, disabled: Z }
        commit('SET_USER_STATS', response.data)

        return {
          success: true,
          stats: response.data
        }
      } else {
        console.warn('⚠️ Respuesta inesperada:', response.data)
        return {
          success: false,
          error: 'Formato de respuesta incorrecto'
        }
      }
    } catch (error) {
      console.error('❌ Error en GET_USER_STATS:', error)

      // Manejar error 401
      if (error.response?.status === 401) {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
      }

      return {
        success: false,
        error: error.response?.data?.error || error.message || 'Error desconocido'
      }
    }
  },

  // Obtener usuario actual - CORREGIDO
  GET_CURRENT_USER: async ({ commit, state }) => {
    try {
      const result = await UserService.getInfo()

      if (result.data && result.data.success && result.data.user) {
        commit('SET_CURRENT_USER', result.data.user)
        return { success: true, user: result.data.user }
      } else if (result.data && result.data.id) {
        commit('SET_CURRENT_USER', result.data)
        return { success: true, user: result.data }
      } else {
        console.warn('⚠️ Formato de usuario actual inesperado:', result.data)
        return { success: false, error: 'Formato de respuesta inesperado' }
      }
    } catch (error) {
      console.error('❌ Error obteniendo usuario actual:', error)
      console.error('❌ Detalles del error:', error.response?.data || error.message)
      return { success: false, error: error.message }
    }
  }
}

export default {
  namespaced: true,
  state,
  getters,
  mutations,
  actions
}
