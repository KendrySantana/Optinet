from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import *
from .gis_views import (
    GisResumenView,
    GisMetaView,
    GisBasemapView,
    GisCuartosView,
    GisCuartoDetalleView,
    GisCuartoUbicacionView,
    GisConexionesView,
    GisEnlacesView,
    GisEnlaceRutaView,
)

router = DefaultRouter()

# Registro de ViewSets
router.register(r'servicio', ServicioViewSet, basename='servicio')
router.register(r'odf', OdfViewSet, basename='odf')
router.register(r'hilo', HiloViewSet, basename='hilo')
router.register(r'enlace', EnlaceViewSet, basename='enlace')
router.register(r'cable', CableViewSet, basename='cable')
router.register(r'activo', ActivoViewSet, basename='activo')
router.register(r'cuarto', CuartoViewSet, basename='cuarto')
router.register(r'user', UsuarioViewSet, basename='usuario')
router.register(r'organizaciones', OrganizacionViewSet)
router.register(r'tipo-activo', TipoActivoViewSet, basename='tipo-activo')
router.register(r'tipo-cable', TipoCableViewSet, basename='tipo-cable')
router.register(r'tipo-odf', TipoOdfViewSet, basename='tipo-odf')
router.register(r'fabricante-odf', FabricanteOdfViewSet, basename='fabricante-odf')
router.register(r'puerto-fo', PuertoFoViewSet, basename='puerto-fo')
router.register(r'conexion-cable-odf', ConexionCableOdfViewSet, basename='conexion-cable-odf')
router.register(r'segmento-enlace', SegmentoEnlaceViewSet, basename='segmento-enlace')
router.register(r'puertos-odf', PuertosOdfViewSet, basename='puertos-odf')
router.register(r'modelo-activo', ModeloActivoViewSet, basename='modelo-activo')
router.register(r'marca-activo', MarcaActivoViewSet, basename='marca-activo')

urlpatterns = [
    # ========== AUTENTICACIÓN JWT + LDAP ==========
    path('auth/login/', JWTAuthLoginView.as_view(), name='jwt_login'),
    path('auth/refresh/', JWTRefreshView.as_view(), name='jwt_refresh'),
    
    # ========== VERIFICACIÓN LDAP ==========
    path('verificar-ldap/', VerificarUsuarioLDAPView.as_view(), name='verificar_ldap'),
    
    # ========== INFORMACIÓN DE USUARIO ==========
    path('me/', UserInfoView.as_view(), name='usuario-info'),
    path('user/info/', UserInfoView.as_view(), name='usuario-info'),
    path('user/stats/', UsuarioStatsView.as_view(), name='usuario-stats'),
    path('user/roles/', UserRolesView.as_view(), name='usuario-roles'),
    path('roles/', RolListView.as_view(), name='roles-list'),
    # Ruta para obtener todas las organizaciones
    path('organizaciones/all/', OrganizacionListView.as_view(), name='organizaciones-all'),
    path('usuario/asignaciones/', UsuarioAsignacionesView.as_view(), name='usuario-asignaciones'),
    
    # ========== GESTIÓN DE USUARIOS ==========
    path('crear-usuario/', CrearUsuarioView.as_view(), name='crear-usuario'),
    
    # ========== ACCIONES SOBRE USUARIOS ==========
    path('user/<int:pk>/enable/', UsuarioViewSet.as_view({'post': 'enable'}), name='usuario-enable'),
    path('user/<int:pk>/disable/', UsuarioViewSet.as_view({'post': 'disable'}), name='usuario-disable'),
    path('user/<int:pk>/reset-password/', UsuarioViewSet.as_view({'post': 'reset_password'}), name='usuario-reset-password'),
    
    # ========== PERMISOS ==========
    path('vista-protegida/', VistaProtegidaPorRol.as_view(), name='vista-protegida'),
    
    # ========== OTROS ==========
    path('validar-puertos-odf-b/', ValidarPuertosOdfBView.as_view(), name='validar-puertos-odf-b'),

    # ========== SIG / GIS ==========
    path('gis/resumen/', GisResumenView.as_view(), name='gis-resumen'),
    path('gis/meta/', GisMetaView.as_view(), name='gis-meta'),
    path('gis/basemap/', GisBasemapView.as_view(), name='gis-basemap'),
    path('gis/cuartos/', GisCuartosView.as_view(), name='gis-cuartos'),
    path('gis/cuartos/<int:pk>/', GisCuartoDetalleView.as_view(), name='gis-cuarto-detalle'),
    path(
        'gis/cuartos/<int:pk>/ubicacion/',
        GisCuartoUbicacionView.as_view(),
        name='gis-cuarto-ubicacion',
    ),
    path('gis/conexiones/', GisConexionesView.as_view(), name='gis-conexiones'),
    path('gis/enlaces/', GisEnlacesView.as_view(), name='gis-enlaces'),
    path('gis/enlaces/<int:pk>/ruta/', GisEnlaceRutaView.as_view(), name='gis-enlace-ruta'),

    # ========== ROUTER PRINCIPAL ==========
    path('', include(router.urls)),  # Esto captura rutas como /api/user/, /api/cable/, etc.
]
