import { normalizeSort } from '../utils'
import ConexionCableOdfService from '../services/ConexionCableOdfService'
import CableService from '../services/CableService'
import OdfService from '../services/OdfService'

/**
 * Normaliza la respuesta del backend y devuelve siempre un array.
 * Soporta: array directo, { results: [...] }, { data: [...] }, { items: [...] }.
 */
function normalizeArray (payload) {
  if (!payload) return []
  if (Array.isArray(payload)) return payload
  if (payload.results && Array.isArray(payload.results)) return payload.results
  if (payload.data && Array.isArray(payload.data)) return payload.data
  if (payload.items && Array.isArray(payload.items)) return payload.items
  return []
}

const state = () => ({
  list: [],
  pagination: {
    page: 1,
    itemsPerPage: 10,
    sortBy: ['id'],
    sortDesc: [false]
  },
  totalItems: 0,
  search: '',
  CURRENT_CONEXIONCABLEODF: null,
  cablesDisponibles: [],
  odfsDisponibles: []
})

const getters = {
  CONEXIONCABLEODFS: state => state.list,
  CONEXIONCABLEODFS_PAG: state => state.pagination,
  CURRENT_CONEXIONCABLEODF: state => state.CURRENT_CONEXIONCABLEODF,
  CABLES_DISPONIBLES: state => state.cablesDisponibles,
  ODFS_DISPONIBLES: state => state.odfsDisponibles
}

const mutations = {
  SET_CONEXIONCABLEODFS: (state, payload) => {
    state.list = payload
  },
  SET_CURRENT_CONEXIONCABLEODF (state, conexion) {
    state.CURRENT_CONEXIONCABLEODF = conexion ?? null
  },
  SET_CONEXIONCABLEODFS_PAG: (state, payload) => {
    // Asegurar que siempre sea un objeto vf¡lido
    state.pagination = {
      page: payload.page || 1,
      itemsPerPage: payload.itemsPerPage || 10,
      sortBy: Array.isArray(payload.sortBy) ? payload.sortBy : ['id'],
      sortDesc: Array.isArray(payload.sortDesc) ? payload.sortDesc : [false]
    }
  },
  SET_TOTAL_ITEMS: (state, payload) => {
    state.totalItems = payload
  },
  SET_CABLES_DISPONIBLES: (state, payload) => {
    state.cablesDisponibles = payload
  },
  SET_ODFS_DISPONIBLES: (state, payload) => {
    state.odfsDisponibles = payload
  },
  ADD_CONEXIONCABLEODF: (state, payload) => {
    state.list.push(payload)
  },
  UPDATE_CONEXIONCABLEODF: (state, payload) => {
    const index = state.list.findIndex(el => el.id === payload.id)
    if (index !== -1) state.list.splice(index, 1, payload)
  },
  DELETE_CONEXIONCABLEODF: (state, payload) => {
    const id = typeof payload === 'number' ? payload : payload?.id
    state.list = state.list.filter(el => el.id !== id)
    state.totalItems = Math.max((state.totalItems || 0) - 1, 0)
  }
}

