"""
Módulo SIG / GIS de Optinet.

Expone la infraestructura de fibra óptica como datos geoespaciales:

- ``/api/gis/resumen/``            Estadísticas globales del sistema.
- ``/api/gis/meta/``               Configuración del mapa (teselas offline, bounds).
- ``/api/gis/cuartos/``            GeoJSON de puntos (cuartos/sitios).
- ``/api/gis/cuartos/<id>/``       Detalle de un cuarto (activos, ODFs, puertos).
- ``/api/gis/cuartos/<id>/ubicacion/``  Mueve un cuarto (arrastrar en el mapa).
- ``/api/gis/conexiones/``         GeoJSON de líneas (cable entre ODFs).
- ``/api/gis/enlaces/``            GeoJSON de líneas (rutas de enlaces).
- ``/api/gis/enlaces/<id>/ruta/``  Ruta detallada de un enlace.
- ``/tiles/<z>/<x>/<y>.png``       Teselas del mapa base offline (MBTiles o carpeta).

No depende de GeoDjango/PostGIS: usa columnas ``latitud``/``longitud`` en ``Cuarto``
y arma GeoJSON a mano, de modo que funciona igual con SQLite o MySQL.
"""

import json
import math
import os
import sqlite3
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db.models import Count, Q, Sum
from django.http import Http404, HttpResponse
from django.views.generic import View
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .enlace_path import analizar_camino_enlace
from .models import (
    Activo,
    Cable,
    ConexionCableOdf,
    Cuarto,
    Enlace,
    Odf,
    PuertosOdf,
)


# ==========================================================================
# Utilidades
# ==========================================================================

def _coords(cuarto):
    """Devuelve [longitud, latitud] (orden GeoJSON) o None."""
    if cuarto is None:
        return None
    if cuarto.latitud is None or cuarto.longitud is None:
        return None
    return [float(cuarto.longitud), float(cuarto.latitud)]


def _coord_by_room():
    """Mapa {cuarto_id: [lng, lat]} para resolver rutas rápidamente."""
    return {
        c.id: _coords(c)
        for c in Cuarto.objects.only('id', 'latitud', 'longitud')
        if c.latitud is not None and c.longitud is not None
    }


def _dedupe_coords(coords):
    """Elimina puntos consecutivos repetidos para no dibujar segmentos vacíos."""
    result = []
    for coord in coords:
        if not coord:
            continue
        if not result or result[-1] != coord:
            result.append(coord)
    return result


def _bbox_from_points(coords):
    if not coords:
        return None
    lngs = [p[0] for p in coords]
    lats = [p[1] for p in coords]
    return [[min(lngs), min(lats)], [max(lngs), max(lats)]]


def _feature(geometry, properties, feature_id=None):
    feature = {
        'type': 'Feature',
        'geometry': geometry,
        'properties': properties,
    }
    if feature_id is not None:
        feature['id'] = feature_id
    return feature


def _collection(features):
    return {
        'type': 'FeatureCollection',
        'features': features,
    }


# ==========================================================================
# Cuartos
# ==========================================================================

def _cuartos_queryset():
    return Cuarto.objects.annotate(
        activos_count=Count('activo', distinct=True),
        activos_habilitados=Count('activo', filter=Q(activo__estado=1), distinct=True),
        odfs_count=Count('odf', distinct=True),
    ).order_by('codigo')


