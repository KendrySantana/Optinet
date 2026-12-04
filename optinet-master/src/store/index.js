// store/index.js - VERSIÓN CORREGIDA
import Vue from 'vue'
import Vuex from 'vuex'
import createPersistedState from 'vuex-persistedstate'
import * as Cookies from 'js-cookie'

import authStore from './AuthStore'
import App from './AppStore'
import OrganizacionStore from './OrganizacionStore'
import RolStore from './RolStore'
import UserStore from './UserStore'
import ToasterStore from './ToasterStore'
import CuartoStore from './CuartoStore'
import ActivoStore from './ActivoStore'
import CableStore from './CableStore'
import EnlaceStore from './EnlaceStore'
import HiloStore from './HiloStore'
import OdfStore from './OdfStore'
import ServicioStore from './ServicioStore'
import ConexionCableOdfStore from './ConexionCableOdfStore'
import SegmentoEnlaceStore from './SegmentoEnlaceStore'
import TipoActivoStore from './TipoActivoStore'
import TipoCable from './TipoCableStore'
import TipoOdfStore from './TipoOdfStore'
import PuertoFoStore from './PuertoFoStore'
import ModeloActivoStore from './ModeloActivoStore'
import MarcaActivoStore from './MarcaActivoStore'
import FabricanteOdfStore from './FabricanteOdfStore'

Vue.use(Vuex)

// Estado inicial del módulo auth
const initialState = {
  token: null,
  refreshToken: null,
  user: null,
  isAuthenticated: false,
  ldapVerification: null,
  loading: false,
  error: null
}

const store = new Vuex.Store({
  // ========== AUTH COMO GLOBAL ==========
  state: {
    // Inicializamos con el estado inicial
    ...initialState
  },

  getters: {
    ...authStore.getters
  },

  mutations: {
    ...authStore.mutations,

    // Añade una mutación para resetear el estado
    RESET_AUTH_STATE (state) {
      Object.assign(state, initialState)
    }
  },

  actions: {
    ...authStore.actions,

    // Añade una acción para inicializar el estado desde localStorage
    INIT_AUTH_FROM_STORAGE ({ commit }) {
      const token = localStorage.getItem('access_token')
      const refreshToken = localStorage.getItem('refresh_token')
      const userStr = localStorage.getItem('user')

      if (token && userStr) {
        try {
          const user = JSON.parse(userStr)
          commit('SET_TOKEN', token)
          commit('SET_REFRESH_TOKEN', refreshToken)
          commit('SET_USER', user)
          commit('SET_AUTHENTICATED', true)
        } catch (error) {
          console.error('Error parseando usuario de localStorage:', error)
          commit('RESET_AUTH_STATE')
        }
      }
    }
  },

  // ========== OTROS MÓDULOS ==========
  modules: {
    app: App,
    organizacion: OrganizacionStore,
    rol: RolStore,
    user: UserStore,
    toaster: ToasterStore,
    cuarto: CuartoStore,
    activo: ActivoStore,
    cable: CableStore,
    enlace: EnlaceStore,
    hilo: HiloStore,
    odf: OdfStore,
    servicio: ServicioStore,
    conexionCableOdf: ConexionCableOdfStore,
    segmentoEnlace: SegmentoEnlaceStore,
    tipoActivo: TipoActivoStore,
    tipoCable: TipoCable,
    tipoOdf: TipoOdfStore,
    puertoFo: PuertoFoStore,
    marcaActivo: MarcaActivoStore,
    modeloActivo: ModeloActivoStore,
    fabricanteOdf: FabricanteOdfStore
  },

  plugins: [
    createPersistedState({
      // ¡NO persistas el estado de auth aquí!
      // paths: []  ← Vacío para auth
      storage: {
        getItem: key => Cookies.get(key),
        setItem: (key, value) => Cookies.set(key, value, { secure: (process.env.NODE_ENV === 'production') }),
        removeItem: key => Cookies.remove(key)
      }
    })
  ]
})

export default store
