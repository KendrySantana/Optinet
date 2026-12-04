from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from api.views import FrontendAppView
from api.gis_views import MapTileView
import os

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    # Mapa base offline (MBTiles en settings.GIS_MBTILES_PATH o carpeta GIS_TILES_DIR)
    path('tiles/<int:z>/<int:x>/<int:y>.png', MapTileView.as_view(), name='gis-tile'),
    path('', FrontendAppView.as_view(), name='frontend'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    # Servir archivos compilados del frontend (js, css, img, fonts) desde la raíz
    dist_path = os.path.join(settings.BASE_DIR, '..', 'optinet-master', 'dist')
    urlpatterns += [
        re_path(r'^(?P<path>(js|css|img|fonts)/.*)$', serve, {'document_root': dist_path}),
        re_path(r'^(?P<path>favicon\.ico)$', serve, {'document_root': dist_path}),
        re_path(r'^(?P<path>precache-manifest\..*)$', serve, {'document_root': dist_path}),
        re_path(r'^(?P<path>service-worker\.js)$', serve, {'document_root': dist_path}),
    ]

# Fallback para el modo history del SPA de Vue: permite abrir/recargar rutas
# como /gis, /cuarto, /enlace servidas directamente por Django.
# Se excluyen API, admin, teselas, estáticos y archivos con extensión.
urlpatterns += [
    re_path(
        r'^(?!api/|admin/|tiles/|static/|js/|css/|img/|fonts/)[^.]*$',
        FrontendAppView.as_view(),
        name='frontend-spa',
    ),
]