def _cuartos_features(solo_geo=True, solo_habilitados=False, search=None):
    qs = _cuartos_queryset()
    if solo_habilitados:
        qs = qs.filter(estado=1)
    if search:
        qs = qs.filter(
            Q(codigo__icontains=search)
            | Q(descripcion__icontains=search)
            | Q(piso__icontains=search)
        )

    cuartos = list(qs)
    ids = [c.id for c in cuartos]

    total_puertos = {
        row['cuarto_id']: int(row['total'] or 0)
        for row in Odf.objects.filter(cuarto_id__in=ids)
        .values('cuarto_id')
        .annotate(total=Sum('cant_puertos'))
    }

    ocupados = {
        row['odf__cuarto_id']: row['c']
        for row in PuertosOdf.objects.filter(odf__cuarto_id__in=ids, estado=2)
        .values('odf__cuarto_id')
        .annotate(c=Count('id'))
    }

    conexiones = {}
    for row in (
        ConexionCableOdf.objects.filter(odf_a__cuarto_id__in=ids)
        .values('odf_a__cuarto_id')
        .annotate(c=Count('id'))
    ):
        key = row['odf_a__cuarto_id']
        conexiones[key] = conexiones.get(key, 0) + row['c']
    for row in (
        ConexionCableOdf.objects.filter(odf_b__cuarto_id__in=ids)
        .values('odf_b__cuarto_id')
        .annotate(c=Count('id'))
    ):
        key = row['odf_b__cuarto_id']
        conexiones[key] = conexiones.get(key, 0) + row['c']

    features = []
    for cuarto in cuartos:
        coords = _coords(cuarto)
        if solo_geo and coords is None:
            continue

        puertos_total = total_puertos.get(cuarto.id, 0)
        puertos_ocupados = int(ocupados.get(cuarto.id, 0))
        disponibilidad = max(puertos_total - puertos_ocupados, 0)
        ocupacion = round((puertos_ocupados / puertos_total) * 100, 1) if puertos_total else 0

        properties = {
            'id': cuarto.id,
            'codigo': cuarto.codigo,
            'descripcion': cuarto.descripcion or '',
            'piso': cuarto.piso or '',
            'estado': cuarto.estado,
            'latitud': float(cuarto.latitud) if cuarto.latitud is not None else None,
            'longitud': float(cuarto.longitud) if cuarto.longitud is not None else None,
            'geolocalizado': coords is not None,
            'activos': cuarto.activos_count,
            'activos_habilitados': cuarto.activos_habilitados,
            'odfs': cuarto.odfs_count,
            'puertos_total': puertos_total,
            'puertos_ocupados': puertos_ocupados,
            'puertos_disponibles': disponibilidad,
            'ocupacion': ocupacion,
            'conexiones': conexiones.get(cuarto.id, 0),
        }

        geometry = None
        if coords is not None:
            geometry = {'type': 'Point', 'coordinates': coords}

        features.append(_feature(geometry, properties, feature_id=cuarto.id))

    return features


class GisCuartosView(APIView):
    """Puntos georreferenciados de los cuartos, con estadísticas por cuarto."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        search = request.query_params.get('search')
        solo_habilitados = request.query_params.get('estado') == '1'
        incluir_sin_geo = request.query_params.get('incluir_sin_geo') in ('1', 'true', 'True')

        features = _cuartos_features(
            solo_geo=not incluir_sin_geo,
            solo_habilitados=solo_habilitados,
            search=search,
        )
        coords = [
            f['geometry']['coordinates']
            for f in features
            if f['geometry'] is not None
        ]
        data = _collection(features)
        data['meta'] = {
            'total': len(features),
            'bounds': _bbox_from_points(coords),
        }
        return Response(data)


class GisCuartoDetalleView(APIView):
    """Detalle de un cuarto para el panel emergente del mapa."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            cuarto = Cuarto.objects.get(pk=pk)
        except Cuarto.DoesNotExist:
            return Response({'detail': 'Cuarto no encontrado.'}, status=404)

        activos = []
        for activo in (
            Activo.objects.filter(cuarto_id=cuarto.id)
            .select_related('tipo', 'marca', 'modelo')
            .order_by('codigo')
        ):
            activos.append({
                'id': activo.id,
                'codigo': activo.codigo,
                'tipo': activo.tipo.descripcion if activo.tipo else '',
                'descripcion': activo.descripcion or '',
                'estado': activo.estado,
                'marca': activo.marca.descripcion if activo.marca else '',
                'modelo': activo.modelo.descripcion if activo.modelo else '',
            })

        odfs = []
        for odf in Odf.objects.filter(cuarto_id=cuarto.id).select_related('tipo'):
            total = int(odf.cant_puertos or 0)
            ocupados = PuertosOdf.objects.filter(odf_id=odf.id, estado=2).count()
            odfs.append({
                'id': odf.id,
                'codigo_odf': odf.codigo_odf,
                'tipo': odf.tipo.descripcion if odf.tipo else '',
                'fabricante': odf.fabricante or '',
                'cant_puertos': total,
                'puertos_ocupados': ocupados,
                'puertos_disponibles': max(total - ocupados, 0),
                'estado': odf.estado,
            })

        conexiones = ConexionCableOdf.objects.filter(
            Q(odf_a__cuarto_id=cuarto.id) | Q(odf_b__cuarto_id=cuarto.id)
        ).select_related('cable__tipo', 'odf_a', 'odf_b')

        conexiones_data = []
        for conexion in conexiones:
            conexiones_data.append({
                'id': conexion.id,
                'cable': conexion.cable.codigo if conexion.cable else '',
                'tipo_cable': (
                    conexion.cable.tipo.tipo
                    if conexion.cable and conexion.cable.tipo
                    else ''
                ),
                'cant_hilos': conexion.cant_hilos,
                'odf_a': conexion.odf_a.codigo_odf if conexion.odf_a else '',
                'odf_b': conexion.odf_b.codigo_odf if conexion.odf_b else '',
            })

        return Response({
            'id': cuarto.id,
            'codigo': cuarto.codigo,
            'descripcion': cuarto.descripcion or '',
            'piso': cuarto.piso or '',
            'estado': cuarto.estado,
            'latitud': float(cuarto.latitud) if cuarto.latitud is not None else None,
            'longitud': float(cuarto.longitud) if cuarto.longitud is not None else None,
            'activos': activos,
            'odfs': odfs,
            'conexiones': conexiones_data,
        })