const actions = {
  async LOAD_CONEXIONCABLEODFS ({ commit, state, dispatch }, filters = {}) {
    try {
      // PRIMERO actualizar el estado con los filtros recibidos
      // Esto es CRfTICO para que la paginacif³n funcione
      if (filters.page !== undefined) {
        state.pagination.page = filters.page
      }
      if (filters.itemsPerPage !== undefined) {
        state.pagination.itemsPerPage = filters.itemsPerPage
      }
      if (filters.sortBy !== undefined) {
        state.pagination.sortBy = Array.isArray(filters.sortBy) ? filters.sortBy : [filters.sortBy]
      }
      if (filters.sortDesc !== undefined) {
        state.pagination.sortDesc = Array.isArray(filters.sortDesc) ? filters.sortDesc : [filters.sortDesc]
      }
      if (filters.search !== undefined) {
        state.search = filters.search
      }

      // Preparar parametros para la API
      const params = {
        page: state.pagination.page,
        itemsPerPage: state.pagination.itemsPerPage,
        search: state.search
      }

      // Solo enviar sortBy si hay campos vf¡lidos
      if (state.pagination.sortBy && state.pagination.sortBy.length > 0) {
        const sortStr = normalizeSort(state.pagination.sortBy, state.pagination.sortDesc)
        if (sortStr) {
          params.sortBy = sortStr
        }
      }

      const { data } = await ConexionCableOdfService.get(params)

      // Manejar la respuesta
      let conexiones = []
      let totalItems = 0

      if (data && data._meta && data.items) {
        // Formato esperado: { items: [...], _meta: {...} }
        conexiones = data.items || []
        totalItems = data._meta.totalCount || 0

        // Actualizar paginacif³n con valores del backend (por si fueron ajustados)
        const updatedPagination = {
          page: data._meta.page || state.pagination.page,
          itemsPerPage: data._meta.perPage || state.pagination.itemsPerPage,
          sortBy: state.pagination.sortBy,
          sortDesc: state.pagination.sortDesc
        }

        commit('SET_CONEXIONCABLEODFS_PAG', updatedPagination)
      } else if (data && Array.isArray(data)) {
        // Fallback: array directo
        conexiones = data
        totalItems = data.length
        console.warn('Aviso: Store - Respuesta en formato array, sin paginación')
      } else {
        console.error('Store - Formato de respuesta no soportado:', data)
        conexiones = []
        totalItems = 0
      }

      commit('SET_CONEXIONCABLEODFS', conexiones)
      commit('SET_TOTAL_ITEMS', totalItems)

      return totalItems
    } catch (error) {
      console.error('Store - Error al cargar conexiones:', error)
      console.error('Detalles del error:', {
        message: error.message,
        response: error.response?.data,
        status: error.response?.status
      })
      commit('SET_CONEXIONCABLEODFS', [])
      commit('SET_TOTAL_ITEMS', 0)
      return 0
    }
  },

  async LOAD_CONEXIONCABLEODF ({ commit }, id) {
    try {
      const { data } = await ConexionCableOdfService.getById(id)
      commit('SET_CURRENT_CONEXIONCABLEODF', data)
      return data
    } catch (error) {
      console.error('Error al cargar conexif³n cable ODF:', error)
      commit('SET_CURRENT_CONEXIONCABLEODF', null)
      throw error
    }
  },

  /**
   * Carga cables disponibles (habilitados y con hilos libres).
   * Intenta primero endpoint especf­fico, si no existe cae a get general.
   */
  async LOAD_CABLES_DISPONIBLES ({ commit }, payload = {}) {
    try {
      let response
      const includeAll = payload.includeAll || payload.all
      if (includeAll) {
        response = await CableService.get({
          ...payload,
          estado: 1,
          page: 1,
          itemsPerPage: 1000
        })
      } else if (CableService.getDisponibles) {
        response = await CableService.getDisponibles(payload)
      } else {
        response = await CableService.get(payload)
      }
      const datos = normalizeArray(response.data)
      commit('SET_CABLES_DISPONIBLES', datos)
      return datos
    } catch (error) {
      console.error('Error al cargar cables disponibles:', error)
      commit('SET_CABLES_DISPONIBLES', [])
      return []
    }
  },

  /**
   * Carga ODFs disponibles (habilitados y con puertos libres).
   */
  async LOAD_ODFS_DISPONIBLES ({ commit }, payload = {}) {
    try {
      let response
      // Si se solicita todos los ODFs (sin paginacif³n)
      if (payload.all || payload.forceAll) {
        // Usar endpoint especf­fico para todos los ODFs
        if (OdfService.getAll) {
          response = await OdfService.getAll(payload)
        } else {
          // Usar el endpoint disponibles que no tiene paginacif³n
          response = await OdfService.get({
            ...payload,
            estado: 'all' // Forzar estado=all para deshabilitar paginacif³n
          })
        }
      } else {
        // Usar endpoint especf­fico para ODFs disponibles (sin paginacif³n)
        if (OdfService.getDisponibles) {
          response = await OdfService.getDisponibles(payload)
        } else {
          // Fallback: usar get con estado=1 y itemsPerPage alto
          response = await OdfService.get({
            ...payload,
            estado: 1,
            page: 1,
            itemsPerPage: 1000 // Nfºmero alto para obtener muchos registros
          })
        }
      }
      const datos = normalizeArray(response.data)
      // Si la respuesta tiene paginacif³n, extraer todos los items
      let todosLosOdFs = []
      if (response.data && response.data._meta && response.data.items) {
        todosLosOdFs = response.data.items || []
      } else if (Array.isArray(response.data)) {
        todosLosOdFs = response.data
      } else if (response.data && response.data.results) {
        todosLosOdFs = response.data.results
      } else {
        todosLosOdFs = datos
      }
      commit('SET_ODFS_DISPONIBLES', todosLosOdFs)
      return todosLosOdFs
    } catch (error) {
      console.error('Error al cargar ODF disponibles:', error)
      commit('SET_ODFS_DISPONIBLES', [])
      return []
    }
  },

  /**
   * Retorna array [1..N] de hilos disponibles para un objeto cable.
   * Si cable provisto es un objeto devuelto por el backend, debe tener
   * propiedades: cant_hilos y hilos_ocupados (o metodo equivalente).
   */
  getHilosDisponibles (_, cable) {
    if (!cable || !cable.cant_hilos) return []
    const usados = Number(cable.hilos_ocupados ?? 0)
    const disponibles = Math.max(0, Number(cable.cant_hilos) - usados)
    return Array.from({ length: disponibles }, (_, i) => i + 1)
  },

  /**
   * Validaciones antes de guardar (alta o edicif³n).
   * Se asegura que el cable/odf seleccionados estaf©n en los disponibles,
   * y que la cantidad de hilos solicitada no exceda los disponibles.
   */
  async validateBeforeSave ({ getters, dispatch }, fields) {
    // Normalizar ids y nfºmeros solo si vienen
    const cableId = fields.cable_id != null ? Number(fields.cable_id) : null
    const odfAId = fields.odf_a_id != null ? Number(fields.odf_a_id) : null
    const odfBId = fields.odf_b_id != null ? Number(fields.odf_b_id) : null
    const cantHilos = fields.cant_hilos != null ? Number(fields.cant_hilos) : null
    const numHiloInicio = fields.num_hilo_inicio != null ? Number(fields.num_hilo_inicio) : null
    const numPtoInicioA = fields.num_pto_inicio_a != null ? Number(fields.num_pto_inicio_a) : null
    const numPtoInicioB = fields.num_pto_inicio_b != null ? Number(fields.num_pto_inicio_b) : null

    // VALIDAR CABLE
    if (cableId === null) return { error: true, message: 'El cable es obligatorio' }

    const cable = (getters.CABLES_DISPONIBLES || []).find(c => Number(c.id) === cableId)
    if (!cable) return { error: true, message: 'El cable seleccionado no esta disponible o no tiene hilos libres' }

    // VALIDAR CANTIDAD DE HILOS
    if (cantHilos === null || cantHilos <= 0) {
      return { error: true, message: 'La cantidad de hilos debe ser mayor que cero' }
    }

    const hilosDisponibles = await dispatch('getHilosDisponibles', cable)
    if (cantHilos > (hilosDisponibles.length || 0)) {
      return { error: true, message: 'La cantidad de hilos excede los hilos disponibles en el cable' }
    }

    // VALIDAR NUMERO DE HILO INICIO
    if (numHiloInicio === null || numHiloInicio <= 0) {
      return { error: true, message: 'Nfºmero de hilo inicio debe ser mayor que cero' }
    }

    // VALIDAR ODF A
    if (odfAId === null) return { error: true, message: 'El ODF A es obligatorio' }

    const odfA = (getters.ODFS_DISPONIBLES || []).find(o => Number(o.id) === odfAId)
    if (!odfA) return { error: true, message: 'El ODF A seleccionado no tiene puertos libres' }

    // VALIDAR ODF B
    if (odfBId === null) return { error: true, message: 'El ODF B es obligatorio' }

    const odfB = (getters.ODFS_DISPONIBLES || []).find(o => Number(o.id) === odfBId)
    if (!odfB) return { error: true, message: 'El ODF B seleccionado no tiene puertos libres' }

    // ODF A y B distintos
    if (odfAId === odfBId) return { error: true, message: 'ODF A y ODF B deben ser distintos' }

    // VALIDAR PUERTOS INICIO
    if (numPtoInicioA === null || numPtoInicioA <= 0) {
      return { error: true, message: 'Nfºmero de puerto inicio ODF A debe ser mayor que cero' }
    }

    if (numPtoInicioB === null || numPtoInicioB <= 0) {
      return { error: true, message: 'Nfºmero de puerto inicio ODF B debe ser mayor que cero' }
    }

    // Todo OK
    return { error: false, message: 'Validacif³n correcta' }
  },

  async ADD_CONEXIONCABLEODF ({ commit, dispatch }, fields) {
    try {
      const validation = await dispatch('validateBeforeSave', fields)
      if (validation.error) return validation

      const { data } = await ConexionCableOdfService.create(fields)
      commit('ADD_CONEXIONCABLEODF', data)
      return { error: false, message: 'La conexif³n cable ODF ha sido registrada satisfactoriamente', data }
    } catch (error) {
      console.error('Error al crear conexif³n cable ODF:', error)
      return { error: true, message: 'Error al guardar la conexif³n cable ODF', data: error.response?.data }
    }
  },

  async UPDATE_CONEXIONCABLEODF ({ commit, dispatch }, fields) {
    try {
      const validation = await dispatch('validateBeforeSave', fields)
      if (validation.error) return validation

      const { data } = await ConexionCableOdfService.update(fields.id, fields)
      commit('UPDATE_CONEXIONCABLEODF', data)
      return { error: false, message: 'La conexif³n cable ODF ha sido actualizada satisfactoriamente', data }
    } catch (error) {
      console.error('Error al actualizar conexif³n cable ODF:', error)
      return { error: true, message: 'Error al actualizar la conexif³n cable ODF', data: error.response?.data }
    }
  },

  async DELETE_CONEXIONCABLEODF ({ commit }, payload) {
    try {
      const id = typeof payload === 'number' ? payload : payload?.id
      const { data } = await ConexionCableOdfService.delete(id)
      commit('DELETE_CONEXIONCABLEODF', { id })
      const afectados = Number(data?.segmentos_afectados || 0)
      const message = afectados > 0
        ? `Conexión eliminada. ${afectados} segmento(s) quedaron en revisión.`
        : (data?.detail || 'La conexión cable ODF ha sido eliminada satisfactoriamente')
      window.app.$toast.success(message)
      return { error: false }
    } catch (error) {
      console.error('Error al eliminar conexif³n cable ODF:', error)
      const message = error.response?.data?.detail || 'Error al eliminar la conexif³n cable ODF'
      window.app.$toast.error(message)
      return { error: true, message }
    }
  }
}

export default {
  state,
  getters,
  mutations,
  actions,
  namespaced: true // IMPORTANTE: Agregar namespaced para evitar conflictos
}
