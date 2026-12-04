const Menu = [
  {
    title: 'Escritorio',
    group: 'main',
    icon: 'mdi-view-dashboard',
    name: 'Dashboard',
    hint: 'Resumen de las principales estadísticas del sistema'
  },
  {
    title: 'Usuarios',
    group: 'main',
    icon: 'mdi-account-group',
    name: 'User',
    roles: ['Administrador'],
    hint: 'Controle el acceso al sistema y sus funcionalidades'
  },
  {
    title: 'Nomencladores',
    group: 'main',
    icon: 'mdi-playlist-edit',
    roles: ['Administrador'],
    hint: 'Gestione los diferentes nomencladores',
    children: [
      {
        title: 'Tipo-Activo',
        group: 'main',
        icon: 'mdi-cube-outline',
        name: 'Tipo-Activo',
        roles: ['Administrador'],
        hint: 'Gestionar el tipo de Activo'
      },
      {
        title: 'Modelo-Activo',
        group: 'main',
        icon: 'mdi-cube-outline',
        name: 'Modelo-Activo',
        roles: ['Administrador'],
        hint: 'Gestión de los Modelos de los Activos'
      },
      {
        title: 'Marca-Activo',
        group: 'main',
        icon: 'mdi-cube-outline',
        name: 'Marca-Activo',
        roles: ['Administrador'],
        hint: 'Gestión de las Marcas de los Activos'
      },
      {
        title: 'Tipo-Cable',
        group: 'main',
        icon: 'mdi-cable-data',
        name: 'Tipo-Cable',
        roles: ['Administrador'],
        hint: 'Gestionar el tipo de Cable'
      },
      {
        title: 'Tipo-Odf',
        group: 'main',
        icon: 'mdi-connection',
        name: 'Tipo-Odf',
        roles: ['Administrador'],
        hint: 'Gestionar los Tipos de Odf'
      },
      {
        title: 'Fabricante-Odf',
        group: 'main',
        icon: 'mdi-factory',
        name: 'Fabricante-Odf',
        roles: ['Administrador'],
        hint: 'Gestionar los fabricantes de Odf'
      },
      {
        title: 'Servicio',
        group: 'main',
        icon: 'mdi-video-input-antenna',
        name: 'Servicio',
        roles: ['Administrador'],
        hint: 'Gestión de los Servicios'
      }
    ]
  },
  {
    title: 'Cuartos',
    group: 'main',
    icon: 'mdi-home-assistant',
    name: 'Cuartos',
    roles: ['Administrador', 'Supervisor'],
    hint: 'Gestión de Cuartos'
  },
  {
    title: 'Activos',
    group: 'main',
    icon: 'mdi-source-branch-check',
    name: 'Activos',
    roles: ['Administrador', 'Supervisor'],
    hint: 'Gestión de Activos',
    children: [
      {
        title: 'Puertos de FO',
        group: 'main',
        icon: 'mdi-serial-port',
        name: 'Puerto-FO',
        roles: ['Administrador', 'Supervisor'],
        hint: 'Gestionar los Puertos de Fibra Óptica'
      }
    ]
  },
  {
    title: 'Cable',
    group: 'main',
    icon: 'mdi-cable-data',
    name: 'Cable',
    roles: ['Administrador', 'Supervisor'],
    hint: 'Gestión de Cables',
    children: [
      {
        title: 'Conexión-Cable-ODF',
        group: 'main',
        icon: 'mdi-connection',
        name: 'Conexión-Cable-ODF',
        roles: ['Administrador', 'Supervisor'],
        hint: 'Gestionar la Conexión-Cable-ODF'
      }
    ]
  },
  {
    title: 'Odf',
    group: 'main',
    icon: 'mdi-switch',
    name: 'Odf',
    roles: ['Administrador', 'Supervisor'],
    hint: 'Gestionar ODF'
  },
  {
    title: 'Enlace',
    group: 'main',
    icon: 'mdi-link-variant',
    name: 'Enlace',
    roles: ['Administrador', 'Supervisor'],
    hint: 'Gestión de enlaces',
    children: [
      {
        title: 'Segmento-Enlace',
        group: 'main',
        icon: 'mdi-arrow-decision-outline',
        name: 'Segmento-Enlace',
        roles: ['Administrador', 'Supervisor'],
        hint: 'Gestionar el Segmento Enlace'
      }
    ]
  },
  {
    title: 'Mapa SIG',
    group: 'main',
    icon: 'mdi-map-marker-radius',
    name: 'GisMap',
    roles: ['Administrador', 'Supervisor'],
    hint: 'Visualizar la infraestructura de fibra óptica sobre el mapa'
  }
]

export default Menu