def _coordinate(value, minimum, maximum, label):
    """Valida una coordenada y la devuelve como Decimal para el modelo."""
    if value is None or value == '':
        raise ValueError(f'Falta la {label}.')
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f'La {label} no es un número válido.')
    if not math.isfinite(number):
        raise ValueError(f'La {label} no es un número válido.')
    if number < minimum or number > maximum:
        raise ValueError(
            f'La {label} debe estar entre {minimum} y {maximum}.'
        )
    try:
        return Decimal(str(round(number, 7)))
    except InvalidOperation:
        raise ValueError(f'La {label} no es un número válido.')


class GisCuartoUbicacionView(APIView):
    """Actualiza la latitud/longitud de un cuarto (arrastrar en el mapa)."""

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        try:
            cuarto = Cuarto.objects.get(pk=pk)
        except Cuarto.DoesNotExist:
            return Response({'detail': 'Cuarto no encontrado.'}, status=404)

        try:
            latitud = _coordinate(request.data.get('latitud'), -90, 90, 'latitud')
            longitud = _coordinate(
                request.data.get('longitud'), -180, 180, 'longitud'
            )
        except ValueError as error:
            return Response({'detail': str(error)}, status=400)

        cuarto.latitud = latitud
        cuarto.longitud = longitud
        cuarto.save(update_fields=['latitud', 'longitud'])

        feature = next(
            (
                item
                for item in _cuartos_features()
                if item['properties']['id'] == cuarto.id
            ),
            None,
        )

        return Response({
            'success': True,
            'feature': feature,
            'latitud': float(latitud),
            'longitud': float(longitud),
        })


# ==========================================================================
# Conexiones cable-ODF (rutas de fibra).
# ==========================================================================

