/* jshint -W024 */
import SpecialistLayout from '@/views/dashboard/layouts/Specialist.vue'

export default [
  // Rutas públicas
  {
    path: '*',
    meta: { public: true },
    redirect: { path: '/404' }
  },
  {
    path: '/',
    meta: { public: true },
    name: 'Root',
    redirect: { name: 'Login' }
  },
  {
    path: '/403',
    meta: { public: true, title: 'Acceso denegado' },
    name: 'AccessDenied',
    component: () => import('../theme/views/Deny')
  },
  {
    path: '/404',
    meta: { public: true, title: 'Página no encontrada' },
    name: 'NotFound',
    component: () => import('../theme/views/NotFound')
  },
  {
    path: '/500',
    meta: { public: true, title: 'Error' },
    name: 'ServerError',
    component: () => import('../theme/views/Error')
  },
  {
    path: '/login',
    meta: { public: true, title: 'Acceder' },
    name: 'Login',
    component: () => import('../views/Login')
  },

  // Rutas privadas (con layout común)
  {
    path: '/',
    component: SpecialistLayout,
    children: [
      {
        path: 'dashboard',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Escritorio'
        },
        name: 'Dashboard',
        component: () => import('../views/dashboard/Dashboard')
      },
      {
        path: 'gis',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Mapa SIG',
          requiresAuth: true,
          roles: ['Administrador', 'Supervisor']
        },
        name: 'GisMap',
        component: () => import('../views/gis/GisMap')
      },
      {
        path: 'tipo-activo',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Tipo de activos de la infraestructura de fibra óptica',
          roles: ['Administrador']
        },
        name: 'Tipo-Activo',
        component: () => import('../views/nomencladores/TipoActivo.vue')
      },
      {
        path: 'modelo-activo',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Tipo de modelos de los activos de la infraestructura de fibra óptica',
          roles: ['Administrador']
        },
        name: 'Modelo-Activo',
        component: () => import('../views/nomencladores/ModeloActivo.vue')
      },
      {
        path: 'marca-activo',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Tipo de marcas de los activos de la infraestructura de fibra óptica',
          roles: ['Administrador']
        },
        name: 'Marca-Activo',
        component: () => import('../views/nomencladores/MarcaActivo.vue')
      },
      {
        path: 'tipo-cable',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Tipo de cables de la infraestructura de fibra óptica',
          roles: ['Administrador']
        },
        name: 'Tipo-Cable',
        component: () => import('../views/nomencladores/TipoCable.vue')
      },
      {
        path: 'tipo-odf',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Tipo de odfs de la infraestructura de fibra óptica',
          roles: ['Administrador']
        },
        name: 'Tipo-Odf',
        component: () => import('../views/nomencladores/TipoOdf.vue')
      },
      {
        path: 'fabricante-odf',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Fabricantes de ODF de la infraestructura de fibra óptica',
          roles: ['Administrador']
        },
        name: 'Fabricante-Odf',
        component: () => import('../views/nomencladores/FabricanteOdf.vue')
      },
      {
        path: 'user',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Usuarios con acceso al sistema',
          roles: ['Administrador']
        },
        name: 'User',
        component: () => import('../views/user/User')
      },
      {
        path: 'cuarto',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Gestión de Cuartos',
          requiresAuth: true,
          roles: ['Administrador', 'Supervisor']
        },
        name: 'Cuartos',
        component: () => import('../views/cuarto/Cuarto')
      },
      {
        path: 'activo',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Gestión de los Activos',
          roles: ['Administrador', 'Supervisor']
        },
        name: 'Activos',
        component: () => import('../views/activo/Activo')
      },
      {
        path: 'cable',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Gestión de Cables',
          requiresAuth: true,
          roles: ['Administrador', 'Supervisor']
        },
        name: 'Cable',
        component: () => import('../views/cable/Cable')
      },
      {
        path: 'servicio',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Gestión de los Servicios',
          requiresAuth: true,
          roles: ['Administrador', 'Supervisor']
        },
        name: 'Servicio',
        component: () => import('../views/nomencladores/Servicio')
      },
      {
        path: 'odf',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Gestión de ODF',
          requiresAuth: true,
          roles: ['Administrador', 'Supervisor']
        },
        name: 'Odf',
        component: () => import('../views/odf/Odf')
      },
      {
        path: 'enlace',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Gestión de enlaces',
          requiresAuth: true,
          roles: ['Administrador', 'Supervisor']
        },
        name: 'Enlace',
        component: () => import('../views/enlace/Enlace')
      },
      {
        path: 'enlaces-eliminados',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Enlaces Eliminados',
          requiresAuth: true,
          roles: ['Administrador', 'Supervisor']
        },
        name: 'EnlacesEliminados',
        component: () => import('../views/enlace/EnlacesEliminados')
      },
      {
        path: 'conexion-cable-odf',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Gestión de conexiones de ODF por Cables',
          requiresAuth: true,
          roles: ['Administrador', 'Supervisor']
        },
        name: 'Conexión-Cable-ODF',
        component: () => import('../views/conexioncableodf/ConexionCableOdf')
      },
      {
        path: 'segmento-enlace',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Gestión de los segmentos de enlaces',
          requiresAuth: true,
          roles: ['Administrador', 'Supervisor']
        },
        name: 'Segmento-Enlace',
        component: () => import('../views/segmentoenlace/SegmentoEnlace')
      },
      {
        path: 'puerto-fo',
        meta: {
          public: false,
          breadcrumb: true,
          title: 'Gestión de los puertos de fibra óptica',
          requiresAuth: true,
          roles: ['Administrador', 'Supervisor']
        },
        name: 'Puerto-FO',
        component: () => import('../views/puertofo/PuertoFo.vue')
      }
    ]
  }
]