class GisConexionesView(APIView):
    """Líneas de fibra óptica: una por cada conexión cable-ODF georreferenciada."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        conexiones = (
            ConexionCableOdf.objects.select_related(
                'cable__tipo', 'odf_a__cuarto', 'odf_b__cuarto'
            )
            .order_by('id')
        )

        features = []
        for conexion in conexiones:
            coords_a = _coords(conexion.odf_a.cuarto) if conexion.odf_a else None
            coords_b = _coords(conexion.odf_b.cuarto) if conexion.odf_b else None
            if not coords_a or not coords_b or coords_a == coords_b:
                continue

            properties = {
                'id': conexion.id,
                'cable': conexion.cable.codigo if conexion.cable else '',
                'tipo_cable': (
                    conexion.cable.tipo.tipo
                    if conexion.cable and conexion.cable.tipo
                    else ''
                ),
                'cant_hilos': conexion.cant_hilos,
                'num_hilo_inicio': conexion.num_hilo_inicio,
                'odf_a': conexion.odf_a.codigo_odf if conexion.odf_a else '',
                'odf_b': conexion.odf_b.codigo_odf if conexion.odf_b else '',
                'cuarto_a': conexion.odf_a.cuarto.codigo if conexion.odf_a and conexion.odf_a.cuarto else '',
                'cuarto_b': conexion.odf_b.cuarto.codigo if conexion.odf_b and conexion.odf_b.cuarto else '',
            }
            features.append(
                _feature(
                    {'type': 'LineString', 'coordinates': [coords_a, coords_b]},
                    properties,
                    feature_id=conexion.id,
                )
            )

        data = _collection(features)
        all_coords = []
        for feature in features:
            all_coords.extend(feature['geometry']['coordinates'])
        data['meta'] = {
            'total': len(features),
            'bounds': _bbox_from_points(all_coords),
        }
        return Response(data)


# ==========================================================================
# Enlaces (rutas lógicas desde extremo A hasta extremo B).
# ==========================================================================

def _enlace_features():
    coord_by_room = _coord_by_room()
    features = []

    enlaces = (
        Enlace.objects.filter(eliminado=False)
        .select_related(
            'servicio',
            'puerto_fo_extremo_a__activo__cuarto',
            'puerto_fo_extremo_b__activo__cuarto',
        )
        .order_by('codigo_enlace')
    )

    for enlace in enlaces:
        info = analizar_camino_enlace(enlace)
        rooms = info.get('room_path') or []

        coords = _dedupe_coords([coord_by_room.get(room_id) for room_id in rooms])

        # Respaldo: si la ruta no tiene coordenadas, usar los extremos A/B.
        if len(coords) < 2:
            extremo_a = enlace.puerto_fo_extremo_a
            extremo_b = enlace.puerto_fo_extremo_b
            coords_a = (
                _coords(extremo_a.activo.cuarto)
                if extremo_a and extremo_a.activo and extremo_a.activo.cuarto
                else None
            )
            coords_b = (
                _coords(extremo_b.activo.cuarto)
                if extremo_b and extremo_b.activo and extremo_b.activo.cuarto
                else None
            )
            coords = _dedupe_coords([coords_a, coords_b])

        if len(coords) < 2:
            continue

        properties = {
            'id': enlace.id,
            'codigo_enlace': enlace.codigo_enlace,
            'servicio': enlace.servicio.descripcion if enlace.servicio else '',
            'estado': enlace.estado,
            'completo': info.get('completo', False),
            'incompleto': info.get('incompleto', True),
            'motivo': info.get('motivo', ''),
            'total_segmentos': info.get('total_segmentos', 0),
            'room_path': info.get('room_path', []),
            'odf_path': info.get('odf_path', []),
            'segment_path': info.get('segment_path', []),
        }
        features.append(
            _feature(
                {'type': 'LineString', 'coordinates': coords},
                properties,
                feature_id=enlace.id,
            )
        )

    return features


class GisEnlacesView(APIView):
    """Rutas de enlaces como líneas GeoJSON."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        features = _enlace_features()
        all_coords = []
        for feature in features:
            all_coords.extend(feature['geometry']['coordinates'])
        data = _collection(features)
        data['meta'] = {
            'total': len(features),
            'bounds': _bbox_from_points(all_coords),
        }
        return Response(data)


class GisEnlaceRutaView(APIView):
    """Ruta detallada de un enlace (para resaltarla en el mapa)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            enlace = Enlace.objects.select_related(
                'servicio',
                'puerto_fo_extremo_a__activo__cuarto',
                'puerto_fo_extremo_b__activo__cuarto',
            ).get(pk=pk, eliminado=False)
        except Enlace.DoesNotExist:
            return Response({'detail': 'Enlace no encontrado.'}, status=404)

        info = analizar_camino_enlace(enlace)
        coord_by_room = _coord_by_room()
        rooms = info.get('room_path') or []
        coords = _dedupe_coords([coord_by_room.get(room_id) for room_id in rooms])

        pasos = []
        for paso in info.get('path_steps', []):
            pasos.append({
                'segment_id': paso.get('segment_id'),
                'source_room_id': paso.get('source_room_id'),
                'target_room_id': paso.get('target_room_id'),
                'source_coords': coord_by_room.get(paso.get('source_room_id')),
                'target_coords': coord_by_room.get(paso.get('target_room_id')),
                'reversed': paso.get('reversed', False),
            })

        return Response({
            'id': enlace.id,
            'codigo_enlace': enlace.codigo_enlace,
            'servicio': enlace.servicio.descripcion if enlace.servicio else '',
            'estado': enlace.estado,
            'completo': info.get('completo', False),
            'motivo': info.get('motivo', ''),
            'room_path': rooms,
            'odf_path': info.get('odf_path', []),
            'segment_path': info.get('segment_path', []),
            'pasos': pasos,
            'geometry': (
                {'type': 'LineString', 'coordinates': coords}
                if len(coords) >= 2
                else None
            ),
        })


# ==========================================================================
# Resumen estadístico.
# ==========================================================================

class GisResumenView(APIView):
    """Indicadores globales de la infraestructura para el panel del SIG."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        total_cuartos = Cuarto.objects.count()
        cuartos_habilitados = Cuarto.objects.filter(estado=1).count()
        cuartos_geo = (
            Cuarto.objects.exclude(latitud__isnull=True)
            .exclude(longitud__isnull=True)
            .count()
        )

        total_activos = Activo.objects.count()
        activos_habilitados = Activo.objects.filter(estado=1).count()

        total_odfs = Odf.objects.count()
        total_puertos_odf = int(Odf.objects.aggregate(t=Sum('cant_puertos'))['t'] or 0)
        puertos_ocupados = PuertosOdf.objects.filter(estado=2).count()
        puertos_disponibles = max(total_puertos_odf - puertos_ocupados, 0)

        total_cables = Cable.objects.count()
        hilos_totales = int(Cable.objects.aggregate(t=Sum('cant_hilos'))['t'] or 0)
        hilos_ocupados = int(
            ConexionCableOdf.objects.aggregate(t=Sum('cant_hilos'))['t'] or 0
        )
        hilos_disponibles = max(hilos_totales - hilos_ocupados, 0)

        enlaces = list(Enlace.objects.filter(eliminado=False))
        total_enlaces = len(enlaces)
        enlaces_completos = 0
        for enlace in enlaces:
            if analizar_camino_enlace(enlace).get('completo'):
                enlaces_completos += 1

        cobertura_geo = (
            round((cuartos_geo / total_cuartos) * 100, 1) if total_cuartos else 0
        )
        ocupacion_puertos = (
            round((puertos_ocupados / total_puertos_odf) * 100, 1)
            if total_puertos_odf
            else 0
        )
        ocupacion_hilos = (
            round((hilos_ocupados / hilos_totales) * 100, 1) if hilos_totales else 0
        )

        return Response({
            'cuartos': {
                'total': total_cuartos,
                'habilitados': cuartos_habilitados,
                'geolocalizados': cuartos_geo,
                'sin_geolocalizar': total_cuartos - cuartos_geo,
                'cobertura_geo': cobertura_geo,
            },
            'activos': {
                'total': total_activos,
                'habilitados': activos_habilitados,
            },
            'odfs': {
                'total': total_odfs,
                'puertos_total': total_puertos_odf,
                'puertos_ocupados': puertos_ocupados,
                'puertos_disponibles': puertos_disponibles,
                'ocupacion': ocupacion_puertos,
            },
            'cables': {
                'total': total_cables,
                'hilos_total': hilos_totales,
                'hilos_ocupados': hilos_ocupados,
                'hilos_disponibles': hilos_disponibles,
                'ocupacion': ocupacion_hilos,
            },
            'enlaces': {
                'total': total_enlaces,
                'completos': enlaces_completos,
                'incompletos': total_enlaces - enlaces_completos,
            },
        })


# ==========================================================================
# Configuración del mapa / teselas offline.
# ==========================================================================

def _tiles_dir():
    return getattr(settings, 'GIS_TILES_DIR', os.path.join(settings.BASE_DIR, 'tiles'))


def _mbtiles_path():
    return getattr(
        settings,
        'GIS_MBTILES_PATH',
        os.path.join(_tiles_dir(), 'basemap.mbtiles'),
    )


def _offline_tiles_available():
    mbtiles = _mbtiles_path()
    if mbtiles and os.path.isfile(mbtiles):
        return True
    directory = _tiles_dir()
    if directory and os.path.isdir(directory):
        try:
            return bool(os.listdir(directory))
        except OSError:
            return False
    return False


# --------------------------------------------------------------------------
# Mapa base vectorial (GeoJSON generado por `manage.py import_osm`).
# --------------------------------------------------------------------------

_BASEMAP_CACHE = {'mtime': None, 'data': None}


def _basemap_path():
    return getattr(
        settings,
        'GIS_BASEMAP_GEOJSON',
        os.path.join(settings.BASE_DIR, 'gis_data', 'basemap.geojson'),
    )


def _load_basemap():
    """Lee el GeoJSON del mapa base, cacheándolo en memoria por fecha."""
    path = _basemap_path()
    if not path or not os.path.isfile(path):
        return None
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return None

    if _BASEMAP_CACHE['data'] is not None and _BASEMAP_CACHE['mtime'] == mtime:
        return _BASEMAP_CACHE['data']

    try:
        with open(path, 'r', encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None

    if not isinstance(data, dict) or data.get('type') != 'FeatureCollection':
        return None

    _BASEMAP_CACHE['mtime'] = mtime
    _BASEMAP_CACHE['data'] = data
    return data


def _basemap_info():
    data = _load_basemap()
    if not data:
        return None
    meta = data.get('meta') or {}
    return {
        'vector': True,
        'url': '/api/gis/basemap/',
        'name': meta.get('name') or 'Mapa base vectorial',
        'source': meta.get('source') or 'OpenStreetMap',
        'bounds': meta.get('bounds'),
        'center': meta.get('center'),
        'zoom': meta.get('zoom') or 15,
        'features': meta.get('features') or len(data.get('features') or []),
        'layers': meta.get('layers') or {},
    }


class GisBasemapView(APIView):
    """Mapa base vectorial offline (GeoJSON) para Leaflet."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = _load_basemap()
        if not data:
            return Response(
                {
                    'detail': (
                        'Mapa base vectorial no disponible. Ejecute '
                        '`python manage.py import_osm <archivo.osm>`.'
                    )
                },
                status=404,
            )
        response = Response(data)
        response['Cache-Control'] = 'public, max-age=3600'
        return response


class GisMetaView(APIView):
    """Configuración que el frontend usa para montar el mapa."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        features = _cuartos_features(solo_geo=True)
        coords = [
            f['geometry']['coordinates']
            for f in features
            if f['geometry'] is not None
        ]
        bounds = _bbox_from_points(coords)
        center = None
        if bounds:
            center = [
                (bounds[0][0] + bounds[1][0]) / 2,
                (bounds[0][1] + bounds[1][1]) / 2,
            ]

        basemap = _basemap_info()
        zoom = 13
        if basemap:
            bounds = basemap.get('bounds') or bounds
            center = basemap.get('center') or center
            zoom = basemap.get('zoom') or 15

        offline = _offline_tiles_available()
        return Response({
            'offline_tiles': offline,
            'tile_url': '/tiles/{z}/{x}/{y}.png',
            'tiles_dir': _tiles_dir() if offline else None,
            'basemap': basemap,
            'bounds': bounds,
            'center': center,
            'zoom': zoom,
            'cuartos_geolocalizados': len(features),
        })


def _tile_response(data):
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        content_type = 'image/png'
    elif data[:2] == b'\xff\xd8':
        content_type = 'image/jpeg'
    elif data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        content_type = 'image/webp'
    else:
        content_type = 'application/octet-stream'

    response = HttpResponse(data, content_type=content_type)
    response['Cache-Control'] = 'public, max-age=86400'
    return response


def _read_mbtiles_tile(path, z, x, y):
    # MBTiles usa esquema TMS: la fila Y está invertida respecto a XYZ/Leaflet.
    tms_y = (2 ** z) - 1 - y
    try:
        connection = sqlite3.connect(path)
        try:
            row = connection.execute(
                'SELECT tile_data FROM tiles '
                'WHERE zoom_level = ? AND tile_column = ? AND tile_row = ?',
                (z, x, tms_y),
            ).fetchone()
        finally:
            connection.close()
        return row[0] if row else None
    except sqlite3.Error:
        return None


class MapTileView(View):
    """
    Sirve teselas del mapa base sin conexión.

    Prioriza un archivo ``basemap.mbtiles`` (formato único, fácil de copiar) y,
    si no existe, busca una estructura de carpetas ``<z>/<x>/<y>.png``.
    """

    def get(self, request, z, x, y):
        mbtiles = _mbtiles_path()
        if mbtiles and os.path.isfile(mbtiles):
            data = _read_mbtiles_tile(mbtiles, int(z), int(x), int(y))
            if data:
                return _tile_response(data)

        directory = _tiles_dir()
        if directory:
            for ext in ('png', 'jpg', 'jpeg', 'webp'):
                path = os.path.join(directory, str(z), str(x), f'{y}.{ext}')
                if os.path.isfile(path):
                    with open(path, 'rb') as tile:
                        return _tile_response(tile.read())

        raise Http404('Tesela no encontrada')
